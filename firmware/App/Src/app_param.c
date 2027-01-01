/**
 * 文件名称：app_param.c
 * 功能说明：参数管理实现：出厂默认安全阈值、数值范围钳制与结构体 CRC32 校验。
 * 所属项目：电力行业全氟异丁腈（C4F7N）泄漏报警监控系统 - 主控制机固件
 * 编码说明：本文件采用 GBK (ANSI 936) 编码保存。在 Keil 中可直接编辑保存；
 *           若用 VS Code 编辑，请按 GB2312/GBK 打开并保存，切勿另存为 UTF-8。
 */
#include "app_param.h"
#include "app_util.h"
#include <string.h>

void Param_LoadDefaults(ParamStore_t *p)
{
    memset(p, 0, sizeof(*p));
    p->magic = PARAM_MAGIC;
    p->version = PARAM_VERSION;
    p->seq = 1;

    /* C4F7N high limit: L1 150 ppm, L2 300 ppm, recover < 120 ppm */
    p->c4f7n.th1 = 150.0f;                        /* 参考厂商 TWA 限值设定一级预警值，最终须按 MSDS 与企业标准确认 */
    p->c4f7n.th2 = 300.0f;
    p->c4f7n.rec = 120.0f;
    p->c4f7n.ton_s = 3;
    p->c4f7n.toff_s = 60;
    p->c4f7n.is_low_alarm = 0;

    /* O2 low limit: L1 19.5 %VOL, L2 18.0 %VOL, recover > 19.8 %VOL */
    p->o2.th1 = 19.5f;                            /* 欠氧一级报警阈值 19.5%VOL（GB 8958 缺氧界定值） */
    p->o2.th2 = 18.0f;                            /* 严重欠氧二级报警阈值 18.0%VOL */
    p->o2.rec = 19.8f;
    p->o2.ton_s = 3;
    p->o2.toff_s = 60;
    p->o2.is_low_alarm = 1;

    p->prevent_min_run_s = 15u * 60u;    /* 15 min */
    p->blowdown_s = 10u * 60u;           /* 10 min */
    p->poweron_vent_s = 60u;             /* 60 s power-on purge */
    p->enter_voice_gap_s = 45u;          /* 45 s anti-repeat */
    p->fan_feedback_timeout_s = 10u;     /* 10 s KM feedback timeout */
    p->prevent_fan_count = 2u;           /* pre-vent uses 2 fans on rotation */
    p->auto_vent_on_probe_fault = 1u;
    p->use_mmwave_to_stop = 0u;          /* conservative: stop pre-vent by timer, not person signal */
    p->enable_door_lock_l2 = 0u;
    p->float_word_swap = 0u;
    Param_Finalize(p);
}

uint32_t Param_ComputeCrc(const ParamStore_t *p)
{
    ParamStore_t tmp = *p;
    tmp.crc32 = 0u;
    return crc32_calc((const uint8_t *)&tmp, (uint32_t)sizeof(ParamStore_t));
}

void Param_Finalize(ParamStore_t *p)
{
    p->magic = PARAM_MAGIC;
    p->version = PARAM_VERSION;
    p->crc32 = Param_ComputeCrc(p);
}

static uint16_t clamp_u16(uint16_t v, uint16_t lo, uint16_t hi)
{
    if (v < lo) return lo;
    if (v > hi) return hi;
    return v;
}

static float clamp_f(float v, float lo, float hi)
{
    if (v < lo) return lo;
    if (v > hi) return hi;
    return v;
}

/* 参数校验与钳制：返回原 CRC 是否有效，同时保证阈值关系合理（回差小于阈值等），
 * 防止损坏或误写的极端参数导致系统拒报。 */
bool Param_ValidateAndClamp(ParamStore_t *p)
{
    bool ok = (p->magic == PARAM_MAGIC) && (p->version == PARAM_VERSION) && (p->crc32 == Param_ComputeCrc(p));

    p->c4f7n.th1 = clamp_f(p->c4f7n.th1, 50.0f, 1000.0f);
    p->c4f7n.th2 = clamp_f(p->c4f7n.th2, p->c4f7n.th1 + 10.0f, 2000.0f);
    /* 强制恢复阈值小于报警阈值（高报回差保护） */
    p->c4f7n.rec = clamp_f(p->c4f7n.rec, 10.0f, p->c4f7n.th1 - 1.0f);
    p->c4f7n.ton_s = clamp_u16(p->c4f7n.ton_s, 1u, 30u);
    p->c4f7n.toff_s = clamp_u16(p->c4f7n.toff_s, 10u, 600u);
    p->c4f7n.is_low_alarm = 0;

    p->o2.th1 = clamp_f(p->o2.th1, 18.0f, 20.5f);
    p->o2.th2 = clamp_f(p->o2.th2, 15.0f, p->o2.th1 - 0.2f);
    /* 强制氧气恢复阈值高于报警阈值（低报回差保护） */
    p->o2.rec = clamp_f(p->o2.rec, p->o2.th1 + 0.1f, 21.0f);
    p->o2.ton_s = clamp_u16(p->o2.ton_s, 1u, 30u);
    p->o2.toff_s = clamp_u16(p->o2.toff_s, 10u, 600u);
    p->o2.is_low_alarm = 1;

    p->prevent_min_run_s = clamp_u16(p->prevent_min_run_s, 60u, 7200u);
    p->blowdown_s = clamp_u16(p->blowdown_s, 60u, 3600u);
    p->poweron_vent_s = clamp_u16(p->poweron_vent_s, 0u, 600u);
    p->enter_voice_gap_s = clamp_u16(p->enter_voice_gap_s, 10u, 300u);
    p->fan_feedback_timeout_s = clamp_u16(p->fan_feedback_timeout_s, 5u, 30u);
    p->prevent_fan_count = clamp_u16(p->prevent_fan_count, 1u, FAN_GROUP_COUNT);
    p->auto_vent_on_probe_fault = p->auto_vent_on_probe_fault ? 1u : 0u;
    p->use_mmwave_to_stop = p->use_mmwave_to_stop ? 1u : 0u;
    p->enable_door_lock_l2 = p->enable_door_lock_l2 ? 1u : 0u;
    p->float_word_swap = p->float_word_swap ? 1u : 0u;
    return ok;
}
