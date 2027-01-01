/**
 * 文件名称：stm32f4xx_it.c
 * 功能说明：中断向量服务函数实现：转发串口中断与 TIM6 心跳，并为 HardFault 提供硬件级安全排风。
 * 所属项目：电力行业全氟异丁腈（C4F7N）泄漏报警监控系统 - 主控制机固件
 * 编码说明：本文件采用 GBK (ANSI 936) 编码保存。在 Keil 中可直接编辑保存；
 *           若用 VS Code 编辑，请按 GB2312/GBK 打开并保存，切勿另存为 UTF-8。
 */
#include "stm32f4xx_it.h"
#include "bsp.h"
#include "main.h"

void NMI_Handler(void) { for (;;) {} }

/* HardFault 硬件错误异常：直接通过寄存器写 GPIO 口（不依赖任何任务或堆栈函数）释放 KA_FS 并吸合全部风机启动继电器，
 * 随后死等独立看门狗复位系统。在死机瞬间也能保证现场排风处于安全状态。 */
void HardFault_Handler(void)
{
    /* On CPU fault, immediately release KA_FS and command all fans before watchdog reset so ventilation runs */
    cpu_irq_disable();
    GPIOG->BSRR = (uint32_t)GPIO_PIN_0 << 16; /* PG0 low -> KA_FS off */
    GPIOG->BSRR = GPIO_PIN_1 | GPIO_PIN_2 | GPIO_PIN_3 | GPIO_PIN_4; /* PG1..PG4 high -> fan start KA relays */
    for (;;) { /* spin until IWDG/external WDT resets */ }
}

void MemManage_Handler(void) { Error_Handler(); }
void BusFault_Handler(void)  { Error_Handler(); }
void UsageFault_Handler(void) { Error_Handler(); }

void SVC_Handler(void)      {}
void DebugMon_Handler(void) {}
void PendSV_Handler(void)   {}
void SysTick_Handler(void)  {} /* System uses TIM6 tick; SysTick intentionally unused */

/* USART interrupt handlers mapped by logical port index (0..5) */
void USART1_IRQHandler(void) { BSP_UART_IrqHandler(0u); }
void USART2_IRQHandler(void) { BSP_UART_IrqHandler(1u); }
void USART3_IRQHandler(void) { BSP_UART_IrqHandler(2u); }
void UART4_IRQHandler(void)  { BSP_UART_IrqHandler(3u); }
void UART5_IRQHandler(void)  { BSP_UART_IrqHandler(4u); }
void USART6_IRQHandler(void) { BSP_UART_IrqHandler(5u); }

void TIM6_DAC_IRQHandler(void)
{
    BSP_Tick_IsrHandler();
}
