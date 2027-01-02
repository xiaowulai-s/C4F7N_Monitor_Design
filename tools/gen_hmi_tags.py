#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Generate HMI Modbus tag database CSV (UTF-8 BOM so Excel/WPS opens Chinese cleanly).
Addresses match firmware/App/Src/reg_map.c and App/Inc/app_controller.h exactly.
Formula for 4x notation (1-based): 4x_addr = 40001 + protocol_address_dec.
"""
import csv
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "hmi", "HMI_Tags_Modbus.csv")

rows = []


def add(name, addr, dtype, rw, scale, unit, desc, minv="", maxv="", page=""):
    hx = f"0x{addr:04X}" if addr is not None else ""
    dec = str(addr) if addr is not None else ""
    f4x = str(40001 + addr) if addr is not None else ""
    rows.append([name, hx, dec, f4x, dtype, rw, scale, unit, minv, maxv, page, desc])


for i in range(16):
    base = i * 8
    tag_p = "第1页-主监控(主显)" if i < 6 else "扩展槽位(备用)"
    add(f"P{i+1}_C4F7N", base + 0, "Float32(ABCD高字在前)", "只读", 1, "ppm", f"探头{i+1} C4F7N浓度(占2寄存器,起始协议地址{base})", 0, 1000, tag_p)
    add(f"P{i+1}_O2", base + 2, "Float32(ABCD高字在前)", "只读", 1, "%VOL", f"探头{i+1} 氧气浓度(保留1位小数)", 0, 25, tag_p)
    add(f"P{i+1}_DevStatus", base + 4, "UINT16", "只读", 1, "", f"探头{i+1} 设备状态字(bit2预热/bit3超量程/bit4标定到期)", "", "", tag_p)
    add(f"P{i+1}_Online", base + 5, "UINT16", "只读", 1, "", f"探头{i+1} 在线状态:0正常 1离线故障 2预热中 3未启用", 0, 3, tag_p)
    add(f"P{i+1}_TempX10", base + 6, "INT16", "只读", 0.1, "℃", f"探头{i+1} 温度(读值除以10显示)", -20, 70, tag_p)

add("Sys_StatusWord", 0x0100, "UINT16", "只读", 1, "", "系统总状态字 bit0报警(L1/L2均置位) bit1二级报警 bit2综合故障 bit3预通风 bit4吹扫(含上电吹扫) bit5有人 bit6市电失电 bit8检修闭锁 bit9急停 bit10探头离线/故障 bit11风机非自动 bit12远程排风 bit13已消音 bit14语音播放中 bit15标定到期提醒 bit15标定到期", "", "", "全局")
add("Sys_AlarmBitmap", 0x0101, "UINT16", "只读", 1, "", "报警探头位图(bit0~15对应槽1~16)", "", "", "第1页-主监控")
add("Sys_FaultBitmap", 0x0102, "UINT16", "只读", 1, "", "故障探头位图(bit0~15对应槽1~16)", "", "", "第1页-主监控")
add("Sys_PersonCount", 0x0103, "UINT16", "只读", 1, "人", "室内估计人数", 0, 99, "第1页-主监控")
add("Sys_MmwavePresent", 0x0104, "UINT16", "只读", 1, "", "毫米波有人状态(1有人 0无人)", 0, 1, "第1页-主监控")
add("Sys_State", 0x0105, "UINT16", "只读", 1, "", "主状态机:0正常 1预通风 2吹扫 3一级报警 4二级报警", 0, 4, "第1页-主监控")
add("Sys_FwVer", 0x0106, "UINT16", "只读", 1, "", "固件版本号(高字节主版本.低字节次版本)", "", "", "第3页-参数页")
add("Sys_LastCmdResult", 0x0107, "UINT16", "只读", 1, "", "上次控制命令(0x0200)结果:1成功 2安全拒绝(报警中禁停风) 3参数错误(注意:不记录参数保存结果!)", 0, 3, "第2页-风机控制")

for i in range(4):
    base = 0x0110 + i * 2
    add(f"F{i+1}_StatusWord", base, "UINT16", "只读", 1, "", f"{i+1}#风机状态字 bit0命令 bit1运行反馈KM bit2故障FR bit3手动位 bit4自动位 bit5停止位 bit6启动失败 bit7档位异常", "", "", "第2页-风机控制")
    add(f"F{i+1}_RunHours", base + 1, "UINT16", "只读", 1, "h", f"{i+1}#风机累计运行小时", 0, 65535, "第2页-风机控制")

add("Cmd_ObjID_Staged", 0x0201, "UINT16", "读写", 1, "", "命令对象参数(先写此寄存器,当前远程强排固定全投4台填0即可)", 0, 4, "第2页-风机控制")
add("Cmd_Execute", 0x0200, "UINT16", "只写触发", 1, "", "执行命令:1远程强制排风 2远程停风(报警时返回异常码04并置0x0107=2) 3消音(不灭灯) 4人数清零 5取消消音", 1, 5, "第2页-风机控制")

params = [
    ("C4F7N_Th1", 0x0300, "C4F7N一级报警值", "ppm", 50, 1000, 150),
    ("C4F7N_Th2", 0x0301, "C4F7N二级报警值", "ppm", 60, 2000, 300),
    ("C4F7N_Rec", 0x0302, "C4F7N恢复值(<一级值)", "ppm", 10, 999, 120),
    ("C4F7N_Ton", 0x0303, "C4F7N报警确认延时", "s", 1, 30, 3),
    ("C4F7N_Toff", 0x0304, "C4F7N恢复延时", "s", 10, 600, 60),
    ("O2_Th1X10", 0x0305, "O2一级欠氧值(19.5%输入195)", "0.1%", 180, 205, 195),
    ("O2_Th2X10", 0x0306, "O2二级欠氧值(18.0%输入180)", "0.1%", 150, 203, 180),
    ("O2_RecX10", 0x0307, "O2恢复值(19.8%输入198,需>一级)", "0.1%", 181, 210, 198),
    ("O2_Ton", 0x0308, "O2报警确认延时", "s", 1, 30, 3),
    ("O2_Toff", 0x0309, "O2恢复延时", "s", 10, 600, 60),
    ("Prevent_MinRun", 0x030A, "进入预通风最小运行时间", "s", 60, 7200, 900),
    ("Blowdown_Time", 0x030B, "报警恢复后强制吹扫时间", "s", 60, 3600, 600),
    ("Enter_VoiceGap", 0x030C, "人员进入语音防重复间隔", "s", 10, 300, 45),
    ("Fan_FbTimeout", 0x030D, "风机运行反馈超时", "s", 5, 30, 10),
    ("Fault_Vent_En", 0x030E, "探头故障自动安全排风(1开0关,建议保持1)", "开关", 0, 1, 1),
    ("Mmwave_Stop_En", 0x030F, "预通风停机参考毫米波信号(0延时停最稳妥)", "开关", 0, 1, 0),
    ("Door_Lock_L2_En", 0x0310, "二级报警门禁联动(1开0关,绝不影响逃生)", "开关", 0, 1, 0),
    ("Prevent_FanCnt", 0x0311, "预通风投入风机台数", "台", 1, 4, 2),
    ("PowerOn_Vent", 0x0312, "上电自检吹扫时间", "s", 0, 600, 60),
]
for name, addr, desc, unit, lo, hi, dv in params:
    add(name, addr, "UINT16", "读写", 1, unit, f"{desc}（默认{dv}，暂存写，需点保存生效）", lo, hi, "第3页-参数设置")

add("Param_Commit", 0x031F, "UINT16", "只写触发", 1, "", "参数提交寄存器：写入十进制23103(0x5A5A)提交保存全部暂存参数；成功正常应答，回差关系错误或魔法字错返回异常码03；保存时Flash擦写停顿约1~2s(驱动超时必须>=5000ms)", "", "", "第3页-参数设置")


def main():
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, lineterminator="\r\n")
        w.writerow(["变量名称", "协议地址Hex", "协议地址Dec(0基)", "组态4x地址(40001+n)", "数据类型", "读写属性", "换算系数", "单位", "允许最小值", "允许最大值", "所属画面", "说明与位定义"])
        w.writerows(rows)
    print("Wrote %d tag rows to %s" % (len(rows), OUT))


if __name__ == "__main__":
    main()
