/**
 * 文件名称：main.c
 * 功能说明：主程序入口：初始化硬件 BSP、加载双备份参数、运行 10ms 周期非阻塞主循环。
 * 所属项目：电力行业全氟异丁腈（C4F7N）泄漏报警监控系统 - 主控制机固件
 * 编码说明：本文件采用 GBK (ANSI 936) 编码保存。在 Keil 中可直接编辑保存；
 *           若用 VS Code 编辑，请按 GB2312/GBK 打开并保存，切勿另存为 UTF-8。
 */
#include "main.h"
#include "bsp.h"
#include "app_controller.h"
#include "app_param.h"
#include "app_platform.h"
#include <string.h>

/*
 * Main entry: initializes hardware BSP, loads persisted parameters (with CRC check),
 * injects hardware PlatformOps callbacks into pure logic App and runs 10 ms superloop.
 * No third-party RTOS/HAL required; application Step functions can also be wrapped into
 * FreeRTOS tasks if desired (see docs/Firmware_Guide.md).
 */
/* 主函数流程：时钟 168MHz -> TIM6 1ms 时基 -> GPIO/串口/RTC/Flash 初始化 -> 读 Flash 参数 ->
 * 注入硬件回调启动 App -> 开启独立看门狗 -> 进入 10ms 节拍超级循环 */
int main(void)
{
    /* Enable AHB/APB clocks and configure SYSCLK to 168 MHz (HSE 8 MHz -> PLL) */
    RCC->AHB1ENR |= 0xFFu;
    BSP_Clock_Init168MHz();

    /* 1 ms hardware timebase on TIM6 (independent from SysTick) */
    BSP_Tick_Init();

    /* GPIOs (all DO default low; KA_FS released -> safety fans can start immediately if wired in AUTO) */
    BSP_GPIO_InitAll();

    /* UARTs: 3 probe RS485 buses @19200 8N1, HMI @19200, North @19200 (or 115200 per serial server), TTS @9600 */
    BSP_UART_InitAll(PROBE_MODBUS_BAUD, TTS_BAUD);

    /* I2C1 RTC (DS3231), SPI2 external Flash log storage, independent watchdog */
    BSP_RTC_Init();
    BSP_Storage_Init();

    /* Load persisted parameters from internal Flash sectors 10/11 (dual backup) */
    ParamStore_t stored;
    ParamStore_t *param_ptr = NULL;
    if (BSP_LoadParams(&stored)) {
        param_ptr = &stored;
    }

    /* Inject hardware callbacks and initialize pure logic controller */
    App_SetPlatform(&g_bsp_platform);
    App_Init(param_ptr);

    /* Start independent watchdog last (survives long flash erase stall) */
    BSP_IWDG_Init(20000u);

    uint32_t next_10ms = BSP_Millis();
    uint32_t led_ms = BSP_Millis();

    for (;;) {
        /* Handle RX frames as soon as inter-frame gaps elapse */
        BSP_UART_Poll();

        uint32_t now = BSP_Millis();
        if ((int32_t)(now - next_10ms) >= 0) {
            next_10ms = now + 10u;
            App_Task10ms();
        }

        /* Status LEDs & local fault buzzer (buzzer silenced when voice_muted) */
        if ((uint32_t)(now - led_ms) >= 250u) {
            led_ms = now;
            AppController_t *ctx = Ctrl_Get();
            static uint8_t blink = 0u;
            blink = (uint8_t)!blink;
            /* PF11 run LED blinks; PF12 fault LED on when fault */
            gpio_write(LED_RUN_PORT, LED_RUN_PIN, blink);
            uint8_t fault_on = (ctx->sys_status_word & ST_FAULT) ? 1u : 0u;
            gpio_write(LED_FAULT_PORT, LED_FAULT_PIN, fault_on);
            /* Local buzzer on yellow fault only when not voice_muted */
            gpio_write(BUZZER_PORT, BUZZER_PIN, (fault_on && !ctx->voice_muted) ? 1u : 0u);
        }
    }
}

/* 致命错误兜底处理：立即断开 KA_FS 并吸合全部风机启动继电器，随后关中断停喂狗，等待看门狗复位重启 */
void Error_Handler(void)
{
    /* Never enter silent infinite loop without safety action: release KA_FS (DO4=0) and start fan KA commands */
    BSP_DO_Write(3u, 0u);  /* KA_FS release */
    BSP_DO_Write(4u, 1u);  /* fan KA commands */
    BSP_DO_Write(5u, 1u);
    BSP_DO_Write(6u, 1u);
    BSP_DO_Write(7u, 1u);
    /* Stay here: external watchdog (and KA_FS fail-safe) handles recovery; do not feed IWDG */
    cpu_irq_disable();
    for (;;) {
        /* spin until watchdog reset */
    }
}
