/**
 * 文件名称：app_types.h
 * 功能说明：全局数据类型、结构体、枚举与状态位定义。
 * 所属项目：电力行业全氟异丁腈（C4F7N）泄漏报警监控系统 - 主控制机固件
 * 编码说明：本文件采用 GBK (ANSI 936) 编码保存。在 Keil 中可直接编辑保存；
 *           若用 VS Code 编辑，请按 GB2312/GBK 打开并保存，切勿另存为 UTF-8。
 */
#ifndef APP_TYPES_H
#define APP_TYPES_H

#include <stdint.h>
#include <stdbool.h>
#include "app_config.h"

#ifdef __cplusplus
extern "C" {
#endif

/* Probe status bits reported by probe firmware (register 0x0004) */
#define PST_FAULT                  0x0001u        /* 探头自检故障位（寄存器 0x0004 状态字 bit0） */
#define PST_ALARM                  0x0002u        /* 探头本地报警指示位（bit1） */
#define PST_WARMUP                 0x0004u        /* 传感器预热中标志位（bit2），预热数据仅供参考 */
#define PST_OVER                   0x0008u        /* 超量程标志位（bit3），视为极高浓度危险 */
#define PST_CAL_DUE                0x0010u        /* 标定到期提醒位（bit4） */
#define PST_LIFE_LOW               0x0020u
#define PST_HUMID                  0x0040u

typedef enum {
    Q_VALID = 0,                                  /* 测量数据有效，可用于浓度报警判定 */
    Q_WARMUP,                                     /* 传感器预热中，只显示数值不参与报警，并保持原报警状态 */
    Q_FAULT,                                      /* 探头离线或自检故障，浓度无效，走故障安全排风逻辑 */
    Q_OVER_RANGE                                  /* 测量超量程，直接按二级严重报警处理 */
} DataQuality_t;

/* Limit configuration; is_low_alarm: 1 = trip when value <= threshold, 0 = trip when value >= threshold */
/* ---- 以下为通用报警限值结构体（高报/低报通用，靠 is_low_alarm 区分方向） ---- */
typedef struct {
    float    th1;
    float    th2;
    float    rec;
    uint16_t ton_s;
    uint16_t toff_s;
    uint8_t  is_low_alarm;
    uint8_t  reserved;
} LimitCfg_t;

typedef struct {
    uint32_t     magic;
    uint32_t     version;
    uint32_t     seq;
    LimitCfg_t   c4f7n;                  /* gas C4F7N high limit */
    LimitCfg_t   o2;                     /* O2 low limit */
    uint16_t     prevent_min_run_s;      /* minimum pre-ventilation run time after entry */
    uint16_t     blowdown_s;             /* post-alarm purge run time */
    uint16_t     poweron_vent_s;         /* initial power-on purge time */
    uint16_t     enter_voice_gap_s;      /* anti-repeat interval for entry voice */
    uint16_t     fan_feedback_timeout_s; /* KM run feedback timeout */
    uint16_t     prevent_fan_count;      /* how many fans run during normal pre-ventilation */
    uint8_t      auto_vent_on_probe_fault;
    uint8_t      use_mmwave_to_stop;     /* 1 = also require mmWave "no person" to stop pre-vent */
    uint8_t      enable_door_lock_l2;    /* 1 = DO11 access control linkage on L2 alarm */
    uint8_t      float_word_swap;        /* Modbus float order: 0 = ABCD, 1 = CDAB */
    uint32_t     crc32;
} ParamStore_t;

typedef struct {
    uint8_t       enabled;
    uint8_t       bus_idx;               /* 0..2 */
    uint8_t       addr;                  /* Modbus slave address */
    uint8_t       kind;                  /* 0 = C4F7N + O2 composite */
    float         raw_ppm;
    float         ppm;                   /* filtered */
    float         raw_o2;
    float         o2;                    /* filtered */
    float         med_buf[5];
    uint8_t       med_cnt;
    uint8_t       med_idx;
    uint8_t       filt_init;
    uint16_t      dev_status;
    float         temp_c;
    DataQuality_t quality;
    uint8_t       poll_err_cnt;
    uint8_t       offline_reported;
    uint8_t       cal_due;
    uint32_t      last_ok_ms;
    uint32_t      last_poll_ms;
    uint32_t      sample_seq;     /* increments on every accepted new sample from probe */
} ProbeCh_t;

typedef struct {
    bool     alm1;
    bool     alm2;
    uint32_t ton1_ms;
    uint32_t ton2_ms;
    uint32_t toff_ms;
    uint8_t  fast_cnt;
    uint32_t last_sample_seq;     /* last sample sequence counted by fast path */
} ChannelAlarm_t;

typedef enum {
    SYS_NORMAL = 0,                               /* 正常运行态（无报警、无预通风） */
    SYS_PRE_VENT = 1,                             /* 预通风态（人员进入或开机自检等非事故原因排风） */
    SYS_BLOWDOWN = 2,   /* also used for initial power-on safety ventilation */
    SYS_ALARM_L1 = 3,                             /* 一级气体/缺氧报警态 */
    SYS_ALARM_L2 = 4                              /* 二级严重报警态 */
} SysState_t;

typedef enum {
    FAN_STOP = 0,                                 /* 风机未命令运行 */
    FAN_PREVENT = 1,                              /* 预通风运行模式 */
    FAN_FORCE = 2,                                /* 事故强制排风模式（全投） */
    FAN_MANUAL_RUN = 3,                           /* 现场手动档启动运行中 */
    FAN_FAULT = 4                                 /* 风机故障态（如热继动作） */
} FanRunMode_t;

typedef struct {
    uint8_t      auto_pos;
    uint8_t      man_pos;
    uint8_t      stop_pos;
    uint8_t      sa_fault;
    uint8_t      cmd_on;
    uint8_t      km_run_fb;
    uint8_t      fr_fault;
    uint8_t      fault_type;   /* 0 none, 1 start-no-feedback, 2 stop-failed/stuck */
    FanRunMode_t mode;
    uint32_t     cmd_change_ms;
    uint32_t     run_min_acc;
    uint32_t     last_min_tick_ms;
} FanGroup_t;

typedef enum {
    EVT_POWER_ON = 1,
    EVT_ALARM_L1_ON,
    EVT_ALARM_L2_ON,
    EVT_ALARM_CLEAR,
    EVT_PREVENT_ON,
    EVT_PREVENT_OFF,
    EVT_BLOWDOWN_ON,
    EVT_PERSON_ENTER,
    EVT_PERSON_LEAVE,
    EVT_PROBE_OFFLINE,
    EVT_PROBE_ONLINE,
    EVT_FAN_CMD_ON,
    EVT_FAN_CMD_OFF,
    EVT_FAN_START_FAIL,
    EVT_SA_NOT_AUTO,
    EVT_PARAM_CHANGED,
    EVT_MAINT_LOCK_ON,
    EVT_MAINT_LOCK_OFF,
    EVT_ESTOP_ON,
    EVT_CALIBRATION
} EvtType_t;

typedef struct {
    uint32_t tick_ms;
    uint16_t type;
    uint16_t obj_id;
    uint8_t  level;    /* 0 info, 1 warning/fault, 2 alarm */
    uint8_t  rsv;
    float    value;
    float    value2;
} AppEvent_t;

/* Voice item */
typedef struct {
    uint8_t  used;
    uint8_t  prio;
    uint8_t  category;
    uint8_t  repeat_left;
    uint32_t first_submit_ms;
    char     text[VOICE_TEXT_MAX];
} VoiceItem_t;

#ifdef __cplusplus
}
#endif
#endif /* APP_TYPES_H */
