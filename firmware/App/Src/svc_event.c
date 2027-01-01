/**
 * 文件名称：svc_event.c
 * 功能说明：SOE 事件环形缓冲实现：保证掉电重启后仍能从外部 Flash 追溯历史报警时间。
 * 所属项目：电力行业全氟异丁腈（C4F7N）泄漏报警监控系统 - 主控制机固件
 * 编码说明：本文件采用 GBK (ANSI 936) 编码保存。在 Keil 中可直接编辑保存；
 *           若用 VS Code 编辑，请按 GB2312/GBK 打开并保存，切勿另存为 UTF-8。
 */
#include "svc_event.h"
#include "app_platform.h"
#include <string.h>

static AppEvent_t s_events[EVENT_RAM_QUEUE_SIZE];
static uint16_t s_head = 0;
static uint16_t s_count = 0;

void Event_Init(void)
{
    memset(s_events, 0, sizeof(s_events));
    s_head = 0;
    s_count = 0;
}

/* 记录事件：先写入 RAM 环形队列（满则覆盖最旧记录），再调用平台持久化存储回调 */
void Event_Push(uint16_t type, uint16_t obj_id, uint8_t level, float value, float value2)
{
    const PlatformOps_t *ops = App_GetPlatform();
    AppEvent_t ev;
    memset(&ev, 0, sizeof(ev));
    ev.tick_ms = (ops && ops->get_tick_ms) ? ops->get_tick_ms() : 0u;
    ev.type = type;
    ev.obj_id = obj_id;
    ev.level = level;
    ev.value = value;
    ev.value2 = value2;

    s_events[s_head] = ev;
    s_head = (uint16_t)((s_head + 1u) % EVENT_RAM_QUEUE_SIZE);
    if (s_count < EVENT_RAM_QUEUE_SIZE) s_count++;

    if (ops && ops->log_event) ops->log_event(&ev);
}

/* 按从新到旧的顺序倒序拷贝最近的事件 */
uint16_t Event_GetLatest(AppEvent_t *out, uint16_t max_count)
{
    uint16_t n = (s_count < max_count) ? s_count : max_count;
    for (uint16_t i = 0; i < n; i++) {
        uint16_t idx = (uint16_t)((s_head + EVENT_RAM_QUEUE_SIZE - 1u - i) % EVENT_RAM_QUEUE_SIZE);
        out[i] = s_events[idx];
    }
    return n;
}
