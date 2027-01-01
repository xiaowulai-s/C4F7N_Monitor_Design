/**
 * 文件名称：svc_fan.c
 * 功能说明：风机联动控制实现：档位解码、最小运行小时轮值预通风、接触器反馈超时校验。
 * 所属项目：电力行业全氟异丁腈（C4F7N）泄漏报警监控系统 - 主控制机固件
 * 编码说明：本文件采用 GBK (ANSI 936) 编码保存。在 Keil 中可直接编辑保存；
 *           若用 VS Code 编辑，请按 GB2312/GBK 打开并保存，切勿另存为 UTF-8。
 */
#include "svc_fan.h"
#include "svc_event.h"
#include <string.h>

static FanGroup_t s_fan[FAN_GROUP_COUNT];
static uint32_t s_rot_mask = 0u;
static uint8_t  s_prev_prevent = 0u;
static uint32_t s_stop_warn_ms[FAN_GROUP_COUNT];
static uint8_t  s_stop_warn_active[FAN_GROUP_COUNT];
static uint8_t  s_prev_fault_type[FAN_GROUP_COUNT];

void Fan_Init(void)
{
    memset(s_fan, 0, sizeof(s_fan));
    memset(s_stop_warn_ms, 0, sizeof(s_stop_warn_ms));
    memset(s_stop_warn_active, 0, sizeof(s_stop_warn_active));
    memset(s_prev_fault_type, 0, sizeof(s_prev_fault_type));
    s_rot_mask = 0x01u; /* default fan 1 if rotation not yet computed */
    s_prev_prevent = 0u;
}

void Fan_UpdateInputs(uint32_t now_ms, uint8_t idx, uint8_t sa_auto, uint8_t sa_man, uint8_t km_run, uint8_t fr_fault)
{
    if (idx >= FAN_GROUP_COUNT) return;
    FanGroup_t *f = &s_fan[idx];
    f->auto_pos = (sa_auto && !sa_man) ? 1u : 0u;
    f->man_pos  = (sa_man && !sa_auto) ? 1u : 0u;
    f->stop_pos = (!sa_auto && !sa_man) ? 1u : 0u;
    f->sa_fault = (sa_auto && sa_man) ? 1u : 0u;
    f->km_run_fb = km_run ? 1u : 0u;
    f->fr_fault = fr_fault ? 1u : 0u;

    /* Accumulate running minutes for wear-balancing rotation */
    if (f->km_run_fb) {
        if ((uint32_t)(now_ms - f->last_min_tick_ms) >= 60000u) {
            f->run_min_acc += (uint32_t)((now_ms - f->last_min_tick_ms) / 60000u);
            f->last_min_tick_ms = now_ms;
        }
    } else {
        f->last_min_tick_ms = now_ms;
    }
}

/* Select lowest run-hour fans to operate during pre-ventilation */
/* 轮值计算：挑出累计运行分钟数最少的 N 台风机执行日常预通风，均衡磨损延长寿命。
 * 掩码在一次预通风过程中保持不变，避免中途频繁切换风机。 */
static void compute_rotation_mask(uint8_t want)
{
    uint32_t mask = 0u;
    uint8_t picked = 0;
    if (want == 0u) want = 1u;
    if (want > FAN_GROUP_COUNT) want = FAN_GROUP_COUNT;
    while (picked < want) {
        int best = -1;
        for (uint8_t i = 0; i < FAN_GROUP_COUNT; i++) {
            if (mask & (1u << i)) continue;
            if (best < 0 || s_fan[i].run_min_acc < s_fan[best].run_min_acc) best = (int)i;
        }
        if (best < 0) break;
        mask |= (1u << best);
        picked++;
    }
    s_rot_mask = mask;
}

void Fan_Step(uint32_t now_ms, uint8_t force_vent, uint8_t prevent_active, uint8_t remote_vent_on,
              uint16_t fb_timeout_s, uint8_t prevent_fan_count)
{
    if (prevent_active && !s_prev_prevent) {
        compute_rotation_mask(prevent_fan_count);
    }
    s_prev_prevent = prevent_active;
    uint8_t effective_force = (force_vent || remote_vent_on) ? 1u : 0u;

    for (uint8_t i = 0; i < FAN_GROUP_COUNT; i++) {
        FanGroup_t *f = &s_fan[i];
        uint8_t prev_cmd = f->cmd_on;

        if (effective_force) {
            f->cmd_on = 1u;
            f->mode = FAN_FORCE;
        } else if (prevent_active && (s_rot_mask & (1u << i))) {
            f->cmd_on = 1u;
            f->mode = FAN_PREVENT;
        } else {
            f->cmd_on = 0u;
            if (f->fr_fault) f->mode = FAN_FAULT;
            else if (f->km_run_fb) f->mode = FAN_MANUAL_RUN;
            else f->mode = FAN_STOP;
        }

        if (f->cmd_on != prev_cmd) {
            f->cmd_change_ms = now_ms;
            Event_Push(f->cmd_on ? EVT_FAN_CMD_ON : EVT_FAN_CMD_OFF, i + 1u, 0u, (float)f->mode, 0.0f);
        }

        /* Fault type 1: command ON, SA in AUTO, yet KM feedback not received within timeout */
        /* 启动失败判定（fault_type=1）：仅在自动位且命令启动时检查。
         * 手动档下主控命令被 SA 开关物理隔断属于正常，不能误判为接触器坏了。 */
        if (f->cmd_on && f->auto_pos && !f->km_run_fb) {
            if ((uint32_t)(now_ms - f->cmd_change_ms) >= (uint32_t)fb_timeout_s * 1000u) {
                if (f->fault_type != 1u) {
                    f->fault_type = 1u;
                    Event_Push(EVT_FAN_START_FAIL, i + 1u, 2u, (float)fb_timeout_s, 0.0f);
                }
            }
        }
        /* Fault type 2: fan physically running in AUTO while command is OFF for > 15 s (KA_FS active / contactor stuck) */
        /* 非指令运行（fault_type=2）：自动位下主控未发启动命令但风机在转且持续超 15s，
         * 可能为接触器粘连或硬线 KA_FS 故障安全回路动作，给出提示 */
        if (!f->cmd_on && f->km_run_fb && f->auto_pos && !f->fr_fault) {
            if (!s_stop_warn_active[i]) {
                s_stop_warn_active[i] = 1u;
                s_stop_warn_ms[i] = now_ms;
            } else if ((uint32_t)(now_ms - s_stop_warn_ms[i]) >= 15000u) {
                if (f->fault_type == 0u) f->fault_type = 2u;
            }
        } else {
            s_stop_warn_active[i] = 0u;
        }

        /* Clear type 1 when feedback returns or command withdrawn; clear type 2 when fan stops */
        if (f->fault_type == 1u && (f->km_run_fb || !f->cmd_on || !f->auto_pos)) {
            f->fault_type = 0u;
        }
        if (f->fault_type == 2u && (!f->km_run_fb || f->cmd_on || !f->auto_pos)) {
            f->fault_type = 0u;
        }
        if (f->fr_fault) {
            if (f->mode != FAN_FORCE && f->mode != FAN_PREVENT) f->mode = FAN_FAULT;
        }
    }
}

FanGroup_t *Fan_Array(void) { return s_fan; }
FanGroup_t *Fan_Get(uint8_t idx) { return (idx < FAN_GROUP_COUNT) ? &s_fan[idx] : NULL; }

uint8_t Fan_AnyStartFail(void)
{
    for (uint8_t i = 0; i < FAN_GROUP_COUNT; i++) {
        if (s_fan[i].fault_type == 1u) return 1u;
    }
    return 0u;
}

uint8_t Fan_AnyFault(void)
{
    for (uint8_t i = 0; i < FAN_GROUP_COUNT; i++) {
        if (s_fan[i].fr_fault || s_fan[i].fault_type != 0u || s_fan[i].sa_fault) return 1u;
    }
    return 0u;
}
