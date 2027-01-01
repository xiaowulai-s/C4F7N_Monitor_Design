/**
 * 文件名称：app_param.h
 * 功能说明：参数默认值装载、合法性钳制校验与 CRC 计算接口。
 * 所属项目：电力行业全氟异丁腈（C4F7N）泄漏报警监控系统 - 主控制机固件
 * 编码说明：本文件采用 GBK (ANSI 936) 编码保存。在 Keil 中可直接编辑保存；
 *           若用 VS Code 编辑，请按 GB2312/GBK 打开并保存，切勿另存为 UTF-8。
 */
#ifndef APP_PARAM_H
#define APP_PARAM_H

#include "app_types.h"

void Param_LoadDefaults(ParamStore_t *p);         /* 装载出厂安全默认值并计算 CRC */
bool Param_ValidateAndClamp(ParamStore_t *p); /* returns true if originally valid CRC, also clamps ranges */
uint32_t Param_ComputeCrc(const ParamStore_t *p);
void Param_Finalize(ParamStore_t *p);             /* 参数修改完成后重算并写入 CRC32 与魔数 */

#endif /* APP_PARAM_H */
