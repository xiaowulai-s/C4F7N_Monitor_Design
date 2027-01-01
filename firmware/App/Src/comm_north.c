/**
 * 文件名称：comm_north.c
 * 功能说明：北向 Modbus-TCP 通信实现：MBAP 头解析、流式缓冲重组与请求响应。
 * 所属项目：电力行业全氟异丁腈（C4F7N）泄漏报警监控系统 - 主控制机固件
 * 编码说明：本文件采用 GBK (ANSI 936) 编码保存。在 Keil 中可直接编辑保存；
 *           若用 VS Code 编辑，请按 GB2312/GBK 打开并保存，切勿另存为 UTF-8。
 */
#include "comm_north.h"
#include "modbus_rtu.h"
#include "app_config.h"
#include "app_platform.h"
#include "app_util.h"
#include <string.h>

static RingBuf_t s_rx_rb;

void North_Init(void)
{
    RingBuf_Init(&s_rx_rb);
}

/* 处理单帧完整 Modbus-TCP 报文：拆 MBAP 头，调用共用 PDU 处理器后重新封装 MBAP 头返回 */
uint16_t North_ProcessTcpFrame(const uint8_t *frame, uint16_t len, uint8_t *out, uint16_t out_cap)
{
    /* MBAP: transaction id (2B), protocol id (2B = 0), length (2B, includes unit id + PDU) */
    if (len < 8u) return 0u;
    uint16_t proto = (uint16_t)(((uint16_t)frame[2] << 8) | frame[3]);
    uint16_t mlen = (uint16_t)(((uint16_t)frame[4] << 8) | frame[5]);
    if (proto != 0u || mlen < 2u) return 0u;
    uint16_t total = (uint16_t)(6u + mlen);
    if (total != len) return 0u;
    if (total > out_cap || mlen > 252u) return 0u;

    uint8_t unit_id = frame[6];
    uint8_t pdu_out[260];
    uint16_t n = mb_handle_pdu(unit_id, &frame[7], (uint16_t)(mlen - 1u), pdu_out, sizeof(pdu_out));
    if (n == 0u) return 0u;

    out[0] = frame[0];
    out[1] = frame[1];
    out[2] = 0x00u;
    out[3] = 0x00u;
    uint16_t resp_mlen = (uint16_t)(n + 1u);
    out[4] = (uint8_t)(resp_mlen >> 8);
    out[5] = (uint8_t)(resp_mlen & 0xFFu);
    out[6] = unit_id;
    memcpy(&out[7], pdu_out, n);
    return (uint16_t)(7u + n);
}

/* 流式喂入字节：从环形缓冲尝试提取完整 MBAP 帧。支持半包留待下次拼齐、多帧粘连一次拆完，
 * 遇到协议号非 0 或长度非法字节自动丢弃 1 字节进行重同步。 */
void North_Feed(const uint8_t *data, uint16_t len)
{
    if (!data || len == 0u) return;
    RingBuf_Push(&s_rx_rb, data, len);

    const PlatformOps_t *ops = App_GetPlatform();
    uint8_t hdr[6];

    for (;;) {
        if (RingBuf_Count(&s_rx_rb) < 7u) break;

        /* Peek first 6 bytes of MBAP */
        for (uint8_t i = 0; i < 6u; i++) RingBuf_PeekAt(&s_rx_rb, i, &hdr[i]);
        uint16_t proto = (uint16_t)(((uint16_t)hdr[2] << 8) | hdr[3]);
        uint16_t mlen = (uint16_t)(((uint16_t)hdr[4] << 8) | hdr[5]);

        /* Resync on garbage bytes (protocol id != 0 or invalid length) */
        if (proto != 0u || mlen < 2u || mlen > 254u) {
            RingBuf_Pop(&s_rx_rb, hdr, 1u);
            continue;
        }

        uint16_t total = (uint16_t)(6u + mlen);
        if (RingBuf_Count(&s_rx_rb) < total) break; /* wait for remaining bytes */

        uint8_t frame[260];
        RingBuf_Pop(&s_rx_rb, frame, total);
        uint8_t resp[264];
        uint16_t rlen = North_ProcessTcpFrame(frame, total, resp, sizeof(resp));
        if (rlen > 0u && ops && ops->mb_send) {
            ops->mb_send(PORT_NORTH_TCP, resp, rlen);
        }
    }
}
