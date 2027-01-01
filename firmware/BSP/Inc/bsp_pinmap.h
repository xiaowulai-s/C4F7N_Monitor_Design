/**
 * 文件名称：bsp_pinmap.h
 * 功能说明：MCU 引脚分配唯一真值表（STM32F407ZGT6 LQFP144），与原理图符号清单和端子接线表完全一致。
 * 所属项目：电力行业全氟异丁腈（C4F7N）泄漏报警监控系统 - 主控制机固件
 * 编码说明：本文件采用 GBK (ANSI 936) 编码保存。在 Keil 中可直接编辑保存；
 *           若用 VS Code 编辑，请按 GB2312/GBK 打开并保存，切勿另存为 UTF-8。
 */
#ifndef BSP_PINMAP_H
#define BSP_PINMAP_H

/*
 * Single source of truth for MCU pin assignments (STM32F407ZGT6, LQFP144).
 * Must match Schematic_Symbol_List.md and Firmware_Guide.md.
 */
#include "stm32f407_min.h"

/* Logical GPIO helper */
/* 使用 BSRR 寄存器原子写引脚电平：低 16 位置 1、高 16 位清 0，避免读-改-写竞争 */
static __inline void gpio_write(GPIO_TypeDef *port, uint16_t pin, uint8_t high)
{
    port->BSRR = high ? (uint32_t)pin : ((uint32_t)pin << 16);
}

static __inline uint8_t gpio_read(GPIO_TypeDef *port, uint16_t pin)
{
    return (port->IDR & pin) ? 1u : 0u;
}

/* ---------------- 串口与 RS-485 DE 引脚定义（TX/RX 复用功能 AF7） ----------------
 * DE 引脚高电平控制 RS-485 芯片进入发送状态，低电平进入接收状态。 */
/* ---------------- RS485 / UART pins (TX/RX AF7) ---------------- */
#define U1_DE_PORT      GPIOA
#define U1_DE_PIN       GPIO_PIN_8     /* PA8  USART1 DE */
#define U1_TX_PORT      GPIOA
#define U1_TX_PIN       GPIO_PIN_9     /* PA9  USART1 TX */
#define U1_RX_PORT      GPIOA
#define U1_RX_PIN       GPIO_PIN_10    /* PA10 USART1 RX */

#define U2_DE_PORT      GPIOD
#define U2_DE_PIN       GPIO_PIN_4     /* PD4  USART2 DE */
#define U2_TX_PORT      GPIOD
#define U2_TX_PIN       GPIO_PIN_5     /* PD5  USART2 TX */
#define U2_RX_PORT      GPIOD
#define U2_RX_PIN       GPIO_PIN_6     /* PD6  USART2 RX */

#define U3_DE_PORT      GPIOD
#define U3_DE_PIN       GPIO_PIN_11    /* PD11 USART3 DE */
#define U3_TX_PORT      GPIOB
#define U3_TX_PIN       GPIO_PIN_10    /* PB10 USART3 TX */
#define U3_RX_PORT      GPIOB
#define U3_RX_PIN       GPIO_PIN_11    /* PB11 USART3 RX */

#define U4_DE_PORT      GPIOD
#define U4_DE_PIN       GPIO_PIN_12    /* PD12 UART4 DE (HMI Modbus RTU) */
#define U4_TX_PORT      GPIOC
#define U4_TX_PIN       GPIO_PIN_10    /* PC10 UART4 TX */
#define U4_RX_PORT      GPIOC
#define U4_RX_PIN       GPIO_PIN_11    /* PC11 UART4 RX */

/* UART5: northbound serial-server transparent channel, TTL no DE */
#define U5_TX_PORT      GPIOC
#define U5_TX_PIN       GPIO_PIN_12    /* PC12 UART5 TX */
#define U5_RX_PORT      GPIOD
#define U5_RX_PIN       GPIO_PIN_2     /* PD2  UART5 RX */

/* USART6: TTS module */
#define U6_TX_PORT      GPIOC
#define U6_TX_PIN       GPIO_PIN_6     /* PC6  USART6 TX */
#define U6_RX_PORT      GPIOC
#define U6_RX_PIN       GPIO_PIN_7     /* PC7  USART6 RX */
#define TTS_BUSY_PORT   GPIOC
#define TTS_BUSY_PIN    GPIO_PIN_8     /* PC8  TTS BUSY input (high = speaking) */

/* SPI2 总线：同时挂载 microSD 卡（片选 PG8）与 W25Q128 日志 Flash（片选 PG7），两者分开片选 */
/* SPI2: SD card (CS=PG8) and W25Q128 SPI Flash (CS=PG7) */
#define SPI2_SCK_PORT   GPIOB
#define SPI2_SCK_PIN    GPIO_PIN_13    /* PB13 */
#define SPI2_MISO_PORT  GPIOB
#define SPI2_MISO_PIN   GPIO_PIN_14    /* PB14 */
#define SPI2_MOSI_PORT  GPIOB
#define SPI2_MOSI_PIN   GPIO_PIN_15    /* PB15 */
#define FLASH_CS_PORT   GPIOG
#define FLASH_CS_PIN    GPIO_PIN_7     /* PG7  W25Q128 CS (active low) */
#define SD_CS_PORT      GPIOG
#define SD_CS_PIN       GPIO_PIN_8     /* PG8  SD card CS (active low) */

/* I2C1: DS3231 RTC (0x68) + AT24C32 EEPROM (0x50) */
#define I2C1_SCL_PORT   GPIOB
#define I2C1_SCL_PIN    GPIO_PIN_8     /* PB8  I2C1 SCL (AF4) */
#define I2C1_SDA_PORT   GPIOB
#define I2C1_SDA_PIN    GPIO_PIN_9     /* PB9  I2C1 SDA (AF4) */

/* 外置硬件看门狗 TPL5010 的喂狗脉冲输入脚（PB12），由软件定时翻转电平喂狗 */
/* External watchdog feed pin (TPL5010 WDI) */
#define WDT_WDI_PORT    GPIOB
#define WDT_WDI_PIN     GPIO_PIN_12    /* PB12 WDI toggle output */

/* On-board status LEDs (active high) */
#define LED_RUN_PORT    GPIOF
#define LED_RUN_PIN     GPIO_PIN_11    /* PF11 */
#define LED_FAULT_PORT  GPIOF
#define LED_FAULT_PIN   GPIO_PIN_12    /* PF12 */
#define LED_COMM_PORT   GPIOF
#define LED_COMM_PIN    GPIO_PIN_13    /* PF13 */
#define BUZZER_PORT     GPIOF
#define BUZZER_PIN      GPIO_PIN_14    /* PF14 local buzzer */

/* 以太网 PHY 硬复位引脚（RMII 其余引脚为固定复用：PA1/PA2/PA7/PC1/PG11/PG13/PG14） */
/* Ethernet PHY LAN8720A RMII (reserved for LwIP port) */
#define ETH_RESET_PORT  GPIOG
#define ETH_RESET_PIN   GPIO_PIN_15    /* PG15 PHY hard reset */

/* ---------------- DI table (32 channels, indices 0..31) ---------------- */
typedef struct {
    GPIO_TypeDef *port;
    uint16_t      pin;
    uint8_t       active_high;  /* 1: high pin level means active; 0: low pin level means active (optocoupler ON) */
} DiPinDef_t;

/* active_high=0 (default): optocoupler conducts -> pin pulled low -> active=1.
 * Exception DI6 (index 5) is ESTOP NC contact: closed(normal)=low -> business active 0; open(estop/wire-break)=high -> active 1,
 * so its active_high is set to 1 (high pin voltage means active).
 */
#define DI_PIN_TABLE_INIT { \
    {GPIOE, GPIO_PIN_0, 0},  /* 0  DI1  Door outer beam */ \
    {GPIOE, GPIO_PIN_1, 0},  /* 1  DI2  Door inner beam */ \
    {GPIOE, GPIO_PIN_4, 0},  /* 2  DI3  mmWave person present */ \
    {GPIOE, GPIO_PIN_5, 0},  /* 3  DI4  Mute button */ \
    {GPIOE, GPIO_PIN_6, 0},  /* 4  DI5  Reset button */ \
    {GPIOE, GPIO_PIN_7, 1},  /* 5  DI6  ESTOP status (NC contact: high = estop / broken wire) */ \
    {GPIOE, GPIO_PIN_8, 0},  /* 6  DI7  Maintenance lock */ \
    {GPIOE, GPIO_PIN_9, 0},  /* 7  DI8  Door magnet */ \
    {GPIOE, GPIO_PIN_10, 0}, /* 8  DI9  Fan1 SA auto */ \
    {GPIOE, GPIO_PIN_11, 0}, /* 9  DI10 Fan1 SA manual */ \
    {GPIOE, GPIO_PIN_12, 0}, /* 10 DI11 Fan1 KM run */ \
    {GPIOE, GPIO_PIN_13, 0}, /* 11 DI12 Fan1 FR fault */ \
    {GPIOE, GPIO_PIN_14, 0}, /* 12 DI13 Fan2 SA auto */ \
    {GPIOE, GPIO_PIN_15, 0}, /* 13 DI14 Fan2 SA manual */ \
    {GPIOB, GPIO_PIN_5, 0},  /* 14 DI15 Fan2 KM run */ \
    {GPIOD, GPIO_PIN_3, 0},  /* 15 DI16 Fan2 FR fault */ \
    {GPIOE, GPIO_PIN_2, 0},  /* 16 DI17 Fan3 SA auto */ \
    {GPIOB, GPIO_PIN_7, 0},  /* 17 DI18 Fan3 SA manual */ \
    {GPIOD, GPIO_PIN_0, 0},  /* 18 DI19 Fan3 KM run */ \
    {GPIOD, GPIO_PIN_1, 0},  /* 19 DI20 Fan3 FR fault */ \
    {GPIOD, GPIO_PIN_8, 0},  /* 20 DI21 Fan4 SA auto */ \
    {GPIOD, GPIO_PIN_9, 0},  /* 21 DI22 Fan4 SA manual */ \
    {GPIOD, GPIO_PIN_10, 0}, /* 22 DI23 Fan4 KM run */ \
    {GPIOD, GPIO_PIN_13, 0}, /* 23 DI24 Fan4 FR fault */ \
    {GPIOD, GPIO_PIN_14, 0}, /* 24 DI25 AC loss signal (active when closed) */ \
    {GPIOD, GPIO_PIN_15, 0}, /* 25 DI26 Spare */ \
    {GPIOF, GPIO_PIN_0, 0},  /* 26 DI27 Spare */ \
    {GPIOF, GPIO_PIN_1, 0},  /* 27 DI28 Spare */ \
    {GPIOF, GPIO_PIN_2, 0},  /* 28 DI29 Spare */ \
    {GPIOF, GPIO_PIN_3, 0},  /* 29 DI30 Spare */ \
    {GPIOF, GPIO_PIN_4, 0},  /* 30 DI31 Spare */ \
    {GPIOF, GPIO_PIN_5, 0}   /* 31 DI32 Spare */ \
}

/* ---------------- DO table (12 channels, indices 0..11) ---------------- */
typedef struct {
    GPIO_TypeDef *port;
    uint16_t      pin;
} DoPinDef_t;

#define DO_PIN_TABLE_INIT { \
    {GPIOF, GPIO_PIN_6},  /* 0  DO1  Indoor red strobe */ \
    {GPIOF, GPIO_PIN_7},  /* 1  DO2  Outdoor strobe */ \
    {GPIOF, GPIO_PIN_8},  /* 2  DO3  Fault yellow lamp */ \
    {GPIOG, GPIO_PIN_0},  /* 3  DO4  KA_FS coil-enable dry contact (1 = energized) */ \
    {GPIOG, GPIO_PIN_1},  /* 4  DO5  KA1 fan1 command */ \
    {GPIOG, GPIO_PIN_2},  /* 5  DO6  KA2 fan2 command */ \
    {GPIOG, GPIO_PIN_3},  /* 6  DO7  KA3 fan3 command */ \
    {GPIOG, GPIO_PIN_4},  /* 7  DO8  KA4 fan4 command */ \
    {GPIOG, GPIO_PIN_5},  /* 8  DO9  Total leak dry contact */ \
    {GPIOG, GPIO_PIN_6},  /* 9  DO10 Total fault dry contact */ \
    {GPIOB, GPIO_PIN_0},  /* 10 DO11 Access control linkage */ \
    {GPIOB, GPIO_PIN_1}   /* 11 DO12 Spare / amp enable */ \
}

#endif /* BSP_PINMAP_H */
