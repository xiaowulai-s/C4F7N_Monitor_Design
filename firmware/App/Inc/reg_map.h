/**
 * 文件名称：reg_map.h
 * 功能说明：保持寄存器映射表接口：HMI 屏与北向 Modbus-TCP 共用同一套数据/命令映射。
 * 所属项目：电力行业全氟异丁腈（C4F7N）泄漏报警监控系统 - 主控制机固件
 * 编码说明：本文件采用 GBK (ANSI 936) 编码保存。在 Keil 中可直接编辑保存；
 *           若用 VS Code 编辑，请按 GB2312/GBK 打开并保存，切勿另存为 UTF-8。
 */
#ifndef REG_MAP_H
#define REG_MAP_H

#include <stdint.h>

/* Holding register map shared by HMI Modbus-RTU and Northbound Modbus-TCP */
uint8_t regmap_read_holding(uint16_t start, uint16_t count, uint16_t *out);
uint8_t regmap_write_holding(uint16_t addr, uint16_t value);

/*
 * Address regions:
 * 0x0000.. : Probe info blocks (8 regs per probe: float ppm[2], float o2[2], status, link, reserved[2])
 *            probe i block starts at 0x0000 + i*8  (i = 0..MAX_PROBES-1)
 * 0x0100.. : System status words
 * 0x0110.. : Fan group blocks (2 regs per fan: status word, run hours)
 * 0x0200.. : Control command registers
 * 0x0300.. : Parameter staging + commit
 */

#endif /* REG_MAP_H */
