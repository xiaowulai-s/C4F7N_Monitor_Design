#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Add detailed Chinese comments to App/ headers and source files (GBK output)."""
import os
from comment_lib import apply_to_file, file_header_comment, WARNINGS

# ============================ App/Inc headers ============================

file_header_comment("App/Inc/app_config.h", "全局编译期参数配置：总线数量、超时阈值、轮询间隔、TTS 参数与语音优先级定义。")
apply_to_file("App/Inc/app_config.h", inline_list=[
    ("#define PROBE_BUS_COUNT            3u", "探头 RS-485 总线数量（Bus0=USART1, Bus1=USART2, Bus2=USART3）"),
    ("#define MAX_PROBES                 16u", "支持的最大逻辑探头槽位数（可扩展配置）"),
    ("#define FAN_GROUP_COUNT            4u", "事故排风机控制组数（对应接触器 KM1~KM4 / 启动继电器 KA1~KA4）"),
    ("#define PROBE_MODBUS_BAUD          19200u", "探头 Modbus-RTU 通信波特率（8 数据位、无校验、1 停止位）"),
    ("#define MODBUS_FRAME_GAP_MS        5u", "Modbus 帧间间隔判定门限（毫秒），空闲超过该时间视为一帧结束"),
    ("#define PROBE_RESP_TIMEOUT_MS      150u", "单次探头轮询应答超时时间，超时计一次失败"),
    ("#define PROBE_OFFLINE_THRESHOLD    5u", "连续失败达到此次数判定探头离线故障"),
    ("#define PROBE_NORMAL_POLL_GAP_MS   450u", "正常在线探头两次被轮询的最小间隔（同总线 3 只探头可保证整轮远小于 1s）"),
    ("#define PROBE_OFFLINE_RETRY_MS     3000u", "离线探头降频重试间隔：既减少无效等待，又不拖慢在线探头且能较快发现恢复"),
    ("#define TTS_CODEC_PARAM            0x00u", "TTS 文本编码参数（源码 GBK 编码对应 GBK/GB2312 参数，请按芯片手册核对）"),
    ("#define TTS_BAUD                   9600u", "TTS 语音合成模块串口波特率"),
    ("#define TTS_MIN_BUSY_HOLD_MS       250u", "TTS 发送命令后的最小保护忙时，防 BUSY 脚延迟拉高导致连发"),
    ("#define VOICE_QUEUE_SIZE           8u", "语音优先级消息队列最大容量（静态数组，无动态内存分配）"),
    ("#define VOICE_PRIO_L2              1u", "语音优先级数值越小级别越高：二级严重撤离报警最高"),
    ("#define VOICE_PRIO_L1              2u", "一级泄漏/缺氧报警语音优先级"),
    ("#define VOICE_PRIO_FAN_FAIL        3u", "风机启动失败或未处自动档告警语音优先级"),
    ("#define VOICE_PRIO_FAULT           4u", "探头故障/通信中断提示语音优先级"),
    ("#define VOICE_PRIO_ENTER           5u", "人员进入时播报浓度的普通提示优先级（最低，可被报警打断）"),
    ("#define PARAM_MAGIC                0x43344637u", "参数区标识魔数 ASCII 'C4F7'，用于判断 Flash 参数是否有效"),
])

file_header_comment("App/Inc/app_types.h", "全局数据类型、结构体、枚举与状态位定义。")
apply_to_file("App/Inc/app_types.h", inline_list=[
    ("#define PST_FAULT                  0x0001u", "探头自检故障位（寄存器 0x0004 状态字 bit0）"),
    ("#define PST_ALARM                  0x0002u", "探头本地报警指示位（bit1）"),
    ("#define PST_WARMUP                 0x0004u", "传感器预热中标志位（bit2），预热数据仅供参考"),
    ("#define PST_OVER                   0x0008u", "超量程标志位（bit3），视为极高浓度危险"),
    ("#define PST_CAL_DUE                0x0010u", "标定到期提醒位（bit4）"),
    ("    Q_VALID = 0,", "测量数据有效，可用于浓度报警判定"),
    ("    Q_WARMUP,", "传感器预热中，只显示数值不参与报警，并保持原报警状态"),
    ("    Q_FAULT,", "探头离线或自检故障，浓度无效，走故障安全排风逻辑"),
    ("    Q_OVER_RANGE", "测量超量程，直接按二级严重报警处理"),
    ("    float    th1,", "一级报警阈值（高报为上限、低报为下限）"),
    ("    float    th2,", "二级（严重）报警阈值"),
    ("    float    rec,", "报警恢复阈值（带回差，必须回到 rec 之外才允许复归）"),
    ("    uint16_t ton_s,", "一级报警确认延时（秒），防瞬时干扰误报"),
    ("    uint16_t toff_s,", "报警恢复持续确认时间（秒），防临界抖动"),
    ("    uint8_t  is_low_alarm,", "报警方向：0=高于阈值报警（C4F7N），1=低于阈值报警（O2）"),
    ("    uint32_t     seq,", "参数版本序列号：每次成功保存递增 1，用于选择 A/B 备份中较新的一份"),
    ("    uint16_t     prevent_min_run_s,", "人员进入触发的预通风最小连续运行秒数（默认 900s=15min）"),
    ("    uint16_t     blowdown_s,", "泄漏报警复归后的强制吹扫时间（秒，默认 600s=10min）"),
    ("    uint16_t     poweron_vent_s,", "系统刚上电时的安全自检吹扫时间（秒，默认 60s）"),
    ("    uint16_t     enter_voice_gap_s,", "两次人员进入浓度播报的最小时间间隔（秒，防门口反复走动骚扰）"),
    ("    uint16_t     fan_feedback_timeout_s,", "自动位发启动命令后等待 KM 接触器反馈的超时时间（秒）"),
    ("    uint16_t     prevent_fan_count,", "平时预通风时同时开启的风机台数（事故报警时全部开启）"),
    ("    uint8_t      auto_vent_on_probe_fault,", "探头离线/故障时是否自动投入安全排风（默认 1 开启，安全兜底）"),
    ("    uint8_t      use_mmwave_to_stop,", "预通风停机是否额外要求毫米波传感器确认无人（默认 0 纯定时停机更保守）"),
    ("    uint8_t      enable_door_lock_l2,", "二级报警时是否输出 DO11 门禁联动信号（保留内部逃生）"),
    ("    uint8_t      float_word_swap,", "Modbus 浮点字序：0=ABCD 高字在前，1=CDAB（预留）"),
    ("    uint32_t     crc32,", "参数结构体 CRC32 校验值，防止 Flash 数据损坏导致阈值出错"),
    ("    float         raw_ppm,", "C4F7N 原始浓度值（未经滤波，供快通道报警判定使用）"),
    ("    float         ppm,", "C4F7N 滤波后浓度值（3 点中值+低通，供慢通道显示与慢报警使用）"),
    ("    uint32_t      sample_seq,", "成功接收新样本计数器：每次收到新数据加 1，快通道据此识别新样本"),
    ("    DataQuality_t quality,", "当前通道数据质量标识"),
    ("    uint8_t       offline_reported,", "离线事件去重标志：已上报过离线后不再重复刷日志，恢复上线时清零"),
    ("    bool     alm1,", "该报警通道一级报警锁存状态"),
    ("    bool     alm2,", "该报警通道二级报警锁存状态"),
    ("    uint32_t ton1_ms,", "慢通道一级超阈累计计时（毫秒）"),
    ("    uint32_t toff_ms,", "浓度回到恢复阈值之外的持续计时（毫秒）"),
    ("    uint8_t  fast_cnt,", "快通道连续超快阈的独立新样本个数"),
    ("    uint32_t last_sample_seq;", "快通道上次处理过的样本序号（防同一样本重复计次）"),
    ("    SYS_NORMAL = 0,", "正常运行态（无报警、无预通风）"),
    ("    SYS_PRE_VENT = 1,", "预通风态（人员进入或开机自检等非事故原因排风）"),
    ("    SYS_BLOWDOWN = 2,", "事故吹扫态（报警刚复归后的持续强制排风阶段）"),
    ("    SYS_ALARM_L1 = 3,", "一级气体/缺氧报警态"),
    ("    SYS_ALARM_L2 = 4", "二级严重报警态"),
    ("    FAN_STOP = 0,", "风机未命令运行"),
    ("    FAN_PREVENT = 1,", "预通风运行模式"),
    ("    FAN_FORCE = 2,", "事故强制排风模式（全投）"),
    ("    FAN_MANUAL_RUN = 3,", "现场手动档启动运行中"),
    ("    FAN_FAULT = 4", "风机故障态（如热继动作）"),
    ("    uint8_t      auto_pos,", "SA 旋钮处于自动位反馈（auto=1 且 man=0）"),
    ("    uint8_t      man_pos,", "SA 旋钮处于手动位反馈（auto=0 且 man=1）"),
    ("    uint8_t      stop_pos,", "SA 旋钮处于停止位反馈（auto=0 且 man=0）"),
    ("    uint8_t      sa_fault,", "档位开关异常（auto 与 man 反馈同时为 1）"),
    ("    uint8_t      cmd_on,", "主控下发的风机启动命令状态（驱动 KA1~KA4）"),
    ("    uint8_t      km_run_fb,", "接触器 KM 辅助触点运行反馈"),
    ("    uint8_t      fr_fault,", "热继电器 FR 过载/缺相故障反馈"),
    ("    uint8_t      fault_type,", "风机反馈异常类型：0无、1启动超时无反馈、2停止命令后仍非指令运行"),
    ("    uint32_t     run_min_acc,", "累计运行分钟数，用于多风机轮换预通风时均衡设备磨损"),
    ("    uint32_t tick_ms,", "事件发生时的系统上电毫秒时间戳"),
    ("    uint16_t type,", "事件类型编码（见 EvtType_t）"),
    ("    uint16_t obj_id,", "关联对象编号（探头地址/槽号/风机组号等）"),
    ("    uint8_t  level,", "事件等级：0 普通信息、1 故障警告、2 浓度报警"),
    ("    float    value,", "事件关联数值 1（如当时的 C4F7N 浓度或阈值）"),
    ("    float    value2,", "事件关联数值 2（如当时的 O2 浓度）"),
], before_list=[
    ("typedef struct {", "/* ---- 以下为通用报警限值结构体（高报/低报通用，靠 is_low_alarm 区分方向） ---- */"),
])

file_header_comment("App/Inc/app_platform.h", "硬件抽象层（HAL）回调接口表定义：使 App 逻辑层与具体单片机外设解耦，便于 PC 仿真测试。")
apply_to_file("App/Inc/app_platform.h", inline_list=[
    ("    uint32_t (*get_tick_ms)(void);", "获取系统毫秒时钟（非阻塞递增计数）"),
    ("    void     (*set_do)(uint8_t do_index, uint8_t on);", "写继电器输出：do_index 0~11 对应 DO1~DO12，on=1 吸合"),
    ("    uint8_t  (*read_di)(uint8_t di_index);", "读消抖后的业务开关量：0~31 对应 DI1~DI32，1 代表业务有效"),
    ("    void     (*mb_send)(uint8_t port_idx, const uint8_t *data, uint16_t len);", "非阻塞串口发送：0~2 探头总线，3 HMI，4 北向 TCP，5 TTS"),
    ("    void     (*tts_speak)(const char *text, uint16_t len);", "驱动 TTS 芯片合成并播放指定文本"),
    ("    void     (*tts_stop)(void);", "立即停止 TTS 当前语音播报（用于高优先级抢占）"),
    ("    uint8_t  (*tts_is_busy)(void);", "查询 TTS 是否正在播放（1 忙 / 0 空闲）"),
    ("    void     (*log_event)(const AppEvent_t *ev);", "持久化记录一条 SOE 事件（写入外部 SPI Flash 等）"),
    ("    void     (*save_params)(const ParamStore_t *params);", "将参数永久写入内部 Flash 双备份扇区"),
    ("    void     (*wdt_feed)(void);", "喂内部独立看门狗并翻转外部看门狗喂狗引脚"),
])

file_header_comment("App/Inc/app_util.h", "通用工具函数：CRC16/CRC32 校验、环形缓冲区、消抖、数字滤波与语音中文数字格式化。")
apply_to_file("App/Inc/app_util.h", inline_list=[
    ("uint16_t crc16_modbus(const uint8_t *data, uint16_t len);", "Modbus RTU 专用 CRC16 校验（多项式 0xA001，初值 0xFFFF）"),
    ("uint32_t crc32_calc(const uint8_t *data, uint32_t len);", "参数存储完整性校验 CRC32"),
    ("float med_filter3(float *buf, uint8_t *cnt, uint8_t *idx, float new_val);", "3 点中值滤波：仅滤除单点毛刺，几乎不增加阶跃响应延迟"),
    ("float lowpass_step(float prev, float x, float alpha);", "一阶低通滤波：prev + alpha*(x-prev)"),
    ("void fmt_int_cn(unsigned int v, char *out, unsigned int cap);", "整数转中文汉字读法（如 150 转“一百五十”），让 TTS 朗读更标准"),
    ("void fmt_o2_cn(float o2, char *out, unsigned int cap);", "氧浓度转中文读法（如 20.9 转“百分之二十点九”，避免 % 符号发音错误）"),
])

file_header_comment("App/Inc/app_param.h", "参数默认值装载、合法性钳制校验与 CRC 计算接口。")
apply_to_file("App/Inc/app_param.h", inline_list=[
    ("void Param_LoadDefaults(ParamStore_t *p);", "装载出厂安全默认值并计算 CRC"),
    ("bool Param_ValidateAndClamp(ParamStore_t *p);", "校验 CRC 与版本号并将越界参数钳制到安全范围；返回原始 CRC 是否正确"),
    ("void Param_Finalize(ParamStore_t *p);", "参数修改完成后重算并写入 CRC32 与魔数"),
])

file_header_comment("App/Inc/modbus_rtu.h", "Modbus 协议底层：RTU 主站组帧、RTU 从站解析、PDU 通用处理器与浮点字节序转换。")
apply_to_file("App/Inc/modbus_rtu.h", inline_list=[
    ("uint16_t mb_handle_pdu(uint8_t func_unit_id, const uint8_t *pdu, uint16_t pdu_len, uint8_t *out_pdu, uint16_t out_cap);", "PDU 通用处理核心：供 RTU 从站与 Modbus-TCP 服务器共同复用，避免两份重复逻辑"),
    ("uint16_t mb_slave_handle_rtu(uint8_t my_slave_addr, const uint8_t *req, uint16_t req_len, uint8_t *resp, uint16_t resp_cap);", "处理一整帧 RTU 请求：检查站号与 CRC，生成带 CRC 的 RTU 响应帧（长度 0 表示不应答）"),
])

file_header_comment("App/Inc/svc_probe.h", "探头轮询与数据采集服务：非阻塞 Modbus-RTU 主站状态机、离线重试与质量标识。")
apply_to_file("App/Inc/svc_probe.h", inline_list=[
    ("void Probe_Task(uint32_t now_ms);", "探头轮询调度步进（建议每 10 ms 调用），完全非阻塞"),
    ("int  Probe_OnFrame(uint8_t port_idx, const uint8_t *data, uint16_t len, uint32_t now_ms);", "接收探头总线回复帧并更新滤波与状态；返回 1 表示有效接收"),
    ("void Probe_SendWriteReg(uint8_t index, uint16_t reg, uint16_t val);", "向指定探头发送单帧 06 写寄存器命令（供标定三步状态机调用）"),
])

file_header_comment("App/Inc/svc_person.h", "人员进出检测服务：门内/门外双红外对射顺序状态机与毫米波存在信号消抖。")
apply_to_file("App/Inc/svc_person.h", inline_list=[
    ("void Person_Update(uint32_t now_ms, uint8_t door_out_raw, uint8_t door_in_raw, uint8_t mmwave_raw);", "更新三路输入（原始电平，内部自带消抖）并推进进出判定状态机"),
    ("int      Person_ConsumeEnter(void);", "消费一次“人员进入”事件标志（读取后清零，防重复处理）"),
    ("int      Person_ConsumeLeave(void);", "消费一次“人员离开”事件标志"),
])

file_header_comment("App/Inc/svc_voice.h", "语音播报调度服务：优先级队列、同类合并与可抢占播报控制。")
apply_to_file("App/Inc/svc_voice.h", inline_list=[
    ("void Voice_Submit(uint8_t prio, uint8_t category, const char *text);", "投递一条语音到队列（同类别自动合并更新，队列满时优先淘汰最低优先级）"),
    ("void Voice_Task(uint32_t now_ms);", "语音播放调度：高优先级抢占正在播放的低优先级内容"),
])

file_header_comment("App/Inc/svc_fan.h", "风机联动与状态反馈服务：三档旋钮解码、预通风轮值与启动反馈超时闭环。")
apply_to_file("App/Inc/svc_fan.h", inline_list=[
    ("void Fan_Step(uint32_t now_ms, uint8_t force_vent, uint8_t prevent_active, uint8_t remote_vent_on,", "推进风机控制：事故排风全投、预通风轮值部分投、反馈一致性校验"),
])

file_header_comment("App/Inc/svc_alarm.h", "单通道报警判定算法：快慢双通道、回差滞环、断线保持锁存与超量程直判。")
apply_to_file("App/Inc/svc_alarm.h", inline_list=[
    ("void Alarm_ResetChannel(ChannelAlarm_t *cs);", "清零某报警通道的全部计时器与锁存状态"),
])

file_header_comment("App/Inc/svc_event.h", "SOE 事件记录服务：RAM 环形队列缓存并通过平台回调持久化存储。")
apply_to_file("App/Inc/svc_event.h", inline_list=[
    ("void Event_Push(uint16_t type, uint16_t obj_id, uint8_t level, float value, float value2);", "写入一条事件到 RAM 环形日志并调用外部存储回调"),
    ("uint16_t Event_GetLatest(AppEvent_t *out, uint16_t max_count);", "读取最近 max_count 条事件（按从新到旧顺序排列），返回实际读取条数"),
])

file_header_comment("App/Inc/reg_map.h", "保持寄存器映射表接口：HMI 屏与北向 Modbus-TCP 共用同一套数据/命令映射。")

file_header_comment("App/Inc/comm_north.h", "北向 Modbus-TCP 通信服务：处理 TCP 字节流的半包、粘包与异常字节重同步。")
apply_to_file("App/Inc/comm_north.h", inline_list=[
    ("uint16_t North_ProcessTcpFrame(const uint8_t *frame, uint16_t len, uint8_t *out, uint16_t out_cap);", "解析单帧完整 Modbus-TCP 报文并生成响应帧；供 LwIP 以太网直接调用"),
])

file_header_comment("App/Inc/app_controller.h", "系统总控制器接口与上下文结构：整合探头、报警、风机、人员、语音和通信调度。")
apply_to_file("App/Inc/app_controller.h", inline_list=[
    ("void App_Init(const ParamStore_t *loaded_params);", "系统初始化：装载有效参数或默认参数、初始化各模块、启动开机安全吹扫"),
    ("void App_Task10ms(void);", "主控制周期任务（每 10 ms 调用一次），内部按 100 ms 节拍执行安全联动核心"),
    ("void App_OnSerialFrame(uint8_t port_idx, const uint8_t *data, uint16_t len);", "串口收帧统一入口：自动分发到探头总线、HMI 从站或北向 TCP 解析器"),
])

# ============================ App/Src source files ============================

file_header_comment("App/Src/app_platform.c", "平台回调表注册与获取：通过函数指针注入实现逻辑层与底层硬件隔离。")

file_header_comment("App/Src/svc_event.c", "SOE 事件环形缓冲实现：保证掉电重启后仍能从外部 Flash 追溯历史报警时间。")
apply_to_file("App/Src/svc_event.c", before_list=[
    ("void Event_Push(uint16_t type, uint16_t obj_id, uint8_t level, float value, float value2)", "/* 记录事件：先写入 RAM 环形队列（满则覆盖最旧记录），再调用平台持久化存储回调 */"),
    ("uint16_t Event_GetLatest(AppEvent_t *out, uint16_t max_count)", "/* 按从新到旧的顺序倒序拷贝最近的事件 */"),
])

file_header_comment("App/Src/app_param.c", "参数管理实现：出厂默认安全阈值、数值范围钳制与结构体 CRC32 校验。")
apply_to_file("App/Src/app_param.c", inline_list=[
    ("    p->c4f7n.th1 = 150.0f;", "参考厂商 TWA 限值设定一级预警值，最终须按 MSDS 与企业标准确认"),
    ("    p->o2.th1 = 19.5f;", "欠氧一级报警阈值 19.5%VOL（GB 8958 缺氧界定值）"),
    ("    p->o2.th2 = 18.0f;", "严重欠氧二级报警阈值 18.0%VOL"),
], before_list=[
    ("bool Param_ValidateAndClamp(ParamStore_t *p)", "/* 参数校验与钳制：返回原 CRC 是否有效，同时保证阈值关系合理（回差小于阈值等），\n * 防止损坏或误写的极端参数导致系统拒报。 */"),
    ("    p->c4f7n.rec = clamp_f(p->c4f7n.rec, 10.0f, p->c4f7n.th1 - 1.0f);", "强制恢复阈值小于报警阈值（高报回差保护）"),
    ("    p->o2.rec = clamp_f(p->o2.rec, p->o2.th1 + 0.1f, 21.0f);", "强制氧气恢复阈值高于报警阈值（低报回差保护）"),
])

file_header_comment("App/Src/app_util.c", "基础工具实现：CRC、字节环形队列、消抖滤波与中文读数转换。")
apply_to_file("App/Src/app_util.c", before_list=[
    ("uint16_t RingBuf_Push(RingBuf_t *rb, const uint8_t *data, uint16_t len)", "/* 环形缓冲写入：只写入空闲容量，空间不足时截断防止覆盖未读旧数据 */"),
    ("uint8_t debounce_update(DebounceState_t *d, uint8_t raw, uint32_t now_ms, uint32_t debounce_ms)", "/* 积分消抖：输入电平变化后持续稳定 debounce_ms 毫秒才更新输出状态 */"),
    ("float med_filter3(float *buf, uint8_t *cnt, uint8_t *idx, float new_val)", "/* 3 点中值滤波：前不足 3 个样本时直接输出原值，避免初始历史数组拉偏低浓度 */"),
    ("static void fmt4_cn(unsigned int x, bool need_lead_zero, char *out, unsigned int cap)", "/* 格式化 0~9999 的中文读法：处理千位/百位后的缺位补零及十位的“一十”读法 */"),
])

file_header_comment("App/Src/modbus_rtu.c", "Modbus 协议底层实现：RTU 帧编解码、03/06/10 功能码处理与 CRC 校验。")
apply_to_file("App/Src/modbus_rtu.c", inline_list=[
    ("#include <string.h>", "说明：本模块通过 regmap 访问共享寄存器映射，HMI 与北向复用同一处理器"),
], before_list=[
    ("int mb_parse_read03(const uint8_t *frame, uint16_t len, uint8_t expect_addr, uint16_t expected_byte_cnt, const uint8_t **payload_out)", "/* 严格解析探头 03 应答帧：依次校验最小长度、CRC16、站号、异常功能码(0x83)、功能码、字节数与总帧长 */"),
    ("    uint16_t regs[120];", "/* 局部栈数组最大 120 个寄存器（对应功能码 03 协议上限 125 内），零动态内存 */"),
])

file_header_comment("App/Src/comm_north.c", "北向 Modbus-TCP 通信实现：MBAP 头解析、流式缓冲重组与请求响应。")
apply_to_file("App/Src/comm_north.c", before_list=[
    ("uint16_t North_ProcessTcpFrame(const uint8_t *frame, uint16_t len, uint8_t *out, uint16_t out_cap)", "/* 处理单帧完整 Modbus-TCP 报文：拆 MBAP 头，调用共用 PDU 处理器后重新封装 MBAP 头返回 */"),
    ("void North_Feed(const uint8_t *data, uint16_t len)", "/* 流式喂入字节：从环形缓冲尝试提取完整 MBAP 帧。支持半包留待下次拼齐、多帧粘连一次拆完，\n * 遇到协议号非 0 或长度非法字节自动丢弃 1 字节进行重同步。 */"),
])

file_header_comment("App/Src/reg_map.c", "保持寄存器映射实现：探头数据块、系统状态字、风机状态块、控制命令与参数暂存区。")
apply_to_file("App/Src/reg_map.c", inline_list=[
    ("static uint16_t s_cmd_obj = 0u;", "控制命令关联对象号暂存（写 0x0200 命令前先写 0x0201 指定对象）"),
], before_list=[
    ("uint16_t regmap_read_single_internal(uint16_t addr)", "/* 读取单个保持寄存器：探头区每个探头占 8 个寄存器（两个 Float 占 4 个，其余为状态与通信状态） */"),
    ("    if (addr == 0x0200u) {", "/* 写 0x0200 执行控制命令：若处于报警保护状态，返回异常码 04 (MB_EX_DEVICE) 明确拒绝 */"),
    ("    if (addr == PARAM_COMMIT_REG) {", "/* 参数提交：必须写入特定魔法字 0x5A5A，防止触摸屏误触单步写导致阈值被改 */"),
])

file_header_comment("App/Src/svc_alarm.c", "核心报警判定算法：快慢双通道、故障保持锁存、超量程升级与恢复回差确认。")
apply_to_file("App/Src/svc_alarm.c", before_list=[
    ("    if (q == Q_FAULT || q == Q_WARMUP) {", "/* 安全红线 1：探头离线或预热时，只清零过程计时器，绝不自动清除已经锁存的报警！\n * 否则报警时探头断线会被误判成“浓度恢复正常”而停掉排风。 */"),
    ("    if (q == Q_OVER_RANGE || (dev_status & PST_OVER)) {", "/* 安全红线 2：超量程意味着气体浓度超出仪表上限（极高浓度），直接置一级+二级报警 */"),
    ("    if (sample_seq != cs->last_sample_seq) {", "/* 快通道（防大泄漏延迟）：只在收到“新样本”时检查原始值 val_raw。\n * 连续 2 个独立新样本超过快阈即报警：既不怕低通滤波慢，又能滤掉单个毛刺样本。 */"),
    ("    if (is_exceed(val_filtered, cfg->th1, is_low)) {", "/* 慢通道一级：对滤波后的值做 ton_s 时间累积确认，平稳防误报 */"),
    ("    if (cs->alm1 || cs->alm2) {", "/* 恢复判定：只有滤波值回到恢复阈值 rec 之外并持续 toff_s 秒，才解除锁存。二级同样保持到此完整恢复才退出（天然滞环）。 */"),
])

file_header_comment("App/Src/svc_person.c", "人员进出方向检测实现：双红外对射遮挡顺序判定与防重复锁存。")
apply_to_file("App/Src/svc_person.c", inline_list=[
    ("#define PS_LATCH     3u", "进出事件已触发后的锁存态：直到两束光都恢复通畅一段时间才回到空闲，保证一次进门只计一次"),
], before_list=[
    ("void Person_Update(uint32_t now_ms, uint8_t door_out_raw, uint8_t door_in_raw, uint8_t mmwave_raw)", "/* 状态机原理：门外光束先遮挡、随后门内光束被遮挡 -> 判定进入；反之为离开。\n * 若遮挡一路后两路都断开且超时未形成另一束遮挡 -> 视为在门口路过未进屋，取消计数。 */"),
])

file_header_comment("App/Src/svc_voice.c", "语音播报队列与抢占调度实现。")
apply_to_file("App/Src/svc_voice.c", before_list=[
    ("    /* Coalesce same category so a burst of events never floods the TTS */", "/* 同类合并：同类消息（如周期性报警提示）只保留队列里最新的一条，防止报警循环把队列塞满普通提示 */"),
    ("    /* Preemption: if a strictly higher priority message arrives while speaking, stop current speech */", "/* 高优先级抢占：当前正在播放语音时若收到优先级数值更小（级别更高）的消息，先发送停止命令，\n * 留出 180ms 冷却时间让芯片停止音频输出后再播放新内容 */"),
])

file_header_comment("App/Src/svc_fan.c", "风机联动控制实现：档位解码、最小运行小时轮值预通风、接触器反馈超时校验。")
apply_to_file("App/Src/svc_fan.c", before_list=[
    ("static void compute_rotation_mask(uint8_t want)", "/* 轮值计算：挑出累计运行分钟数最少的 N 台风机执行日常预通风，均衡磨损延长寿命。\n * 掩码在一次预通风过程中保持不变，避免中途频繁切换风机。 */"),
    ("        if (f->cmd_on && f->auto_pos && !f->km_run_fb) {", "/* 启动失败判定（fault_type=1）：仅在自动位且命令启动时检查。\n * 手动档下主控命令被 SA 开关物理隔断属于正常，不能误判为接触器坏了。 */"),
    ("        if (!f->cmd_on && f->km_run_fb && f->auto_pos && !f->fr_fault) {", "/* 非指令运行（fault_type=2）：自动位下主控未发启动命令但风机在转且持续超 15s，\n * 可能为接触器粘连或硬线 KA_FS 故障安全回路动作，给出提示 */"),
])

file_header_comment("App/Src/svc_probe.c", "探头非阻塞轮询与数据处理实现：多总线并行调度、离线降频重试与滤波补偿。")
apply_to_file("App/Src/svc_probe.c", before_list=[
    ("static int select_next_probe(uint8_t bus_idx, uint32_t now_ms)", "/* 轮询节点选择：轮转公平选择到期探头。在线探头间隔 450ms，离线探头间隔 3000ms（降频重试），\n * 这样个别探头断线后其超时时间不会频繁占用总线，同总线其他探头刷新依然保持亚秒级。 */"),
    ("static void mark_poll_failure(ProbeCh_t *p)", "/* 记录一次轮询失败：达到连续失败次数后置离线故障质量位、锁存离线已报标志并发一次 SOE */"),
    ("    if (status & PST_WARMUP)", "/* 数据质量分级：预热中和超量程均视为非普通有效态，其中超量程由报警层直接升级为二级 */"),
    ("    if (ret < 0) {", "/* 坏帧（CRC错/非本机地址/长度不符）不释放总线占用，继续等正确应答直到 150ms 超时，防止噪声干扰引起连续发帧碰撞 */"),
])

file_header_comment("App/Src/app_controller.c", "系统总控制器核心：报警状态机、排风联锁矩阵、语音播报调度、参数两步提交与标定状态机。")
apply_to_file("App/Src/app_controller.c", inline_list=[
    ("#define DO_I_KA_FS         3u", "DO4：KA_FS 故障安全继电器允许信号（1=吸合 KA_FS 不强制排风，0=释放 KA_FS 硬线强制排风）"),
], before_list=[
    ("static uint8_t is_protected_vent_active(void)", "/* 判断是否存在“受保护的安全排风”（浓度报警、吹扫、上电自检吹扫、探头故障安全排风）。\n * 注意：不包含 remote_vent_on，否则远程启动后会被当成受保护状态导致永远无法远程停止（自锁死）。 */"),
    ("void App_Init(const ParamStore_t *loaded_params)", "/* 系统初始化：优先用 Flash 里 CRC 正确的参数，失败用默认值；上电默认进入一段安全吹扫，\n * 在摸清现场气体环境前先排风（Fail-safe 思路）。 */"),
    ("static void build_entry_text(char *buf, unsigned int cap, uint8_t open_fan)", "/* 生成人员进入播报文案：取全部有效探头的“最大 C4F7N 浓度”和“最低 O2 浓度”作为室内最不利安全指标。 */"),
    ("void Ctrl_StageParamWrite(uint16_t reg, uint16_t value)", "/* 参数暂存写入：只写入 pending_params 暂存区并做单项范围检查，不立即影响现场运行，必须提交后才生效。 */"),
    ("uint8_t Ctrl_CommitParams(void)", "/* 参数提交：做交叉阈值关系校验（防止用户把恢复值改得比报警值还高），通过后写入内部 Flash 双备份并记审计事件 */"),
    ("    switch (cmd) {", "/* 远程/面板命令执行：\n * 远程启动排风永远允许（安全方向）；远程停止在报警/吹扫/故障排风时拒绝执行；\n * 消音只清语音与本地蜂鸣器，绝不断声光报警灯输出和风机 */"),
    ("static void calibration_step(uint32_t now)", "/* 非阻塞三步标定状态机：1 发解锁密码 -> 2 写标气浓度值 -> 3 发零点/跨度标定命令。\n * 每一步都先判断探头总线是否空闲（!Probe_AnyBusBusy），避免与正常轮询帧在 485 半双工总线上撞车。 */"),
    ("static void control_step_100ms(uint32_t now)", "/* 安全控制核心步进（固定 100ms 执行一次）：包含通道扫描、状态机迁移、风机联锁、输出驱动与语音节流 */"),
    ("    /* 3. System state transitions (strictly alarm-first) */", "/* 系统状态迁移优先级：二级报警 > 一级报警 > 报警恢复后吹扫 > 人员进入预通风 > 正常待机。\n * 报警优先于一切普通通风，且状态迁移只改变请求，安全输出在步骤 6 统一执行。 */"),
    ("    /* 6. Drive discrete safety outputs */", "/* 驱动安全输出：\n * - 声光报警灯（DO1/DO2）与总泄漏干接点（DO9）只看是否处于报警状态，消音不影响它们；\n * - KA_FS 输出（DO4）：平时吸合（1）允许不排风，需强制排风时断开（0），KA_FS 失电后其外部常闭触点闭合强启风机。 */"),
    ("void App_Task10ms(void)", "/* 10ms 周期任务：喂看门狗、处理面板消音/复位按钮、驱动探头轮询、人员感应、风机输入更新、\n * 标定步进、语音队列调度，并按 100ms 累加触发一次安全联锁核心 */"),
    ("void App_OnSerialFrame(uint8_t port_idx, const uint8_t *data, uint16_t len)", "/* 串口接收帧统一分发：0~2 交给探头采集器；3 (UART4) 作为 Modbus-RTU 从站（站号1）回复 HMI 屏；\n * 4 (UART5) 作为 Modbus-TCP 服务器处理上位机请求 */"),
])
