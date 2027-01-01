/**
 * 文件名称：svc_voice.h
 * 功能说明：语音播报调度服务：优先级队列、同类合并与可抢占播报控制。
 * 所属项目：电力行业全氟异丁腈（C4F7N）泄漏报警监控系统 - 主控制机固件
 * 编码说明：本文件采用 GBK (ANSI 936) 编码保存。在 Keil 中可直接编辑保存；
 *           若用 VS Code 编辑，请按 GB2312/GBK 打开并保存，切勿另存为 UTF-8。
 */
#ifndef SVC_VOICE_H
#define SVC_VOICE_H

#include <stdint.h>

void Voice_Init(void);
void Voice_Submit(uint8_t prio, uint8_t category, const char *text);  /* 投递一条语音到队列（同类别自动合并更新，队列满时优先淘汰最低优先级） */
void Voice_Task(uint32_t now_ms);                 /* 语音播放调度：高优先级抢占正在播放的低优先级内容 */
uint8_t Voice_PendingCount(void);
void Voice_ClearCategory(uint8_t category);
uint8_t Voice_GetCurrentPrio(void);

#endif /* SVC_VOICE_H */
