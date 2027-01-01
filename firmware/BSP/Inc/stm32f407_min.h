/**
 * 文件名称：stm32f407_min.h
 * 功能说明：自包含精简 CMSIS 风格寄存器定义（STM32F407），无需下载外部 HAL 库即可编译。
 * 所属项目：电力行业全氟异丁腈（C4F7N）泄漏报警监控系统 - 主控制机固件
 * 编码说明：本文件采用 GBK (ANSI 936) 编码保存。在 Keil 中可直接编辑保存；
 *           若用 VS Code 编辑，请按 GB2312/GBK 打开并保存，切勿另存为 UTF-8。
 */
#ifndef STM32F407_MIN_H
#define STM32F407_MIN_H

/*
 * Self-contained minimal CMSIS-style register definitions for STM32F407xx (Cortex-M4).
 * No external CMSIS/HAL download required. Register offsets follow RM0090.
 * Compatible with ARMCC V5 (__CC_ARM), ARMCC V6 (__ARMCC_VERSION) and GNU GCC (__GNUC__).
 */
#include <stdint.h>

#ifndef __IO
#define __IO volatile
#endif

/* Cortex-M4 compiler barrier & interrupt control */
/* 总中断开关：针对 Keil ARMCC V5 (__CC_ARM)、ARMCC V6/GCC 分别使用对应内联汇编语法 */
#if defined(__CC_ARM)
static __inline void cpu_irq_disable(void) { __asm { CPSID i } }
static __inline void cpu_irq_enable(void)  { __asm { CPSIE i } }
#else
static __inline void cpu_irq_disable(void) { __asm volatile ("cpsid i" ::: "memory"); }
static __inline void cpu_irq_enable(void)  { __asm volatile ("cpsie i" ::: "memory"); }
#endif

typedef enum {
    WWDG_IRQn = 0, PVD_IRQn = 1, TAMP_STAMP_IRQn = 2, RTC_WKUP_IRQn = 3,
    FLASH_IRQn = 4, RCC_IRQn = 5, EXTI0_IRQn = 6, EXTI1_IRQn = 7,
    EXTI2_IRQn = 8, EXTI3_IRQn = 9, EXTI4_IRQn = 10,
    DMA1_Stream0_IRQn = 11, DMA1_Stream1_IRQn = 12, DMA1_Stream2_IRQn = 13,
    DMA1_Stream3_IRQn = 14, DMA1_Stream4_IRQn = 15, DMA1_Stream5_IRQn = 16,
    DMA1_Stream6_IRQn = 17, ADC_IRQn = 18, CAN1_TX_IRQn = 19, CAN1_RX0_IRQn = 20,
    CAN1_RX1_IRQn = 21, CAN1_SCE_IRQn = 22, EXTI9_5_IRQn = 23,
    TIM1_BRK_TIM9_IRQn = 24, TIM1_UP_TIM10_IRQn = 25, TIM1_TRG_COM_TIM11_IRQn = 26,
    TIM1_CC_IRQn = 27, TIM2_IRQn = 28, TIM3_IRQn = 29, TIM4_IRQn = 30,
    I2C1_EV_IRQn = 31, I2C1_ER_IRQn = 32, I2C2_EV_IRQn = 33, I2C2_ER_IRQn = 34,
    SPI1_IRQn = 35, SPI2_IRQn = 36, USART1_IRQn = 37, USART2_IRQn = 38, USART3_IRQn = 39,
    EXTI15_10_IRQn = 40, RTC_Alarm_IRQn = 41, OTG_FS_WKUP_IRQn = 42,
    TIM8_BRK_TIM12_IRQn = 43, TIM8_UP_TIM13_IRQn = 44, TIM8_TRG_COM_TIM14_IRQn = 45,
    TIM8_CC_IRQn = 46, DMA1_Stream7_IRQn = 47, FSMC_IRQn = 48, SDIO_IRQn = 49,
    TIM5_IRQn = 50, SPI3_IRQn = 51, UART4_IRQn = 52, UART5_IRQn = 53,
    TIM6_DAC_IRQn = 54, TIM7_IRQn = 55,
    DMA2_Stream0_IRQn = 56, DMA2_Stream1_IRQn = 57, DMA2_Stream2_IRQn = 58,
    DMA2_Stream3_IRQn = 59, DMA2_Stream4_IRQn = 60, ETH_IRQn = 61, ETH_WKUP_IRQn = 62,
    CAN2_TX_IRQn = 63, CAN2_RX0_IRQn = 64, CAN2_RX1_IRQn = 65, CAN2_SCE_IRQn = 66,
    OTG_FS_IRQn = 67, DMA2_Stream5_IRQn = 68, DMA2_Stream6_IRQn = 69,
    DMA2_Stream7_IRQn = 70, USART6_IRQn = 71, I2C3_EV_IRQn = 72, I2C3_ER_IRQn = 73,
    OTG_HS_EP1_OUT_IRQn = 74, OTG_HS_EP1_IN_IRQn = 75, OTG_HS_WKUP_IRQn = 76,
    OTG_HS_IRQn = 77, DCMI_IRQn = 78, CRYP_IRQn = 79, HASH_RNG_IRQn = 80, FPU_IRQn = 81
} IRQn_Type;

#define NVIC_ISER_BASE   ((volatile uint32_t *)0xE000E100u)
#define NVIC_ICER_BASE   ((volatile uint32_t *)0xE000E180u)
#define NVIC_IPR_BASE    ((volatile uint8_t  *)0xE000E400u)
#define SCB_AIRCR        (*(volatile uint32_t *)0xE000ED0Cu)
#define SCB_VTOR         (*(volatile uint32_t *)0xE000ED08u)

static __inline void nvic_enable_irq(IRQn_Type irqn, uint8_t preempt_prio)
{
    uint32_t n = (uint32_t)irqn;
    /* Priority grouping = 4 (4 preemption bits in upper nibble, implemented 4 bits on STM32F4) */
    NVIC_IPR_BASE[n] = (uint8_t)((preempt_prio & 0x0Fu) << 4);
    NVIC_ISER_BASE[n >> 5] = (1uL << (n & 0x1Fu));
}

/* Peripheral register layouts */
typedef struct {
    __IO uint32_t MODER;     /* 0x00 */
    __IO uint32_t OTYPER;    /* 0x04 */
    __IO uint32_t OSPEEDR;   /* 0x08 */
    __IO uint32_t PUPDR;     /* 0x0C */
    __IO uint32_t IDR;       /* 0x10 */
    __IO uint32_t ODR;       /* 0x14 */
    __IO uint32_t BSRR;      /* 0x18 */
    __IO uint32_t LCKR;      /* 0x1C */
    __IO uint32_t AFR[2];    /* 0x20, 0x24 */
} GPIO_TypeDef;

typedef struct {
    __IO uint32_t CR;            /* 0x00 */
    __IO uint32_t PLLCFGR;       /* 0x04 */
    __IO uint32_t CFGR;          /* 0x08 */
    __IO uint32_t CIR;           /* 0x0C */
    __IO uint32_t AHB1RSTR;      /* 0x10 */
    __IO uint32_t AHB2RSTR;      /* 0x14 */
    __IO uint32_t AHB3RSTR;      /* 0x18 */
    uint32_t reserved0;          /* 0x1C */
    __IO uint32_t APB1RSTR;      /* 0x20 */
    __IO uint32_t APB2RSTR;      /* 0x24 */
    uint32_t reserved1[2];       /* 0x28, 0x2C */
    __IO uint32_t AHB1ENR;       /* 0x30 */
    __IO uint32_t AHB2ENR;       /* 0x34 */
    __IO uint32_t AHB3ENR;       /* 0x38 */
    uint32_t reserved2;          /* 0x3C */
    __IO uint32_t APB1ENR;       /* 0x40 */
    __IO uint32_t APB2ENR;       /* 0x44 */
    uint32_t reserved3[2];       /* 0x48, 0x4C */
    __IO uint32_t AHB1LPENR;     /* 0x50 */
    __IO uint32_t AHB2LPENR;     /* 0x54 */
    __IO uint32_t AHB3LPENR;     /* 0x58 */
    uint32_t reserved4;          /* 0x5C */
    __IO uint32_t APB1LPENR;     /* 0x60 */
    __IO uint32_t APB2LPENR;     /* 0x64 */
    uint32_t reserved5[2];       /* 0x68, 0x6C */
    __IO uint32_t BDCR;          /* 0x70 */
    __IO uint32_t CSR;           /* 0x74 */
    uint32_t reserved6[2];       /* 0x78, 0x7C */
    __IO uint32_t SSCGR;         /* 0x80 */
    __IO uint32_t PLLI2SCFGR;    /* 0x84 */
} RCC_TypeDef;

typedef struct {
    __IO uint32_t SR;        /* 0x00 */
    __IO uint32_t DR;        /* 0x04 */
    __IO uint32_t BRR;       /* 0x08 */
    __IO uint32_t CR1;       /* 0x0C */
    __IO uint32_t CR2;       /* 0x10 */
    __IO uint32_t CR3;       /* 0x14 */
    __IO uint32_t GTPR;      /* 0x18 */
} USART_TypeDef;

typedef struct {
    __IO uint32_t CR1;
    __IO uint32_t CR2;
    __IO uint32_t SMCR;
    __IO uint32_t DIER;
    __IO uint32_t SR;
    __IO uint32_t EGR;
    __IO uint32_t CCMR1;
    __IO uint32_t CCMR2;
    __IO uint32_t CCER;
    __IO uint32_t CNT;
    __IO uint32_t PSC;
    __IO uint32_t ARR;
    __IO uint32_t RCR;
    __IO uint32_t CCR1;
    __IO uint32_t CCR2;
    __IO uint32_t CCR3;
    __IO uint32_t CCR4;
    __IO uint32_t BDTR;
    __IO uint32_t DCR;
    __IO uint32_t DMAR;
} TIM_TypeDef;

typedef struct {
    __IO uint32_t ACR;       /* 0x00 */
    __IO uint32_t KEYR;      /* 0x04 */
    __IO uint32_t OPTKEYR;   /* 0x08 */
    __IO uint32_t SR;        /* 0x0C */
    __IO uint32_t CR;        /* 0x10 */
    __IO uint32_t OPTCR;     /* 0x14 */
} FLASH_TypeDef;

typedef struct {
    __IO uint32_t KR;        /* 0x00 */
    __IO uint32_t PR;        /* 0x04 */
    __IO uint32_t RLR;       /* 0x08 */
    __IO uint32_t SR;        /* 0x0C */
} IWDG_TypeDef;

typedef struct {
    __IO uint32_t CR1;       /* 0x00 */
    __IO uint32_t CR2;       /* 0x04 */
    __IO uint32_t SR;        /* 0x08 */
    __IO uint32_t DR;        /* 0x0C */
    __IO uint32_t CRCPR;     /* 0x10 */
    __IO uint32_t RXCRCR;    /* 0x14 */
    __IO uint32_t TXCRCR;    /* 0x18 */
    __IO uint32_t I2SCFGR;   /* 0x1C */
    __IO uint32_t I2SPR;     /* 0x20 */
} SPI_TypeDef;

typedef struct {
    __IO uint32_t CR1;       /* 0x00 */
    __IO uint32_t CR2;       /* 0x04 */
    __IO uint32_t OAR1;      /* 0x08 */
    __IO uint32_t OAR2;      /* 0x0C */
    __IO uint32_t DR;        /* 0x10 */
    __IO uint32_t SR1;       /* 0x14 */
    __IO uint32_t SR2;       /* 0x18 */
    __IO uint32_t CCR;       /* 0x1C */
    __IO uint32_t TRISE;     /* 0x20 */
    __IO uint32_t FLTR;      /* 0x24 */
} I2C_TypeDef;

/* Peripheral base addresses (RM0090) */
#define GPIOA_BASE       0x40020000u              /* AHB1 总线上的 GPIO 端口基地址（每个端口步长 0x400） */
#define GPIOB_BASE       0x40020400u
#define GPIOC_BASE       0x40020800u
#define GPIOD_BASE       0x40020C00u
#define GPIOE_BASE       0x40021000u
#define GPIOF_BASE       0x40021400u
#define GPIOG_BASE       0x40021800u
#define GPIOH_BASE       0x40021C00u

#define GPIOA            ((GPIO_TypeDef *)GPIOA_BASE)
#define GPIOB            ((GPIO_TypeDef *)GPIOB_BASE)
#define GPIOC            ((GPIO_TypeDef *)GPIOC_BASE)
#define GPIOD            ((GPIO_TypeDef *)GPIOD_BASE)
#define GPIOE            ((GPIO_TypeDef *)GPIOE_BASE)
#define GPIOF            ((GPIO_TypeDef *)GPIOF_BASE)
#define GPIOG            ((GPIO_TypeDef *)GPIOG_BASE)
#define GPIOH            ((GPIO_TypeDef *)GPIOH_BASE)

/* 常用外设寄存器基地址映射指针 */
#define RCC              ((RCC_TypeDef *)0x40023800u)
#define FLASH            ((FLASH_TypeDef *)0x40023C00u)
#define USART1           ((USART_TypeDef *)0x40011000u)
#define USART2           ((USART_TypeDef *)0x40004400u)
#define USART3           ((USART_TypeDef *)0x40004800u)
#define UART4            ((USART_TypeDef *)0x40004C00u)
#define UART5            ((USART_TypeDef *)0x40005000u)
#define USART6           ((USART_TypeDef *)0x40011400u)
#define TIM6             ((TIM_TypeDef *)0x40001000u)
#define IWDG             ((IWDG_TypeDef *)0x40003000u)
#define SPI2             ((SPI_TypeDef *)0x40003800u)
#define I2C1             ((I2C_TypeDef *)0x40005400u)

/* GPIO pin masks */
#define GPIO_PIN_0   ((uint16_t)0x0001u)
#define GPIO_PIN_1   ((uint16_t)0x0002u)
#define GPIO_PIN_2   ((uint16_t)0x0004u)
#define GPIO_PIN_3   ((uint16_t)0x0008u)
#define GPIO_PIN_4   ((uint16_t)0x0010u)
#define GPIO_PIN_5   ((uint16_t)0x0020u)
#define GPIO_PIN_6   ((uint16_t)0x0040u)
#define GPIO_PIN_7   ((uint16_t)0x0080u)
#define GPIO_PIN_8   ((uint16_t)0x0100u)
#define GPIO_PIN_9   ((uint16_t)0x0200u)
#define GPIO_PIN_10  ((uint16_t)0x0400u)
#define GPIO_PIN_11  ((uint16_t)0x0800u)
#define GPIO_PIN_12  ((uint16_t)0x1000u)
#define GPIO_PIN_13  ((uint16_t)0x2000u)
#define GPIO_PIN_14  ((uint16_t)0x4000u)
#define GPIO_PIN_15  ((uint16_t)0x8000u)

/* USART bits */
#define USART_SR_PE     (1u << 0)
#define USART_SR_FE     (1u << 1)
#define USART_SR_NF     (1u << 2)
#define USART_SR_ORE    (1u << 3)
#define USART_SR_IDLE   (1u << 4)
#define USART_SR_RXNE   (1u << 5)
#define USART_SR_TC     (1u << 6)
#define USART_SR_TXE    (1u << 7)
#define USART_CR1_RE    (1u << 2)
#define USART_CR1_TE    (1u << 3)
#define USART_CR1_IDLEIE (1u << 4)
#define USART_CR1_RXNEIE (1u << 5)
#define USART_CR1_TCIE  (1u << 6)
#define USART_CR1_TXEIE (1u << 7)
#define USART_CR1_UE    (1u << 13)

/* TIM6 bits */
#define TIM_CR1_CEN     (1u << 0)
#define TIM_DIER_UIE    (1u << 0)
#define TIM_SR_UIF      (1u << 0)

/* FLASH bits */
#define FLASH_KEY1      0x45670123u
#define FLASH_KEY2      0xCDEF89ABu
#define FLASH_SR_BSY    (1u << 16)
#define FLASH_SR_EOP    (1u << 0)
#define FLASH_SR_ERR_MSK ((1u << 1) | (1u << 2) | (1u << 3) | (1u << 4) | (1u << 5) | (1u << 6) | (1u << 7))
#define FLASH_CR_PG     (1u << 0)
#define FLASH_CR_SER    (1u << 1)
#define FLASH_CR_STRT   (1u << 16)
#define FLASH_CR_LOCK   (1u << 31)

/* SPI bits */
#define SPI_CR1_CPHA    (1u << 0)
#define SPI_CR1_CPOL    (1u << 1)
#define SPI_CR1_MSTR    (1u << 2)
#define SPI_CR1_BR_256  (7u << 3)
#define SPI_CR1_SPE     (1u << 6)
#define SPI_CR1_SSI     (1u << 8)
#define SPI_CR1_SSM     (1u << 9)
#define SPI_SR_RXNE     (1u << 0)
#define SPI_SR_TXE      (1u << 1)
#define SPI_SR_BSY      (1u << 7)

#endif /* STM32F407_MIN_H */
