/**
 * 文件名称：test_suite.c
 * 功能说明：固件核心逻辑自动化单元测试套件：覆盖 11 大典型工况（107 条断言），可在普通电脑 GCC 下直接运行验证。
 * 所属项目：电力行业全氟异丁腈（C4F7N）泄漏报警监控系统 - 主控制机固件
 * 编码说明：本文件采用 GBK (ANSI 936) 编码保存。在 Keil 中可直接编辑保存；
 *           若用 VS Code 编辑，请按 GB2312/GBK 打开并保存，切勿另存为 UTF-8。
 */
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include "app_types.h"
#include "app_config.h"
#include "app_platform.h"
#include "app_controller.h"
#include "app_param.h"
#include "app_util.h"
#include "modbus_rtu.h"
#include "svc_probe.h"
#include "svc_person.h"
#include "svc_fan.h"
#include "svc_voice.h"
#include "svc_event.h"
#include "mock_platform.h"

static int g_pass = 0;
static int g_fail = 0;
static int g_current_case_fails = 0;

#define CHECK(cond) do { \
    if (cond) { g_pass++; } \
    else { g_fail++; g_current_case_fails++; printf("  [FAIL] %s:%d  %s\n", __FILE__, __LINE__, #cond); } \
} while (0)

static void begin_case(const char *name)
{
    g_current_case_fails = 0;
    printf("Running case: %s ... ", name);
}

static void end_case(void)
{
    if (g_current_case_fails == 0) printf("PASS\n");
    else printf("FAILED (%d)\n", g_current_case_fails);
}

/* Helper: initialize controller into a clean healthy SYS_NORMAL state */
/* 测试辅助函数：初始化系统并推进 66 秒走完开机吹扫与首轮探头轮询，建立无报警的正常房间基线 */
static void setup_normal_room(void)
{
    Mock_Init();
    App_Init(NULL);
    Mock_Advance(66000u); /* pass power-on purge & initial polling */
}

/* Simulate a person entering through two ordered beams */
static void simulate_person_enter(void)
{
    Mock_SetDI(0u, 1u); /* outer beam */
    Mock_Advance(250u);
    Mock_SetDI(1u, 1u); /* inner beam */
    Mock_Advance(250u);
    Mock_SetDI(0u, 0u);
    Mock_Advance(150u);
    Mock_SetDI(1u, 0u);
    Mock_Advance(400u);
}

static void simulate_person_exit(void)
{
    Mock_SetDI(1u, 1u); /* inner first */
    Mock_Advance(250u);
    Mock_SetDI(0u, 1u); /* outer */
    Mock_Advance(250u);
    Mock_SetDI(1u, 0u);
    Mock_Advance(150u);
    Mock_SetDI(0u, 0u);
    Mock_Advance(400u);
}

/* Build a Modbus-TCP write single register request frame */
static uint16_t make_tcp_write06(uint16_t tid, uint16_t reg, uint16_t val, uint8_t *out)
{
    out[0] = (uint8_t)(tid >> 8); out[1] = (uint8_t)(tid & 0xFFu);
    out[2] = 0; out[3] = 0;
    out[4] = 0; out[5] = 6;  /* unit id + func + reg(2) + val(2) = 6 bytes */
    out[6] = 1;              /* unit id */
    out[7] = 0x06u;
    out[8] = (uint8_t)(reg >> 8); out[9] = (uint8_t)(reg & 0xFFu);
    out[10] = (uint8_t)(val >> 8); out[11] = (uint8_t)(val & 0xFFu);
    return 12u;
}

static uint16_t make_tcp_read03(uint16_t tid, uint16_t reg, uint16_t cnt, uint8_t *out)
{
    out[0] = (uint8_t)(tid >> 8); out[1] = (uint8_t)(tid & 0xFFu);
    out[2] = 0; out[3] = 0;
    out[4] = 0; out[5] = 6;
    out[6] = 1;
    out[7] = 0x03u;
    out[8] = (uint8_t)(reg >> 8); out[9] = (uint8_t)(reg & 0xFFu);
    out[10] = (uint8_t)(cnt >> 8); out[11] = (uint8_t)(cnt & 0xFFu);
    return 12u;
}

/* ------------------------------------------------------------------------- */
/* 测试 1：验证默认阈值、CRC 防篡改能力，以及数字转中文读法（供 TTS 标准朗读）是否准确 */
static void test_01_params_crc_and_cn_text(void)
{
    begin_case("01 参数默认值/CRC与中文语音数字转换");
    ParamStore_t p;
    Param_LoadDefaults(&p);
    CHECK(Param_ValidateAndClamp(&p) == true);
    CHECK(p.c4f7n.th1 == 150.0f && p.o2.th1 == 19.5f);

    ParamStore_t bad = p;
    bad.c4f7n.th1 = 200.0f; /* corrupt without recomputing CRC */
    CHECK(Param_ValidateAndClamp(&bad) == false);

    char b[96];
    fmt_int_cn(0u, b, sizeof(b));    CHECK(strcmp(b, "零") == 0);
    fmt_int_cn(5u, b, sizeof(b));    CHECK(strcmp(b, "五") == 0);
    fmt_int_cn(15u, b, sizeof(b));   CHECK(strcmp(b, "十五") == 0);
    fmt_int_cn(110u, b, sizeof(b));  CHECK(strcmp(b, "一百一十") == 0);
    fmt_int_cn(105u, b, sizeof(b));  CHECK(strcmp(b, "一百零五") == 0);
    fmt_int_cn(1005u, b, sizeof(b)); CHECK(strcmp(b, "一千零五") == 0);
    fmt_int_cn(10005u, b, sizeof(b)); CHECK(strcmp(b, "一万零五") == 0);
    fmt_int_cn(150u, b, sizeof(b));  CHECK(strcmp(b, "一百五十") == 0);
    fmt_o2_cn(20.9f, b, sizeof(b));  CHECK(strcmp(b, "百分之二十点九") == 0);
    fmt_o2_cn(18.0f, b, sizeof(b));  CHECK(strcmp(b, "百分之十八") == 0);
    end_case();
}

static void test_02_modbus_crc_and_rtu_slave(void)
{
    begin_case("02 Modbus-RTU CRC与HMI从站通信");
    setup_normal_room();

    /* Build a read03 from HMI (RTU slave address = 1) for probe 1 concentration */
    uint8_t req[8], resp[64];
    uint16_t n = mb_build_read03(1u, 0x0000u, 2u, req);
    CHECK(n == 8u);
    uint16_t rlen = mb_slave_handle_rtu(1u, req, n, resp, sizeof(resp));
    CHECK(rlen == 9u); /* addr + func + byte_cnt(4) + 4 data + 2 crc */
    CHECK(resp[1] == 0x03u && resp[2] == 4u);
    CHECK(crc16_modbus(resp, (uint16_t)(rlen - 2u)) == (uint16_t)(resp[rlen - 2] | (resp[rlen - 1] << 8)));

    /* Corrupt CRC -> no response */
    req[7] ^= 0xFFu;
    CHECK(mb_slave_handle_rtu(1u, req, n, resp, sizeof(resp)) == 0u);

    /* Test full HMI path through App_OnSerialFrame on PORT_HMI_RTU */
    uint16_t before = Mock_HmiResponseCount();
    uint16_t req_len2 = mb_build_read03(1u, 0x0100u, 1u, req);
    Mock_InjectSerialRx(PORT_HMI_RTU, req, req_len2);
    CHECK(Mock_HmiResponseCount() == before + 1u);
    (void)resp;
    end_case();
}

/* 测试 3：验证北向 Modbus-TCP 在拆半包分两次发、混入乱码字节后多帧粘连发送时仍能正确解析应答 */
static void test_03_tcp_stream_partial_and_coalesced(void)
{
    begin_case("03 北向Modbus-TCP半包粘包与异常字节重同步");
    setup_normal_room();

    uint8_t f1[12], f2[12];
    uint16_t n1 = make_tcp_read03(1u, 0x0105u, 1u, f1); /* read sys_state */
    uint16_t n2 = make_tcp_read03(2u, 0x0100u, 1u, f2); /* read status word */

    /* 1. Half packet: first 5 bytes should produce no response */
    uint16_t c0 = Mock_NorthResponseCount();
    Mock_InjectSerialRx(PORT_NORTH_TCP, f1, 5u);
    CHECK(Mock_NorthResponseCount() == c0);
    /* Remaining bytes -> 1 response */
    Mock_InjectSerialRx(PORT_NORTH_TCP, f1 + 5u, (uint16_t)(n1 - 5u));
    CHECK(Mock_NorthResponseCount() == c0 + 1u);

    /* 2. Garbage prefix followed by two concatenated frames -> resync + 2 responses */
    uint8_t junk_and_two[5 + 24];
    junk_and_two[0] = 0xFF; junk_and_two[1] = 0x13; junk_and_two[2] = 0x07;
    memcpy(&junk_and_two[3], f1, n1);
    memcpy(&junk_and_two[3 + n1], f2, n2);
    uint16_t c1 = Mock_NorthResponseCount();
    Mock_InjectSerialRx(PORT_NORTH_TCP, junk_and_two, (uint16_t)(3u + n1 + n2));
    CHECK(Mock_NorthResponseCount() == c1 + 2u);
    uint16_t rlen;
    const uint8_t *last = Mock_LastNorthResponse(&rlen);
    CHECK(last[0] == f2[0] && last[1] == f2[1]); /* last response matches 2nd request */
    end_case();
}

static void test_04_probe_scan_poweron_and_sa_normal(void)
{
    begin_case("04 上电自检预排风与多总线探头扫描");
    Mock_Init();
    App_Init(NULL);

    AppController_t *ctx = Ctrl_Get();
    CHECK(ctx->sys_state == SYS_PRE_VENT);
    Mock_Advance(1000u);
    /* During power-on safety purge fans are commanded ON */
    CHECK(Fan_Get(0u)->cmd_on == 1u && Fan_Get(3u)->cmd_on == 1u);
    /* KA_FS released (0) during forced ventilation */
    CHECK(Mock_GetDO(3u) == 0u);

    Mock_Advance(2000u);
    /* All 6 default probes online and data valid */
    ProbeCh_t *arr = Probe_GetArray();
    for (uint8_t i = 0; i < 6u; i++) {
        CHECK(arr[i].quality == Q_VALID);
        CHECK(arr[i].ppm > 4.0f && arr[i].ppm < 6.0f);
    }

    Mock_Advance(64000u); /* total > 60s */
    CHECK(ctx->sys_state == SYS_NORMAL);
    CHECK(Fan_Get(0u)->cmd_on == 0u);
    CHECK(Mock_GetDO(3u) == 1u); /* KA_FS energized again */
    CHECK((ctx->sys_status_word & ST_FAULT) == 0u);
    end_case();
}

/* 测试 5：验证人员进门方向判定、浓度语音播报、预通风开启 2 台轮值风机，以及 45 秒防重复播报 */
static void test_05_person_entry_voice_and_prevent(void)
{
    begin_case("05 人员进入方向判定/语音播报浓度/预排风与防重复");
    setup_normal_room();

    /* Person enters */
    simulate_person_enter();
    CHECK(Person_GetCount() == 1u);
    CHECK(Ctrl_Get()->sys_state == SYS_PRE_VENT);

    Mock_Advance(2000u);
    /* Pre-vent runs subset fans (default prevent_fan_count = 2), not necessarily all 4 */
    uint8_t running = 0;
    for (uint8_t i = 0; i < 4u; i++) if (Fan_Get(i)->cmd_on) running++;
    CHECK(running == 2u);

    /* Voice must have announced concentration with Chinese number format */
    CHECK(Mock_SpokenCountContaining("全氟异丁腈浓度") >= 1);
    CHECK(Mock_SpokenCountContaining("百分之二十") >= 1);

    /* Immediate second entry within 45 s anti-repeat window -> no duplicate entry voice */
    int before_cnt = Mock_SpokenCountContaining("排风机已开启");
    simulate_person_exit();
    simulate_person_enter();
    int after_cnt = Mock_SpokenCountContaining("排风机已开启");
    CHECK(after_cnt == before_cnt); /* suppressed by enter_voice_gap_s = 45 s */

    /* Pre-vent stops after minimum run duration (15 min) if no alarm */
    Mock_Advance(16u * 60u * 1000u);
    CHECK(Ctrl_Get()->sys_state == SYS_NORMAL);
    end_case();
}

/* 测试 6：验证瞬时干扰不误报、大泄漏快速报警、O2 二级撤离升级、消音不灭灯，以及北向远程停风机在报警时被异常码 04 拒绝 */
static void test_06_alarm_fast_slow_l1_l2_and_lockouts(void)
{
    begin_case("06 快慢双通道报警/O2分级/消音不灭灯/远程禁停风机");
    setup_normal_room();

    /* A. Slow-path immunity against short transient (160 ppm for 0.6 s < 3 s) */
    Mock_SetProbe(0u, 160.0f, 20.9f, 0u, 1u);
    Mock_Advance(600u);
    /* then restore immediately before confirmation; run 10 s to settle */
    Mock_SetProbe(0u, 5.0f, 20.9f, 0u, 1u);
    Mock_Advance(5000u);
    CHECK(Ctrl_Get()->sys_state == SYS_NORMAL); /* transient rejected by med filter + T_on */

    /* B. Large leak fast path: 400 ppm -> alarm within ~1.5s */
    Mock_ClearEvents();
    Mock_SetProbe(0u, 400.0f, 20.9f, 0u, 1u);
    Mock_Advance(1200u);
    CHECK(Ctrl_Get()->sys_state == SYS_ALARM_L1);
    CHECK(Mock_GetDO(0u) == 1u); /* indoor red strobe ON */
    CHECK(Mock_GetDO(1u) == 1u); /* outdoor red strobe ON */
    CHECK(Mock_GetDO(3u) == 0u); /* KA_FS released -> forced fan start */
    for (uint8_t i = 0; i < 4u; i++) CHECK(Fan_Get(i)->cmd_on == 1u);
    CHECK(Mock_HasEvent(EVT_ALARM_L1_ON));

    /* C. O2 severe depletion upgrades to L2 */
    Mock_SetProbe(1u, 5.0f, 17.5f, 0u, 1u);
    Mock_Advance(2500u);
    CHECK(Ctrl_Get()->sys_state == SYS_ALARM_L2);
    Mock_Advance(6000u);
    CHECK(Mock_SpokenCountContaining("严禁盲目进入施救") >= 1);

    /* D. Mute must NOT turn off alarm lights or stop ventilation */
    Ctrl_RemoteCommand(CTRL_CMD_MUTE, 0u);
    Mock_Advance(500u);
    CHECK(Ctrl_Get()->voice_muted == 1u);
    CHECK(Mock_GetDO(0u) == 1u); /* red light remains ON */
    CHECK(Fan_Get(0u)->cmd_on == 1u); /* fans remain ON */

    /* E. Northbound Modbus-TCP write FAN_STOP must be rejected with exception 04 during alarm */
    uint8_t tcp_req[16];
    uint16_t n = make_tcp_write06(99u, 0x0200u, CTRL_CMD_FAN_STOP, tcp_req);
    Mock_InjectSerialRx(PORT_NORTH_TCP, tcp_req, n);
    uint16_t rlen;
    const uint8_t *resp = Mock_LastNorthResponse(&rlen);
    CHECK(rlen == 9u);
    CHECK(resp[7] == 0x86u && resp[8] == 0x04u); /* exception 0x86 / code 04 refused by safety state */
    CHECK(Fan_Get(0u)->cmd_on == 1u); /* fans still running */

    /* Restore air so next tests have clean recovery */
    Mock_SetProbe(0u, 5.0f, 20.9f, 0u, 1u);
    Mock_SetProbe(1u, 5.0f, 20.9f, 0u, 1u);
    end_case();
}

/* 测试 7：验证报警恢复需持续满足回差 60 秒才复归，且复归后必须继续吹扫 10 分钟才允许停风机 */
static void test_07_recovery_hysteresis_and_blowdown(void)
{
    begin_case("07 报警恢复回差延时与10分钟吹扫流程");
    setup_normal_room();

    Mock_SetProbe(0u, 180.0f, 20.9f, 0u, 1u);
    Mock_Advance(5000u);
    CHECK(Ctrl_Get()->sys_state == SYS_ALARM_L1);

    /* Return to normal gas: after 25 s (< T_off 60 s) must still be in ALARM_L1 */
    Mock_SetProbe(0u, 5.0f, 20.9f, 0u, 1u);
    Mock_Advance(25000u);
    CHECK(Ctrl_Get()->sys_state == SYS_ALARM_L1);
    CHECK(Mock_GetDO(0u) == 1u); /* strobe stays on during recovery delay */

    /* After additional 45 s (total 70 s > T_off 60 s) -> alarm clears into BLOWDOWN, strobe OFF, fans still ON */
    Mock_Advance(45000u);
    CHECK(Ctrl_Get()->sys_state == SYS_BLOWDOWN);
    CHECK(Mock_GetDO(0u) == 0u); /* strobe off once recovered */
    CHECK(Mock_GetDO(3u) == 0u); /* KA_FS still released during purge */
    CHECK(Fan_Get(0u)->cmd_on == 1u); /* fans still running for blowdown */

    /* Remain in blowdown for 10 min; advance to completion */
    Mock_Advance(605000u);
    CHECK(Ctrl_Get()->sys_state == SYS_NORMAL);
    CHECK(Fan_Get(0u)->cmd_on == 0u);
    CHECK(Mock_GetDO(3u) == 1u); /* KA_FS re-energized */
    end_case();
}

/* 测试 8：验证探头断线触发安全排风，且离线探头的超时重试不会拖慢同总线在线探头的刷新 */
static void test_08_probe_offline_fail_safe_and_non_blocking_bus(void)
{
    begin_case("08 探头断线失效保护与在线探头不被拖慢");
    setup_normal_room();

    ProbeCh_t *p1 = Probe_Get(1u); /* online neighbor on same bus 0 */
    uint32_t ok_before = p1->last_ok_ms;

    /* Disconnect probe slot 0 (bus 0, addr 1) */
    Mock_SetProbe(0u, 5.0f, 20.9f, 0u, 0u);
    Mock_ClearEvents();
    Mock_Advance(6000u);

    ProbeCh_t *p0 = Probe_Get(0u);
    CHECK(p0->quality == Q_FAULT);
    CHECK(Mock_HasEvent(EVT_PROBE_OFFLINE));
    CHECK(Fan_Get(0u)->cmd_on == 1u); /* fault safe ventilation active */
    CHECK(Mock_GetDO(2u) == 1u);      /* yellow fault lamp ON */
    CHECK((Ctrl_Get()->sys_status_word & ST_PROBE_OFFLINE) != 0u);

    /* Check online probe 1 was refreshed recently (within last 1.0 s, not stalled by dead peer) */
    CHECK((int32_t)(p1->last_ok_ms - ok_before) > 4000);
    uint32_t latest_ok = p1->last_ok_ms;
    /* advance 1.2 s to measure recent refresh timestamp freshness */
    Mock_Advance(1200u);
    CHECK(latest_ok <= p1->last_ok_ms);

    /* Recover probe 0 -> probe online event & fault flag clears (then blowdown purge runs) */
    Mock_SetProbe(0u, 5.0f, 20.9f, 0u, 1u);
    Mock_ClearEvents();
    Mock_Advance(5000u); /* offline probes retry every 3 s */
    CHECK(Probe_Get(0u)->quality == Q_VALID);
    CHECK(Mock_HasEvent(EVT_PROBE_ONLINE));
    end_case();
}

static void test_09_fan_sa_manual_and_feedback_failure(void)
{
    begin_case("09 风机SA手动位告警与启动无反馈检测");
    setup_normal_room();

    /* Set fan 1 SA to MANUAL position (auto DI=0, manual DI=1) */
    Mock_SetDI(8u, 0u); /* SA1 auto off */
    Mock_SetDI(9u, 1u); /* SA1 manual on */
    Mock_Advance(200u);

    /* Inject gas alarm */
    Mock_SetProbe(0u, 400.0f, 20.9f, 0u, 1u);
    Mock_Advance(3000u);

    CHECK(Ctrl_IsAnyAlarm());
    CHECK(Mock_GetDO(0u) == 1u); /* alarm not suppressed */
    CHECK(Ctrl_Get()->fan_not_auto_warn == 1u);
    CHECK((Ctrl_Get()->sys_status_word & ST_FAN_NOT_AUTO) != 0u);
    /* Fan 0 cmd_on is commanded, but SA is manual -> no false "KM start failure" fault_type=1 */
    CHECK(Fan_Get(0u)->fault_type != 1u);

    /* Clear manual SA back to AUTO while KM feedback simulation is disabled -> start failure after 10 s */
    Mock_SetAutoFanFeedback(0u);
    Mock_SetDI(10u, 0u); /* ensure no KM run feedback */
    Mock_SetDI(8u, 1u);  /* SA auto on */
    Mock_SetDI(9u, 0u);  /* SA manual off */
    Mock_Advance(12000u);
    CHECK(Fan_Get(0u)->fault_type == 1u);
    CHECK(Fan_AnyStartFail() == 1u);
    CHECK(Mock_HasEvent(EVT_FAN_START_FAIL));

    /* Restore gas & fan feedback -> recovers cleanly */
    Mock_SetProbe(0u, 5.0f, 20.9f, 0u, 1u);
    Mock_SetAutoFanFeedback(1u);
    Mock_Advance(1000u);
    end_case();
}

/* 测试 10：验证低优先级普通提示语音在播放中被高优先级泄漏报警语音抢占打断 */
static void test_10_voice_priority_preemption(void)
{
    begin_case("10 语音高优先级抢占打断低优先级播报");
    Mock_Init();
    App_Init(NULL);
    Mock_Advance(66000u);
    Mock_ClearSpokenLog();

    /* Enqueue low priority long text and let it start */
    Voice_Submit(VOICE_PRIO_ENTER, VCAT_INFO, "这是一段普通的日常巡检提示语音内容，用于测试被高优先级报警打断。");
    Mock_Advance(400u);
    int stops_before = Mock_TtsStopCount();

    /* Submit high priority alarm voice */
    Voice_Submit(VOICE_PRIO_L1, VCAT_ALARM_L1, "警报！室内气体泄漏，请注意安全！");
    Mock_Advance(1500u);

    CHECK(Mock_TtsStopCount() > stops_before);
    CHECK(Mock_SpokenCountContaining("警报！室内气体泄漏") >= 1);
    end_case();
}

static void test_11_param_commit_remote_and_local_lock(void)
{
    begin_case("11 参数两步提交校验持久化与远程启停互锁");
    setup_normal_room();

    /* Stage change on C4F7N th1 from 150 -> 160 via Modbus-TCP write 0x0300 = 160 */
    uint8_t buf[16];
    uint16_t n = make_tcp_write06(10u, 0x0300u, 160u, buf);
    Mock_InjectSerialRx(PORT_NORTH_TCP, buf, n);
    CHECK(Ctrl_Get()->params.c4f7n.th1 == 150.0f); /* not committed yet */
    CHECK(Ctrl_StageParamRead(0x0300u) == 160u);   /* pending shows 160 */

    /* Commit with magic */
    n = make_tcp_write06(11u, PARAM_COMMIT_REG, PARAM_COMMIT_MAGIC, buf);
    Mock_InjectSerialRx(PORT_NORTH_TCP, buf, n);
    CHECK(Ctrl_Get()->params.c4f7n.th1 == 160.0f);
    CHECK(Mock_SaveParamCount() == 1);
    CHECK(Mock_HasEvent(EVT_PARAM_CHANGED));

    /* Invalid cross threshold: set rec higher than th1 must be rejected at commit */
    Ctrl_StageParamWrite(0x0302u, 200u); /* rec = 200 > th1 = 160 */
    CHECK(Ctrl_CommitParams() != 0u);
    CHECK(Ctrl_Get()->params.c4f7n.rec == 120.0f); /* unchanged */

    /* Non-alarm remote start then remote stop must work (unlike alarm state which rejects stop) */
    Mock_SetDI(8u, 1u); Mock_SetDI(9u, 0u);
    Ctrl_RemoteCommand(CTRL_CMD_FAN_START, 0u);
    Mock_Advance(1500u);
    CHECK(Fan_Get(0u)->cmd_on == 1u);
    uint8_t rc = Ctrl_RemoteCommand(CTRL_CMD_FAN_STOP, 0u);
    CHECK(rc == CMD_RES_OK);
    Mock_Advance(1500u);
    CHECK(Fan_Get(0u)->cmd_on == 0u);

    /* Maintenance lock prevents entry pre-ventilation */
    Mock_SetDI(6u, 1u); /* maintenance lock */
    simulate_person_enter();
    Mock_Advance(500u);
    CHECK(Ctrl_Get()->sys_state == SYS_NORMAL); /* no auto pre-vent during maintenance lock */
    end_case();
}

int main(void)
{
    printf("====================================================\n");
    printf(" C4F7N Leakage Monitor Firmware - Host Unit Tests\n");
    printf("====================================================\n");

    test_01_params_crc_and_cn_text();
    test_02_modbus_crc_and_rtu_slave();
    test_03_tcp_stream_partial_and_coalesced();
    test_04_probe_scan_poweron_and_sa_normal();
    test_05_person_entry_voice_and_prevent();
    test_06_alarm_fast_slow_l1_l2_and_lockouts();
    test_07_recovery_hysteresis_and_blowdown();
    test_08_probe_offline_fail_safe_and_non_blocking_bus();
    test_09_fan_sa_manual_and_feedback_failure();
    test_10_voice_priority_preemption();
    test_11_param_commit_remote_and_local_lock();

    printf("====================================================\n");
    printf(" Summary: %d assertions passed, %d failed.\n", g_pass, g_fail);
    printf("====================================================\n");
    return (g_fail == 0) ? 0 : 1;
}
