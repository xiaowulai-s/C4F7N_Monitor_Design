/**
 * 文件名称：system_stm32f4xx.c
 * 功能说明：芯片上电底层初始化：开启浮点运算单元（FPU）与向量表基址配置。
 * 所属项目：电力行业全氟异丁腈（C4F7N）泄漏报警监控系统 - 主控制机固件
 * 编码说明：本文件采用 GBK (ANSI 936) 编码保存。在 Keil 中可直接编辑保存；
 *           若用 VS Code 编辑，请按 GB2312/GBK 打开并保存，切勿另存为 UTF-8。
 */
#include "stm32f407_min.h"
#include "main.h"

uint32_t SystemCoreClock = 168000000u;

/* Called by startup code before main(). Vector table base in internal Flash 0x08000000, enable FPU. */
/* 启动汇编在调用 main 之前调用此函数：开启 Cortex-M4F 硬件浮点协处理器 CP10/CP11 */
void SystemInit(void)
{
    /* Enable CP10 and CP11 full access for Cortex-M4F FPU */
    *(volatile uint32_t *)0xE000ED88u |= (0xFu << 20);

    /* Vector table offset register -> internal Flash base */
    SCB_VTOR = 0x08000000u;

    /* Priority grouping: PRIGROUP = 3 corresponds to ST NVIC_PRIORITYGROUP_4 (4 bits preemption, 0 subpriority on STM32F4) */
    uint32_t aircr = SCB_AIRCR;
    aircr = (aircr & ~0x700u) | 0x05FA0000u | (3u << 8);
    SCB_AIRCR = aircr;
}
