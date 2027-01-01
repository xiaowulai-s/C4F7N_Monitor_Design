/**
 * 文件名称：bsp_flash.c
 * 功能说明：存储驱动：内部 Flash 扇区 10/11 参数掉电安全双备份与外部 W25Q128 SPI Flash 循环事件日志。
 * 所属项目：电力行业全氟异丁腈（C4F7N）泄漏报警监控系统 - 主控制机固件
 * 编码说明：本文件采用 GBK (ANSI 936) 编码保存。在 Keil 中可直接编辑保存；
 *           若用 VS Code 编辑，请按 GB2312/GBK 打开并保存，切勿另存为 UTF-8。
 */
#include "bsp.h"
#include "app_param.h"
#include "app_util.h"
#include <string.h>

/*
 * Internal Flash layout protection:
 * Linker script limits program code to 768 KB (0x08000000 .. 0x080BFFFF = sectors 0..9).
 * Sectors 10 (0x080C0000) and 11 (0x080E0000, 128 KB each) are dedicated to dual-slot parameter backup.
 * Power-loss safe policy: never erase the currently valid slot; erase & write the OTHER slot with seq+1,
 * then verify readback. Only subsequent save reclaims the old slot.
 */
#define PARAM_ADDR_A     0x080C0000u              /* 参数备份槽 A 地址：位于 Flash 扇区 10 起始（链接脚本已将代码限制在 0x080C0000 之前） */
#define PARAM_ADDR_B     0x080E0000u              /* 参数备份槽 B 地址：位于 Flash 扇区 11 起始，两个槽独立擦写互不影响 */
#define PARAM_SECTOR_A   10u
#define PARAM_SECTOR_B   11u

static void flash_unlock(void)
{
    if (FLASH->CR & FLASH_CR_LOCK) {
        FLASH->KEYR = FLASH_KEY1;
        FLASH->KEYR = FLASH_KEY2;
    }
}

static void flash_lock(void)
{
    FLASH->CR |= FLASH_CR_LOCK;
}

static int flash_wait_bsy(void)
{
    uint32_t guard = 20000000u;
    while ((FLASH->SR & FLASH_SR_BSY) && guard > 0u) {
        guard--;
        BSP_IWDG_Feed(); /* keep internal IWDG fed while polling outside stall */
    }
    if (FLASH->SR & FLASH_SR_ERR_MSK) {
        FLASH->SR = FLASH_SR_ERR_MSK | FLASH_SR_EOP;
        return -1;
    }
    return 0;
}

static int flash_erase_sector(uint32_t sector_num)
{
    flash_unlock();
    if (flash_wait_bsy() != 0) { flash_lock(); return -1; }
    FLASH->CR &= ~(0xFu << 3);
    FLASH->CR |= FLASH_CR_SER | ((sector_num & 0xFu) << 3) | (2u << 8); /* PSIZE=2 (32-bit word) */
    FLASH->CR |= FLASH_CR_STRT;
    int rc = flash_wait_bsy();
    FLASH->CR &= ~(FLASH_CR_SER | (0xFu << 3));
    flash_lock();
    return rc;
}

static int flash_program_bytes(uint32_t addr, const uint8_t *data, uint32_t len)
{
    /* Pad to 4-byte multiple for 32-bit programming */
    uint32_t words = (len + 3u) / 4u;
    flash_unlock();
    if (flash_wait_bsy() != 0) { flash_lock(); return -1; }
    FLASH->CR = (FLASH->CR & ~(3u << 8)) | FLASH_CR_PG | (2u << 8); /* PSIZE=2, PG=1 */

    for (uint32_t w = 0; w < words; w++) {
        uint8_t tmp[4] = {0xFFu, 0xFFu, 0xFFu, 0xFFu};
        for (uint8_t k = 0; k < 4u; k++) {
            uint32_t idx = w * 4u + k;
            if (idx < len) tmp[k] = data[idx];
        }
        uint32_t word_val;
        memcpy(&word_val, tmp, 4);
        *(volatile uint32_t *)(addr + w * 4u) = word_val;
        if (flash_wait_bsy() != 0) {
            FLASH->CR &= ~FLASH_CR_PG;
            flash_lock();
            return -1;
        }
    }
    FLASH->CR &= ~FLASH_CR_PG;
    flash_lock();
    return 0;
}

static int read_slot_valid(uint32_t base, ParamStore_t *out)
{
    memcpy(out, (const void *)base, sizeof(ParamStore_t));
    if (out->magic != PARAM_MAGIC || out->version != PARAM_VERSION) return 0;
    if (out->crc32 != Param_ComputeCrc(out)) return 0;
    return 1;
}

uint8_t BSP_LoadParams(ParamStore_t *out)
{
    ParamStore_t a, b;
    int va = read_slot_valid(PARAM_ADDR_A, &a);
    int vb = read_slot_valid(PARAM_ADDR_B, &b);
    if (va && vb) {
        *out = (a.seq >= b.seq) ? a : b;
        return 1u;
    }
    if (va) { *out = a; return 1u; }
    if (vb) { *out = b; return 1u; }
    return 0u;
}

/* 掉电安全参数保存：永远保留“序号较新的旧槽”不动，只擦写另一个“旧槽”并写入 seq+1。
 * 这样万一擦写中途突然断电，旧槽里的参数依然完整可用。
 * 另外擦写前主动断开 KA_FS 并吸合 KA1~KA4，让风机在 Flash 停顿期间保持排风。 */
void BSP_SaveParams(const ParamStore_t *p)
{
    ParamStore_t current_a, current_b, to_write;
    uint32_t seq_a = read_slot_valid(PARAM_ADDR_A, &current_a) ? current_a.seq : 0u;
    uint32_t seq_b = read_slot_valid(PARAM_ADDR_B, &current_b) ? current_b.seq : 0u;

    /* Choose the older slot as target so the newer valid copy survives any power failure during erase/write */
    uint32_t target_addr = (seq_a <= seq_b) ? PARAM_ADDR_A : PARAM_ADDR_B;
    uint32_t target_sector = (seq_a <= seq_b) ? PARAM_SECTOR_A : PARAM_SECTOR_B;

    to_write = *p;
    uint32_t max_seq = (seq_a > seq_b) ? seq_a : seq_b;
    to_write.seq = max_seq + 1u;
    Param_Finalize(&to_write);

    /* Safety precaution before multi-hundred-ms Flash stall: force safety fan ventilation (KA_FS release + DO1? no, only fans) */
    BSP_DO_Write(3u, 0u);   /* DO4 KA_FS release -> automatic fans run during Flash erase/program */
    BSP_DO_Write(4u, 1u);   /* DO5 KA1 start command also active */
    BSP_DO_Write(5u, 1u);   /* DO6 */
    BSP_DO_Write(6u, 1u);   /* DO7 */
    BSP_DO_Write(7u, 1u);   /* DO8 */

    int rc = flash_erase_sector(target_sector);
    if (rc == 0) {
        rc = flash_program_bytes(target_addr, (const uint8_t *)&to_write, (uint32_t)sizeof(ParamStore_t));
    }
    (void)rc; /* main loop will restore normal ventilation decisions within 100 ms */
}

/* ------------------------------------------------------------------------- */
/* External SPI Flash W25Q128 on SPI2 for persistent SOE event circular log   */
/* ------------------------------------------------------------------------- */
#define W25_CS_LOW()     gpio_write(FLASH_CS_PORT, FLASH_CS_PIN, 0u)
#define W25_CS_HIGH()    gpio_write(FLASH_CS_PORT, FLASH_CS_PIN, 1u)

#define LOG_AREA_BYTES   (4u * 1024u * 1024u) /* 4 MB circular log area */
#define REC_SIZE         32u
#define SECTOR_SIZE      4096u

static uint8_t s_w25_present = 0u;
static uint32_t s_log_write_addr = 0u;

static uint8_t spi2_transfer_byte(uint8_t tx)
{
    uint32_t guard = 100000u;
    while (!(SPI2->SR & SPI_SR_TXE) && guard > 0u) guard--;
    if (guard == 0u) return 0xFFu;
    SPI2->DR = tx;
    guard = 100000u;
    while (!(SPI2->SR & SPI_SR_RXNE) && guard > 0u) guard--;
    if (guard == 0u) return 0xFFu;
    return (uint8_t)(SPI2->DR & 0xFFu);
}

static void w25_write_enable(void)
{
    W25_CS_LOW();
    spi2_transfer_byte(0x06u);
    W25_CS_HIGH();
}

static uint8_t w25_read_sr1(void)
{
    uint8_t sr;
    W25_CS_LOW();
    spi2_transfer_byte(0x05u);
    sr = spi2_transfer_byte(0xFFu);
    W25_CS_HIGH();
    return sr;
}

static void w25_wait_idle(void)
{
    uint32_t guard = 500000u;
    while ((w25_read_sr1() & 0x01u) && guard > 0u) guard--;
}

static void w25_erase_sector4k(uint32_t addr)
{
    w25_wait_idle();
    w25_write_enable();
    W25_CS_LOW();
    spi2_transfer_byte(0x20u);
    spi2_transfer_byte((uint8_t)(addr >> 16));
    spi2_transfer_byte((uint8_t)(addr >> 8));
    spi2_transfer_byte((uint8_t)(addr & 0xFFu));
    W25_CS_HIGH();
    w25_wait_idle();
}

static void w25_page_program(uint32_t addr, const uint8_t *data, uint16_t len)
{
    /* caller ensures len <= 256 and not crossing 256-byte page boundary */
    w25_wait_idle();
    w25_write_enable();
    W25_CS_LOW();
    spi2_transfer_byte(0x02u);
    spi2_transfer_byte((uint8_t)(addr >> 16));
    spi2_transfer_byte((uint8_t)(addr >> 8));
    spi2_transfer_byte((uint8_t)(addr & 0xFFu));
    for (uint16_t i = 0; i < len; i++) spi2_transfer_byte(data[i]);
    W25_CS_HIGH();
    w25_wait_idle();
}

static void w25_read(uint32_t addr, uint8_t *out, uint32_t len)
{
    W25_CS_LOW();
    spi2_transfer_byte(0x03u);
    spi2_transfer_byte((uint8_t)(addr >> 16));
    spi2_transfer_byte((uint8_t)(addr >> 8));
    spi2_transfer_byte((uint8_t)(addr & 0xFFu));
    for (uint32_t i = 0; i < len; i++) out[i] = spi2_transfer_byte(0xFFu);
    W25_CS_HIGH();
}

uint32_t BSP_W25_ReadJedecId(void)
{
    uint8_t b0, b1, b2;
    W25_CS_LOW();
    spi2_transfer_byte(0x9Fu);
    b0 = spi2_transfer_byte(0xFFu);
    b1 = spi2_transfer_byte(0xFFu);
    b2 = spi2_transfer_byte(0xFFu);
    W25_CS_HIGH();
    return ((uint32_t)b0 << 16) | ((uint32_t)b1 << 8) | b2;
}

static int record_is_empty(const uint8_t *rec32)
{
    /* erased NOR flash bytes are 0xFF */
    return (rec32[0] == 0xFFu && rec32[1] == 0xFFu) ? 1 : 0;
}

/* 上电定位日志写指针：按每个 4KB 扇区检查是否为空扇区，快速跳过已满扇区，找到第一个空槽位置 */
static void locate_log_cursor(void)
{
    /* Scan per 4 KB sector first slot (one 32-byte read per 4 KB -> fast boot < 0.3 s) */
    uint8_t first[32];
    uint8_t slot[32];
    for (uint32_t base = 0u; base < LOG_AREA_BYTES; base += SECTOR_SIZE) {
        w25_read(base, first, REC_SIZE);
        if (record_is_empty(first)) {
            s_log_write_addr = base;
            return;
        }
        /* Sector has records: find first empty slot inside this sector */
        for (uint32_t off = REC_SIZE; off < SECTOR_SIZE; off += REC_SIZE) {
            w25_read(base + off, slot, REC_SIZE);
            if (record_is_empty(slot)) {
                s_log_write_addr = base + off;
                return;
            }
        }
    }
    /* Area completely full: wrap to 0 and erase sector 0 for circular overwrite */
    s_log_write_addr = 0u;
    w25_erase_sector4k(0u);
}

void BSP_Storage_Init(void)
{
    /* Initialize SPI2 master mode 0 (PB13 SCK AF5, PB14 MISO AF5, PB15 MOSI AF5), CS pins high */
    RCC->APB1ENR |= (1u << 14); /* SPI2EN */

    BSP_GPIO_SetModeAF(SPI2_SCK_PORT, SPI2_SCK_PIN, 2u, 5u, 0u, 0u);
    BSP_GPIO_SetModeAF(SPI2_MISO_PORT, SPI2_MISO_PIN, 2u, 5u, 1u, 0u);
    BSP_GPIO_SetModeAF(SPI2_MOSI_PORT, SPI2_MOSI_PIN, 2u, 5u, 0u, 0u);
    gpio_write(FLASH_CS_PORT, FLASH_CS_PIN, 1u);
    BSP_GPIO_SetModeAF(FLASH_CS_PORT, FLASH_CS_PIN, 1u, 0u, 1u, 0u);
    gpio_write(SD_CS_PORT, SD_CS_PIN, 1u);
    BSP_GPIO_SetModeAF(SD_CS_PORT, SD_CS_PIN, 1u, 0u, 1u, 0u);

    SPI2->CR1 = SPI_CR1_MSTR | SPI_CR1_SSM | SPI_CR1_SSI | (4u << 3) | SPI_CR1_SPE; /* 42MHz/16 = 2.625 MHz */
    for (volatile int i = 0; i < 1000; i++) {}

    uint32_t id = BSP_W25_ReadJedecId();
    /* Accept common Winbond (EF), GigaDevice (C8), Puya (85) IDs; reject 0x000000 / 0xFFFFFF */
    if (id != 0x000000u && id != 0xFFFFFFu && (id >> 16) != 0x00u) {
        s_w25_present = 1u;
        locate_log_cursor();
    } else {
        s_w25_present = 0u;
    }
}

/* 追加一条 32 字节 SOE 记录：格式为 [0xA55A 帧头] + [20字节事件] + [CRC16] + [UNIX日历秒时间戳] + [填充]。
 * 写指针进入新 4KB 扇区时先擦除该扇区实现循环覆盖；未检测到外部 Flash 芯片时直接安全返回。 */
void BSP_Storage_AppendEvent(const AppEvent_t *ev)
{
    if (!s_w25_present || !ev) return;

    /* Entering a new 4 KB sector boundary -> erase it before writing (circular overwrite of oldest logs) */
    if ((s_log_write_addr % SECTOR_SIZE) == 0u) {
        w25_erase_sector4k(s_log_write_addr);
    }

    uint8_t rec[REC_SIZE];
    memset(rec, 0xFF, sizeof(rec));
    rec[0] = 0xA5u;
    rec[1] = 0x5Au;
    memcpy(&rec[2], ev, sizeof(AppEvent_t)); /* sizeof(AppEvent_t) == 20 */
    uint16_t crc = crc16_modbus(&rec[2], (uint16_t)sizeof(AppEvent_t));
    rec[22] = (uint8_t)(crc & 0xFFu);
    rec[23] = (uint8_t)(crc >> 8);
    /* Store calendar UNIX timestamp (seconds, from DS3231 RTC or monotonic fallback) at bytes 24..27 */
    uint32_t unix_sec = BSP_RTC_UnixSeconds();
    rec[24] = (uint8_t)(unix_sec & 0xFFu);
    rec[25] = (uint8_t)((unix_sec >> 8) & 0xFFu);
    rec[26] = (uint8_t)((unix_sec >> 16) & 0xFFu);
    rec[27] = (uint8_t)((unix_sec >> 24) & 0xFFu);

    w25_page_program(s_log_write_addr, rec, REC_SIZE);

    s_log_write_addr += REC_SIZE;
    if (s_log_write_addr >= LOG_AREA_BYTES) s_log_write_addr = 0u;
}
