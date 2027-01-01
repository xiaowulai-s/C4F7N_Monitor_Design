/**
 * 文件名称：svc_alarm.c
 * 功能说明：核心报警判定算法：快慢双通道、故障保持锁存、超量程升级与恢复回差确认。
 * 所属项目：电力行业全氟异丁腈（C4F7N）泄漏报警监控系统 - 主控制机固件
 * 编码说明：本文件采用 GBK (ANSI 936) 编码保存。在 Keil 中可直接编辑保存；
 *           若用 VS Code 编辑，请按 GB2312/GBK 打开并保存，切勿另存为 UTF-8。
 */
#include "svc_alarm.h"
#include <string.h>

void Alarm_ResetChannel(ChannelAlarm_t *cs)
{
    memset(cs, 0, sizeof(*cs));
}

static int is_exceed(float v, float th, uint8_t is_low)
{
    return is_low ? (v <= th) : (v >= th);
}

static int is_recovered(float v, float rec, uint8_t is_low)
{
    return is_low ? (v > rec) : (v < rec);
}

void Alarm_StepChannel(uint16_t dt_ms, const LimitCfg_t *cfg, uint8_t enabled,
                       DataQuality_t q, uint16_t dev_status, float val_filtered, float val_raw,
                       uint32_t sample_seq, ChannelAlarm_t *cs)
{
    if (!enabled) {
        Alarm_ResetChannel(cs);
        return;
    }

    /* 安全红线 1：探头离线或预热时，只清零过程计时器，绝不自动清除已经锁存的报警！
     * 否则报警时探头断线会被误判成“浓度恢复正常”而停掉排风。 */
    if (q == Q_FAULT || q == Q_WARMUP) {
        cs->ton1_ms = 0u;
        cs->ton2_ms = 0u;
        cs->toff_ms = 0u;
        cs->fast_cnt = 0u;
        /* sync sequence counter so stale samples are never counted on reconnect */
        cs->last_sample_seq = sample_seq;
        return;
    }

    /* 安全红线 2：超量程意味着气体浓度超出仪表上限（极高浓度），直接置一级+二级报警 */
    if (q == Q_OVER_RANGE || (dev_status & PST_OVER)) {
        cs->alm1 = 1u;
        cs->alm2 = 1u;
        cs->toff_ms = 0u;
        return;
    }

    uint8_t is_low = cfg->is_low_alarm;

    /* Fast path: evaluate only on fresh independent samples (2 consecutive samples over fast threshold) */
    /* 快通道（防大泄漏延迟）：只在收到“新样本”时检查原始值 val_raw。
     * 连续 2 个独立新样本超过快阈即报警：既不怕低通滤波慢，又能滤掉单个毛刺样本。 */
    if (sample_seq != cs->last_sample_seq) {
        cs->last_sample_seq = sample_seq;
        float fast_th = is_low ? (cfg->th1 - 0.3f) : (cfg->th1 * 1.15f);
        if (is_exceed(val_raw, fast_th, is_low)) {
            if (cs->fast_cnt < 10u) cs->fast_cnt++;
            if (cs->fast_cnt >= 2u) cs->alm1 = 1u;
        } else {
            cs->fast_cnt = 0u;
        }
    }

    /* Slow path L1 on filtered value */
    uint32_t ton1_limit = (uint32_t)cfg->ton_s * 1000u;
    /* 慢通道一级：对滤波后的值做 ton_s 时间累积确认，平稳防误报 */
    if (is_exceed(val_filtered, cfg->th1, is_low)) {
        if (cs->ton1_ms < ton1_limit) cs->ton1_ms += dt_ms;
        if (cs->ton1_ms >= ton1_limit) cs->alm1 = 1u;
    } else {
        cs->ton1_ms = 0u;
    }

    /* Slow path L2 */
    uint32_t ton2_limit = (uint32_t)cfg->ton_s * 500u;
    if (ton2_limit < 300u) ton2_limit = 300u;
    if (is_exceed(val_filtered, cfg->th2, is_low)) {
        if (cs->ton2_ms < ton2_limit) cs->ton2_ms += dt_ms;
        if (cs->ton2_ms >= ton2_limit) cs->alm2 = 1u;
    } else {
        cs->ton2_ms = 0u;
    }

    /* Recovery with hysteresis and T_off */
    /* 恢复判定：只有滤波值回到恢复阈值 rec 之外并持续 toff_s 秒，才解除锁存。二级同样保持到此完整恢复才退出（天然滞环）。 */
    if (cs->alm1 || cs->alm2) {
        if (is_recovered(val_filtered, cfg->rec, is_low)) {
            uint32_t toff_limit = (uint32_t)cfg->toff_s * 1000u;
            cs->toff_ms += dt_ms;
            if (cs->toff_ms >= toff_limit) {
                cs->alm1 = 0u;
                cs->alm2 = 0u;
                cs->ton1_ms = 0u;
                cs->ton2_ms = 0u;
                cs->toff_ms = 0u;
                cs->fast_cnt = 0u;
            }
        } else {
            cs->toff_ms = 0u;
        }
    } else {
        cs->toff_ms = 0u;
    }
}
