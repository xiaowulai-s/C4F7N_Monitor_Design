/**
 * 文件名称：bsp_periph.c
 * 功能说明：内部独立看门狗（IWDG）配置与 I2C1 主控读写（DS3231 高精度 RTC 日历芯片）驱动。
 * 所属项目：电力行业全氟异丁腈（C4F7N）泄漏报警监控系统 - 主控制机固件
 * 编码说明：本文件采用 GBK (ANSI 936) 编码保存。在 Keil 中可直接编辑保存；
 *           若用 VS Code 编辑，请按 GB2312/GBK 打开并保存，切勿另存为 UTF-8。
 */
#include "bsp.h"

/*
 * Independent Watchdog (IWDG) + external TPL5010 watchdog strategy:
 * Single-bank STM32 Flash stalls CPU instruction fetch AND interrupts during sector erase (up to ~2 s).
 * Therefore:
 * - Internal IWDG timeout is configured to ~21..32 s (must exceed max flash erase time).
 * - External TPL5010 timeout on PCB MUST be set >= 15 s (via REXT resistor per datasheet). DO NOT use a
 *   1.6 s / 2 s timeout on TPL5010 unless flash erase routines are executed from RAM.
 * - Safety fan trip during hang/stall is independently guaranteed by KA_FS de-energized fail-safe hardware,
 *   which does not depend on MCU reset speed at all.
 */
/* 启动内部独立看门狗：LSI 时钟经 256 分频、重装载 4000，超时约 21~32 秒。
 * 故意设长是为了容忍 STM32 单 Bank Flash 扇区擦除时 CPU 停顿（约 1~2 秒）不会误复位。 */
void BSP_IWDG_Init(uint32_t timeout_ms)
{
    (void)timeout_ms; /* fixed long window to survive flash erase stall; external TPL5010 handles 2 s fast reset */
    IWDG->KR = 0x5555u;  /* unlock PR/RLR */
    IWDG->PR = 6u;       /* prescaler /256 */
    IWDG->RLR = 4000u;   /* ~21..32 s depending on LSI frequency */
    IWDG->KR = 0xAAAAu;  /* reload counter */
    IWDG->KR = 0xCCCCu;  /* start IWDG (once started cannot be stopped until reset) */
}

void BSP_IWDG_Feed(void)
{
    IWDG->KR = 0xAAAAu;
    /* Toggle external watchdog WDI pin (PB12) */
    static uint8_t wdi_level = 0u;
    wdi_level = (uint8_t)!wdi_level;
    gpio_write(WDT_WDI_PORT, WDT_WDI_PIN, wdi_level);
}

/* ------------------------------------------------------------------------- */
/* I2C1 master (polling, PB8 SCL / PB9 SDA AF4 open-drain) + DS3231 RTC        */
/* ------------------------------------------------------------------------- */
#define I2C_TIMEOUT_COUNT 100000u                 /* I2C 等待标志位的最大循环次数，防外接 RTC/EEPROM 未焊接时死循环卡死 */

static void i2c1_init_pins(void)
{
    RCC->APB1ENR |= (1u << 21); /* I2C1EN */
    BSP_GPIO_SetModeAF(I2C1_SCL_PORT, I2C1_SCL_PIN, 2u, 4u, 1u, 1u);
    BSP_GPIO_SetModeAF(I2C1_SDA_PORT, I2C1_SDA_PIN, 2u, 4u, 1u, 1u);

    I2C1->CR1 = (1u << 15); /* SWRST */
    for (volatile int i = 0; i < 1000; i++) {}
    I2C1->CR1 = 0u;
    /* APB1 = 42 MHz: CCR = 42 MHz / (2 * 100 kHz) = 210; TRISE = 42 MHz * 1 us + 1 = 43 */
    I2C1->CR2 = 42u;        /* FREQ = 42 MHz */
    I2C1->CCR = 210u;       /* 100 kHz standard mode */
    I2C1->TRISE = 43u;
    I2C1->OAR1 = 0x4000u;   /* MSL default bit14 must be set per RM0090 */
    I2C1->CR1 = (1u << 0);  /* PE */
}

static int i2c1_wait_flag(uint32_t mask, int set)
{
    uint32_t guard = I2C_TIMEOUT_COUNT;
    while (guard > 0u) {
        uint32_t sr1 = I2C1->SR1;
        if (set ? ((sr1 & mask) != 0u) : ((sr1 & mask) == 0u)) return 0;
        guard--;
    }
    I2C1->SR1 = 0u; /* clear any error flags best effort */
    return -1;
}

/* Robust read via register pointer write + repeated-start read */
/* 按标准 I2C 寄存器指针+重复起始（Repeated Start）时序从 DS3231（从地址 0x68）读取连续字节 */
static int ds3231_read_bytes(uint8_t start_reg, uint8_t *buf, uint8_t n)
{
    if (n == 0u || n > 7u) return -1;
    I2C1->CR1 |= (1u << 10); /* ACK = 1 */
    I2C1->CR1 |= (1u << 8);  /* START */
    if (i2c1_wait_flag(1u << 0, 1) != 0) return -1;
    I2C1->DR = (uint8_t)(0x68u << 1); /* DS3231 address 0x68 write */
    if (i2c1_wait_flag(1u << 1, 1) != 0) { I2C1->CR1 |= (1u << 9); return -1; }
    { volatile uint32_t t = I2C1->SR1; t = I2C1->SR2; (void)t; }

    I2C1->DR = start_reg;
    if (i2c1_wait_flag(1u << 2, 1) != 0) { I2C1->CR1 |= (1u << 9); return -1; } /* BTF */

    I2C1->CR1 |= (1u << 8); /* Repeated START */
    if (i2c1_wait_flag(1u << 0, 1) != 0) return -1;
    I2C1->DR = (uint8_t)((0x68u << 1) | 1u); /* read */
    if (i2c1_wait_flag(1u << 1, 1) != 0) { I2C1->CR1 |= (1u << 9); return -1; }
    { volatile uint32_t t = I2C1->SR1; t = I2C1->SR2; (void)t; }

    for (uint8_t i = 0; i < n; i++) {
        if (i == (uint8_t)(n - 1u)) {
            I2C1->CR1 &= ~(1u << 10); /* clear ACK on last byte */
            I2C1->CR1 |= (1u << 9);   /* generate STOP */
        }
        if (i2c1_wait_flag(1u << 6, 1) != 0) { I2C1->CR1 |= (1u << 9); return -1; } /* RXNE */
        buf[i] = (uint8_t)I2C1->DR;
    }
    I2C1->CR1 |= (1u << 10); /* restore ACK */
    return 0;
}

static uint8_t bcd_to_dec(uint8_t bcd)
{
    return (uint8_t)(((bcd >> 4) & 0x0Fu) * 10u + (bcd & 0x0Fu));
}

static uint8_t s_rtc_ok = 0u;
static uint32_t s_rtc_boot_unix = 1704067200u; /* fallback base 2024-01-01 00:00:00 if RTC unavailable */

void BSP_RTC_Init(void)
{
    i2c1_init_pins();
    uint8_t regs[7];
    /* Write 0x00 reg 0x00 to verify presence via successful pointer write */
    if (ds3231_read_bytes(0x00u, regs, 7u) == 0) {
        s_rtc_ok = 1u;
        /* Parse sec,min,hour,day,date,mon,year (24h mode assumed if bit6=0) */
        uint8_t sec = bcd_to_dec(regs[0] & 0x7Fu);
        uint8_t min = bcd_to_dec(regs[1] & 0x7Fu);
        uint8_t hour = bcd_to_dec(regs[2] & 0x3Fu);
        uint8_t date = bcd_to_dec(regs[4] & 0x3Fu);
        uint8_t month = bcd_to_dec(regs[5] & 0x1Fu);
        int year = 2000 + bcd_to_dec(regs[6]);
        /* Compute days since 1970-01-01 using simple civil algorithm */
        int y = year - ((month <= 2) ? 1 : 0);
        int era = (y >= 0 ? y : y - 399) / 400;
        unsigned int yoe = (unsigned int)(y - era * 400);
        unsigned int doy = (153u * (unsigned int)(month + (month > 2 ? -3 : 9)) + 2u) / 5u + (unsigned int)date - 1u;
        unsigned int doe = yoe * 365u + yoe / 4u - yoe / 100u + doy;
        long days = (long)era * 146097L + (long)doe - 719468L;
        s_rtc_boot_unix = (uint32_t)(days * 86400L + hour * 3600L + min * 60L + sec);
        s_rtc_boot_unix -= BSP_Millis() / 1000u;
    } else {
        s_rtc_ok = 0u;
    }
}

/* 读取 DS3231 实时日期时间并换算成自 1970-01-01 起的 UNIX 秒时间戳（用于 SOE 事件日历时间记录） */
uint32_t BSP_RTC_UnixSeconds(void)
{
    uint32_t sec = BSP_Millis() / 1000u;
    if (!s_rtc_ok) return s_rtc_boot_unix + sec;
    uint8_t regs[7];
    if (ds3231_read_bytes(0x00u, regs, 7u) != 0) return s_rtc_boot_unix + sec;
    uint8_t s = bcd_to_dec(regs[0] & 0x7Fu);
    uint8_t mi = bcd_to_dec(regs[1] & 0x7Fu);
    uint8_t h = bcd_to_dec(regs[2] & 0x3Fu);
    uint8_t d = bcd_to_dec(regs[4] & 0x3Fu);
    uint8_t m = bcd_to_dec(regs[5] & 0x1Fu);
    int yr = 2000 + bcd_to_dec(regs[6]);
    int y = yr - ((m <= 2) ? 1 : 0);
    int era = (y >= 0 ? y : y - 399) / 400;
    unsigned int yoe = (unsigned int)(y - era * 400);
    unsigned int doy = (153u * (unsigned int)(m + (m > 2 ? -3 : 9)) + 2u) / 5u + (unsigned int)d - 1u;
    unsigned int doe = yoe * 365u + yoe / 4u - yoe / 100u + doy;
    long days = (long)era * 146097L + (long)doe - 719468L;
    return (uint32_t)(days * 86400L + h * 3600L + mi * 60L + s);
}

void BSP_Debug_Printf(const char *msg)
{
    /* Debug messages are intentionally NOT sent to UART5 (reserved for Modbus-TCP traffic).
     * Use SWD debugger Live Expressions / watch on g_bsp_ms_ticks or inspect SOE events on W25Q flash. */
    (void)msg;
}
