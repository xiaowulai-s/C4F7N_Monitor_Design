/**
 * 文件名称：svc_event.h
 * 功能说明：SOE 事件记录服务：RAM 环形队列缓存并通过平台回调持久化存储。
 * 所属项目：电力行业全氟异丁腈（C4F7N）泄漏报警监控系统 - 主控制机固件
 * 编码说明：本文件采用 GBK (ANSI 936) 编码保存。在 Keil 中可直接编辑保存；
 *           若用 VS Code 编辑，请按 GB2312/GBK 打开并保存，切勿另存为 UTF-8。
 */
#ifndef SVC_EVENT_H
#define SVC_EVENT_H

#include "app_types.h"

void Event_Init(void);
void Event_Push(uint16_t type, uint16_t obj_id, uint8_t level, float value, float value2);  /* 写入一条事件到 RAM 环形日志并调用外部存储回调 */
uint16_t Event_GetLatest(AppEvent_t *out, uint16_t max_count);  /* 读取最近 max_count 条事件（按从新到旧顺序排列），返回实际读取条数 */

#endif /* SVC_EVENT_H */
