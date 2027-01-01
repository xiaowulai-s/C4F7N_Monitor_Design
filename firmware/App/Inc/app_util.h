/**
 * 文件名称：app_util.h
 * 功能说明：通用工具函数：CRC16/CRC32 校验、环形缓冲区、消抖、数字滤波与语音中文数字格式化。
 * 所属项目：电力行业全氟异丁腈（C4F7N）泄漏报警监控系统 - 主控制机固件
 * 编码说明：本文件采用 GBK (ANSI 936) 编码保存。在 Keil 中可直接编辑保存；
 *           若用 VS Code 编辑，请按 GB2312/GBK 打开并保存，切勿另存为 UTF-8。
 */
#ifndef APP_UTIL_H
#define APP_UTIL_H

#include <stdint.h>
#include <stdbool.h>

#define RING_BUF_SIZE 512u

typedef struct {
    uint8_t buf[RING_BUF_SIZE];
    volatile uint16_t head;
    volatile uint16_t tail;
} RingBuf_t;

void RingBuf_Init(RingBuf_t *rb);
uint16_t RingBuf_Count(const RingBuf_t *rb);
uint16_t RingBuf_Free(const RingBuf_t *rb);
uint16_t RingBuf_Push(RingBuf_t *rb, const uint8_t *data, uint16_t len);
uint16_t RingBuf_Pop(RingBuf_t *rb, uint8_t *out, uint16_t max_len);
int      RingBuf_PeekAt(const RingBuf_t *rb, uint16_t offset, uint8_t *byte_out);

uint16_t crc16_modbus(const uint8_t *data, uint16_t len);  /* Modbus RTU 专用 CRC16 校验（多项式 0xA001，初值 0xFFFF） */
uint32_t crc32_calc(const uint8_t *data, uint32_t len);  /* 参数存储完整性校验 CRC32 */

typedef struct {
    uint8_t  last_raw;
    uint32_t change_ms;
    uint8_t  stable;
} DebounceState_t;

uint8_t debounce_update(DebounceState_t *d, uint8_t raw, uint32_t now_ms, uint32_t debounce_ms);

float med_filter5(float *buf, uint8_t *cnt, uint8_t *idx, float new_val);
float med_filter3(float *buf, uint8_t *cnt, uint8_t *idx, float new_val);  /* 3 点中值滤波：仅滤除单点毛刺，几乎不增加阶跃响应延迟 */
float lowpass_step(float prev, float x, float alpha);  /* 一阶低通滤波：prev + alpha*(x-prev) */

/* Format integer 0..99999 into Chinese reading text for natural TTS speech */
void fmt_int_cn(unsigned int v, char *out, unsigned int cap);  /* 整数转中文汉字读法（如 150 转“一百五十”），让 TTS 朗读更标准 */
/* Format O2 %VOL (e.g. 20.9 -> "百分之二十点九") */
void fmt_o2_cn(float o2, char *out, unsigned int cap);  /* 氧浓度转中文读法（如 20.9 转“百分之二十点九”，避免 % 符号发音错误） */

#endif /* APP_UTIL_H */
