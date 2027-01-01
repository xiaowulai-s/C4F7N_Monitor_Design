/**
 * 文件名称：svc_probe.c
 * 功能说明：探头非阻塞轮询与数据处理实现：多总线并行调度、离线降频重试与滤波补偿。
 * 所属项目：电力行业全氟异丁腈（C4F7N）泄漏报警监控系统 - 主控制机固件
 * 编码说明：本文件采用 GBK (ANSI 936) 编码保存。在 Keil 中可直接编辑保存；
 *           若用 VS Code 编辑，请按 GB2312/GBK 打开并保存，切勿另存为 UTF-8。
 */
#include "svc_probe.h"
#include "modbus_rtu.h"
#include "app_util.h"
#include "app_platform.h"
#include "svc_event.h"
#include <string.h>

#define BP_IDLE 0u
#define BP_WAIT 1u

typedef struct {
    uint8_t  state;
    int8_t   current_probe_idx;
    uint32_t tx_ms;
} BusPollState_t;

static ProbeCh_t s_probes[MAX_PROBES];
static BusPollState_t s_bus[PROBE_BUS_COUNT];
static uint8_t s_rr_cursor[PROBE_BUS_COUNT];

void Probe_InitRuntime(void)
{
    memset(s_bus, 0, sizeof(s_bus));
    memset(s_rr_cursor, 0, sizeof(s_rr_cursor));
    for (uint8_t i = 0; i < MAX_PROBES; i++) {
        s_probes[i].med_cnt = 0u;
        s_probes[i].med_idx = 0u;
        s_probes[i].filt_init = 0u;
        s_probes[i].poll_err_cnt = 0u;
        s_probes[i].offline_reported = 0u;
        s_probes[i].last_poll_ms = 0u;
        s_probes[i].last_ok_ms = 0u;
        /* Newly powered system treats unpolled enabled probes as WARMUP during first cycle, not offline fault */
        s_probes[i].quality = s_probes[i].enabled ? Q_WARMUP : Q_VALID;
        s_probes[i].dev_status = PST_WARMUP;
        s_probes[i].ppm = 0.0f;
        s_probes[i].o2 = 20.9f;
        s_probes[i].raw_ppm = 0.0f;
        s_probes[i].raw_o2 = 20.9f;
        s_probes[i].cal_due = 0u;
    }
    for (uint8_t b = 0; b < PROBE_BUS_COUNT; b++) {
        s_bus[b].state = BP_IDLE;
        s_bus[b].current_probe_idx = -1;
        s_bus[b].tx_ms = 0u;
    }
}

void Probe_InitDefaultConfig(void)
{
    memset(s_probes, 0, sizeof(s_probes));
    for (uint8_t i = 0; i < 3u; i++) {
        s_probes[i].enabled = 1u;
        s_probes[i].bus_idx = 0u;
        s_probes[i].addr = (uint8_t)(i + 1u);
    }
    for (uint8_t i = 3u; i < 6u; i++) {
        s_probes[i].enabled = 1u;
        s_probes[i].bus_idx = 1u;
        s_probes[i].addr = (uint8_t)(i - 2u);
    }
    Probe_InitRuntime();
}

void Probe_SetSlotConfig(uint8_t index, uint8_t enabled, uint8_t bus_idx, uint8_t addr)
{
    if (index >= MAX_PROBES) return;
    s_probes[index].enabled = enabled ? 1u : 0u;
    s_probes[index].bus_idx = (bus_idx < PROBE_BUS_COUNT) ? bus_idx : 0u;
    s_probes[index].addr = addr;
}

ProbeCh_t *Probe_GetArray(void) { return s_probes; }
ProbeCh_t *Probe_Get(uint8_t index) { return (index < MAX_PROBES) ? &s_probes[index] : NULL; }

/* 轮询节点选择：轮转公平选择到期探头。在线探头间隔 450ms，离线探头间隔 3000ms（降频重试），
 * 这样个别探头断线后其超时时间不会频繁占用总线，同总线其他探头刷新依然保持亚秒级。 */
static int select_next_probe(uint8_t bus_idx, uint32_t now_ms)
{
    for (uint8_t n = 0; n < MAX_PROBES; n++) {
        uint8_t idx = (uint8_t)((s_rr_cursor[bus_idx] + n) % MAX_PROBES);
        ProbeCh_t *p = &s_probes[idx];
        if (!p->enabled || p->bus_idx != bus_idx) continue;
        uint32_t gap = (p->poll_err_cnt >= PROBE_OFFLINE_THRESHOLD) ? PROBE_OFFLINE_RETRY_MS : PROBE_NORMAL_POLL_GAP_MS;
        if (p->last_poll_ms == 0u || (uint32_t)(now_ms - p->last_poll_ms) >= gap) {
            s_rr_cursor[bus_idx] = (uint8_t)((idx + 1u) % MAX_PROBES);
            return (int)idx;
        }
    }
    return -1;
}

/* 记录一次轮询失败：达到连续失败次数后置离线故障质量位、锁存离线已报标志并发一次 SOE */
static void mark_poll_failure(ProbeCh_t *p)
{
    if (p->poll_err_cnt < 255u) p->poll_err_cnt++;
    if (p->poll_err_cnt >= PROBE_OFFLINE_THRESHOLD) {
        p->quality = Q_FAULT;
        p->dev_status |= PST_FAULT;
        if (!p->offline_reported) {
            p->offline_reported = 1u;
            Event_Push(EVT_PROBE_OFFLINE, p->addr, 1u, (float)p->bus_idx, (float)p->addr);
        }
    }
}

void Probe_Task(uint32_t now_ms)
{
    const PlatformOps_t *ops = App_GetPlatform();
    if (!ops || !ops->mb_send) return;

    for (uint8_t b = 0; b < PROBE_BUS_COUNT; b++) {
        BusPollState_t *bs = &s_bus[b];
        if (bs->state == BP_WAIT) {
            if ((uint32_t)(now_ms - bs->tx_ms) >= PROBE_RESP_TIMEOUT_MS) {
                if (bs->current_probe_idx >= 0 && bs->current_probe_idx < (int)MAX_PROBES) {
                    mark_poll_failure(&s_probes[bs->current_probe_idx]);
                }
                bs->state = BP_IDLE;
                bs->current_probe_idx = -1;
            }
            continue;
        }
        int idx = select_next_probe(b, now_ms);
        if (idx >= 0) {
            ProbeCh_t *p = &s_probes[idx];
            uint8_t frame[8];
            uint16_t len = mb_build_read03(p->addr, 0x0000u, 6u, frame);
            p->last_poll_ms = now_ms;
            bs->state = BP_WAIT;
            bs->current_probe_idx = (int8_t)idx;
            bs->tx_ms = now_ms;
            ops->mb_send(b, frame, len);
        }
    }
}

uint8_t Probe_AnyBusBusy(void)
{
    for (uint8_t b = 0; b < PROBE_BUS_COUNT; b++) {
        if (s_bus[b].state != BP_IDLE) return 1u;
    }
    return 0u;
}

static void apply_sample(ProbeCh_t *p, float raw_ppm, float raw_o2, uint16_t status, float temp_c, uint32_t now_ms)
{
    if (!(raw_ppm >= 0.0f && raw_ppm < 1e6f)) raw_ppm = (p->ppm >= 0.0f) ? p->ppm : 0.0f;
    if (!(raw_o2 >= 0.0f && raw_o2 <= 30.0f)) raw_o2 = (p->o2 >= 0.0f && p->o2 <= 25.0f) ? p->o2 : 20.9f;

    p->raw_ppm = raw_ppm;
    p->raw_o2 = raw_o2;
    p->temp_c = temp_c;
    p->dev_status = status;

    if (!p->filt_init) {
        p->med_buf[0] = p->med_buf[1] = p->med_buf[2] = raw_ppm;
        p->med_cnt = 3u;
        p->med_idx = 0u;
        p->ppm = raw_ppm;
        p->o2 = raw_o2;
        p->filt_init = 1u;
    } else {
        float med = med_filter3(p->med_buf, &p->med_cnt, &p->med_idx, raw_ppm);
        p->ppm = lowpass_step(p->ppm, med, 0.35f);
        p->o2 = lowpass_step(p->o2, raw_o2, 0.25f);
    }

    if (status & PST_WARMUP)       p->quality = Q_WARMUP;
    else if (status & PST_OVER)    p->quality = Q_OVER_RANGE;
    else if (status & PST_FAULT)   p->quality = Q_FAULT;
    else                           p->quality = Q_VALID;

    if (p->quality != Q_FAULT) {
        if (p->offline_reported) Event_Push(EVT_PROBE_ONLINE, p->addr, 0u, raw_ppm, raw_o2);
        p->offline_reported = 0u;
        p->poll_err_cnt = 0u;
        p->last_ok_ms = now_ms;
    }
    p->sample_seq++;
    p->cal_due = (status & PST_CAL_DUE) ? 1u : 0u;
}

int Probe_OnFrame(uint8_t port_idx, const uint8_t *data, uint16_t len, uint32_t now_ms)
{
    if (port_idx >= PROBE_BUS_COUNT) return 0;
    BusPollState_t *bs = &s_bus[port_idx];
    if (bs->state != BP_WAIT || bs->current_probe_idx < 0) return 0;

    ProbeCh_t *p = &s_probes[bs->current_probe_idx];
    const uint8_t *payload = NULL;
    int ret = mb_parse_read03(data, len, p->addr, 12u, &payload);
    /* 坏帧（CRC错/非本机地址/长度不符）不释放总线占用，继续等正确应答直到 150ms 超时，防止噪声干扰引起连续发帧碰撞 */
    if (ret < 0) {
        /* Bad CRC / stray frame: keep bus busy until valid response or 150 ms timeout to avoid bus collision */
        return 0;
    }

    float ppm = mb_float_from_be(&payload[0], 0);
    float o2  = mb_float_from_be(&payload[4], 0);
    uint16_t status = mb_u16_from_be(&payload[8]);
    int16_t temp_x10 = (int16_t)mb_u16_from_be(&payload[10]);

    apply_sample(p, ppm, o2, status, (float)temp_x10 * 0.1f, now_ms);
    bs->state = BP_IDLE;
    bs->current_probe_idx = -1;
    return 1;
}

uint8_t Probe_AnyEnabledOffline(void)
{
    for (uint8_t i = 0; i < MAX_PROBES; i++) {
        if (s_probes[i].enabled && s_probes[i].quality == Q_FAULT) return 1u;
    }
    return 0u;
}

uint8_t Probe_AnyEnabledWarmup(void)
{
    for (uint8_t i = 0; i < MAX_PROBES; i++) {
        if (s_probes[i].enabled && s_probes[i].quality == Q_WARMUP) return 1u;
    }
    return 0u;
}

uint8_t Probe_AnyEnabledFault(void)
{
    for (uint8_t i = 0; i < MAX_PROBES; i++) {
        if (s_probes[i].enabled && (s_probes[i].quality == Q_FAULT || (s_probes[i].dev_status & PST_FAULT))) return 1u;
    }
    return 0u;
}

void Probe_SendWriteReg(uint8_t index, uint16_t reg, uint16_t val)
{
    const PlatformOps_t *ops = App_GetPlatform();
    if (!ops || !ops->mb_send || index >= MAX_PROBES) return;
    ProbeCh_t *p = &s_probes[index];
    uint8_t f[8];
    uint16_t n = mb_build_write06(p->addr, reg, val, f);
    ops->mb_send(p->bus_idx, f, n);
}
