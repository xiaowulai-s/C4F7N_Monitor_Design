/**
 * 文件名称：mock_platform.h
 * 功能说明：PC 仿真测试平台接口头文件：模拟探头、风机反馈、TTS 与北向串口收发。
 * 所属项目：电力行业全氟异丁腈（C4F7N）泄漏报警监控系统 - 主控制机固件
 * 编码说明：本文件采用 GBK (ANSI 936) 编码保存。在 Keil 中可直接编辑保存；
 *           若用 VS Code 编辑，请按 GB2312/GBK 打开并保存，切勿另存为 UTF-8。
 */
#ifndef MOCK_PLATFORM_H
#define MOCK_PLATFORM_H

#include <stdint.h>
#include "app_types.h"

void Mock_Init(void);
void Mock_SetProbe(uint8_t slot, float ppm, float o2, uint16_t status, uint8_t online);
void Mock_SetDI(uint8_t di_index, uint8_t level);
uint8_t Mock_GetDO(uint8_t do_index);
void Mock_SetAutoFanFeedback(uint8_t enable);

void Mock_Advance(uint32_t ms);

const char *Mock_LastSpoken(void);
int  Mock_SpokenCountContaining(const char *substr);
void Mock_ClearSpokenLog(void);
int  Mock_TtsStopCount(void);

int  Mock_HasEvent(uint16_t type);
int  Mock_CountEvent(uint16_t type);
void Mock_ClearEvents(void);

uint16_t Mock_NorthResponseCount(void);
const uint8_t *Mock_LastNorthResponse(uint16_t *out_len);
uint16_t Mock_HmiResponseCount(void);
const uint8_t *Mock_LastHmiResponse(uint16_t *out_len);

int Mock_SaveParamCount(void);
const ParamStore_t *Mock_LastSavedParams(void);

/* Feed raw bytes from external north port (simulating UART5 RX from serial server) */
void Mock_InjectSerialRx(uint8_t port_idx, const uint8_t *data, uint16_t len);

#endif /* MOCK_PLATFORM_H */
