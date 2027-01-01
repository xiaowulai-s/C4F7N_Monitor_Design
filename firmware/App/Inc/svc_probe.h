/**
 * 文件名称：svc_probe.h
 * 功能说明：探头轮询与数据采集服务：非阻塞 Modbus-RTU 主站状态机、离线重试与质量标识。
 * 所属项目：电力行业全氟异丁腈（C4F7N）泄漏报警监控系统 - 主控制机固件
 * 编码说明：本文件采用 GBK (ANSI 936) 编码保存。在 Keil 中可直接编辑保存；
 *           若用 VS Code 编辑，请按 GB2312/GBK 打开并保存，切勿另存为 UTF-8。
 */
#ifndef SVC_PROBE_H
#define SVC_PROBE_H

#include "app_types.h"

void Probe_InitDefaultConfig(void);
void Probe_InitRuntime(void);
ProbeCh_t *Probe_GetArray(void);
ProbeCh_t *Probe_Get(uint8_t index);
void Probe_SetSlotConfig(uint8_t index, uint8_t enabled, uint8_t bus_idx, uint8_t addr);

void Probe_Task(uint32_t now_ms);                 /* 探头轮询调度步进（建议每 10 ms 调用），完全非阻塞 */
int  Probe_OnFrame(uint8_t port_idx, const uint8_t *data, uint16_t len, uint32_t now_ms);  /* 接收探头总线回复帧并更新滤波与状态；返回 1 表示有效接收 */

uint8_t Probe_AnyEnabledOffline(void);
uint8_t Probe_AnyEnabledWarmup(void);
uint8_t Probe_AnyEnabledFault(void);
uint8_t Probe_AnyBusBusy(void);

/* Single non-blocking Modbus 06 write request on a probe's bus (used by calibration step machine) */
void Probe_SendWriteReg(uint8_t index, uint16_t reg, uint16_t val);  /* 向指定探头发送单帧 06 写寄存器命令（供标定三步状态机调用） */

#endif /* SVC_PROBE_H */
