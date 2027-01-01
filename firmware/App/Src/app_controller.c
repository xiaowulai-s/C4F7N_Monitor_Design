/**
 * 文件名称：app_controller.c
 * 功能说明：系统总控制器核心：报警状态机、排风联锁矩阵、语音播报调度、参数两步提交与标定状态机。
 * 所属项目：电力行业全氟异丁腈（C4F7N）泄漏报警监控系统 - 主控制机固件
 * 编码说明：本文件采用 GBK (ANSI 936) 编码保存。在 Keil 中可直接编辑保存；
 *           若用 VS Code 编辑，请按 GB2312/GBK 打开并保存，切勿另存为 UTF-8。
 */
#include "app_controller.h"
#include "app_config.h"
#include "app_platform.h"
#include "app_util.h"
#include "app_param.h"
#include "modbus_rtu.h"
#include "svc_probe.h"
#include "svc_person.h"
#include "svc_voice.h"
#include "svc_alarm.h"
#include "svc_fan.h"
#include "svc_event.h"
#include "comm_north.h"
#include <string.h>
#include <stdio.h>
#include <math.h>

/* Business logic DI indices (0-based) */
#define DI_I_DOOR_OUT      0u
#define DI_I_DOOR_IN       1u
#define DI_I_MMWAVE        2u
#define DI_I_MUTE_BTN      3u
#define DI_I_RESET_BTN     4u
#define DI_I_ESTOP         5u
#define DI_I_MAINT         6u
#define DI_I_DOOR_MAG      7u
#define DI_I_FAN_BASE      8u   /* per fan: +0 SA_auto, +1 SA_man, +2 KM_run, +3 FR_fault */
#define DI_I_AC_LOSS       24u  /* DI25 optional AC-loss dry contact (1 = mains lost) */

/* Business logic DO indices (0-based) */
#define DO_I_LEAK_IN       0u   /* DO1 indoor red strobe */
#define DO_I_LEAK_OUT      1u   /* DO2 outdoor red strobe */
#define DO_I_FAULT         2u   /* DO3 yellow fault lamp / buzzer */
#define DO_I_KA_FS         3u   /* DO4 KA_FS coil-enable dry contact (1 = KA_FS energized = normal) */
#define DO_I_KA1           4u   /* DO5..DO8 = fan start command dry contacts */
#define DO_I_TOTAL_LEAK    8u   /* DO9 total gas alarm dry contact */
#define DO_I_TOTAL_FAULT   9u   /* DO10 total fault dry contact */
#define DO_I_ACCESS        10u  /* DO11 optional access control alarm */
#define DO_I_AMP_EN        11u  /* DO12 amplifier enable / spare */

static AppController_t s_ctrl;
static uint8_t s_prev_mute_btn = 0;
static uint8_t s_prev_reset_btn = 0;

AppController_t *Ctrl_Get(void) { return &s_ctrl; }

uint8_t Ctrl_IsAnyAlarm(void)
{
    return (s_ctrl.sys_state == SYS_ALARM_L1 || s_ctrl.sys_state == SYS_ALARM_L2) ? 1u : 0u;
}

/* 判断是否存在“受保护的安全排风”（浓度报警、吹扫、上电自检吹扫、探头故障安全排风）。
 * 注意：不包含 remote_vent_on，否则远程启动后会被当成受保护状态导致永远无法远程停止（自锁死）。 */
static uint8_t is_protected_vent_active(void)
{
    uint32_t now = App_GetPlatform()->get_tick_ms();
    uint8_t fault_vent = (Probe_AnyEnabledFault() && s_ctrl.params.auto_vent_on_probe_fault) ? 1u : 0u;
    return (s_ctrl.sys_state == SYS_ALARM_L1 || s_ctrl.sys_state == SYS_ALARM_L2 ||
            s_ctrl.sys_state == SYS_BLOWDOWN || now < s_ctrl.poweron_force_until_ms ||
            fault_vent) ? 1u : 0u;
}

uint8_t Ctrl_IsSafetyVentActive(void)
{
    return (is_protected_vent_active() || s_ctrl.remote_vent_on) ? 1u : 0u;
}

/* 系统初始化：优先用 Flash 里 CRC 正确的参数，失败用默认值；上电默认进入一段安全吹扫，
 * 在摸清现场气体环境前先排风（Fail-safe 思路）。 */
void App_Init(const ParamStore_t *loaded_params)
{
    memset(&s_ctrl, 0, sizeof(s_ctrl));
    if (loaded_params && Param_ValidateAndClamp((ParamStore_t *)loaded_params)) {
        s_ctrl.params = *loaded_params;
        Param_Finalize(&s_ctrl.params);
    } else {
        Param_LoadDefaults(&s_ctrl.params);
    }
    s_ctrl.pending_params = s_ctrl.params;

    Probe_InitDefaultConfig();
    Fan_Init();
    Person_Init();
    Voice_Init();
    Event_Init();
    North_Init();

    uint32_t now = App_GetPlatform()->get_tick_ms();
    s_ctrl.poweron_force_until_ms = now + (uint32_t)s_ctrl.params.poweron_vent_s * 1000u;
    if (s_ctrl.params.poweron_vent_s > 0u) {
        s_ctrl.sys_state = SYS_PRE_VENT;
        s_ctrl.prevent_until_ms = now + (uint32_t)s_ctrl.params.poweron_vent_s * 1000u;
    } else {
        s_ctrl.sys_state = SYS_NORMAL;
    }
    s_ctrl.last_100ms_ms = now;
    s_ctrl.last_enter_voice_ms = now - ((uint32_t)s_ctrl.params.enter_voice_gap_s * 1000u);

    Event_Push(EVT_POWER_ON, APP_FW_VERSION_MAJOR, 0u, 0.0f, 0.0f);

    /* Initialize safe outputs immediately (KA_FS held energized by default hardware pull-down state) */
    App_GetPlatform()->set_do(DO_I_KA_FS, 1u);
}

static void write_fan_cmds(void)
{
    for (uint8_t i = 0; i < FAN_GROUP_COUNT; i++) {
        FanGroup_t *f = Fan_Get(i);
        if (f) App_GetPlatform()->set_do((uint8_t)(DO_I_KA1 + i), f->cmd_on);
    }
}

/* Build concentration text representing worst-case enabled probes */
/* 生成人员进入播报文案：取全部有效探头的“最大 C4F7N 浓度”和“最低 O2 浓度”作为室内最不利安全指标。 */
static void build_entry_text(char *buf, unsigned int cap, uint8_t open_fan)
{
    float max_ppm = 0.0f, min_o2 = 20.9f;
    uint8_t found = 0, any_bad = 0;
    ProbeCh_t *arr = Probe_GetArray();
    for (uint8_t i = 0; i < MAX_PROBES; i++) {
        if (!arr[i].enabled) continue;
        if (arr[i].quality == Q_FAULT) { any_bad = 1; continue; }
        if (arr[i].ppm > max_ppm) max_ppm = arr[i].ppm;
        if (arr[i].o2 < min_o2) min_o2 = arr[i].o2;
        found = 1;
    }

    char ppm_cn[64], o2_cn[64];
    fmt_int_cn((unsigned int)(max_ppm + 0.5f), ppm_cn, sizeof(ppm_cn));
    fmt_o2_cn(min_o2, o2_cn, sizeof(o2_cn));

    if (any_bad || !found) {
        snprintf(buf, cap, "请注意，部分探测器异常或预热中，已开启排风。当前氧气浓度约%s，请谨慎进入。", o2_cn);
    } else if (max_ppm >= s_ctrl.params.c4f7n.th1 || min_o2 <= s_ctrl.params.o2.th1) {
        snprintf(buf, cap, "警告！当前全氟异丁腈浓度%s%s，氧气浓度%s，浓度异常，请注意安全。",
                 ppm_cn, TTS_UNIT_PPM, o2_cn);
    } else {
        snprintf(buf, cap, "请注意，当前室内全氟异丁腈浓度%s%s，氧气浓度%s，浓度正常。%s",
                 ppm_cn, TTS_UNIT_PPM, o2_cn,
                 open_fan ? "排风机已开启。" : "检修闭锁中，风机保持原状态。");
    }
}

static void build_alarm_text(char *buf, unsigned int cap, uint8_t is_l2)
{
    float max_ppm = 0.0f, min_o2 = 20.9f;
    ProbeCh_t *arr = Probe_GetArray();
    for (uint8_t i = 0; i < MAX_PROBES; i++) {
        if (!arr[i].enabled || arr[i].quality == Q_FAULT) continue;
        if (arr[i].ppm > max_ppm) max_ppm = arr[i].ppm;
        if (arr[i].o2 < min_o2) min_o2 = arr[i].o2;
    }
    char ppm_cn[64], o2_cn[64];
    fmt_int_cn((unsigned int)(max_ppm + 0.5f), ppm_cn, sizeof(ppm_cn));
    fmt_o2_cn(min_o2, o2_cn, sizeof(o2_cn));
    if (is_l2) {
        snprintf(buf, cap, "严重警报！氧气浓度偏低或气体严重泄漏，氧气浓度%s，全氟异丁腈浓度%s%s，人员立即撤离监控室，严禁盲目进入施救！",
                 o2_cn, ppm_cn, TTS_UNIT_PPM);
    } else {
        snprintf(buf, cap, "警报！室内气体浓度异常，全氟异丁腈浓度%s%s，氧气浓度%s，事故风机已启动，请注意安全。",
                 ppm_cn, TTS_UNIT_PPM, o2_cn);
    }
}

static uint8_t reg_to_param_u16(uint16_t val, uint16_t min_v, uint16_t max_v)
{
    if (val < min_v || val > max_v) return 0u;
    return 1u;
}

static void params_to_regs(const ParamStore_t *p, uint16_t out[PARAM_STAGE_COUNT])
{
    out[0]  = (uint16_t)(p->c4f7n.th1 + 0.5f);
    out[1]  = (uint16_t)(p->c4f7n.th2 + 0.5f);
    out[2]  = (uint16_t)(p->c4f7n.rec + 0.5f);
    out[3]  = p->c4f7n.ton_s;
    out[4]  = p->c4f7n.toff_s;
    out[5]  = (uint16_t)(p->o2.th1 * 10.0f + 0.5f);
    out[6]  = (uint16_t)(p->o2.th2 * 10.0f + 0.5f);
    out[7]  = (uint16_t)(p->o2.rec * 10.0f + 0.5f);
    out[8]  = p->o2.ton_s;
    out[9]  = p->o2.toff_s;
    out[10] = p->prevent_min_run_s;
    out[11] = p->blowdown_s;
    out[12] = p->enter_voice_gap_s;
    out[13] = p->fan_feedback_timeout_s;
    out[14] = p->auto_vent_on_probe_fault;
    out[15] = p->use_mmwave_to_stop;
    out[16] = p->enable_door_lock_l2;
    out[17] = p->prevent_fan_count;
    out[18] = p->poweron_vent_s;
}

void Ctrl_GetParamsAsRegs(uint16_t *out)
{
    if (!out) return;
    params_to_regs(&s_ctrl.params, out);
}

/* 参数暂存写入：只写入 pending_params 暂存区并做单项范围检查，不立即影响现场运行，必须提交后才生效。 */
void Ctrl_StageParamWrite(uint16_t reg, uint16_t value)
{
    uint16_t idx = (uint16_t)(reg - PARAM_STAGE_BASE);
    if (idx >= PARAM_STAGE_COUNT) return;
    ParamStore_t *p = &s_ctrl.pending_params;

    switch (idx) {
    case 0: if (!reg_to_param_u16(value, 50u, 1000u)) return; p->c4f7n.th1 = (float)value; break;
    case 1: if (!reg_to_param_u16(value, 60u, 2000u)) return; p->c4f7n.th2 = (float)value; break;
    case 2: if (!reg_to_param_u16(value, 10u, 990u)) return;  p->c4f7n.rec = (float)value; break;
    case 3: if (!reg_to_param_u16(value, 1u, 30u)) return;    p->c4f7n.ton_s = value; break;
    case 4: if (!reg_to_param_u16(value, 10u, 600u)) return;  p->c4f7n.toff_s = value; break;
    case 5: if (!reg_to_param_u16(value, 180u, 205u)) return; p->o2.th1 = (float)value / 10.0f; break;
    case 6: if (!reg_to_param_u16(value, 150u, 200u)) return; p->o2.th2 = (float)value / 10.0f; break;
    case 7: if (!reg_to_param_u16(value, 181u, 210u)) return; p->o2.rec = (float)value / 10.0f; break;
    case 8: if (!reg_to_param_u16(value, 1u, 30u)) return;    p->o2.ton_s = value; break;
    case 9: if (!reg_to_param_u16(value, 10u, 600u)) return;  p->o2.toff_s = value; break;
    case 10: if (!reg_to_param_u16(value, 60u, 7200u)) return; p->prevent_min_run_s = value; break;
    case 11: if (!reg_to_param_u16(value, 60u, 3600u)) return; p->blowdown_s = value; break;
    case 12: if (!reg_to_param_u16(value, 10u, 300u)) return;  p->enter_voice_gap_s = value; break;
    case 13: if (!reg_to_param_u16(value, 5u, 30u)) return;    p->fan_feedback_timeout_s = value; break;
    case 14: p->auto_vent_on_probe_fault = value ? 1u : 0u; break;
    case 15: p->use_mmwave_to_stop = value ? 1u : 0u; break;
    case 16: p->enable_door_lock_l2 = value ? 1u : 0u; break;
    case 17: if (!reg_to_param_u16(value, 1u, FAN_GROUP_COUNT)) return; p->prevent_fan_count = value; break;
    case 18: if (!reg_to_param_u16(value, 0u, 600u)) return;   p->poweron_vent_s = value; break;
    default: return;
    }
    s_ctrl.pending_dirty = 1u;
}

uint16_t Ctrl_StageParamRead(uint16_t reg)
{
    if (reg < PARAM_STAGE_BASE || reg >= (uint16_t)(PARAM_STAGE_BASE + PARAM_STAGE_COUNT)) return 0u;
    uint16_t tmp[PARAM_STAGE_COUNT];
    params_to_regs(s_ctrl.pending_dirty ? &s_ctrl.pending_params : &s_ctrl.params, tmp);
    return tmp[reg - PARAM_STAGE_BASE];
}

/* 参数提交：做交叉阈值关系校验（防止用户把恢复值改得比报警值还高），通过后写入内部 Flash 双备份并记审计事件 */
uint8_t Ctrl_CommitParams(void)
{
    if (!s_ctrl.pending_dirty) return MB_EX_NONE;
    ParamStore_t candidate = s_ctrl.pending_params;

    /* Cross-field safety validation before applying */
    if (!(candidate.c4f7n.rec < candidate.c4f7n.th1 && candidate.c4f7n.th2 > candidate.c4f7n.th1)) {
        return MB_EX_VALUE;
    }
    if (!(candidate.o2.th2 < candidate.o2.th1 && candidate.o2.rec > candidate.o2.th1)) {
        return MB_EX_VALUE;
    }

    candidate.seq = s_ctrl.params.seq + 1u;
    Param_ValidateAndClamp(&candidate);
    Param_Finalize(&candidate);

    s_ctrl.params = candidate;
    s_ctrl.pending_params = candidate;
    s_ctrl.pending_dirty = 0u;

    const PlatformOps_t *ops = App_GetPlatform();
    if (ops->save_params) ops->save_params(&s_ctrl.params);
    Event_Push(EVT_PARAM_CHANGED, candidate.seq, 0u, (float)candidate.c4f7n.th1, (float)candidate.o2.th1);
    return MB_EX_NONE;
}

uint8_t Ctrl_RemoteCommand(uint16_t cmd, uint16_t obj_id)
{
    /* 远程/面板命令执行：
     * 远程启动排风永远允许（安全方向）；远程停止在报警/吹扫/故障排风时拒绝执行；
     * 消音只清语音与本地蜂鸣器，绝不断声光报警灯输出和风机 */
    switch (cmd) {
    case CTRL_CMD_FAN_START:
        /* Safety policy: remote forced ventilation always runs all accident fans (never partial subset). */
        (void)obj_id;
        s_ctrl.remote_vent_on = 1u;
        s_ctrl.last_cmd_result = CMD_RES_OK;
        return CMD_RES_OK;

    case CTRL_CMD_FAN_STOP:
        /* Safety lockout: cannot remotely stop fans during gas/O2 alarm, blowdown or probe-fault safety vent!
         * But remote_vent_on itself can be cancelled here (not counted as protected). */
        if (is_protected_vent_active()) {
            s_ctrl.last_cmd_result = CMD_RES_REJECTED_SAFE;
            return CMD_RES_REJECTED_SAFE;
        }
        s_ctrl.remote_vent_on = 0u;
        s_ctrl.last_cmd_result = CMD_RES_OK;
        return CMD_RES_OK;

    case CTRL_CMD_MUTE:
        /* Mute voice & local buzzer only. Strobe lights, fans, northbound alarm signals remain active. */
        s_ctrl.voice_muted = 1u;
        Voice_ClearCategory(VCAT_ALARM_L1);
        Voice_ClearCategory(VCAT_ALARM_L2);
        Voice_ClearCategory(VCAT_FAN_WARN);
        Voice_ClearCategory(VCAT_FAULT);
        s_ctrl.last_cmd_result = CMD_RES_OK;
        return CMD_RES_OK;

    case CTRL_CMD_PERSON_CLR:
        Person_ResetCount();
        s_ctrl.last_cmd_result = CMD_RES_OK;
        return CMD_RES_OK;

    case CTRL_CMD_UNMUTE_RESET:
        s_ctrl.voice_muted = 0u;
        s_ctrl.last_cmd_result = CMD_RES_OK;
        return CMD_RES_OK;

    default:
        s_ctrl.last_cmd_result = CMD_RES_BAD_ARG;
        return CMD_RES_BAD_ARG;
    }
}

uint8_t Ctrl_RequestCalib(uint16_t probe_index, uint16_t mode, uint16_t gas_ppm)
{
    if (s_ctrl.cal_state != 0u) return MB_EX_DEVICE;
    if (probe_index >= MAX_PROBES || mode < 1u || mode > 2u) return MB_EX_VALUE;
    ProbeCh_t *p = Probe_Get((uint8_t)probe_index);
    if (!p || !p->enabled) return MB_EX_VALUE;
    if (mode == 2u && (gas_ppm < 50u || gas_ppm > 2000u)) return MB_EX_VALUE;

    s_ctrl.cal_probe_idx = (uint8_t)probe_index;
    s_ctrl.cal_gas_val = (mode == 1u) ? 0u : gas_ppm;
    s_ctrl.cal_cmd = mode; /* 1 = zero, 2 = span (matches probe firmware 0x0120 protocol) */
    s_ctrl.cal_state = 1u;
    s_ctrl.cal_next_ms = App_GetPlatform()->get_tick_ms();
    return MB_EX_NONE;
}

/* 非阻塞三步标定状态机：1 发解锁密码 -> 2 写标气浓度值 -> 3 发零点/跨度标定命令。
 * 每一步都先判断探头总线是否空闲（!Probe_AnyBusBusy），避免与正常轮询帧在 485 半双工总线上撞车。 */
static void calibration_step(uint32_t now)
{
    if (s_ctrl.cal_state == 0u) return;
    if ((int32_t)(now - s_ctrl.cal_next_ms) < 0) return;

    switch (s_ctrl.cal_state) {
    case 1u: /* unlock */
        if (Probe_AnyBusBusy()) return;
        Probe_SendWriteReg(s_ctrl.cal_probe_idx, 0x01FFu, 0xA55Au);
        s_ctrl.cal_next_ms = now + 250u;
        s_ctrl.cal_state = 2u;
        break;
    case 2u: /* set span gas concentration value */
        if (Probe_AnyBusBusy()) return;
        Probe_SendWriteReg(s_ctrl.cal_probe_idx, 0x0121u, s_ctrl.cal_gas_val);
        s_ctrl.cal_next_ms = now + 250u;
        s_ctrl.cal_state = 3u;
        break;
    case 3u: /* send calibration command */
        if (Probe_AnyBusBusy()) return;
        Probe_SendWriteReg(s_ctrl.cal_probe_idx, 0x0120u, s_ctrl.cal_cmd);
        s_ctrl.cal_next_ms = now + 1500u;
        s_ctrl.cal_state = 4u;
        break;
    case 4u:
    default:
        Event_Push(EVT_CALIBRATION, s_ctrl.cal_probe_idx, 0u, (float)s_ctrl.cal_cmd, (float)s_ctrl.cal_gas_val);
        s_ctrl.cal_state = 0u;
        break;
    }
}

/* 安全控制核心步进（固定 100ms 执行一次）：包含通道扫描、状态机迁移、风机联锁、输出驱动与语音节流 */
static void control_step_100ms(uint32_t now)
{
    /* 1. Per-channel alarm step for all configured probes */
    uint8_t any_l1 = 0, any_l2 = 0;
    uint16_t alarm_bm = 0, fault_bm = 0;
    ProbeCh_t *arr = Probe_GetArray();

    for (uint8_t i = 0; i < MAX_PROBES; i++) {
        ProbeCh_t *p = &arr[i];
        Alarm_StepChannel(100u, &s_ctrl.params.c4f7n, p->enabled, p->quality, p->dev_status, p->ppm, p->raw_ppm, p->sample_seq, &s_ctrl.ch_alarm[i][0]);
        Alarm_StepChannel(100u, &s_ctrl.params.o2, p->enabled, p->quality, p->dev_status, p->o2, p->raw_o2, p->sample_seq, &s_ctrl.ch_alarm[i][1]);

        uint8_t pa1 = (s_ctrl.ch_alarm[i][0].alm1 || s_ctrl.ch_alarm[i][1].alm1 || s_ctrl.ch_alarm[i][0].alm2 || s_ctrl.ch_alarm[i][1].alm2) ? 1u : 0u;
        uint8_t pa2 = (s_ctrl.ch_alarm[i][0].alm2 || s_ctrl.ch_alarm[i][1].alm2) ? 1u : 0u;
        if (pa1) {
            any_l1 = 1u;
            if (i < 16u) alarm_bm |= (uint16_t)(1u << i);
        }
        if (pa2) any_l2 = 1u;
        if (p->enabled && (p->quality == Q_FAULT || (p->dev_status & PST_FAULT))) {
            if (i < 16u) fault_bm |= (uint16_t)(1u << i);
        }
    }
    s_ctrl.alarm_bitmap = alarm_bm;
    s_ctrl.fault_bitmap = fault_bm;

    /* 2. Aggregate inputs and fault flags */
    uint8_t maint_lock = App_GetPlatform()->read_di(DI_I_MAINT);
    uint8_t estop = App_GetPlatform()->read_di(DI_I_ESTOP);
    uint8_t ac_loss = App_GetPlatform()->read_di(DI_I_AC_LOSS);
    uint8_t probe_fault = Probe_AnyEnabledFault() || Probe_AnyEnabledOffline();
    uint8_t fan_fault = Fan_AnyFault();

    if (maint_lock != s_ctrl.prev_maint_lock) {
        Event_Push(maint_lock ? EVT_MAINT_LOCK_ON : EVT_MAINT_LOCK_OFF, 0u, 1u, 0.0f, 0.0f);
        s_ctrl.prev_maint_lock = maint_lock;
    }
    if (estop != s_ctrl.prev_estop) {
        if (estop) Event_Push(EVT_ESTOP_ON, 0u, 2u, 0.0f, 0.0f);
        s_ctrl.prev_estop = estop;
    }
    s_ctrl.maint_lock = maint_lock;

    uint8_t any_fault = (uint8_t)(probe_fault || fan_fault || estop || ac_loss || Probe_AnyEnabledOffline());

    /* 系统状态迁移优先级：二级报警 > 一级报警 > 报警恢复后吹扫 > 人员进入预通风 > 正常待机。
     * 报警优先于一切普通通风，且状态迁移只改变请求，安全输出在步骤 6 统一执行。 */
    /* 3. System state transitions (strictly alarm-first) */
    SysState_t prev_state = s_ctrl.sys_state;
    if (any_l2) {
        s_ctrl.sys_state = SYS_ALARM_L2;
    } else if (any_l1) {
        s_ctrl.sys_state = SYS_ALARM_L1;
    } else {
        if (s_ctrl.sys_state == SYS_ALARM_L1 || s_ctrl.sys_state == SYS_ALARM_L2) {
            /* All channels recovered (already held for T_off inside channels) -> post-alarm blowdown */
            s_ctrl.sys_state = SYS_BLOWDOWN;
            s_ctrl.blowdown_until_ms = now + (uint32_t)s_ctrl.params.blowdown_s * 1000u;
            Event_Push(EVT_BLOWDOWN_ON, s_ctrl.params.blowdown_s, 0u, 0.0f, 0.0f);
            if (!s_ctrl.voice_muted) {
                Voice_Submit(VOICE_PRIO_ENTER, VCAT_INFO, "气体浓度已恢复正常，风机继续吹扫通风，请勿立即进入低洼区域。");
            }
        } else if (s_ctrl.sys_state == SYS_BLOWDOWN) {
            if (now < s_ctrl.poweron_force_until_ms) {
                /* stay in blowdown/pre-vent during initial power-on purge */
            } else if ((int32_t)(now - s_ctrl.blowdown_until_ms) >= 0) {
                s_ctrl.sys_state = SYS_NORMAL;
            }
        }

        if (s_ctrl.sys_state == SYS_NORMAL || s_ctrl.sys_state == SYS_PRE_VENT) {
            /* Maintenance lock blocks auto pre-ventilation on personnel entry (protects maintenance personnel) */
            if (maint_lock && s_ctrl.sys_state == SYS_PRE_VENT && now >= s_ctrl.poweron_force_until_ms) {
                s_ctrl.sys_state = SYS_NORMAL;
            }
            if (s_ctrl.sys_state == SYS_PRE_VENT) {
                if ((int32_t)(now - s_ctrl.prevent_until_ms) >= 0 && now >= s_ctrl.poweron_force_until_ms) {
                    uint8_t can_stop = 1u;
                    if (s_ctrl.params.use_mmwave_to_stop && Person_IsMmwavePresent()) can_stop = 0u;
                    if (can_stop) {
                        s_ctrl.sys_state = SYS_NORMAL;
                        Event_Push(EVT_PREVENT_OFF, 0u, 0u, 0.0f, 0.0f);
                    } else {
                        s_ctrl.prevent_until_ms = now + 60000u;
                    }
                }
            }
        }

        /* Consume edge events from person service */
        if (Person_ConsumeLeave()) {
            Event_Push(EVT_PERSON_LEAVE, Person_GetCount(), 0u, (float)Person_GetCount(), 0.0f);
        }
        if (Person_ConsumeEnter()) {
            Event_Push(EVT_PERSON_ENTER, Person_GetCount(), 0u, (float)Person_GetCount(), 0.0f);
            uint8_t will_prevent = (s_ctrl.sys_state == SYS_NORMAL || s_ctrl.sys_state == SYS_PRE_VENT) && !maint_lock;
            if (will_prevent) {
                if (s_ctrl.sys_state != SYS_PRE_VENT) Event_Push(EVT_PREVENT_ON, 0u, 0u, 0.0f, 0.0f);
                s_ctrl.sys_state = SYS_PRE_VENT;
                s_ctrl.prevent_until_ms = now + (uint32_t)s_ctrl.params.prevent_min_run_s * 1000u;
            }
            if (!s_ctrl.voice_muted && (uint32_t)(now - s_ctrl.last_enter_voice_ms) >= (uint32_t)s_ctrl.params.enter_voice_gap_s * 1000u) {
                s_ctrl.last_enter_voice_ms = now;
                char text[VOICE_TEXT_MAX];
                build_entry_text(text, sizeof(text), will_prevent);
                Voice_Submit(VOICE_PRIO_ENTER, VCAT_ENTER, text);
            }
        }

        /* Initial power-on purge expiry: return PRE_VENT to NORMAL cleanly */
        if (prev_state == SYS_PRE_VENT && now < s_ctrl.poweron_force_until_ms) {
            /* keep */
        }
    }

    if (prev_state != s_ctrl.sys_state) {
        if (s_ctrl.sys_state == SYS_ALARM_L1 && prev_state != SYS_ALARM_L2) {
            Event_Push(EVT_ALARM_L1_ON, alarm_bm, 2u, arr[0].ppm, arr[0].o2);
        } else if (s_ctrl.sys_state == SYS_ALARM_L2 && prev_state != SYS_ALARM_L2) {
            Event_Push(EVT_ALARM_L2_ON, alarm_bm, 2u, arr[0].ppm, arr[0].o2);
        } else if ((prev_state == SYS_ALARM_L1 || prev_state == SYS_ALARM_L2) &&
                   (s_ctrl.sys_state != SYS_ALARM_L1 && s_ctrl.sys_state != SYS_ALARM_L2)) {
            Event_Push(EVT_ALARM_CLEAR, alarm_bm, 0u, 0.0f, 0.0f);
        }
    }
    s_ctrl.prev_any_l1 = any_l1;
    s_ctrl.prev_any_l2 = any_l2;

    /* 4. Safety ventilation demand */
    uint8_t fault_safe_vent = (probe_fault && s_ctrl.params.auto_vent_on_probe_fault) ? 1u : 0u;
    uint8_t poweron_force = (now < s_ctrl.poweron_force_until_ms) ? 1u : 0u;
    uint8_t force_vent = (s_ctrl.sys_state == SYS_ALARM_L1 || s_ctrl.sys_state == SYS_ALARM_L2 ||
                          s_ctrl.sys_state == SYS_BLOWDOWN || poweron_force || fault_safe_vent) ? 1u : 0u;
    uint8_t prevent_active = (s_ctrl.sys_state == SYS_PRE_VENT && !maint_lock) ? 1u : 0u;

    Fan_Step(now, force_vent, prevent_active, s_ctrl.remote_vent_on,
             s_ctrl.params.fan_feedback_timeout_s, (uint8_t)s_ctrl.params.prevent_fan_count);
    write_fan_cmds();

    /* 5. Check SA positions: warn if safety ventilation is demanded but any group is not in AUTO */
    uint8_t sa_warn = 0;
    if (force_vent || s_ctrl.remote_vent_on) {
        for (uint8_t i = 0; i < FAN_GROUP_COUNT; i++) {
            FanGroup_t *f = Fan_Get(i);
            if (f && !f->auto_pos) { sa_warn = 1u; break; }
        }
    }
    s_ctrl.fan_not_auto_warn = sa_warn;

    /* 驱动安全输出：
     * - 声光报警灯（DO1/DO2）与总泄漏干接点（DO9）只看是否处于报警状态，消音不影响它们；
     * - KA_FS 输出（DO4）：平时吸合（1）允许不排风，需强制排风时断开（0），KA_FS 失电后其外部常闭触点闭合强启风机。 */
    /* 6. Drive discrete safety outputs */
    uint8_t alarm_any = Ctrl_IsAnyAlarm();
    const PlatformOps_t *ops = App_GetPlatform();
    ops->set_do(DO_I_LEAK_IN, alarm_any);
    ops->set_do(DO_I_LEAK_OUT, alarm_any);
    ops->set_do(DO_I_FAULT, (uint8_t)(any_fault || sa_warn));
    ops->set_do(DO_I_TOTAL_LEAK, alarm_any);
    ops->set_do(DO_I_TOTAL_FAULT, (uint8_t)(any_fault || sa_warn));
    ops->set_do(DO_I_ACCESS, (s_ctrl.sys_state == SYS_ALARM_L2 && s_ctrl.params.enable_door_lock_l2) ? 1u : 0u);

    /* KA_FS coil enable (fail-safe relay): 1 = energized (normal), 0 = released (force fan start via NC contacts).
     * Release during: concentration alarm, blowdown, fault-driven safety ventilation, remote forced ventilation,
     * OR automatic release by hardware on MCU reset/power loss/watchdog timeout. */
    uint8_t ka_fs_energize = (force_vent || s_ctrl.remote_vent_on) ? 0u : 1u;
    ops->set_do(DO_I_KA_FS, ka_fs_energize);

    /* 7. Periodic voice prompts (rate-limited & coalesced by category) */
    if (!s_ctrl.voice_muted) {
        if (s_ctrl.sys_state == SYS_ALARM_L2) {
            if ((uint32_t)(now - s_ctrl.last_l2_voice_ms) >= 10000u) {
                s_ctrl.last_l2_voice_ms = now;
                char text[VOICE_TEXT_MAX];
                build_alarm_text(text, sizeof(text), 1u);
                Voice_Submit(VOICE_PRIO_L2, VCAT_ALARM_L2, text);
            }
        } else if (s_ctrl.sys_state == SYS_ALARM_L1) {
            if ((uint32_t)(now - s_ctrl.last_l1_voice_ms) >= 15000u) {
                s_ctrl.last_l1_voice_ms = now;
                char text[VOICE_TEXT_MAX];
                build_alarm_text(text, sizeof(text), 0u);
                Voice_Submit(VOICE_PRIO_L1, VCAT_ALARM_L1, text);
            }
        }

        if (estop) {
            if ((uint32_t)(now - s_ctrl.last_fan_warn_ms) >= 10000u) {
                s_ctrl.last_fan_warn_ms = now;
                Voice_Submit(VOICE_PRIO_FAN_FAIL, VCAT_FAN_WARN, "紧急提示！急停按钮已动作或线路断开，事故排风回路已切断，请立即现场处理！");
            }
        } else if (Fan_AnyStartFail() || sa_warn) {
            if ((uint32_t)(now - s_ctrl.last_fan_warn_ms) >= 30000u) {
                s_ctrl.last_fan_warn_ms = now;
                if (Fan_AnyStartFail()) {
                    Voice_Submit(VOICE_PRIO_FAN_FAIL, VCAT_FAN_WARN, "警告！排风机启动失败，运行反馈异常，请立即现场检查风机！");
                } else {
                    Voice_Submit(VOICE_PRIO_FAN_FAIL, VCAT_FAN_WARN, "警告！气体报警状态下，排风机未处于自动档，自动排风未执行，请立即现场处理！");
                }
            }
        } else if (probe_fault && !alarm_any) {
            if ((uint32_t)(now - s_ctrl.last_fault_voice_ms) >= 60000u) {
                s_ctrl.last_fault_voice_ms = now;
                Voice_Submit(VOICE_PRIO_FAULT, VCAT_FAULT, "注意！探测器故障或通信中断，系统已投入安全排风，请尽快安排检修。");
            }
        }
    }

    /* 8. Status word for HMI / Northbound */
    uint16_t sw = 0u;
    if (s_ctrl.sys_state == SYS_ALARM_L1 || (s_ctrl.sys_state == SYS_ALARM_L2)) sw |= ST_L1_ALARM;
    if (s_ctrl.sys_state == SYS_ALARM_L2) sw |= ST_L2_ALARM;
    if (any_fault || sa_warn) sw |= ST_FAULT;
    if (s_ctrl.sys_state == SYS_PRE_VENT) sw |= ST_PRE_VENT;
    if (s_ctrl.sys_state == SYS_BLOWDOWN || poweron_force) sw |= ST_BLOWDOWN;
    if (Person_IsMmwavePresent() || Person_GetCount() > 0u) sw |= ST_PERSON_PRESENT;
    if (ac_loss) sw |= ST_POWER_LOSS;
    if (maint_lock) sw |= ST_MAINT_LOCK;
    if (estop) sw |= ST_ESTOP;
    if (probe_fault) sw |= ST_PROBE_OFFLINE;
    if (sa_warn) sw |= ST_FAN_NOT_AUTO;
    if (s_ctrl.remote_vent_on) sw |= ST_REMOTE_VENT;
    if (s_ctrl.voice_muted) sw |= ST_MUTED;
    if (ops->tts_is_busy && ops->tts_is_busy()) sw |= ST_VOICE_PLAYING;
    for (uint8_t i = 0; i < MAX_PROBES; i++) {
        if (arr[i].enabled && arr[i].cal_due) { sw |= ST_CAL_DUE; break; }
    }
    s_ctrl.sys_status_word = sw;
}

/* 10ms 周期任务：喂看门狗、处理面板消音/复位按钮、驱动探头轮询、人员感应、风机输入更新、
 * 标定步进、语音队列调度，并按 100ms 累加触发一次安全联锁核心 */
void App_Task10ms(void)
{
    const PlatformOps_t *ops = App_GetPlatform();
    if (!ops) return;
    uint32_t now = ops->get_tick_ms();

    if (ops->wdt_feed) ops->wdt_feed();

    /* Panel physical buttons (edge-triggered) */
    uint8_t mute_btn = ops->read_di(DI_I_MUTE_BTN);
    if (mute_btn && !s_prev_mute_btn) {
        if (s_ctrl.voice_muted) Ctrl_RemoteCommand(CTRL_CMD_UNMUTE_RESET, 0u);
        else Ctrl_RemoteCommand(CTRL_CMD_MUTE, 0u);
    }
    s_prev_mute_btn = mute_btn;

    uint8_t reset_btn = ops->read_di(DI_I_RESET_BTN);
    if (reset_btn && !s_prev_reset_btn) {
        s_ctrl.voice_muted = 0u;
    }
    s_prev_reset_btn = reset_btn;

    Probe_Task(now);
    Person_Update(now, ops->read_di(DI_I_DOOR_OUT), ops->read_di(DI_I_DOOR_IN), ops->read_di(DI_I_MMWAVE));
    for (uint8_t i = 0; i < FAN_GROUP_COUNT; i++) {
        uint8_t base = (uint8_t)(DI_I_FAN_BASE + i * 4u);
        Fan_UpdateInputs(now, i, ops->read_di(base), ops->read_di(base + 1u), ops->read_di(base + 2u), ops->read_di(base + 3u));
    }

    calibration_step(now);
    Voice_Task(now);

    if ((uint32_t)(now - s_ctrl.last_100ms_ms) >= 100u) {
        s_ctrl.last_100ms_ms = now;
        control_step_100ms(now);
    }
}

/* 串口接收帧统一分发：0~2 交给探头采集器；3 (UART4) 作为 Modbus-RTU 从站（站号1）回复 HMI 屏；
 * 4 (UART5) 作为 Modbus-TCP 服务器处理上位机请求 */
void App_OnSerialFrame(uint8_t port_idx, const uint8_t *data, uint16_t len)
{
    if (!data || len == 0u) return;
    if (port_idx < PROBE_BUS_COUNT) {
        Probe_OnFrame(port_idx, data, len, App_GetPlatform()->get_tick_ms());
    } else if (port_idx == PORT_HMI_RTU) {
        /* HMI touchscreen Modbus-RTU slave address = 1 (configurable constant) */
        uint8_t resp[270];
        uint16_t rlen = mb_slave_handle_rtu(1u, data, len, resp, sizeof(resp));
        if (rlen > 0u) {
            App_GetPlatform()->mb_send(PORT_HMI_RTU, resp, rlen);
        }
    } else if (port_idx == PORT_NORTH_TCP) {
        North_Feed(data, len);
    }
}
