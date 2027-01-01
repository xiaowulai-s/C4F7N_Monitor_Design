/**
 * 文件名称：app_controller.h
 * 功能说明：系统总控制器接口与上下文结构：整合探头、报警、风机、人员、语音和通信调度。
 * 所属项目：电力行业全氟异丁腈（C4F7N）泄漏报警监控系统 - 主控制机固件
 * 编码说明：本文件采用 GBK (ANSI 936) 编码保存。在 Keil 中可直接编辑保存；
 *           若用 VS Code 编辑，请按 GB2312/GBK 打开并保存，切勿另存为 UTF-8。
 */
#ifndef APP_CONTROLLER_H
#define APP_CONTROLLER_H

#include "app_types.h"

/* System status word bit definitions (exposed over Modbus 0x0100) */
#define ST_L1_ALARM         (1u << 0)
#define ST_L2_ALARM         (1u << 1)
#define ST_FAULT            (1u << 2)
#define ST_PRE_VENT         (1u << 3)
#define ST_BLOWDOWN         (1u << 4)
#define ST_PERSON_PRESENT   (1u << 5)
#define ST_POWER_LOSS       (1u << 6)   /* optional UPS/AC-loss input DI25 if wired */
#define ST_UPS_LOW          (1u << 7)   /* reserved */
#define ST_MAINT_LOCK       (1u << 8)
#define ST_ESTOP            (1u << 9)
#define ST_PROBE_OFFLINE    (1u << 10)
#define ST_FAN_NOT_AUTO     (1u << 11)
#define ST_REMOTE_VENT      (1u << 12)
#define ST_MUTED            (1u << 13)
#define ST_VOICE_PLAYING    (1u << 14)
#define ST_CAL_DUE          (1u << 15)

/* Remote / HMI control command codes (write to register 0x0200) */
#define CTRL_CMD_FAN_START      1u   /* obj_id 0 = all fans, 1..4 = specific group -> sets remote_vent_on (safe direction) */
#define CTRL_CMD_FAN_STOP       2u   /* allowed only when no alarm / no safety ventilation is active */
#define CTRL_CMD_MUTE           3u   /* mute repeating voice & local buzzer; alarm lights and fans remain ON */
#define CTRL_CMD_PERSON_CLR     4u   /* reset personnel count to 0 */
#define CTRL_CMD_UNMUTE_RESET   5u   /* clear mute flag (does NOT clear gas thresholds or active trips) */

/* Param staging register map offsets (0x0300 + idx) */
#define PARAM_STAGE_BASE        0x0300u
#define PARAM_STAGE_COUNT       19u
#define PARAM_COMMIT_REG        0x031Fu
#define PARAM_COMMIT_MAGIC     0x5A5Au

/* Command status readback (register 0x0203) */
#define CMD_RES_OK              1u
#define CMD_RES_REJECTED_SAFE   2u
#define CMD_RES_BAD_ARG         3u

typedef struct {
    SysState_t     sys_state;
    ParamStore_t   params;
    ParamStore_t   pending_params;
    uint8_t        pending_dirty;

    ChannelAlarm_t ch_alarm[MAX_PROBES][2]; /* [i][0] = C4F7N, [i][1] = O2 */
    uint32_t       poweron_force_until_ms;
    uint32_t       prevent_until_ms;
    uint32_t       blowdown_until_ms;
    uint32_t       last_enter_voice_ms;
    uint32_t       last_l1_voice_ms;
    uint32_t       last_l2_voice_ms;
    uint32_t       last_fan_warn_ms;
    uint32_t       last_fault_voice_ms;
    uint32_t       last_100ms_ms;
    uint32_t       last_sa_event_ms;

    uint8_t        remote_vent_on;
    uint8_t        voice_muted;
    uint8_t        fan_not_auto_warn;
    uint8_t        maint_lock;
    uint8_t        prev_maint_lock;
    uint8_t        prev_estop;
    uint8_t        prev_any_l1;
    uint8_t        prev_any_l2;
    uint8_t        prev_prevent_state;
    uint16_t       sys_status_word;
    uint16_t       alarm_bitmap;
    uint16_t       fault_bitmap;
    uint8_t        last_cmd_result;

    /* Non-blocking calibration sequencer */
    uint8_t        cal_state;      /* 0 idle, 1 wait unlock, 2 wait gas value, 3 wait cmd, 4 hold cooldown */
    uint8_t        cal_probe_idx;
    uint16_t       cal_gas_val;
    uint16_t       cal_cmd;
    uint32_t       cal_next_ms;
} AppController_t;

AppController_t *Ctrl_Get(void);
void App_Init(const ParamStore_t *loaded_params);  /* 系统初始化：装载有效参数或默认参数、初始化各模块、启动开机安全吹扫 */
void App_Task10ms(void);                          /* 主控制周期任务（每 10 ms 调用一次），内部按 100 ms 节拍执行安全联动核心 */
void App_OnSerialFrame(uint8_t port_idx, const uint8_t *data, uint16_t len);  /* 串口收帧统一入口：自动分发到探头总线、HMI 从站或北向 TCP 解析器 */

/* Services called by register map (shared by HMI RTU and North TCP) */
uint8_t Ctrl_RemoteCommand(uint16_t cmd, uint16_t obj_id);
void    Ctrl_StageParamWrite(uint16_t reg, uint16_t value);
uint16_t Ctrl_StageParamRead(uint16_t reg);
uint8_t Ctrl_CommitParams(void);
void    Ctrl_GetParamsAsRegs(uint16_t *out19);
uint8_t Ctrl_RequestCalib(uint16_t probe_index, uint16_t mode, uint16_t gas_ppm);

/* Register map can address calibration command registers via regmap; bind these addresses:
 * 0x0204 = probe index (0..15), 0x0205 = span gas ppm, 0x0206 = mode (1 zero, 2 span) */

/* Helpful safety predicates for UI/register map */
uint8_t Ctrl_IsSafetyVentActive(void);
uint8_t Ctrl_IsAnyAlarm(void);

#endif /* APP_CONTROLLER_H */
