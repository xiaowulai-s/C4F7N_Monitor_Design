/**
 * 文件名称：svc_alarm.h
 * 功能说明：单通道报警判定算法：快慢双通道、回差滞环、断线保持锁存与超量程直判。
 * 所属项目：电力行业全氟异丁腈（C4F7N）泄漏报警监控系统 - 主控制机固件
 * 编码说明：本文件采用 GBK (ANSI 936) 编码保存。在 Keil 中可直接编辑保存；
 *           若用 VS Code 编辑，请按 GB2312/GBK 打开并保存，切勿另存为 UTF-8。
 */
#ifndef SVC_ALARM_H
#define SVC_ALARM_H

#include "app_types.h"

/*
 * Per-channel alarm step (call every 100 ms with dt_ms = 100).
 * - Fast path evaluates RAW value (val_raw) on NEW SAMPLES (sample_seq change), not every 100 ms,
 *   so filter lag never slows down fast leak detection and one single sample spike cannot trip.
 * - Slow path evaluates FILTERED value (val_filtered) with ton_s confirmation.
 * - Sensor fault/warmup holds previous alarm state (never auto-clears on signal loss).
 * - Over-range immediately forces L2.
 */
void Alarm_StepChannel(uint16_t dt_ms, const LimitCfg_t *cfg, uint8_t enabled,
                       DataQuality_t q, uint16_t dev_status, float val_filtered, float val_raw,
                       uint32_t sample_seq, ChannelAlarm_t *cs);

void Alarm_ResetChannel(ChannelAlarm_t *cs);      /* 清零某报警通道的全部计时器与锁存状态 */

#endif /* SVC_ALARM_H */
