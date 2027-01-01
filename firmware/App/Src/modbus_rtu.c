/**
 * 文件名称：modbus_rtu.c
 * 功能说明：Modbus 协议底层实现：RTU 帧编解码、03/06/10 功能码处理与 CRC 校验。
 * 所属项目：电力行业全氟异丁腈（C4F7N）泄漏报警监控系统 - 主控制机固件
 * 编码说明：本文件采用 GBK (ANSI 936) 编码保存。在 Keil 中可直接编辑保存；
 *           若用 VS Code 编辑，请按 GB2312/GBK 打开并保存，切勿另存为 UTF-8。
 */
#include "modbus_rtu.h"
#include "app_util.h"
#include "reg_map.h"
#include <string.h>                               /* 说明：本模块通过 regmap 访问共享寄存器映射，HMI 与北向复用同一处理器 */

uint16_t mb_build_read03(uint8_t addr, uint16_t start_reg, uint16_t count, uint8_t *out)
{
    out[0] = addr;
    out[1] = 0x03;
    out[2] = (uint8_t)(start_reg >> 8);
    out[3] = (uint8_t)(start_reg & 0xFFu);
    out[4] = (uint8_t)(count >> 8);
    out[5] = (uint8_t)(count & 0xFFu);
    uint16_t crc = crc16_modbus(out, 6);
    out[6] = (uint8_t)(crc & 0xFFu);
    out[7] = (uint8_t)(crc >> 8);
    return 8;
}

uint16_t mb_build_write06(uint8_t addr, uint16_t reg, uint16_t val, uint8_t *out)
{
    out[0] = addr;
    out[1] = 0x06;
    out[2] = (uint8_t)(reg >> 8);
    out[3] = (uint8_t)(reg & 0xFFu);
    out[4] = (uint8_t)(val >> 8);
    out[5] = (uint8_t)(val & 0xFFu);
    uint16_t crc = crc16_modbus(out, 6);
    out[6] = (uint8_t)(crc & 0xFFu);
    out[7] = (uint8_t)(crc >> 8);
    return 8;
}

uint16_t mb_u16_from_be(const uint8_t *p)
{
    return (uint16_t)(((uint16_t)p[0] << 8) | (uint16_t)p[1]);
}

static uint16_t put_u16(uint16_t v, uint8_t *p)
{
    p[0] = (uint8_t)(v >> 8);
    p[1] = (uint8_t)(v & 0xFFu);
    return 2;
}

float mb_float_from_be(const uint8_t *p, uint8_t word_swap)
{
    union { uint32_t u; float f; } u;
    uint8_t b0 = p[0], b1 = p[1], b2 = p[2], b3 = p[3];
    if (word_swap) {
        u.u = ((uint32_t)b2 << 24) | ((uint32_t)b3 << 16) | ((uint32_t)b0 << 8) | (uint32_t)b1;
    } else {
        u.u = ((uint32_t)b0 << 24) | ((uint32_t)b1 << 16) | ((uint32_t)b2 << 8) | (uint32_t)b3;
    }
    return u.f;
}

void mb_float_to_be(float v, uint8_t *p, uint8_t word_swap)
{
    union { uint32_t u; float f; } u;
    u.f = v;
    uint8_t b0 = (uint8_t)(u.u >> 24), b1 = (uint8_t)(u.u >> 16), b2 = (uint8_t)(u.u >> 8), b3 = (uint8_t)u.u;
    if (word_swap) {
        p[0] = b2; p[1] = b3; p[2] = b0; p[3] = b1;
    } else {
        p[0] = b0; p[1] = b1; p[2] = b2; p[3] = b3;
    }
}

/* 严格解析探头 03 应答帧：依次校验最小长度、CRC16、站号、异常功能码(0x83)、功能码、字节数与总帧长 */
int mb_parse_read03(const uint8_t *frame, uint16_t len, uint8_t expect_addr, uint16_t expected_byte_cnt, const uint8_t **payload_out)
{
    if (len < 5u) return MB_PARSE_ERR_LEN;
    uint16_t rx_crc = (uint16_t)frame[len - 2] | ((uint16_t)frame[len - 1] << 8);
    if (crc16_modbus(frame, (uint16_t)(len - 2)) != rx_crc) return MB_PARSE_ERR_CRC;
    if (frame[0] != expect_addr) return MB_PARSE_ERR_ADDR;
    if (frame[1] & 0x80u) return MB_PARSE_REMOTE_EX - frame[2];
    if (frame[1] != 0x03u) return MB_PARSE_ERR_FUNC;
    if (frame[2] != (uint8_t)expected_byte_cnt) return MB_PARSE_ERR_LEN;
    if (len != (uint16_t)(5u + expected_byte_cnt)) return MB_PARSE_ERR_LEN;
    *payload_out = &frame[3];
    return (int)expected_byte_cnt;
}

static uint16_t build_exception(uint8_t func, uint8_t ex, uint8_t *out)
{
    out[0] = (uint8_t)(func | 0x80u);
    out[1] = ex;
    return 2;
}

uint16_t mb_handle_pdu(uint8_t func_unit_id, const uint8_t *pdu, uint16_t pdu_len, uint8_t *out_pdu, uint16_t out_cap)
{
    (void)func_unit_id;
    if (pdu_len < 1u || out_cap < 3u) return 0;
    uint8_t func = pdu[0];

    if (func == 0x03u) {
        if (pdu_len != 5u) {
            uint16_t n = build_exception(func, MB_EX_VALUE, out_pdu);
            return n;
        }
        uint16_t start = mb_u16_from_be(&pdu[1]);
        uint16_t count = mb_u16_from_be(&pdu[3]);
        if (count == 0u || count > 120u || out_cap < (uint16_t)(3u + count * 2u)) {
            return build_exception(func, MB_EX_VALUE, out_pdu);
        }
        /* 局部栈数组最大 120 个寄存器（对应功能码 03 协议上限 125 内），零动态内存 */
        uint16_t regs[120];
        uint8_t ex = regmap_read_holding(start, count, regs);
        if (ex != MB_EX_NONE) return build_exception(func, ex, out_pdu);
        out_pdu[0] = 0x03u;
        out_pdu[1] = (uint8_t)(count * 2u);
        uint16_t pos = 2;
        for (uint16_t i = 0; i < count; i++) {
            uint8_t tmp[2];
            put_u16(regs[i], tmp);
            out_pdu[pos++] = tmp[0];
            out_pdu[pos++] = tmp[1];
        }
        return pos;
    }

    if (func == 0x06u) {
        if (pdu_len != 5u) return build_exception(func, MB_EX_VALUE, out_pdu);
        uint16_t reg = mb_u16_from_be(&pdu[1]);
        uint16_t val = mb_u16_from_be(&pdu[3]);
        uint8_t ex = regmap_write_holding(reg, val);
        if (ex != MB_EX_NONE) return build_exception(func, ex, out_pdu);
        /* Echo original 5-byte PDU on success */
        memcpy(out_pdu, pdu, 5);
        return 5;
    }

    if (func == 0x10u) {
        if (pdu_len < 6u) return build_exception(func, MB_EX_VALUE, out_pdu);
        uint16_t start = mb_u16_from_be(&pdu[1]);
        uint16_t count = mb_u16_from_be(&pdu[3]);
        if (count == 0u || count > 60u || pdu[4] != (uint8_t)(count * 2u) || pdu_len != (uint16_t)(5u + count * 2u)) {
            return build_exception(func, MB_EX_VALUE, out_pdu);
        }
        for (uint16_t i = 0; i < count; i++) {
            uint8_t ex = regmap_write_holding((uint16_t)(start + i), mb_u16_from_be(&pdu[5 + i * 2]));
            if (ex != MB_EX_NONE) return build_exception(func, ex, out_pdu);
        }
        memcpy(out_pdu, pdu, 5); /* response: func, start_hi, start_lo, cnt_hi, cnt_lo */
        return 5;
    }

    return build_exception(func, MB_EX_FUNC, out_pdu);
}

uint16_t mb_slave_handle_rtu(uint8_t my_slave_addr, const uint8_t *req, uint16_t req_len, uint8_t *resp, uint16_t resp_cap)
{
    if (req_len < 4u || req[0] != my_slave_addr) return 0;
    uint16_t rx_crc = (uint16_t)req[req_len - 2] | ((uint16_t)req[req_len - 1] << 8);
    if (crc16_modbus(req, (uint16_t)(req_len - 2)) != rx_crc) return 0;

    uint8_t pdu_out[260];
    uint16_t n = mb_handle_pdu(my_slave_addr, &req[1], (uint16_t)(req_len - 3), pdu_out, sizeof(pdu_out));
    if (n == 0u || (uint16_t)(n + 3u) > resp_cap) return 0;

    resp[0] = my_slave_addr;
    memcpy(&resp[1], pdu_out, n);
    uint16_t crc = crc16_modbus(resp, (uint16_t)(n + 1u));
    resp[n + 1u] = (uint8_t)(crc & 0xFFu);
    resp[n + 2u] = (uint8_t)(crc >> 8);
    return (uint16_t)(n + 3u);
}
