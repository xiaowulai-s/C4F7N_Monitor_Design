/**
 * 文件名称：bsp_clock.c
 * 功能说明：系统时钟配置（HSE 8MHz 倍频至 168MHz）与基于 TIM6 的 1ms 系统心跳。
 * 所属项目：电力行业全氟异丁腈（C4F7N）泄漏报警监控系统 - 主控制机固件
 * 编码说明：本文件采用 GBK (ANSI 936) 编码保存。在 Keil 中可直接编辑保存；
 *           若用 VS Code 编辑，请按 GB2312/GBK 打开并保存，切勿另存为 UTF-8。
 */
#include "bsp.h"

volatile uint32_t g_bsp_ms_ticks = 0u;
static uint32_t s_core_clock_hz = 16000000u;

uint32_t BSP_CoreClockHz(void);
uint32_t BSP_APB1ClockHz(void);
uint32_t BSP_APB2ClockHz(void);

/* Configure HSE 8 MHz -> PLL 336/8/2 = 168 MHz SYSCLK, AHB=168 MHz, APB1=42 MHz, APB2=84 MHz */
/* 配置系统时钟为 168MHz：PLL 参数 M=8, N=336, P=2 -> 8MHz/8*336/2 = 168MHz；
 * AHB=168MHz，APB1=42MHz，APB2=84MHz；Flash 等待周期设为 5WS 并开启指令预取。
 * 若外部晶振起振失败则自动退回内部 HSI 16MHz 保证系统仍能运行。 */
void BSP_Clock_Init168MHz(void)
{
    /* 1. Enable HSE and wait ready (timeout -> fallback to internal HSI 16 MHz so firmware still runs safely) */
    RCC->CR |= (1u << 16); /* HSEON */
    uint32_t timeout = 2000000u;
    while (!(RCC->CR & (1u << 17)) && timeout > 0u) { timeout--; }
    if (!(RCC->CR & (1u << 17))) {
        /* HSE failed: remain on HSI 16 MHz (UART baud calculation must adapt) */
        s_core_clock_hz = 16000000u;
        RCC->CFGR = 0u;
        return;
    }

    /* 2. Flash latency 5 wait states + instruction/data prefetch + caches */
    FLASH->ACR = (5u << 0) | (1u << 8) | (1u << 9) | (1u << 10);

    /* 3. Bus prescalers: AHB=/1, APB1=/4, APB2=/2 */
    RCC->CFGR = (0u << 4) | (5u << 10) | (4u << 13);

    /* 4. PLL config: PLLM=8, PLLN=336, PLLP=2 (/2 -> bits 16..17 = 0), PLLSRC=HSE (bit22=1), PLLQ=7 */
    RCC->PLLCFGR = (8u << 0) | (336u << 6) | (0u << 16) | (1u << 22) | (7u << 24);
    RCC->CR |= (1u << 24); /* PLLON */
    timeout = 4000000u;
    while (!(RCC->CR & (1u << 25)) && timeout > 0u) { timeout--; }
    if (!(RCC->CR & (1u << 25))) {
        s_core_clock_hz = 16000000u;
        return;
    }

    /* 5. Switch SYSCLK to PLL */
    RCC->CFGR = (RCC->CFGR & ~0x3u) | 0x2u;
    timeout = 2000000u;
    while (((RCC->CFGR >> 2) & 0x3u) != 0x2u && timeout > 0u) { timeout--; }

    s_core_clock_hz = (((RCC->CFGR >> 2) & 0x3u) == 0x2u) ? 168000000u : 16000000u;
}

uint32_t BSP_CoreClockHz(void)
{
    return s_core_clock_hz;
}

uint32_t BSP_APB1ClockHz(void)
{
    return (s_core_clock_hz == 168000000u) ? 42000000u : 16000000u;
}

uint32_t BSP_APB2ClockHz(void)
{
    return (s_core_clock_hz == 168000000u) ? 84000000u : 16000000u;
}

/* 使用基本定时器 TIM6 产生 1ms 中断作为系统节拍（不使用 SysTick，便于以后扩展 RTOS 时用 SysTick）：
 * APB1 定时器时钟 = 42MHz x 2 = 84MHz，预分频 83 得 1MHz 计数，重装载 999 得 1kHz（1ms）中断 */
void BSP_Tick_Init(void)
{
    /* TIM6 on APB1: timer clock = 42 MHz * 2 = 84 MHz. PSC=83 -> 1 MHz counter, ARR=999 -> 1 kHz (1 ms) update */
    RCC->APB1ENR |= (1u << 4); /* TIM6EN */
    TIM6->CR1 = 0u;
    TIM6->PSC = 83u;
    TIM6->ARR = 999u;
    TIM6->EGR = (1u << 0);     /* UG: generate update to load prescaler */
    TIM6->SR = ~TIM_SR_UIF;    /* clear update flag */
    TIM6->DIER |= TIM_DIER_UIE;
    TIM6->CR1 |= TIM_CR1_CEN;
    nvic_enable_irq(TIM6_DAC_IRQn, 1u);
}

/* 读取全局毫秒计数器（在临界区内读取确保原子性） */
uint32_t BSP_Millis(void)
{
    uint32_t t;
    cpu_irq_disable();
    t = g_bsp_ms_ticks;
    cpu_irq_enable();
    return t;
}

void BSP_DelayMs(uint32_t ms)
{
    uint32_t start = g_bsp_ms_ticks;
    while ((uint32_t)(g_bsp_ms_ticks - start) < ms) {
        /* busy wait on hardware tick */
    }
}

void BSP_Tick_IsrHandler(void)
{
    TIM6->SR &= ~TIM_SR_UIF;
    g_bsp_ms_ticks++;
    BSP_Debounce_Isr1ms();
}
