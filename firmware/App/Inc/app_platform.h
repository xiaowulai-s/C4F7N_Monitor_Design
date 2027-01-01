/**
 * 文件名称：app_platform.h
 * 功能说明：硬件抽象层（HAL）回调接口表定义：使 App 逻辑层与具体单片机外设解耦，便于 PC 仿真测试。
 * 所属项目：电力行业全氟异丁腈（C4F7N）泄漏报警监控系统 - 主控制机固件
 * 编码说明：本文件采用 GBK (ANSI 936) 编码保存。在 Keil 中可直接编辑保存；
 *           若用 VS Code 编辑，请按 GB2312/GBK 打开并保存，切勿另存为 UTF-8。
 */
#ifndef APP_PLATFORM_H
#define APP_PLATFORM_H

#include <stdint.h>
#include <stddef.h>   /* defines NULL for strict compilers like ARMCC V5 */
#include "app_types.h"

/*
 * Hardware abstraction callbacks injected into pure logic App layer.
 * Implementations live in Core/Src/bsp_platform.c on MCU and Tests_PC on PC.
 */
typedef struct {
    uint32_t (*get_tick_ms)(void);                /* 获取系统毫秒时钟（非阻塞递增计数） */
    /* DO index 0..11 maps to DO1..DO12, on=1 relay energized */
    void     (*set_do)(uint8_t do_index, uint8_t on);  /* 写继电器输出：do_index 0~11 对应 DO1~DO12，on=1 吸合 */
    /* DI index 0..31 maps to DI1..DI32. Returns debounced business logic:
     * 1 = active (contact closed / fault present as defined in pinmap polarity) */
    uint8_t  (*read_di)(uint8_t di_index);        /* 读消抖后的业务开关量：0~31 对应 DI1~DI32，1 代表业务有效 */
    /* Non-blocking serial TX (RS485 DE handled inside BSP using TC flag).
     * port_idx: 0,1,2 = probe RS485 buses, 3 = HMI RTU, 4 = North TCP, 5 = TTS */
    void     (*mb_send)(uint8_t port_idx, const uint8_t *data, uint16_t len);  /* 非阻塞串口发送：0~2 探头总线，3 HMI，4 北向 TCP，5 TTS */

    void     (*tts_speak)(const char *text, uint16_t len);  /* 驱动 TTS 芯片合成并播放指定文本 */
    void     (*tts_stop)(void);                   /* 立即停止 TTS 当前语音播报（用于高优先级抢占） */
    uint8_t  (*tts_is_busy)(void);                /* 查询 TTS 是否正在播放（1 忙 / 0 空闲） */

    void     (*log_event)(const AppEvent_t *ev);  /* 持久化记录一条 SOE 事件（写入外部 SPI Flash 等） */
    void     (*save_params)(const ParamStore_t *params);  /* 将参数永久写入内部 Flash 双备份扇区 */
    void     (*wdt_feed)(void);                   /* 喂内部独立看门狗并翻转外部看门狗喂狗引脚 */
} PlatformOps_t;

void App_SetPlatform(const PlatformOps_t *ops);
const PlatformOps_t *App_GetPlatform(void);

#endif /* APP_PLATFORM_H */
