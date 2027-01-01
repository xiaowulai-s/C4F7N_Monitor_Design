/**
 * 文件名称：bsp_gpio.c
 * 功能说明：GPIO 初始化、光耦输入硬件极性转换与 1ms 积分消抖、继电器输出控制。
 * 所属项目：电力行业全氟异丁腈（C4F7N）泄漏报警监控系统 - 主控制机固件
 * 编码说明：本文件采用 GBK (ANSI 936) 编码保存。在 Keil 中可直接编辑保存；
 *           若用 VS Code 编辑，请按 GB2312/GBK 打开并保存，切勿另存为 UTF-8。
 */
#include "bsp.h"

static const DiPinDef_t s_di_pins[32] = DI_PIN_TABLE_INIT;
static const DoPinDef_t s_do_pins[12] = DO_PIN_TABLE_INIT;

static volatile uint8_t s_di_stable[32];
static uint8_t s_di_cnt[32];

/* 通用引脚模式配置函数：mode(0输入/1输出/2复用/3模拟)，af(复用功能号)，pull(0无/1上/2下拉)，otype_od(1开漏) */
void BSP_GPIO_SetModeAF(GPIO_TypeDef *port, uint16_t pin, uint32_t mode, uint32_t af, uint32_t pull, uint32_t otype_od)
{
    uint32_t pos = 0u;
    while (((uint32_t)pin >> pos) > 1u) pos++; /* convert pin mask to pin number */
    if (((uint32_t)pin >> pos) != 1u || pos > 15u) return;

    /* MODER: 2 bits per pin */
    port->MODER &= ~(3u << (pos * 2u));
    port->MODER |= ((mode & 3u) << (pos * 2u));

    /* OTYPER */
    if (otype_od) port->OTYPER |= (1u << pos);
    else          port->OTYPER &= ~(1u << pos);

    /* OSPEEDR: high speed (2) */
    port->OSPEEDR &= ~(3u << (pos * 2u));
    port->OSPEEDR |= (2u << (pos * 2u));

    /* PUPDR */
    port->PUPDR &= ~(3u << (pos * 2u));
    port->PUPDR |= ((pull & 3u) << (pos * 2u));

    /* AFRL / AFRH */
    if (mode == 2u) {
        uint32_t idx = (pos >= 8u) ? 1u : 0u;
        uint32_t shift = ((pos & 7u) * 4u);
        port->AFR[idx] &= ~(0xFu << shift);
        port->AFR[idx] |= ((af & 0xFu) << shift);
    }
}

/* 初始化全部 GPIO：先把所有 DO 置低（安全默认态，KA_FS 处于释放状态便于硬线安全排风），再配方向 */
/* 光耦输入接内部上拉，消抖前先读出初始电平赋给稳定状态 */
void BSP_GPIO_InitAll(void)
{
    /* Enable AHB1 clocks for GPIOA..GPIOH */
    RCC->AHB1ENR |= 0xFFu;
    /* Small delay after enabling peripheral clock */
    for (volatile int i = 0; i < 100; i++) {}

    /* Default all DO pins low (safe state; KA_FS released so safety fans can start) */
    for (uint8_t i = 0; i < 12u; i++) {
        gpio_write(s_do_pins[i].port, s_do_pins[i].pin, 0u);
        BSP_GPIO_SetModeAF(s_do_pins[i].port, s_do_pins[i].pin, 1u, 0u, 0u, 0u);
    }

    /* DI pins: input with pull-up to 3.3 V (opto open-collector pulls to GND) */
    for (uint8_t i = 0; i < 32u; i++) {
        BSP_GPIO_SetModeAF(s_di_pins[i].port, s_di_pins[i].pin, 0u, 0u, 1u, 0u);
        /* Initialize stable state from immediate pin read */
        uint8_t lvl = gpio_read(s_di_pins[i].port, s_di_pins[i].pin);
        s_di_stable[i] = s_di_pins[i].active_high ? lvl : (uint8_t)(!lvl);
        s_di_cnt[i] = 0u;
    }

    /* DE pins initialized low (receive mode) before UART enabling */
    gpio_write(U1_DE_PORT, U1_DE_PIN, 0u); BSP_GPIO_SetModeAF(U1_DE_PORT, U1_DE_PIN, 1u, 0u, 0u, 0u);
    gpio_write(U2_DE_PORT, U2_DE_PIN, 0u); BSP_GPIO_SetModeAF(U2_DE_PORT, U2_DE_PIN, 1u, 0u, 0u, 0u);
    gpio_write(U3_DE_PORT, U3_DE_PIN, 0u); BSP_GPIO_SetModeAF(U3_DE_PORT, U3_DE_PIN, 1u, 0u, 0u, 0u);
    gpio_write(U4_DE_PORT, U4_DE_PIN, 0u); BSP_GPIO_SetModeAF(U4_DE_PORT, U4_DE_PIN, 1u, 0u, 0u, 0u);

    /* Status LEDs & buzzer */
    BSP_GPIO_SetModeAF(LED_RUN_PORT, LED_RUN_PIN, 1u, 0u, 0u, 0u);
    BSP_GPIO_SetModeAF(LED_FAULT_PORT, LED_FAULT_PIN, 1u, 0u, 0u, 0u);
    BSP_GPIO_SetModeAF(LED_COMM_PORT, LED_COMM_PIN, 1u, 0u, 0u, 0u);
    BSP_GPIO_SetModeAF(BUZZER_PORT, BUZZER_PIN, 1u, 0u, 0u, 0u);
    gpio_write(LED_RUN_PORT, LED_RUN_PIN, 1u);

    /* External watchdog feed pin default low */
    gpio_write(WDT_WDI_PORT, WDT_WDI_PIN, 0u);
    BSP_GPIO_SetModeAF(WDT_WDI_PORT, WDT_WDI_PIN, 1u, 0u, 0u, 0u);

    /* PHY reset released (high) */
    gpio_write(ETH_RESET_PORT, ETH_RESET_PIN, 1u);
    BSP_GPIO_SetModeAF(ETH_RESET_PORT, ETH_RESET_PIN, 1u, 0u, 1u, 0u);
}

/* 在 1ms 中断中运行的 DI 消抖：把物理引脚电平转换为业务逻辑 0/1（区分常开与急停常闭反相），
 * 连续 30ms 状态一致才更新输出，有效滤除触点抖动与高频干扰 */
void BSP_Debounce_Isr1ms(void)
{
    for (uint8_t i = 0; i < 32u; i++) {
        uint8_t lvl = gpio_read(s_di_pins[i].port, s_di_pins[i].pin);
        uint8_t biz = s_di_pins[i].active_high ? lvl : (uint8_t)(!lvl);
        if (biz == s_di_stable[i]) {
            s_di_cnt[i] = 0u;
        } else {
            if (s_di_cnt[i] < 30u) s_di_cnt[i]++;
            if (s_di_cnt[i] >= 30u) {
                s_di_stable[i] = biz;
                s_di_cnt[i] = 0u;
            }
        }
    }
}

uint8_t BSP_DI_ReadDebounced(uint8_t idx)
{
    return (idx < 32u) ? s_di_stable[idx] : 0u;
}

void BSP_DO_Write(uint8_t idx, uint8_t on)
{
    if (idx < 12u) {
        gpio_write(s_do_pins[idx].port, s_do_pins[idx].pin, on ? 1u : 0u);
    }
}
