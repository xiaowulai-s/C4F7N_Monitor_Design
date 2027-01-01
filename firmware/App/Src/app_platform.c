/**
 * 文件名称：app_platform.c
 * 功能说明：平台回调表注册与获取：通过函数指针注入实现逻辑层与底层硬件隔离。
 * 所属项目：电力行业全氟异丁腈（C4F7N）泄漏报警监控系统 - 主控制机固件
 * 编码说明：本文件采用 GBK (ANSI 936) 编码保存。在 Keil 中可直接编辑保存；
 *           若用 VS Code 编辑，请按 GB2312/GBK 打开并保存，切勿另存为 UTF-8。
 */
#include "app_platform.h"

static const PlatformOps_t *s_ops = NULL;

void App_SetPlatform(const PlatformOps_t *ops)
{
    s_ops = ops;
}

const PlatformOps_t *App_GetPlatform(void)
{
    return s_ops;
}
