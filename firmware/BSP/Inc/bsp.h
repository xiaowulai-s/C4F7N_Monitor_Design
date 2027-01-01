/**
 * 文件名称：bsp.h
 * 功能说明：板级支持包（BSP）对外函数接口声明汇总。
 * 所属项目：电力行业全氟异丁腈（C4F7N）泄漏报警监控系统 - 主控制机固件
 * 编码说明：本文件采用 GBK (ANSI 936) 编码保存。在 Keil 中可直接编辑保存；
 *           若用 VS Code 编辑，请按 GB2312/GBK 打开并保存，切勿另存为 UTF-8。
 */
#ifndef BSP_H
#define BSP_H

#include "stm32f407_min.h"
#include "bsp_pinmap.h"
#include "app_types.h"
#include "app_platform.h"

/* Clock & SysTick replacement (TIM6 1 ms tick) */
extern volatile uint32_t g_bsp_ms_ticks;
uint32_t BSP_CoreClockHz(void);
uint32_t BSP_APB1ClockHz(void);
uint32_t BSP_APB2ClockHz(void);
void     BSP_Clock_Init168MHz(void);
void     BSP_Tick_Init(void);
uint32_t BSP_Millis(void);
void     BSP_DelayMs(uint32_t ms);
void     BSP_Tick_IsrHandler(void); /* called from TIM6_DAC_IRQHandler */

/* GPIO & optocoupler IO */
void     BSP_GPIO_SetModeAF(GPIO_TypeDef *port, uint16_t pin, uint32_t mode, uint32_t af, uint32_t pull, uint32_t otype_od);
void     BSP_GPIO_InitAll(void);
uint8_t  BSP_DI_ReadDebounced(uint8_t idx);
void     BSP_DO_Write(uint8_t idx, uint8_t on);
void     BSP_Debounce_Isr1ms(void);

/* UART / RS485 (6 logical ports) */
void     BSP_UART_InitAll(uint32_t probe_baud, uint32_t tts_baud);
void     BSP_UART_Send(uint8_t port, const uint8_t *data, uint16_t len);
void     BSP_UART_Poll(void);
void     BSP_UART_IrqHandler(uint8_t port);

/* Internal Flash dual-sector parameter storage (sectors 10 & 11, outside code region) */
uint8_t  BSP_LoadParams(ParamStore_t *out);
void     BSP_SaveParams(const ParamStore_t *p);

/* SPI2 W25Q128 external flash for persistent SOE log (graceful if unpopulated) */
void     BSP_Storage_Init(void);
uint32_t BSP_W25_ReadJedecId(void);
void     BSP_Storage_AppendEvent(const AppEvent_t *ev);

/* Independent watchdog */
void     BSP_IWDG_Init(uint32_t timeout_ms);
void     BSP_IWDG_Feed(void);

/* RTC helper (DS3231 over I2C1, best-effort) */
void     BSP_RTC_Init(void);
uint32_t BSP_RTC_UnixSeconds(void);

/* Hardware debug serial log (goes over UART5 shared console or suppressed in North mode) */
void     BSP_Debug_Printf(const char *msg);

/* PlatformOps instance for App */
extern const PlatformOps_t g_bsp_platform;

#endif /* BSP_H */
