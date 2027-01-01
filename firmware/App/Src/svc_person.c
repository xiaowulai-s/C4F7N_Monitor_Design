/**
 * 文件名称：svc_person.c
 * 功能说明：人员进出方向检测实现：双红外对射遮挡顺序判定与防重复锁存。
 * 所属项目：电力行业全氟异丁腈（C4F7N）泄漏报警监控系统 - 主控制机固件
 * 编码说明：本文件采用 GBK (ANSI 936) 编码保存。在 Keil 中可直接编辑保存；
 *           若用 VS Code 编辑，请按 GB2312/GBK 打开并保存，切勿另存为 UTF-8。
 */
#include "svc_person.h"
#include "app_util.h"
#include <string.h>

/* States for ordered dual-beam direction detection */
#define PS_IDLE      0u
#define PS_OUT_SEEN  1u
#define PS_IN_SEEN   2u
#define PS_LATCH     3u                           /* 进出事件已触发后的锁存态：直到两束光都恢复通畅一段时间才回到空闲，保证一次进门只计一次 */

static DebounceState_t s_db_out, s_db_in, s_db_mw;
static uint8_t  s_state = PS_IDLE;
static uint32_t s_state_ms = 0;
static uint16_t s_person_count = 0;
static uint8_t  s_enter_flag = 0;
static uint8_t  s_leave_flag = 0;
static uint32_t s_clear_since_ms = 0;
static uint8_t  s_clearing = 0;

void Person_Init(void)
{
    memset(&s_db_out, 0, sizeof(s_db_out));
    memset(&s_db_in, 0, sizeof(s_db_in));
    memset(&s_db_mw, 0, sizeof(s_db_mw));
    s_state = PS_IDLE;
    s_state_ms = 0;
    s_person_count = 0;
    s_enter_flag = 0;
    s_leave_flag = 0;
    s_clearing = 0;
    s_clear_since_ms = 0;
}

/* 状态机原理：门外光束先遮挡、随后门内光束被遮挡 -> 判定进入；反之为离开。
 * 若遮挡一路后两路都断开且超时未形成另一束遮挡 -> 视为在门口路过未进屋，取消计数。 */
void Person_Update(uint32_t now_ms, uint8_t door_out_raw, uint8_t door_in_raw, uint8_t mmwave_raw)
{
    uint8_t out = debounce_update(&s_db_out, door_out_raw, now_ms, 50u);
    uint8_t in  = debounce_update(&s_db_in, door_in_raw, now_ms, 50u);
    (void)debounce_update(&s_db_mw, mmwave_raw, now_ms, 200u); /* 200 ms hysteresis filtering */

    switch (s_state) {
    case PS_IDLE:
        if (out && !in) {
            if ((uint32_t)(now_ms - s_state_ms) >= 60u) {
                s_state = PS_OUT_SEEN;
                s_state_ms = now_ms;
                s_clearing = 0;
            }
        } else if (in && !out) {
            if ((uint32_t)(now_ms - s_state_ms) >= 60u) {
                s_state = PS_IN_SEEN;
                s_state_ms = now_ms;
                s_clearing = 0;
            }
        } else {
            s_state_ms = now_ms;
        }
        break;

    case PS_OUT_SEEN: /* outer beam broken first -> potential entry */
        if (in) {
            s_enter_flag = 1u;
            if (s_person_count < 200u) s_person_count++;
            s_state = PS_LATCH;
            s_state_ms = now_ms;
        } else if (!out) {
            if (!s_clearing) { s_clearing = 1u; s_clear_since_ms = now_ms; }
            if ((uint32_t)(now_ms - s_clear_since_ms) >= 150u) {
                s_state = PS_IDLE; /* backed out before entering room */
                s_state_ms = now_ms;
            }
        } else {
            s_clearing = 0;
            if ((uint32_t)(now_ms - s_state_ms) >= 5000u) {
                s_state = PS_LATCH; /* person lingering at doorway: latch without false entry */
                s_state_ms = now_ms;
            }
        }
        break;

    case PS_IN_SEEN: /* inner beam broken first -> potential exit */
        if (out) {
            s_leave_flag = 1u;
            if (s_person_count > 0u) s_person_count--;
            s_state = PS_LATCH;
            s_state_ms = now_ms;
        } else if (!in) {
            if (!s_clearing) { s_clearing = 1u; s_clear_since_ms = now_ms; }
            if ((uint32_t)(now_ms - s_clear_since_ms) >= 150u) {
                s_state = PS_IDLE;
                s_state_ms = now_ms;
            }
        } else {
            s_clearing = 0;
            if ((uint32_t)(now_ms - s_state_ms) >= 5000u) {
                s_state = PS_LATCH;
                s_state_ms = now_ms;
            }
        }
        break;

    case PS_LATCH:
    default:
        if (!out && !in) {
            if (!s_clearing) { s_clearing = 1u; s_clear_since_ms = now_ms; }
            if ((uint32_t)(now_ms - s_clear_since_ms) >= 200u) {
                s_state = PS_IDLE;
                s_state_ms = now_ms;
                s_clearing = 0;
            }
        } else {
            s_clearing = 0;
        }
        break;
    }
}

int Person_ConsumeEnter(void)
{
    if (s_enter_flag) { s_enter_flag = 0u; return 1; }
    return 0;
}

int Person_ConsumeLeave(void)
{
    if (s_leave_flag) { s_leave_flag = 0u; return 1; }
    return 0;
}

uint16_t Person_GetCount(void) { return s_person_count; }

void Person_ResetCount(void) { s_person_count = 0u; }

uint8_t Person_IsMmwavePresent(void)
{
    /* stable value requires time progression; caller advances now_ms in Person_Update */
    return s_db_mw.stable ? 1u : 0u;
}

uint8_t Person_GetState(void) { return s_state; }
