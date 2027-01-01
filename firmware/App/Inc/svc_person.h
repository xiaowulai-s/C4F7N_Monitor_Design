/**
 * 文件名称：svc_person.h
 * 功能说明：人员进出检测服务：门内/门外双红外对射顺序状态机与毫米波存在信号消抖。
 * 所属项目：电力行业全氟异丁腈（C4F7N）泄漏报警监控系统 - 主控制机固件
 * 编码说明：本文件采用 GBK (ANSI 936) 编码保存。在 Keil 中可直接编辑保存；
 *           若用 VS Code 编辑，请按 GB2312/GBK 打开并保存，切勿另存为 UTF-8。
 */
#ifndef SVC_PERSON_H
#define SVC_PERSON_H

#include <stdint.h>

void Person_Init(void);
void Person_Update(uint32_t now_ms, uint8_t door_out_raw, uint8_t door_in_raw, uint8_t mmwave_raw);  /* 更新三路输入（原始电平，内部自带消抖）并推进进出判定状态机 */

int      Person_ConsumeEnter(void);               /* 消费一次“人员进入”事件标志（读取后清零，防重复处理） */
int      Person_ConsumeLeave(void);               /* 消费一次“人员离开”事件标志 */
uint16_t Person_GetCount(void);
void     Person_ResetCount(void);
uint8_t  Person_IsMmwavePresent(void);
uint8_t  Person_GetState(void);

#endif /* SVC_PERSON_H */
