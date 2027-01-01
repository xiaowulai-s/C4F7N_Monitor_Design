/**
 * 文件名称：comm_north.h
 * 功能说明：北向 Modbus-TCP 通信服务：处理 TCP 字节流的半包、粘包与异常字节重同步。
 * 所属项目：电力行业全氟异丁腈（C4F7N）泄漏报警监控系统 - 主控制机固件
 * 编码说明：本文件采用 GBK (ANSI 936) 编码保存。在 Keil 中可直接编辑保存；
 *           若用 VS Code 编辑，请按 GB2312/GBK 打开并保存，切勿另存为 UTF-8。
 */
#ifndef COMM_NORTH_H
#define COMM_NORTH_H

#include <stdint.h>

void North_Init(void);

/*
 * Feed raw stream bytes received from northbound channel (Modbus-TCP frames).
 * Handles partial frames and multiple concatenated frames in one buffer.
 * Responses are sent via PlatformOps.mb_send(PORT_NORTH_TCP, ...).
 */
void North_Feed(const uint8_t *data, uint16_t len);

/* Optional direct single-frame call for socket-based integrations (LwIP recv payload) */
uint16_t North_ProcessTcpFrame(const uint8_t *frame, uint16_t len, uint8_t *out, uint16_t out_cap);  /* 解析单帧完整 Modbus-TCP 报文并生成响应帧；供 LwIP 以太网直接调用 */

#endif /* COMM_NORTH_H */
