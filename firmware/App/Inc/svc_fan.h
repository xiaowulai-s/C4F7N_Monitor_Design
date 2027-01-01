/**
 * 文件名称：svc_fan.h
 * 功能说明：风机联动与状态反馈服务：三档旋钮解码、预通风轮值与启动反馈超时闭环。
 * 所属项目：电力行业全氟异丁腈（C4F7N）泄漏报警监控系统 - 主控制机固件
 * 编码说明：本文件采用 GBK (ANSI 936) 编码保存。在 Keil 中可直接编辑保存；
 *           若用 VS Code 编辑，请按 GB2312/GBK 打开并保存，切勿另存为 UTF-8。
 */
#ifndef SVC_FAN_H
#define SVC_FAN_H

#include "app_types.h"

void Fan_Init(void);
void Fan_UpdateInputs(uint32_t now_ms, uint8_t idx, uint8_t sa_auto, uint8_t sa_man, uint8_t km_run, uint8_t fr_fault);
void Fan_Step(uint32_t now_ms, uint8_t force_vent, uint8_t prevent_active, uint8_t remote_vent_on,  /* 推进风机控制：事故排风全投、预通风轮值部分投、反馈一致性校验 */
              uint16_t fb_timeout_s, uint8_t prevent_fan_count);
FanGroup_t *Fan_Array(void);
FanGroup_t *Fan_Get(uint8_t idx);
uint8_t Fan_AnyStartFail(void);
uint8_t Fan_AnyFault(void);

#endif /* SVC_FAN_H */
