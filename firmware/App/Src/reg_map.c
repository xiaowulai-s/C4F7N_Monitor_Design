/**
 * 文件名称：reg_map.c
 * 功能说明：保持寄存器映射实现：探头数据块、系统状态字、风机状态块、控制命令与参数暂存区。
 * 所属项目：电力行业全氟异丁腈（C4F7N）泄漏报警监控系统 - 主控制机固件
 * 编码说明：本文件采用 GBK (ANSI 936) 编码保存。在 Keil 中可直接编辑保存；
 *           若用 VS Code 编辑，请按 GB2312/GBK 打开并保存，切勿另存为 UTF-8。
 */
#include "reg_map.h"
#include "app_controller.h"
#include "modbus_rtu.h"
#include "svc_probe.h"
#include "svc_fan.h"
#include "svc_person.h"
#include <string.h>

static uint16_t s_cmd_obj = 0u;   /* staged object id written to 0x0201 before command 0x0200 */
static uint16_t s_cal_probe = 0u; /* calibration staging registers */
static uint16_t s_cal_gas = 150u;
static uint16_t s_cal_mode = 1u;

static void float_to_regs(float v, uint16_t *hi, uint16_t *lo)
{
    uint8_t b[4];
    mb_float_to_be(v, b, 0);
    *hi = (uint16_t)(((uint16_t)b[0] << 8) | b[1]);
    *lo = (uint16_t)(((uint16_t)b[2] << 8) | b[3]);
}

/* 读取单个保持寄存器：探头区每个探头占 8 个寄存器（两个 Float 占 4 个，其余为状态与通信状态） */
uint16_t regmap_read_single_internal(uint16_t addr)
{
    AppController_t *ctx = Ctrl_Get();

    uint16_t probe_span = (uint16_t)(MAX_PROBES * 8u);
    if (addr < probe_span) {
        uint16_t p_idx = (uint16_t)(addr / 8u);
        uint16_t off = (uint16_t)(addr % 8u);
        ProbeCh_t *p = Probe_Get((uint8_t)p_idx);
        if (!p) return 0u;
        uint16_t hi = 0u, lo = 0u;
        switch (off) {
        case 0:
        case 1:
            float_to_regs(p->ppm, &hi, &lo);
            return (off == 0u) ? hi : lo;
        case 2:
        case 3:
            float_to_regs(p->o2, &hi, &lo);
            return (off == 2u) ? hi : lo;
        case 4: return p->dev_status;
        case 5:
            if (!p->enabled) return 3u;
            if (p->quality == Q_FAULT) return 1u;
            if (p->quality == Q_WARMUP) return 2u;
            return 0u;
        case 6: return (uint16_t)((int16_t)(p->temp_c * 10.0f));
        case 7: return (uint16_t)((uint8_t)p->quality | ((uint16_t)p->poll_err_cnt << 8));
        default: return 0u;
        }
    }

    switch (addr) {
    case 0x0100u: return ctx->sys_status_word;
    case 0x0101u: return ctx->alarm_bitmap;
    case 0x0102u: return ctx->fault_bitmap;
    case 0x0103u: return Person_GetCount();
    case 0x0104u: return Person_IsMmwavePresent();
    case 0x0105u: return (uint16_t)ctx->sys_state;
    case 0x0106u: return (uint16_t)(((uint16_t)APP_FW_VERSION_MAJOR << 8) | APP_FW_VERSION_MINOR);
    case 0x0107u: return ctx->last_cmd_result;
    default: break;
    }

    if (addr >= 0x0110u && addr < (uint16_t)(0x0110u + FAN_GROUP_COUNT * 2u)) {
        uint16_t idx = (uint16_t)((addr - 0x0110u) / 2u);
        uint16_t off = (uint16_t)((addr - 0x0110u) % 2u);
        FanGroup_t *f = Fan_Get((uint8_t)idx);
        if (!f) return 0u;
        if (off == 0u) {
            uint16_t w = 0u;
            if (f->cmd_on) w |= (1u << 0);
            if (f->km_run_fb) w |= (1u << 1);
            if (f->fr_fault) w |= (1u << 2);
            if (f->man_pos) w |= (1u << 3);
            if (f->auto_pos) w |= (1u << 4);
            if (f->stop_pos) w |= (1u << 5);
            if (f->fault_type == 1u) w |= (1u << 6);
            if (f->sa_fault) w |= (1u << 7);
            if (f->fault_type == 2u) w |= (1u << 8);
            return w;
        }
        return (uint16_t)((f->run_min_acc / 60u) & 0xFFFFu);
    }

    if (addr == 0x0201u) return s_cmd_obj;
    if (addr == 0x0204u) return s_cal_probe;
    if (addr == 0x0205u) return s_cal_gas;
    if (addr == 0x0206u) return s_cal_mode;

    if (addr >= PARAM_STAGE_BASE && addr < (uint16_t)(PARAM_STAGE_BASE + PARAM_STAGE_COUNT)) {
        return Ctrl_StageParamRead(addr);
    }

    return 0u;
}

uint8_t regmap_read_holding(uint16_t start, uint16_t count, uint16_t *out)
{
    if (count == 0u || !out) return MB_EX_VALUE;
    for (uint16_t i = 0; i < count; i++) {
        out[i] = regmap_read_single_internal((uint16_t)(start + i));
    }
    return MB_EX_NONE;
}

uint8_t regmap_write_holding(uint16_t addr, uint16_t value)
{
    if (addr == 0x0201u) {
        s_cmd_obj = value;
        return MB_EX_NONE;
    }
    /* 写 0x0200 执行控制命令：若处于报警保护状态，返回异常码 04 (MB_EX_DEVICE) 明确拒绝 */
    if (addr == 0x0200u) {
        uint8_t rc = Ctrl_RemoteCommand(value, s_cmd_obj);
        if (rc == CMD_RES_REJECTED_SAFE) return MB_EX_DEVICE; /* Modbus exception 04: refused by safety state */
        if (rc == CMD_RES_BAD_ARG) return MB_EX_VALUE;
        return MB_EX_NONE;
    }
    if (addr == 0x0204u) { s_cal_probe = value; return MB_EX_NONE; }
    if (addr == 0x0205u) { s_cal_gas = value; return MB_EX_NONE; }
    if (addr == 0x0206u) { s_cal_mode = value; return MB_EX_NONE; }
    if (addr == 0x0207u) {
        uint8_t rc = Ctrl_RequestCalib(s_cal_probe, s_cal_mode, s_cal_gas);
        return (rc == MB_EX_NONE) ? MB_EX_NONE : rc;
    }
    /* 参数提交：必须写入特定魔法字 0x5A5A，防止触摸屏误触单步写导致阈值被改 */
    if (addr == PARAM_COMMIT_REG) {
        if (value != PARAM_COMMIT_MAGIC) return MB_EX_VALUE;
        uint8_t ok = Ctrl_CommitParams();
        return (ok == MB_EX_NONE) ? MB_EX_NONE : ok;
    }
    if (addr >= PARAM_STAGE_BASE && addr < (uint16_t)(PARAM_STAGE_BASE + PARAM_STAGE_COUNT)) {
        Ctrl_StageParamWrite(addr, value);
        return MB_EX_NONE;
    }
    /* read-only regions (probes, status, fan status) cannot be written */
    return MB_EX_ADDR;
}
