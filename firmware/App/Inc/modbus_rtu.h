/**
 * 文件名称：modbus_rtu.h
 * 功能说明：Modbus 协议底层：RTU 主站组帧、RTU 从站解析、PDU 通用处理器与浮点字节序转换。
 * 所属项目：电力行业全氟异丁腈（C4F7N）泄漏报警监控系统 - 主控制机固件
 * 编码说明：本文件采用 GBK (ANSI 936) 编码保存。在 Keil 中可直接编辑保存；
 *           若用 VS Code 编辑，请按 GB2312/GBK 打开并保存，切勿另存为 UTF-8。
 */
#ifndef MODBUS_RTU_H
#define MODBUS_RTU_H

#include <stdint.h>

/* Modbus exception codes */
#define MB_EX_NONE          0
#define MB_EX_FUNC          1
#define MB_EX_ADDR          2
#define MB_EX_VALUE         3
#define MB_EX_DEVICE        4

/* Parse result codes */
#define MB_PARSE_OK             0
#define MB_PARSE_ERR_CRC      (-1)
#define MB_PARSE_ERR_ADDR     (-2)
#define MB_PARSE_ERR_FUNC     (-3)
#define MB_PARSE_ERR_LEN      (-4)
#define MB_PARSE_REMOTE_EX    (-10) /* subtract exception code from this base: ret = -10 - ex */

uint16_t mb_build_read03(uint8_t addr, uint16_t start_reg, uint16_t count, uint8_t *out);
uint16_t mb_build_write06(uint8_t addr, uint16_t reg, uint16_t val, uint8_t *out);

/* Parse a complete RTU response to function 03. Returns byte count of payload data (>0) or negative error */
int mb_parse_read03(const uint8_t *frame, uint16_t len, uint8_t expect_addr, uint16_t expected_byte_cnt, const uint8_t **payload_out);

float mb_float_from_be(const uint8_t *p, uint8_t word_swap);
void  mb_float_to_be(float v, uint8_t *p, uint8_t word_swap);
uint16_t mb_u16_from_be(const uint8_t *p);

/*
 * Generic Modbus PDU processor shared by RTU slave (HMI) and Modbus-TCP server.
 * Input pdu: [func, ...], output pdu in out_pdu (including exception func if is_ex=1).
 * Returns length of out_pdu in bytes.
 */
uint16_t mb_handle_pdu(uint8_t func_unit_id, const uint8_t *pdu, uint16_t pdu_len, uint8_t *out_pdu, uint16_t out_cap);  /* PDU 通用处理核心：供 RTU 从站与 Modbus-TCP 服务器共同复用，避免两份重复逻辑 */

/* Full RTU frame wrapper (checks slave address, CRC16, builds CRC response). Returns response length or 0 to ignore. */
uint16_t mb_slave_handle_rtu(uint8_t my_slave_addr, const uint8_t *req, uint16_t req_len, uint8_t *resp, uint16_t resp_cap);  /* 处理一整帧 RTU 请求：检查站号与 CRC，生成带 CRC 的 RTU 响应帧（长度 0 表示不应答） */

#endif /* MODBUS_RTU_H */
