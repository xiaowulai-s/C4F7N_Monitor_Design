/**
 * 文件名称：app_util.c
 * 功能说明：基础工具实现：CRC、字节环形队列、消抖滤波与中文读数转换。
 * 所属项目：电力行业全氟异丁腈（C4F7N）泄漏报警监控系统 - 主控制机固件
 * 编码说明：本文件采用 GBK (ANSI 936) 编码保存。在 Keil 中可直接编辑保存；
 *           若用 VS Code 编辑，请按 GB2312/GBK 打开并保存，切勿另存为 UTF-8。
 */
#include "app_util.h"
#include <string.h>
#include <stdio.h>

void RingBuf_Init(RingBuf_t *rb)
{
    rb->head = 0;
    rb->tail = 0;
}

uint16_t RingBuf_Count(const RingBuf_t *rb)
{
    return (uint16_t)((rb->head - rb->tail) % RING_BUF_SIZE);
}

uint16_t RingBuf_Free(const RingBuf_t *rb)
{
    return (uint16_t)(RING_BUF_SIZE - 1u - RingBuf_Count(rb));
}

/* 环形缓冲写入：只写入空闲容量，空间不足时截断防止覆盖未读旧数据 */
uint16_t RingBuf_Push(RingBuf_t *rb, const uint8_t *data, uint16_t len)
{
    uint16_t pushed = 0;
    uint16_t free_n = RingBuf_Free(rb);
    while (len > 0 && pushed < free_n) {
        rb->buf[rb->head] = data[pushed];
        rb->head = (uint16_t)((rb->head + 1u) % RING_BUF_SIZE);
        pushed++;
        len--;
    }
    return pushed;
}

uint16_t RingBuf_Pop(RingBuf_t *rb, uint8_t *out, uint16_t max_len)
{
    uint16_t n = RingBuf_Count(rb);
    if (n > max_len) n = max_len;
    for (uint16_t i = 0; i < n; i++) {
        out[i] = rb->buf[rb->tail];
        rb->tail = (uint16_t)((rb->tail + 1u) % RING_BUF_SIZE);
    }
    return n;
}

int RingBuf_PeekAt(const RingBuf_t *rb, uint16_t offset, uint8_t *byte_out)
{
    if (offset >= RingBuf_Count(rb)) return 0;
    uint16_t idx = (uint16_t)((rb->tail + offset) % RING_BUF_SIZE);
    *byte_out = rb->buf[idx];
    return 1;
}

uint16_t crc16_modbus(const uint8_t *data, uint16_t len)
{
    uint16_t crc = 0xFFFFu;
    for (uint16_t i = 0; i < len; i++) {
        crc ^= data[i];
        for (uint8_t b = 0; b < 8u; b++) {
            if (crc & 1u) crc = (uint16_t)((crc >> 1) ^ 0xA001u);
            else          crc = (uint16_t)(crc >> 1);
        }
    }
    return crc;
}

uint32_t crc32_calc(const uint8_t *data, uint32_t len)
{
    uint32_t crc = 0xFFFFFFFFu;
    for (uint32_t i = 0; i < len; i++) {
        crc ^= data[i];
        for (uint8_t b = 0; b < 8u; b++) {
            if (crc & 1u) crc = (crc >> 1) ^ 0xEDB88320u;
            else          crc >>= 1;
        }
    }
    return ~crc;
}

/* 积分消抖：输入电平变化后持续稳定 debounce_ms 毫秒才更新输出状态 */
uint8_t debounce_update(DebounceState_t *d, uint8_t raw, uint32_t now_ms, uint32_t debounce_ms)
{
    raw = raw ? 1u : 0u;
    if (raw != d->last_raw) {
        d->last_raw = raw;
        d->change_ms = now_ms;
    } else if ((uint32_t)(now_ms - d->change_ms) >= debounce_ms) {
        d->stable = raw;
    }
    return d->stable;
}

float med_filter5(float *buf, uint8_t *cnt, uint8_t *idx, float new_val)
{
    buf[*idx] = new_val;
    *idx = (uint8_t)((*idx + 1u) % 5u);
    if (*cnt < 5u) (*cnt)++;

    float tmp[5];
    for (uint8_t i = 0; i < *cnt; i++) tmp[i] = buf[i];
    for (uint8_t i = 1; i < *cnt; i++) {
        float key = tmp[i];
        int8_t j = (int8_t)i - 1;
        while (j >= 0 && tmp[j] > key) {
            tmp[j + 1] = tmp[j];
            j--;
        }
        tmp[j + 1] = key;
    }
    return tmp[(*cnt) / 2u];
}

/* 3 点中值滤波：前不足 3 个样本时直接输出原值，避免初始历史数组拉偏低浓度 */
float med_filter3(float *buf, uint8_t *cnt, uint8_t *idx, float new_val)
{
    buf[*idx] = new_val;
    *idx = (uint8_t)((*idx + 1u) % 3u);
    if (*cnt < 3u) {
        (*cnt)++;
        return new_val; /* insufficient history: pass raw without startup bias */
    }
    float a = buf[0], b = buf[1], c = buf[2];
    if (a > b) { float t = a; a = b; b = t; }
    if (b > c) { float t = b; b = c; c = t; }
    if (a > b) { float t = a; a = b; b = t; }
    return b;
}

float lowpass_step(float prev, float x, float alpha)
{
    return prev + alpha * (x - prev);
}

static const char *const cn_digits[10] = {
    "零", "一", "二", "三", "四", "五", "六", "七", "八", "九"
};

static void append_str(char *dst, unsigned int cap, const char *src)
{
    size_t cur = strlen(dst);
    size_t room = (cur < cap) ? (cap - 1u - cur) : 0u;
    if (room == 0u) return;
    strncat(dst, src, room);
}

/* Format 0..9999 with explicit leading-zero control */
/* 格式化 0~9999 的中文读法：处理千位/百位后的缺位补零及十位的“一十”读法 */
static void fmt4_cn(unsigned int x, bool need_lead_zero, char *out, unsigned int cap)
{
    unsigned int q = x / 1000u;
    unsigned int b = (x % 1000u) / 100u;
    unsigned int t = (x % 100u) / 10u;
    unsigned int g = x % 10u;

    if (q > 0u) {
        append_str(out, cap, cn_digits[q]);
        append_str(out, cap, "千");
    }
    if (b > 0u) {
        if (q == 0u && need_lead_zero) append_str(out, cap, "零");
        append_str(out, cap, cn_digits[b]);
        append_str(out, cap, "百");
    }

    bool higher = (q > 0u || b > 0u);
    bool lower_present = (t > 0u || g > 0u);
    if (lower_present) {
        if (higher && (b == 0u || t == 0u)) {
            append_str(out, cap, "零");
        } else if (!higher && need_lead_zero) {
            append_str(out, cap, "零");
        }
    }

    if (t > 0u) {
        if (t == 1u) {
            if (higher) append_str(out, cap, "一");
            append_str(out, cap, "十");
        } else {
            append_str(out, cap, cn_digits[t]);
            append_str(out, cap, "十");
        }
    }
    if (g > 0u) {
        append_str(out, cap, cn_digits[g]);
    }
}

void fmt_int_cn(unsigned int v, char *out, unsigned int cap)
{
    if (cap == 0u) return;
    out[0] = '\0';
    if (v > 99999u) v = 99999u;
    if (v == 0u) {
        append_str(out, cap, "零");
        return;
    }
    unsigned int wan = v / 10000u;
    unsigned int rem = v % 10000u;
    if (wan > 0u) {
        append_str(out, cap, cn_digits[wan]);
        append_str(out, cap, "万");
        if (rem > 0u) {
            fmt4_cn(rem, rem < 1000u, out, cap);
        }
    } else {
        fmt4_cn(rem, false, out, cap);
    }
}

void fmt_o2_cn(float o2, char *out, unsigned int cap)
{
    if (cap == 0u) return;
    if (o2 < 0.0f) o2 = 0.0f;
    int tenths = (int)(o2 * 10.0f + 0.5f);
    int whole = tenths / 10;
    int frac = tenths % 10;
    char whole_cn[64];
    fmt_int_cn((unsigned int)whole, whole_cn, sizeof(whole_cn));
    out[0] = '\0';
    append_str(out, cap, "百分之");
    append_str(out, cap, whole_cn);
    if (frac != 0) {
        append_str(out, cap, "点");
        append_str(out, cap, cn_digits[frac]);
    }
}
