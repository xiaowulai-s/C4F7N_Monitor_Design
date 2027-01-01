/**
 * 文件名称：mock_platform.c
 * 功能说明：PC 仿真平台实现：模拟 6 只探头 Modbus-RTU 应答（含 15ms 传输延时）、风机接触器动作延时与语音忙时。
 * 所属项目：电力行业全氟异丁腈（C4F7N）泄漏报警监控系统 - 主控制机固件
 * 编码说明：本文件采用 GBK (ANSI 936) 编码保存。在 Keil 中可直接编辑保存；
 *           若用 VS Code 编辑，请按 GB2312/GBK 打开并保存，切勿另存为 UTF-8。
 */
#include "mock_platform.h"
#include "app_platform.h"
#include "app_config.h"
#include "app_util.h"
#include "modbus_rtu.h"
#include "app_controller.h"
#include "svc_probe.h"
#include "svc_fan.h"
#include <string.h>
#include <stdio.h>

#define MAX_SPOKEN 128
#define MAX_EVENTS 2048
#define MAX_PEND_TX 32

typedef struct {
    float ppm;
    float o2;
    uint16_t status;
    uint8_t online;
} SimProbe_t;

typedef struct {
    uint8_t used;
    uint32_t deliver_ms;
    uint8_t port;
    uint8_t len;
    uint8_t buf[64];
} PendingTx_t;

static uint32_t s_now_ms = 1000u; /* non-zero starting tick like real RTC-free boot */
static uint8_t s_do[12];
static uint8_t s_di[32];
static SimProbe_t s_probes[MAX_PROBES];
static PendingTx_t s_pend[MAX_PEND_TX];

static char s_spoken[MAX_SPOKEN][VOICE_TEXT_MAX];
static int s_spoken_head = 0;
static int s_spoken_total = 0;
static uint32_t s_tts_busy_until_ms = 0;
static int s_tts_stop_cnt = 0;

static AppEvent_t s_events[MAX_EVENTS];
static int s_ev_head = 0;

static uint8_t s_north_last[300];
static uint16_t s_north_last_len = 0;
static int s_north_cnt = 0;

static uint8_t s_hmi_last[300];
static uint16_t s_hmi_last_len = 0;
static int s_hmi_cnt = 0;

static int s_save_cnt = 0;
static ParamStore_t s_saved_params;
static uint8_t s_auto_fan_fb = 1u;

/* Fan feedback delay simulation state */
static uint32_t s_fan_on_delay_until[4] = {0, 0, 0, 0};
static uint32_t s_fan_off_delay_until[4] = {0, 0, 0, 0};

static uint32_t mock_tick(void) { return s_now_ms; }

static void mock_set_do(uint8_t idx, uint8_t on)
{
    if (idx < 12u) s_do[idx] = on ? 1u : 0u;
}

static uint8_t mock_read_di(uint8_t idx)
{
    return (idx < 32u) ? s_di[idx] : 0u;
}

static void push_pending(uint8_t port, const uint8_t *buf, uint8_t len)
{
    for (int i = 0; i < MAX_PEND_TX; i++) {
        if (!s_pend[i].used) {
            s_pend[i].used = 1u;
            s_pend[i].deliver_ms = s_now_ms + 15u; /* 15 ms serial transmission delay */
            s_pend[i].port = port;
            s_pend[i].len = len;
            memcpy(s_pend[i].buf, buf, len);
            return;
        }
    }
}

/* 拦截主控发出的串口请求：若是发给探头的 03 读命令则生成 17 字节合法应答帧放入延时队列；
 * 若探头被设为 offline（断线）则不返回任何数据，真实模拟通信超时场景 */
static void mock_mb_send(uint8_t port, const uint8_t *data, uint16_t len)
{
    if (port < PROBE_BUS_COUNT) {
        if (len < 4u) return;
        uint8_t addr = data[0];
        uint8_t func = data[1];
        for (uint8_t s = 0; s < MAX_PROBES; s++) {
            ProbeCh_t *p = Probe_Get(s);
            if (!p || !p->enabled || p->bus_idx != port || p->addr != addr) continue;
            if (!s_probes[s].online) return; /* simulated disconnected probe */

            if (func == 0x03u) {
                uint8_t resp[17];
                resp[0] = addr;
                resp[1] = 0x03u;
                resp[2] = 12u;
                mb_float_to_be(s_probes[s].ppm, &resp[3], 0);
                mb_float_to_be(s_probes[s].o2, &resp[7], 0);
                resp[11] = (uint8_t)(s_probes[s].status >> 8);
                resp[12] = (uint8_t)(s_probes[s].status & 0xFFu);
                resp[13] = 0x00u; /* 25.0 C -> 250 */
                resp[14] = 0xFAu;
                uint16_t crc = crc16_modbus(resp, 15u);
                resp[15] = (uint8_t)(crc & 0xFFu);
                resp[16] = (uint8_t)(crc >> 8);
                push_pending(port, resp, 17u);
            } else if (func == 0x06u && len >= 8u) {
                /* Echo 06 write response back */
                uint8_t echo[8];
                memcpy(echo, data, 8);
                push_pending(port, echo, 8u);
            }
            return;
        }
    } else if (port == PORT_NORTH_TCP) {
        if (len <= sizeof(s_north_last)) {
            memcpy(s_north_last, data, len);
            s_north_last_len = len;
            s_north_cnt++;
        }
    } else if (port == PORT_HMI_RTU) {
        if (len <= sizeof(s_hmi_last)) {
            memcpy(s_hmi_last, data, len);
            s_hmi_last_len = len;
            s_hmi_cnt++;
        }
    }
}

static void mock_tts_speak(const char *text, uint16_t len)
{
    int idx = s_spoken_head % MAX_SPOKEN;
    strncpy(s_spoken[idx], text, VOICE_TEXT_MAX - 1u);
    s_spoken[idx][VOICE_TEXT_MAX - 1u] = '\0';
    s_spoken_head++;
    s_spoken_total++;
    /* Simulate speech duration ~110 ms per byte */
    s_tts_busy_until_ms = s_now_ms + (uint32_t)len * 110u;
    if (s_tts_busy_until_ms < s_now_ms + 800u) s_tts_busy_until_ms = s_now_ms + 800u;
}

static void mock_tts_stop(void)
{
    s_tts_busy_until_ms = s_now_ms;
    s_tts_stop_cnt++;
}

static uint8_t mock_tts_busy(void)
{
    return (s_now_ms < s_tts_busy_until_ms) ? 1u : 0u;
}

static void mock_log_event(const AppEvent_t *ev)
{
    s_events[s_ev_head % MAX_EVENTS] = *ev;
    s_ev_head++;
}

static void mock_save_params(const ParamStore_t *p)
{
    s_save_cnt++;
    s_saved_params = *p;
}

static void mock_wdt_feed(void)
{
}

static PlatformOps_t s_ops = {
    mock_tick, mock_set_do, mock_read_di, mock_mb_send,
    mock_tts_speak, mock_tts_stop, mock_tts_busy,
    mock_log_event, mock_save_params, mock_wdt_feed
};

void Mock_Init(void)
{
    memset(s_do, 0, sizeof(s_do));
    memset(s_di, 0, sizeof(s_di));
    memset(s_probes, 0, sizeof(s_probes));
    memset(s_pend, 0, sizeof(s_pend));
    memset(s_spoken, 0, sizeof(s_spoken));
    memset(s_events, 0, sizeof(s_events));
    memset(s_fan_on_delay_until, 0, sizeof(s_fan_on_delay_until));
    memset(s_fan_off_delay_until, 0, sizeof(s_fan_off_delay_until));
    s_spoken_head = 0;
    s_spoken_total = 0;
    s_tts_busy_until_ms = 0;
    s_tts_stop_cnt = 0;
    s_ev_head = 0;
    s_north_cnt = 0;
    s_north_last_len = 0;
    s_hmi_cnt = 0;
    s_hmi_last_len = 0;
    s_save_cnt = 0;
    s_auto_fan_fb = 1u;
    s_now_ms = 1000u;

    /* Default healthy probes for slots 0..5 */
    for (uint8_t i = 0; i < 6u; i++) {
        s_probes[i].ppm = 5.0f;
        s_probes[i].o2 = 20.9f;
        s_probes[i].status = 0u;
        s_probes[i].online = 1u;
    }
    /* Default all 4 fans SA in AUTO position */
    for (uint8_t i = 0; i < 4u; i++) {
        uint8_t base = (uint8_t)(8u + i * 4u);
        s_di[base] = 1u;     /* SA auto */
        s_di[base + 1u] = 0u;/* SA manual */
    }
    /* DI25 mains AC normal = 0, estop NC feedback business logic 0 = normal */
    s_di[5] = 0u; /* DI6 estop business logic (1 = estop pressed/line broken) */

    App_SetPlatform(&s_ops);
}

void Mock_SetProbe(uint8_t slot, float ppm, float o2, uint16_t status, uint8_t online)
{
    if (slot >= MAX_PROBES) return;
    s_probes[slot].ppm = ppm;
    s_probes[slot].o2 = o2;
    s_probes[slot].status = status;
    s_probes[slot].online = online;
}

void Mock_SetDI(uint8_t di_index, uint8_t level)
{
    if (di_index < 32u) s_di[di_index] = level ? 1u : 0u;
}

uint8_t Mock_GetDO(uint8_t do_index)
{
    return (do_index < 12u) ? s_do[do_index] : 0u;
}

void Mock_SetAutoFanFeedback(uint8_t enable) { s_auto_fan_fb = enable ? 1u : 0u; }

/* 单次仿真步进（10ms）：模拟接触器延时闭合/断开反馈、投递到期的探头回复帧、调用被测固件 App_Task10ms */
static void sim_step_10ms(void)
{
    s_now_ms += 10u;

    /* Simulate physical fan contactor closing/opening after DO changes */
    if (s_auto_fan_fb) {
        for (uint8_t i = 0; i < 4u; i++) {
            uint8_t cmd_do = (uint8_t)(4u + i);          /* DO5..DO8 array indices 4..7 */
            uint8_t fb_di = (uint8_t)(10u + i * 4u);     /* KM1..KM4 run DI indices 10, 14, 18, 22 */
            if (s_do[cmd_do]) {
                if (!s_di[fb_di] && s_fan_off_delay_until[i] == 0u) {
                    if (s_fan_on_delay_until[i] == 0u) s_fan_on_delay_until[i] = s_now_ms + 600u;
                }
            } else {
                s_fan_on_delay_until[i] = 0u;
                if (s_di[fb_di]) {
                    if (s_fan_off_delay_until[i] == 0u) s_fan_off_delay_until[i] = s_now_ms + 300u;
                }
            }
            if (s_fan_on_delay_until[i] != 0u && (int32_t)(s_now_ms - s_fan_on_delay_until[i]) >= 0) {
                s_di[fb_di] = 1u;
                s_fan_on_delay_until[i] = 0u;
                s_fan_off_delay_until[i] = 0u;
            }
            if (s_fan_off_delay_until[i] != 0u && (int32_t)(s_now_ms - s_fan_off_delay_until[i]) >= 0) {
                s_di[fb_di] = 0u;
                s_fan_off_delay_until[i] = 0u;
            }
        }
    }

    /* Deliver due serial responses */
    for (int i = 0; i < MAX_PEND_TX; i++) {
        if (s_pend[i].used && (int32_t)(s_now_ms - s_pend[i].deliver_ms) >= 0) {
            uint8_t port = s_pend[i].port;
            uint8_t b[64];
            uint8_t n = s_pend[i].len;
            memcpy(b, s_pend[i].buf, n);
            s_pend[i].used = 0u;
            App_OnSerialFrame(port, b, n);
        }
    }

    App_Task10ms();
}

void Mock_Advance(uint32_t ms)
{
    uint32_t steps = ms / 10u;
    for (uint32_t s = 0; s < steps; s++) {
        sim_step_10ms();
    }
}

const char *Mock_LastSpoken(void)
{
    if (s_spoken_total == 0) return "";
    int idx = (s_spoken_head - 1) % MAX_SPOKEN;
    return s_spoken[idx];
}

int Mock_SpokenCountContaining(const char *substr)
{
    int cnt = 0;
    int n = (s_spoken_total < MAX_SPOKEN) ? s_spoken_total : MAX_SPOKEN;
    for (int i = 0; i < n; i++) {
        if (strstr(s_spoken[i], substr) != NULL) cnt++;
    }
    return cnt;
}

void Mock_ClearSpokenLog(void)
{
    memset(s_spoken, 0, sizeof(s_spoken));
    s_spoken_head = 0;
    s_spoken_total = 0;
    s_tts_busy_until_ms = 0;
}

int Mock_TtsStopCount(void) { return s_tts_stop_cnt; }

int Mock_HasEvent(uint16_t type)
{
    int n = (s_ev_head < MAX_EVENTS) ? s_ev_head : MAX_EVENTS;
    for (int i = 0; i < n; i++) if (s_events[i].type == type) return 1;
    return 0;
}

int Mock_CountEvent(uint16_t type)
{
    int cnt = 0;
    int n = (s_ev_head < MAX_EVENTS) ? s_ev_head : MAX_EVENTS;
    for (int i = 0; i < n; i++) if (s_events[i].type == type) cnt++;
    return cnt;
}

void Mock_ClearEvents(void)
{
    s_ev_head = 0;
    memset(s_events, 0, sizeof(s_events));
}

uint16_t Mock_NorthResponseCount(void) { return (uint16_t)s_north_cnt; }
const uint8_t *Mock_LastNorthResponse(uint16_t *out_len) { *out_len = s_north_last_len; return s_north_last; }
uint16_t Mock_HmiResponseCount(void) { return (uint16_t)s_hmi_cnt; }
const uint8_t *Mock_LastHmiResponse(uint16_t *out_len) { *out_len = s_hmi_last_len; return s_hmi_last; }
int Mock_SaveParamCount(void) { return s_save_cnt; }
const ParamStore_t *Mock_LastSavedParams(void) { return &s_saved_params; }

void Mock_InjectSerialRx(uint8_t port_idx, const uint8_t *data, uint16_t len)
{
    App_OnSerialFrame(port_idx, data, len);
}
