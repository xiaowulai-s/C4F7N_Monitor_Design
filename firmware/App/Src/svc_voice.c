/**
 * 文件名称：svc_voice.c
 * 功能说明：语音播报队列与抢占调度实现。
 * 所属项目：电力行业全氟异丁腈（C4F7N）泄漏报警监控系统 - 主控制机固件
 * 编码说明：本文件采用 GBK (ANSI 936) 编码保存。在 Keil 中可直接编辑保存；
 *           若用 VS Code 编辑，请按 GB2312/GBK 打开并保存，切勿另存为 UTF-8。
 */
#include "svc_voice.h"
#include "app_config.h"
#include "app_platform.h"
#include <string.h>

static VoiceItem_t s_q[VOICE_QUEUE_SIZE];
static uint8_t  s_cur_prio = 0xFFu;
static uint32_t s_last_start_ms = 0;
static uint32_t s_stop_cooldown_until_ms = 0;

void Voice_Init(void)
{
    memset(s_q, 0, sizeof(s_q));
    s_cur_prio = 0xFFu;
    s_last_start_ms = 0;
    s_stop_cooldown_until_ms = 0;
}

uint8_t Voice_PendingCount(void)
{
    uint8_t n = 0;
    for (uint8_t i = 0; i < VOICE_QUEUE_SIZE; i++) if (s_q[i].used) n++;
    return n;
}

void Voice_Submit(uint8_t prio, uint8_t category, const char *text)
{
    if (!text || text[0] == '\0') return;
    uint32_t now = 0;
    const PlatformOps_t *ops = App_GetPlatform();
    if (ops && ops->get_tick_ms) now = ops->get_tick_ms();

    /* 同类合并：同类消息（如周期性报警提示）只保留队列里最新的一条，防止报警循环把队列塞满普通提示 */
    /* Coalesce same category so a burst of events never floods the TTS */
    int slot = -1;
    for (uint8_t i = 0; i < VOICE_QUEUE_SIZE; i++) {
        if (s_q[i].used && s_q[i].category == category) {
            slot = (int)i;
            break;
        }
    }

    if (slot < 0) {
        for (uint8_t i = 0; i < VOICE_QUEUE_SIZE; i++) {
            if (!s_q[i].used) { slot = (int)i; break; }
        }
    }

    if (slot < 0) {
        /* queue full: evict the lowest-priority item only if it is lower priority than new msg */
        int victim = -1;
        uint8_t worst_prio = 0;
        for (uint8_t i = 0; i < VOICE_QUEUE_SIZE; i++) {
            if (s_q[i].prio >= prio && s_q[i].prio >= worst_prio) {
                worst_prio = s_q[i].prio;
                victim = (int)i;
            }
        }
        if (victim < 0) return; /* all queued items are higher priority; drop new one */
        slot = victim;
    }

    VoiceItem_t *it = &s_q[slot];
    /* When replacing an existing item of same category, keep higher urgency (smaller prio) */
    if (it->used && it->category == category && it->prio < prio) {
        prio = it->prio;
    }
    memset(it, 0, sizeof(*it));
    it->used = 1u;
    it->prio = prio;
    it->category = category;
    it->first_submit_ms = now;
    strncpy(it->text, text, VOICE_TEXT_MAX - 1u);
    it->text[VOICE_TEXT_MAX - 1u] = '\0';
}

void Voice_ClearCategory(uint8_t category)
{
    for (uint8_t i = 0; i < VOICE_QUEUE_SIZE; i++) {
        if (s_q[i].used && s_q[i].category == category) s_q[i].used = 0u;
    }
}

uint8_t Voice_GetCurrentPrio(void) { return s_cur_prio; }

static int pick_best_item(void)
{
    int best = -1;
    for (uint8_t i = 0; i < VOICE_QUEUE_SIZE; i++) {
        if (!s_q[i].used) continue;
        if (best < 0 || s_q[i].prio < s_q[best].prio ||
           (s_q[i].prio == s_q[best].prio && s_q[i].first_submit_ms < s_q[best].first_submit_ms)) {
            best = (int)i;
        }
    }
    return best;
}

void Voice_Task(uint32_t now_ms)
{
    const PlatformOps_t *ops = App_GetPlatform();
    if (!ops || !ops->tts_speak || !ops->tts_is_busy) return;

    uint8_t busy = ops->tts_is_busy();
    if ((uint32_t)(now_ms - s_last_start_ms) < 300u) busy = 1u;
    if ((int32_t)(now_ms - s_stop_cooldown_until_ms) < 0) return;

    /* 高优先级抢占：当前正在播放语音时若收到优先级数值更小（级别更高）的消息，先发送停止命令，
     * 留出 180ms 冷却时间让芯片停止音频输出后再播放新内容 */
    /* Preemption: if a strictly higher priority message arrives while speaking, stop current speech */
    if (busy && s_cur_prio != 0xFFu) {
        for (uint8_t i = 0; i < VOICE_QUEUE_SIZE; i++) {
            if (s_q[i].used && s_q[i].prio < s_cur_prio) {
                if (ops->tts_stop) ops->tts_stop();
                s_cur_prio = 0xFFu;
                s_stop_cooldown_until_ms = now_ms + 180u;
                return;
            }
        }
        return; /* still busy with non-preempted speech */
    }

    if (busy) return;

    int best = pick_best_item();
    if (best >= 0) {
        char local[VOICE_TEXT_MAX];
        strncpy(local, s_q[best].text, sizeof(local) - 1u);
        local[sizeof(local) - 1u] = '\0';
        s_cur_prio = s_q[best].prio;
        s_q[best].used = 0u;

        ops->tts_speak(local, (uint16_t)strlen(local));
        s_last_start_ms = now_ms;
        s_stop_cooldown_until_ms = 0u;
    } else {
        s_cur_prio = 0xFFu;
    }
}
