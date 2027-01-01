/**
 * 文件名称：app_config.h
 * 功能说明：全局编译期参数配置：总线数量、超时阈值、轮询间隔、TTS 参数与语音优先级定义。
 * 所属项目：电力行业全氟异丁腈（C4F7N）泄漏报警监控系统 - 主控制机固件
 * 编码说明：本文件采用 GBK (ANSI 936) 编码保存。在 Keil 中可直接编辑保存；
 *           若用 VS Code 编辑，请按 GB2312/GBK 打开并保存，切勿另存为 UTF-8。
 */
#ifndef APP_CONFIG_H
#define APP_CONFIG_H

/*
 * Global compile-time configuration for C4F7N leakage monitoring system.
 * Pure C99, no vendor headers. Compatible with ARMCC (Keil) and GCC (CubeIDE).
 */

#define APP_FW_VERSION_MAJOR       1
#define APP_FW_VERSION_MINOR       0

/* Probe buses & channels */
#define PROBE_BUS_COUNT            3u     /* Bus0=USART1, Bus1=USART2, Bus2=USART3 */
#define MAX_PROBES                 16u            /* 支持的最大逻辑探头槽位数（可扩展配置） */
#define FAN_GROUP_COUNT            4u     /* KA1..KA4 driven by DO5..DO8 */

/* Serial logical port indices for PlatformOps.mb_send and App_OnSerialFrame */
#define PORT_BUS0                  0u     /* USART1: probes bus 0 */
#define PORT_BUS1                  1u     /* USART2: probes bus 1 */
#define PORT_BUS2                  2u     /* USART3: probes bus 2 */
#define PORT_HMI_RTU               3u     /* UART4: HMI touchscreen Modbus-RTU slave */
#define PORT_NORTH_TCP             4u     /* UART5: northbound Modbus-TCP (serial server / socket bridge) */
#define PORT_TTS_UART              5u     /* USART6: SYN6658 / XFS5152 TTS module */

/* Modbus RTU parameters */
#define PROBE_MODBUS_BAUD          19200u         /* 探头 Modbus-RTU 通信波特率（8 数据位、无校验、1 停止位） */
#define MODBUS_FRAME_GAP_MS        5u     /* 3.5 chars at 19200 = 2ms, use 5ms margin */
#define PROBE_RESP_TIMEOUT_MS      150u           /* 单次探头轮询应答超时时间，超时计一次失败 */
#define PROBE_OFFLINE_THRESHOLD    5u     /* consecutive failed polls */
#define PROBE_NORMAL_POLL_GAP_MS   450u   /* per probe; per bus 3 probes -> full scan < 0.5s */
#define PROBE_OFFLINE_RETRY_MS     3000u  /* offline probes retry every 3 s: light bus load, fast recovery detection */

/* SYN6658 protocol encoding parameter byte.
 * IMPORTANT: verify against your TTS datasheet (commonly GBK or UTF-8).
 * Adjust here if module is configured for UTF-8/Unicode. */
#define TTS_CODEC_PARAM            0x00u          /* TTS 文本编码参数（源码 GBK 编码对应 GBK/GB2312 参数，请按芯片手册核对） */
#define TTS_BAUD                   9600u          /* TTS 语音合成模块串口波特率 */
#define TTS_MIN_BUSY_HOLD_MS       250u           /* TTS 发送命令后的最小保护忙时，防 BUSY 脚延迟拉高导致连发 */

/* Unit text spoken after C4F7N concentration value. If TTS pronounces "ppm" awkwardly,
 * change to "百万分之一浓度" after on-site check. */
#define TTS_UNIT_PPM               "ppm"

/* Voice queue */
#define VOICE_QUEUE_SIZE           8u             /* 语音优先级消息队列最大容量（静态数组，无动态内存分配） */
#define VOICE_TEXT_MAX             192u

/* Event log */
#define EVENT_RAM_QUEUE_SIZE       128u

/* Priority codes (smaller = higher priority) */
#define VOICE_PRIO_L2              1u     /* severe alarm evacuation */
#define VOICE_PRIO_L1              2u     /* level 1 gas / O2 alarm */
#define VOICE_PRIO_FAN_FAIL        3u     /* fan failed / SA not in auto */
#define VOICE_PRIO_FAULT           4u     /* probe offline / sensor fault */
#define VOICE_PRIO_ENTER           5u     /* personnel entry concentration report */

/* Voice categories (used to coalesce / pre-empt duplicates of same kind) */
#define VCAT_ENTER                 1u
#define VCAT_ALARM_L1              2u
#define VCAT_ALARM_L2              3u
#define VCAT_FAN_WARN              4u
#define VCAT_FAULT                 5u
#define VCAT_INFO                  6u

/* Param store magic and version */
#define PARAM_MAGIC                0x43344637u   /* 'C4F7' */
#define PARAM_VERSION              1u

/* Dry contact feedback from fan box: SA auto & manual contact encoding:
 *   auto=1, man=0 -> AUTO position
 *   auto=0, man=1 -> MANUAL position
 *   auto=0, man=0 -> STOP position
 *   auto=1, man=1 -> switch contact fault (treated as unsafe non-auto)
 */

#endif /* APP_CONFIG_H */
