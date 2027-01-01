/**
 * 文件名称：main.h
 * 功能说明：主程序公共头文件：系统初始化与致命错误处理函数声明。
 * 所属项目：电力行业全氟异丁腈（C4F7N）泄漏报警监控系统 - 主控制机固件
 * 编码说明：本文件采用 GBK (ANSI 936) 编码保存。在 Keil 中可直接编辑保存；
 *           若用 VS Code 编辑，请按 GB2312/GBK 打开并保存，切勿另存为 UTF-8。
 */
#ifndef MAIN_H
#define MAIN_H

#include "stm32f407_min.h"

void SystemInit(void);
void Error_Handler(void);

#endif /* MAIN_H */
