/**
 * 文件名称：bsp_uart.c
 * 功能说明：6 路串口与 RS-485 半双工驱动：环形缓冲 + 中断非阻塞收发，TC 中断精准切换 DE 方向。
 * 所属项目：电力行业全氟异丁腈（C4F7N）泄漏报警监控系统 - 主控制机固件
 * 编码说明：本文件采用 GBK (ANSI 936) 编码保存。在 Keil 中可直接编辑保存；
 *           若用 VS Code 编辑，请按 GB2312/GBK 打开并保存，切勿另存为 UTF-8。
 */
#include "bsp.h"
#include "app_config.h"
#include "app_util.h"
#include "app_controller.h"
#include <string.h>

#define UART_CH_COUNT 6u

typedef struct {
    USART_TypeDef *u;
    GPIO_TypeDef  *tx_port; uint16_t tx_pin;
    GPIO_TypeDef  *rx_port; uint16_t rx_pin;
    GPIO_TypeDef  *de_port; uint16_t de_pin;
    uint8_t        has_de;
    IRQn_Type      irqn;
    uint8_t        is_apb2;
} UartHw_t;

static const UartHw_t s_hw[UART_CH_COUNT] = {
    {USART1, GPIOA, GPIO_PIN_9,  GPIOA, GPIO_PIN_10, GPIOA, GPIO_PIN_8,  1u, USART1_IRQn, 1u}, /* 0 Bus1 */
    {USART2, GPIOD, GPIO_PIN_5,  GPIOD, GPIO_PIN_6,  GPIOD, GPIO_PIN_4,  1u, USART2_IRQn, 0u}, /* 1 Bus2 */
    {USART3, GPIOB, GPIO_PIN_10, GPIOB, GPIO_PIN_11, GPIOD, GPIO_PIN_11, 1u, USART3_IRQn, 0u}, /* 2 Bus3 */
    {UART4,  GPIOC, GPIO_PIN_10, GPIOC, GPIO_PIN_11, GPIOD, GPIO_PIN_12, 1u, UART4_IRQn,  0u}, /* 3 HMI  */
    {UART5,  GPIOC, GPIO_PIN_12, GPIOD, GPIO_PIN_2,  NULL,  0u,          0u, UART5_IRQn,  0u}, /* 4 North TCP */
    {USART6, GPIOC, GPIO_PIN_6,  GPIOC, GPIO_PIN_7,  NULL,  0u,          0u, USART6_IRQn, 1u}  /* 5 TTS  */
};

typedef struct {
    RingBuf_t rx_rb;
    RingBuf_t tx_rb;
    volatile uint8_t  tx_active;
    volatile uint32_t last_rx_ms;
} UartCh_t;

static UartCh_t s_ch[UART_CH_COUNT];

uint32_t BSP_APB1ClockHz(void);
uint32_t BSP_APB2ClockHz(void);

static void uart_init_one(uint8_t port, uint32_t baud)
{
    const UartHw_t *h = &s_hw[port];
    UartCh_t *c = &s_ch[port];
    memset(c, 0, sizeof(*c));
    RingBuf_Init(&c->rx_rb);
    RingBuf_Init(&c->tx_rb);

    /* Enable peripheral clock */
    if (h->u == USART1)      RCC->APB2ENR |= (1u << 4); /* USART1EN */
    else if (h->u == USART6) RCC->APB2ENR |= (1u << 5); /* USART6EN */
    else if (h->u == USART2) RCC->APB1ENR |= (1u << 17);/* USART2EN */
    else if (h->u == USART3) RCC->APB1ENR |= (1u << 18);/* USART3EN */
    else if (h->u == UART4)  RCC->APB1ENR |= (1u << 19);/* UART4EN */
    else if (h->u == UART5)  RCC->APB1ENR |= (1u << 20);/* UART5EN */

    /* Configure TX/RX alternate function AF7 push-pull, pull-up */
    BSP_GPIO_SetModeAF(h->tx_port, h->tx_pin, 2u, 7u, 1u, 0u);
    BSP_GPIO_SetModeAF(h->rx_port, h->rx_pin, 2u, 7u, 1u, 0u);

    uint32_t pclk = h->is_apb2 ? BSP_APB2ClockHz() : BSP_APB1ClockHz();
    h->u->CR1 = 0u;
    h->u->BRR = (uint32_t)((pclk + (baud / 2u)) / baud); /* OVER16 default */
    h->u->CR1 = USART_CR1_UE | USART_CR1_TE | USART_CR1_RE | USART_CR1_RXNEIE;

    nvic_enable_irq(h->irqn, 3u);
}

void BSP_UART_InitAll(uint32_t probe_baud, uint32_t tts_baud)
{
    for (uint8_t p = 0; p < UART_CH_COUNT; p++) {
        uint32_t baud = (p == PORT_TTS_UART) ? tts_baud : probe_baud;
        uart_init_one(p, baud);
    }
}

/* 非阻塞发送：字节先压入 TX 环形缓冲，若发送引擎空闲则启动第一字节并开启 TXE/TC 中断 */
void BSP_UART_Send(uint8_t port, const uint8_t *data, uint16_t len)
{
    if (port >= UART_CH_COUNT || !data || len == 0u) return;
    UartCh_t *c = &s_ch[port];
    const UartHw_t *h = &s_hw[port];

    /* Push bytes into TX ring buffer (drop overflow safely rather than hang forever) */
    RingBuf_Push(&c->tx_rb, data, len);

    /* If transmitter engine is idle, kick off the first byte */
    if (!c->tx_active) {
        uint8_t first;
        cpu_irq_disable();
        if (!c->tx_active && RingBuf_Count(&c->tx_rb) > 0u) {
            c->tx_active = 1u;
            RingBuf_Pop(&c->tx_rb, &first, 1u);
            if (h->has_de) {
                gpio_write(h->de_port, h->de_pin, 1u); /* DE high = transmit */
            }
            /* Clear TC by software write 0 (RM0090 / ST LL) */
            h->u->SR &= ~USART_SR_TC;
            h->u->DR = first; /* writing DR starts TX shift */
            h->u->CR1 |= (USART_CR1_TXEIE | USART_CR1_TCIE);
        }
        cpu_irq_enable();
    }
}

/* 串口中断核心处理：RXNE 收字节入环；TXE 继续填字节，发空后转等 TC（移位寄存器完全发完）；
 * TC 触发时最后一位停止位已出总线，此时拉低 RS-485 的 DE 脚切回接收态，绝不会截断最后一个字节！ */
void BSP_UART_IrqHandler(uint8_t port)
{
    if (port >= UART_CH_COUNT) return;
    const UartHw_t *h = &s_hw[port];
    UartCh_t *c = &s_ch[port];
    uint32_t sr = h->u->SR;

    /* RX byte received */
    if (sr & USART_SR_RXNE) {
        uint8_t b = (uint8_t)(h->u->DR & 0xFFu); /* reading DR clears RXNE */
        RingBuf_Push(&c->rx_rb, &b, 1u);
        c->last_rx_ms = g_bsp_ms_ticks;
    } else if (sr & (USART_SR_ORE | USART_SR_FE | USART_SR_NF)) {
        /* Clear overrun/framing error flags by reading SR then DR */
        volatile uint32_t tmp = h->u->SR;
        tmp = h->u->DR;
        (void)tmp;
    }

    /* TX holding register empty -> feed next byte */
    if ((sr & USART_SR_TXE) && (h->u->CR1 & USART_CR1_TXEIE)) {
        uint8_t b;
        if (RingBuf_Pop(&c->tx_rb, &b, 1u) == 1u) {
            h->u->DR = b;
        } else {
            /* Buffer drained: disable TXEIE, let TC interrupt fire when last byte fully shifted out */
            h->u->CR1 &= ~USART_CR1_TXEIE;
        }
    }

    /* Transmission complete (last stop bit shifted out) */
    if ((sr & USART_SR_TC) && (h->u->CR1 & USART_CR1_TCIE)) {
        h->u->CR1 &= ~USART_CR1_TCIE;
        h->u->SR &= ~USART_SR_TC;
        if (h->has_de) {
            gpio_write(h->de_port, h->de_pin, 0u); /* back to receive */
        }
        c->tx_active = 0u;
        c->last_rx_ms = g_bsp_ms_ticks; /* ignore turnaround echo for one inter-frame window */
    }
}

/* 主循环轮询收帧：当接收缓冲非空且字节间隔超过 5ms（大于 Modbus 3.5 字符间隔）时，
 * 在短临界区内取出整帧并交 App_OnSerialFrame 处理 */
void BSP_UART_Poll(void)
{
    uint32_t now = g_bsp_ms_ticks;
    for (uint8_t p = 0; p < UART_CH_COUNT; p++) {
        UartCh_t *c = &s_ch[p];
        if (c->tx_active) continue;

        uint16_t cnt = RingBuf_Count(&c->rx_rb);
        if (cnt == 0u) continue;

        /* Inter-byte gap >= 5 ms indicates complete RTU frame (or north TCP burst) */
        if ((uint32_t)(now - c->last_rx_ms) >= MODBUS_FRAME_GAP_MS) {
            uint8_t local[320];
            cpu_irq_disable();
            if (cnt > (uint16_t)sizeof(local)) cnt = (uint16_t)sizeof(local);
            uint16_t n = RingBuf_Pop(&c->rx_rb, local, cnt);
            cpu_irq_enable();

            App_OnSerialFrame(p, local, n);
        }
    }
}
