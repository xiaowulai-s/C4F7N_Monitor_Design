/**
 * 文件名称：bsp_platform.c
 * 功能说明：硬件平台回调表实现：把 App 层的抽象请求映射到具体 BSP 串口、GPIO、Flash 与 TTS 帧。
 * 所属项目：电力行业全氟异丁腈（C4F7N）泄漏报警监控系统 - 主控制机固件
 * 编码说明：本文件采用 GBK (ANSI 936) 编码保存。在 Keil 中可直接编辑保存；
 *           若用 VS Code 编辑，请按 GB2312/GBK 打开并保存，切勿另存为 UTF-8。
 */
#include "bsp.h"
#include "app_config.h"
#include "app_types.h"
#include <string.h>

static uint32_t s_last_tts_cmd_ms = 0u;
static uint32_t s_tts_cooldown_until_ms = 0u;

static uint32_t plat_get_tick_ms(void)
{
    return BSP_Millis();
}

static void plat_set_do(uint8_t do_index, uint8_t on)
{
    BSP_DO_Write(do_index, on);
}

static uint8_t plat_read_di(uint8_t di_index)
{
    return BSP_DI_ReadDebounced(di_index);
}

static void plat_mb_send(uint8_t port_idx, const uint8_t *data, uint16_t len)
{
    /* port_idx 0..5 map 1:1 to BSP logical UART ports:
     * 0=USART1(Bus0), 1=USART2(Bus1), 2=USART3(Bus2), 3=UART4(HMI), 4=UART5(North), 5=USART6(TTS) */
    if (port_idx <= 4u) {
        BSP_UART_Send(port_idx, data, len);
    }
}

/* 按 SYN6658 协议封装 TTS 帧：[0xFD 帧头] + [2字节长度] + [0x01 合成播放命令] + [编码参数] + [文本字节] */
static void plat_tts_speak(const char *text, uint16_t len)
{
    if (!text || len == 0u) return;
    uint8_t frame[VOICE_TEXT_MAX + 8u];
    if (len > VOICE_TEXT_MAX) len = VOICE_TEXT_MAX;

    /* SYN6658 / compatible frame:
     * [0xFD, LEN_H, LEN_L, CMD=0x01(synthesize & play), CODEC_PARAM, text bytes...]
     * LEN = bytes after LEN field (CMD + PARAM + text = len + 2)
     */
    uint16_t dlen = (uint16_t)(len + 2u);
    frame[0] = 0xFDu;
    frame[1] = (uint8_t)(dlen >> 8);
    frame[2] = (uint8_t)(dlen & 0xFFu);
    frame[3] = 0x01u;
    frame[4] = TTS_CODEC_PARAM;
    memcpy(&frame[5], text, len);

    uint16_t total = (uint16_t)(5u + len);
    BSP_UART_Send(PORT_TTS_UART, frame, total);
    s_last_tts_cmd_ms = BSP_Millis();
}

/* 发送 TTS 停止合成命令（0x02），并设置 200ms 冷却期防芯片尚未停下就又收到新数据 */
static void plat_tts_stop(void)
{
    /* SYN6658 stop synthesis command: FD 00 01 02 */
    const uint8_t cmd[4] = {0xFDu, 0x00u, 0x01u, 0x02u};
    BSP_UART_Send(PORT_TTS_UART, cmd, 4u);
    s_last_tts_cmd_ms = BSP_Millis();
    s_tts_cooldown_until_ms = s_last_tts_cmd_ms + 200u;
}

/* 查询 TTS 忙状态：综合硬件 BUSY 引脚电平与最小保护时间窗 */
static uint8_t plat_tts_is_busy(void)
{
    uint32_t now = BSP_Millis();
    if ((int32_t)(now - s_tts_cooldown_until_ms) < 0) return 1u;
    if ((uint32_t)(now - s_last_tts_cmd_ms) < TTS_MIN_BUSY_HOLD_MS) return 1u;
    /* Hardware BUSY pin high while synthesizing (SYN6658 BUSY active high by default) */
    uint8_t hw_busy = gpio_read(TTS_BUSY_PORT, TTS_BUSY_PIN);
    return hw_busy ? 1u : 0u;
}

static void plat_log_event(const AppEvent_t *ev)
{
    BSP_Storage_AppendEvent(ev);
}

static void plat_save_params(const ParamStore_t *p)
{
    BSP_SaveParams(p);
}

static void plat_wdt_feed(void)
{
    BSP_IWDG_Feed();
}

const PlatformOps_t g_bsp_platform = {
    plat_get_tick_ms,
    plat_set_do,
    plat_read_di,
    plat_mb_send,
    plat_tts_speak,
    plat_tts_stop,
    plat_tts_is_busy,
    plat_log_event,
    plat_save_params,
    plat_wdt_feed
};
