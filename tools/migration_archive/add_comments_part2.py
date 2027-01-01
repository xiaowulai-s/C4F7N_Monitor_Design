#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Add detailed Chinese comments to BSP, Core and Tests_PC files (GBK output)."""
from comment_lib import apply_to_file, file_header_comment, WARNINGS

# ---------------- BSP Headers ----------------

file_header_comment("BSP/Inc/stm32f407_min.h", "自包含精简 CMSIS 风格寄存器定义（STM32F407），无需下载外部 HAL 库即可编译。")
apply_to_file("BSP/Inc/stm32f407_min.h", before_list=[
    ("#if defined(__CC_ARM)", "/* 总中断开关：针对 Keil ARMCC V5 (__CC_ARM)、ARMCC V6/GCC 分别使用对应内联汇编语法 */"),
    ("typedef struct {\n    __IO uint32_t MODER;", "GPIO 寄存器结构体：严格按参考手册 RM0090 的地址偏移排列"),
    ("#define RCC              ((RCC_TypeDef *)0x40023800u)", "常用外设寄存器基地址映射指针"),
], inline_list=[
    ("#define GPIOA_BASE       0x40020000u", "AHB1 总线上的 GPIO 端口基地址（每个端口步长 0x400）"),
])

file_header_comment("BSP/Inc/bsp_pinmap.h", "MCU 引脚分配唯一真值表（STM32F407ZGT6 LQFP144），与原理图符号清单和端子接线表完全一致。")
apply_to_file("BSP/Inc/bsp_pinmap.h", before_list=[
    ("static __inline void gpio_write(GPIO_TypeDef *port, uint16_t pin, uint8_t high)", "/* 使用 BSRR 寄存器原子写引脚电平：低 16 位置 1、高 16 位清 0，避免读-改-写竞争 */"),
    ("/* ---------------- RS485 / UART pins (TX/RX AF7) ---------------- */", "/* ---------------- 串口与 RS-485 DE 引脚定义（TX/RX 复用功能 AF7） ----------------\n * DE 引脚高电平控制 RS-485 芯片进入发送状态，低电平进入接收状态。 */"),
    ("/* SPI2: SD card (CS=PG8) and W25Q128 SPI Flash (CS=PG7) */", "/* SPI2 总线：同时挂载 microSD 卡（片选 PG8）与 W25Q128 日志 Flash（片选 PG7），两者分开片选 */"),
    ("/* External watchdog feed pin (TPL5010 WDI) */", "/* 外置硬件看门狗 TPL5010 的喂狗脉冲输入脚（PB12），由软件定时翻转电平喂狗 */"),
    ("/* Ethernet PHY LAN8720A RMII (reserved for LwIP port) */", "/* 以太网 PHY 硬复位引脚（RMII 其余引脚为固定复用：PA1/PA2/PA7/PC1/PG11/PG13/PG14） */"),
], inline_list=[
    ("    uint8_t       active_high;", "有效电平极性配置：0=引脚低电平代表业务有效（光耦导通），1=引脚高电平代表业务有效"),
])

file_header_comment("BSP/Inc/bsp.h", "板级支持包（BSP）对外函数接口声明汇总。")

# ---------------- BSP Sources ----------------

file_header_comment("BSP/Src/bsp_clock.c", "系统时钟配置（HSE 8MHz 倍频至 168MHz）与基于 TIM6 的 1ms 系统心跳。")
apply_to_file("BSP/Src/bsp_clock.c", before_list=[
    ("void BSP_Clock_Init168MHz(void)", "/* 配置系统时钟为 168MHz：PLL 参数 M=8, N=336, P=2 -> 8MHz/8*336/2 = 168MHz；\n * AHB=168MHz，APB1=42MHz，APB2=84MHz；Flash 等待周期设为 5WS 并开启指令预取。\n * 若外部晶振起振失败则自动退回内部 HSI 16MHz 保证系统仍能运行。 */"),
    ("void BSP_Tick_Init(void)", "/* 使用基本定时器 TIM6 产生 1ms 中断作为系统节拍（不使用 SysTick，便于以后扩展 RTOS 时用 SysTick）：\n * APB1 定时器时钟 = 42MHz x 2 = 84MHz，预分频 83 得 1MHz 计数，重装载 999 得 1kHz（1ms）中断 */"),
    ("uint32_t BSP_Millis(void)", "/* 读取全局毫秒计数器（在临界区内读取确保原子性） */"),
])

file_header_comment("BSP/Src/bsp_gpio.c", "GPIO 初始化、光耦输入硬件极性转换与 1ms 积分消抖、继电器输出控制。")
apply_to_file("BSP/Src/bsp_gpio.c", before_list=[
    ("void BSP_GPIO_SetModeAF(GPIO_TypeDef *port, uint16_t pin, uint32_t mode, uint32_t af, uint32_t pull, uint32_t otype_od)", "/* 通用引脚模式配置函数：mode(0输入/1输出/2复用/3模拟)，af(复用功能号)，pull(0无/1上/2下拉)，otype_od(1开漏) */"),
    ("void BSP_GPIO_InitAll(void)", "/* 初始化全部 GPIO：先把所有 DO 置低（安全默认态，KA_FS 处于释放状态便于硬线安全排风），再配方向 */\n/* 光耦输入接内部上拉，消抖前先读出初始电平赋给稳定状态 */"),
    ("void BSP_Debounce_Isr1ms(void)", "/* 在 1ms 中断中运行的 DI 消抖：把物理引脚电平转换为业务逻辑 0/1（区分常开与急停常闭反相），\n * 连续 30ms 状态一致才更新输出，有效滤除触点抖动与高频干扰 */"),
])

file_header_comment("BSP/Src/bsp_uart.c", "6 路串口与 RS-485 半双工驱动：环形缓冲 + 中断非阻塞收发，TC 中断精准切换 DE 方向。")
apply_to_file("BSP/Src/bsp_uart.c", before_list=[
    ("void BSP_UART_Send(uint8_t port, const uint8_t *data, uint16_t len)", "/* 非阻塞发送：字节先压入 TX 环形缓冲，若发送引擎空闲则启动第一字节并开启 TXE/TC 中断 */"),
    ("void BSP_UART_IrqHandler(uint8_t port)", "/* 串口中断核心处理：RXNE 收字节入环；TXE 继续填字节，发空后转等 TC（移位寄存器完全发完）；\n * TC 触发时最后一位停止位已出总线，此时拉低 RS-485 的 DE 脚切回接收态，绝不会截断最后一个字节！ */"),
    ("void BSP_UART_Poll(void)", "/* 主循环轮询收帧：当接收缓冲非空且字节间隔超过 5ms（大于 Modbus 3.5 字符间隔）时，\n * 在短临界区内取出整帧并交 App_OnSerialFrame 处理 */"),
])

file_header_comment("BSP/Src/bsp_flash.c", "存储驱动：内部 Flash 扇区 10/11 参数掉电安全双备份与外部 W25Q128 SPI Flash 循环事件日志。")
apply_to_file("BSP/Src/bsp_flash.c", inline_list=[
    ("#define PARAM_ADDR_A     0x080C0000u", "参数备份槽 A 地址：位于 Flash 扇区 10 起始（链接脚本已将代码限制在 0x080C0000 之前）"),
    ("#define PARAM_ADDR_B     0x080E0000u", "参数备份槽 B 地址：位于 Flash 扇区 11 起始，两个槽独立擦写互不影响"),
    ("#define LOG_AREA_BYTES   (4u * 1024u * 1024u)", "外部日志循环存储区大小 4MB（W25Q128 共 16MB，只用前 4MB 作事件循环覆盖）"),
], before_list=[
    ("void BSP_SaveParams(const ParamStore_t *p)", "/* 掉电安全参数保存：永远保留“序号较新的旧槽”不动，只擦写另一个“旧槽”并写入 seq+1。\n * 这样万一擦写中途突然断电，旧槽里的参数依然完整可用。\n * 另外擦写前主动断开 KA_FS 并吸合 KA1~KA4，让风机在 Flash 停顿期间保持排风。 */"),
    ("static void locate_log_cursor(void)", "/* 上电定位日志写指针：按每个 4KB 扇区检查是否为空扇区，快速跳过已满扇区，找到第一个空槽位置 */"),
    ("void BSP_Storage_AppendEvent(const AppEvent_t *ev)", "/* 追加一条 32 字节 SOE 记录：格式为 [0xA55A 帧头] + [20字节事件] + [CRC16] + [UNIX日历秒时间戳] + [填充]。\n * 写指针进入新 4KB 扇区时先擦除该扇区实现循环覆盖；未检测到外部 Flash 芯片时直接安全返回。 */"),
])

file_header_comment("BSP/Src/bsp_periph.c", "内部独立看门狗（IWDG）配置与 I2C1 主控读写（DS3231 高精度 RTC 日历芯片）驱动。")
apply_to_file("BSP/Src/bsp_periph.c", inline_list=[
    ("#define I2C_TIMEOUT_COUNT 100000u", "I2C 等待标志位的最大循环次数，防外接 RTC/EEPROM 未焊接时死循环卡死"),
], before_list=[
    ("void BSP_IWDG_Init(uint32_t timeout_ms)", "/* 启动内部独立看门狗：LSI 时钟经 256 分频、重装载 4000，超时约 21~32 秒。\n * 故意设长是为了容忍 STM32 单 Bank Flash 扇区擦除时 CPU 停顿（约 1~2 秒）不会误复位。 */"),
    ("static int ds3231_read_bytes(uint8_t start_reg, uint8_t *buf, uint8_t n)", "/* 按标准 I2C 寄存器指针+重复起始（Repeated Start）时序从 DS3231（从地址 0x68）读取连续字节 */"),
    ("uint32_t BSP_RTC_UnixSeconds(void)", "/* 读取 DS3231 实时日期时间并换算成自 1970-01-01 起的 UNIX 秒时间戳（用于 SOE 事件日历时间记录） */"),
])

# ---------------- Core Headers & Sources ----------------

file_header_comment("Core/Inc/main.h", "主程序公共头文件：系统初始化与致命错误处理函数声明。")
file_header_comment("Core/Inc/stm32f4xx_it.h", "Cortex-M 内核异常与外部中断服务函数声明。")

file_header_comment("Core/Src/system_stm32f4xx.c", "芯片上电底层初始化：开启浮点运算单元（FPU）与向量表基址配置。")
apply_to_file("Core/Src/system_stm32f4xx.c", before_list=[
    ("void SystemInit(void)", "/* 启动汇编在调用 main 之前调用此函数：开启 Cortex-M4F 硬件浮点协处理器 CP10/CP11 */"),
])

file_header_comment("Core/Src/syscalls_min.c", "GNU newlib 最小系统调用桩（仅在 GCC 编译时有效，Keil ARMCC 编译为空文件）。")

file_header_comment("Core/Src/bsp_platform.c", "硬件平台回调表实现：把 App 层的抽象请求映射到具体 BSP 串口、GPIO、Flash 与 TTS 帧。")
apply_to_file("Core/Src/bsp_platform.c", before_list=[
    ("static void plat_tts_speak(const char *text, uint16_t len)", "/* 按 SYN6658 协议封装 TTS 帧：[0xFD 帧头] + [2字节长度] + [0x01 合成播放命令] + [编码参数] + [文本字节] */"),
    ("static void plat_tts_stop(void)", "/* 发送 TTS 停止合成命令（0x02），并设置 200ms 冷却期防芯片尚未停下就又收到新数据 */"),
    ("static uint8_t plat_tts_is_busy(void)", "/* 查询 TTS 忙状态：综合硬件 BUSY 引脚电平与最小保护时间窗 */"),
])

file_header_comment("Core/Src/main.c", "主程序入口：初始化硬件 BSP、加载双备份参数、运行 10ms 周期非阻塞主循环。")
apply_to_file("Core/Src/main.c", before_list=[
    ("int main(void)", "/* 主函数流程：时钟 168MHz -> TIM6 1ms 时基 -> GPIO/串口/RTC/Flash 初始化 -> 读 Flash 参数 ->\n * 注入硬件回调启动 App -> 开启独立看门狗 -> 进入 10ms 节拍超级循环 */"),
    ("void Error_Handler(void)", "/* 致命错误兜底处理：立即断开 KA_FS 并吸合全部风机启动继电器，随后关中断停喂狗，等待看门狗复位重启 */"),
])

file_header_comment("Core/Src/stm32f4xx_it.c", "中断向量服务函数实现：转发串口中断与 TIM6 心跳，并为 HardFault 提供硬件级安全排风。")
apply_to_file("Core/Src/stm32f4xx_it.c", inline_list=[
    ("void SysTick_Handler(void)  {}", "空实现：本系统使用 TIM6 作为时间基准，SysTick 保留未用"),
], before_list=[
    ("void HardFault_Handler(void)", "/* HardFault 硬件错误异常：直接通过寄存器写 GPIO 口（不依赖任何任务或堆栈函数）释放 KA_FS 并吸合全部风机启动继电器，\n * 随后死等独立看门狗复位系统。在死机瞬间也能保证现场排风处于安全状态。 */"),
])

# ---------------- Tests_PC ----------------

file_header_comment("Tests_PC/mock_platform.h", "PC 仿真测试平台接口头文件：模拟探头、风机反馈、TTS 与北向串口收发。")

file_header_comment("Tests_PC/mock_platform.c", "PC 仿真平台实现：模拟 6 只探头 Modbus-RTU 应答（含 15ms 传输延时）、风机接触器动作延时与语音忙时。")
apply_to_file("Tests_PC/mock_platform.c", inline_list=[
    ("static uint32_t s_now_ms = 1000u;", "模拟时钟毫秒计数，每次步进推进 10ms 以驱动真实的非阻塞状态机"),
], before_list=[
    ("static void mock_mb_send(uint8_t port, const uint8_t *data, uint16_t len)", "/* 拦截主控发出的串口请求：若是发给探头的 03 读命令则生成 17 字节合法应答帧放入延时队列；\n * 若探头被设为 offline（断线）则不返回任何数据，真实模拟通信超时场景 */"),
    ("static void sim_step_10ms(void)", "/* 单次仿真步进（10ms）：模拟接触器延时闭合/断开反馈、投递到期的探头回复帧、调用被测固件 App_Task10ms */"),
])

file_header_comment("Tests_PC/test_suite.c", "固件核心逻辑自动化单元测试套件：覆盖 11 大典型工况（107 条断言），可在普通电脑 GCC 下直接运行验证。")
apply_to_file("Tests_PC/test_suite.c", before_list=[
    ("static void setup_normal_room(void)", "/* 测试辅助函数：初始化系统并推进 66 秒走完开机吹扫与首轮探头轮询，建立无报警的正常房间基线 */"),
    ("static void test_01_params_crc_and_cn_text(void)", "/* 测试 1：验证默认阈值、CRC 防篡改能力，以及数字转中文读法（供 TTS 标准朗读）是否准确 */"),
    ("static void test_03_tcp_stream_partial_and_coalesced(void)", "/* 测试 3：验证北向 Modbus-TCP 在拆半包分两次发、混入乱码字节后多帧粘连发送时仍能正确解析应答 */"),
    ("static void test_05_person_entry_voice_and_prevent(void)", "/* 测试 5：验证人员进门方向判定、浓度语音播报、预通风开启 2 台轮值风机，以及 45 秒防重复播报 */"),
    ("static void test_06_alarm_fast_slow_l1_l2_and_lockouts(void)", "/* 测试 6：验证瞬时干扰不误报、大泄漏快速报警、O2 二级撤离升级、消音不灭灯，以及北向远程停风机在报警时被异常码 04 拒绝 */"),
    ("static void test_07_recovery_hysteresis_and_blowdown(void)", "/* 测试 7：验证报警恢复需持续满足回差 60 秒才复归，且复归后必须继续吹扫 10 分钟才允许停风机 */"),
    ("static void test_08_probe_offline_fail_safe_and_non_blocking_bus(void)", "/* 测试 8：验证探头断线触发安全排风，且离线探头的超时重试不会拖慢同总线在线探头的刷新 */"),
    ("static void test_10_voice_priority_preemption(void)", "/* 测试 10：验证低优先级普通提示语音在播放中被高优先级泄漏报警语音抢占打断 */"),
])

from comment_lib import WARNINGS as W2
print("Part2 comment injection finished.")
