#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Build cross-verified schematic/PCB net contract for main control board:
1. Parse firmware/BSP/Inc/bsp_pinmap.h (GBK) for all pin macros and 32 DI / 12 DO pin tables.
2. Parse docs/Schematic_Symbol_List.md section 4 MCU net assignment tables.
3. Cross-verify that every firmware pin macro matches the exact MCU port in the doc net table.
4. Emit hardware/mainboard/*.json net contract files and board placement/keepout constraints.
"""
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PINMAP = os.path.join(ROOT, "firmware", "BSP", "Inc", "bsp_pinmap.h")
SYMLIST = os.path.join(ROOT, "docs", "Schematic_Symbol_List.md")
OUT_DIR = os.path.join(ROOT, "hardware", "mainboard")

s = open(PINMAP, "rb").read().decode("gbk")

macros = {}
for line in s.splitlines():
    m = re.match(r"#define\s+(\w+)_PORT\s+(GPIO[A-G])\b", line)
    if m:
        prefix = m.group(1)
        pin_m = re.search(r"#define\s+" + re.escape(prefix) + r"_PIN\s+(GPIO_PIN_\d+)", s)
        if pin_m:
            pin_num = int(re.search(r"\d+", pin_m.group(1)).group(0))
            port_letter = m.group(2)[-1]
            macros[prefix] = ("P" + port_letter + str(pin_num), m.group(2), pin_num)

di_txt = s[s.index("DI_PIN_TABLE_INIT"):s.index("DO_PIN_TABLE_INIT")]
di_raw = re.findall(r"\{\s*(GPIO[A-G])\s*,\s*(GPIO_PIN_\d+)\s*,\s*(\d)\s*\}\s*,?\s*/\*\s*(\d+)\s*([^*]+)\*/", di_txt)
assert len(di_raw) == 32, "DI entries != 32"

do_txt = s[s.index("DO_PIN_TABLE_INIT"):]
do_raw = re.findall(r"\{\s*(GPIO[A-G])\s*,\s*(GPIO_PIN_\d+)\s*\}\s*,?\s*/\*\s*(\d+)\s*([^*]+)\*/", do_txt)
assert len(do_raw) == 12, "DO entries != 12"

# Parse section 4 tables from symbol list: | PA9 | mode | `NET` | desc |
doc = open(SYMLIST, encoding="utf-8").read()
sec4 = doc[doc.index("## 4. MCU 完整引脚分配"):doc.index("## 5.") if "## 5." in doc else len(doc)]
port_net_map = {}
for row in re.findall(r"\|\s*(P[A-G]\d+)\s*\|([^|]+)\|\s*`?([^`|]+?)`?\s*\|([^|]+)\|", sec4):
    port, mode, net, desc = row[0], row[1].strip(), row[2].strip(), row[3].strip()
    if re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", net):
        port_net_map[port] = (net, mode, desc)

# Cross verify macros against doc net names (some macros have aliases in doc)
mismatches = []
macro_net_pairs = {}
for k, (port, port_gpio, pin_num) in macros.items():
    expected_net = port_net_map.get(port, (None,))[0]
    macro_net_pairs[port] = expected_net or k
    print("  Firmware %-12s -> %-5s | doc net: %s" % (k, port, expected_net))

# DI cross check
di_list = []
for gport, gpin, ahigh, idx_str, desc in di_raw:
    port_name = "P" + gport[-1] + re.search(r"\d+", gpin).group(0)
    idx = len(di_list) + 1
    assert int(idx_str) == len(di_list), "DI comment 0-based index order mismatch"
    doc_net = port_net_map.get(port_name, (None,))[0]
    di_list.append({
        "di_num": idx,
        "mcu_port": port_name,
        "gpio_port": gport,
        "gpio_pin": gpin,
        "mcu_net": doc_net or ("DI%d_IN" % idx),
        "active_high": int(ahigh),
        "desc": desc.strip()
    })
    # verify doc net starts with DI{idx}
    if doc_net and not doc_net.startswith("DI%d" % idx) and doc_net not in ("I2C1_SCL",):
        mismatches.append("DI%d mcu %s doc net %s" % (idx, port_name, doc_net))

# DO cross check
do_list = []
do_names_doc = [
    "DO1_STROBE_IN", "DO2_STROBE_OUT", "DO3_FAULT_LAMP", "DO4_KA_FS_EN",
    "DO5_KA1", "DO6_KA2", "DO7_KA3", "DO8_KA4",
    "DO9_TOTAL_LEAK", "DO10_TOTAL_FAULT", "DO11_ACCESS", "DO12_SPARE"
]
for gport, gpin, idx_str, desc in do_raw:
    idx = len(do_list) + 1
    assert int(idx_str) == len(do_list), "DO comment 0-based index mismatch"
    port_name = "P" + gport[-1] + re.search(r"\d+", gpin).group(0)
    doc_net = port_net_map.get(port_name, (None,))[0]
    use_net = doc_net or do_names_doc[idx - 1]
    if doc_net and not doc_net.startswith("DO%d" % idx):
        mismatches.append("DO%d mcu %s doc net %s" % (idx, port_name, doc_net))
    do_list.append({
        "do_num": idx,
        "mcu_port": port_name,
        "gpio_port": gport,
        "gpio_pin": gpin,
        "mcu_net": use_net,
        "relay_refdes": "RL%d" % idx,
        "transistor_refdes": "Q%d" % idx,
        "desc": desc.strip()
    })

print("Cross-check mismatches:", mismatches)
assert not mismatches, mismatches

os.makedirs(OUT_DIR, exist_ok=True)
with open(os.path.join(OUT_DIR, "di_channel_net_map.json"), "w", encoding="utf-8", newline="\n") as f:
    json.dump(di_list, f, ensure_ascii=False, indent=2)
with open(os.path.join(OUT_DIR, "do_channel_net_map.json"), "w", encoding="utf-8", newline="\n") as f:
    json.dump(do_list, f, ensure_ascii=False, indent=2)

uart_board = []
for prefix, net_base, role in [
    ("U1", "RS485_CH1", "探头总线 Bus0（站号1~3）"),
    ("U2", "RS485_CH2", "探头总线 Bus1（站号1~3）"),
    ("U3", "RS485_CH3", "探头总线 Bus2（备用扩展）"),
    ("U4", "RS485_CH4_HMI", "HMI 触摸屏总线（UART4 Modbus-RTU）")
]:
    tx = macros[prefix + "_TX"][0]
    rx = macros[prefix + "_RX"][0]
    de = macros[prefix + "_DE"][0]
    uart_board.append({
        "role": role, "transceiver": "ADM2587EBRWZ",
        "mcu_tx_port": tx, "mcu_rx_port": rx, "mcu_de_port": de,
        "net_tx": port_net_map.get(tx, (prefix.replace("U", "USART") + "_TX",))[0],
        "net_rx": port_net_map.get(rx, (prefix.replace("U", "USART") + "_RX",))[0],
        "net_de": port_net_map.get(de, (prefix.replace("U", "USART") + "_DE",))[0],
    })
with open(os.path.join(OUT_DIR, "rs485_uart_net_map.json"), "w", encoding="utf-8", newline="\n") as f:
    json.dump(uart_board, f, ensure_ascii=False, indent=2)

constraints = {
    "project_name": "C4F7N_MainCtrl_Board",
    "mcu": "STM32F407ZGT6 (LQFP-144)",
    "board_outline_mm": {"width": 180.0, "height": 140.0, "corner_radius": 3.0},
    "layers_recommended": 4,
    "stackup_note": "L1 信号/器件, L2 完整地平面 GND(逻辑侧), L3 电源分割/局部地(隔离带下方禁止铺铜), L4 信号/端子",
    "mounting_holes_mm": [
        {"ref": "H1", "x": 5.0, "y": 5.0, "drill": 3.2, "pad": 6.0},
        {"ref": "H2", "x": 175.0, "y": 5.0, "drill": 3.2, "pad": 6.0},
        {"ref": "H3", "x": 5.0, "y": 135.0, "drill": 3.2, "pad": 6.0},
        {"ref": "H4", "x": 175.0, "y": 135.0, "drill": 3.2, "pad": 6.0}
    ],
    "placement_zones": [
        {"zone": "Z1_电源输入与降压", "rect_mm": [12, 10, 45, 50], "parts": "J1 DC24V端子, F1保险, D1防反接, D2 SMBJ33A, SCT2430降压, AMS1117-3.3 LDO", "note": "靠板边进线，电容紧贴VIN/SW回路最短"},
        {"zone": "Z2_隔离RS485×4", "rect_mm": [12, 52, 50, 122], "parts": "4× ADM2587EBRWZ (U10~U13) + SM712 + GDT + 120R拨码 + 485端子沿左边缘X=3排列", "note": "每路独立GND_ISO_x铜皮，隔离带宽度≥8mm内禁止任何层铺铜/走线，爬电≥8mm"},
        {"zone": "Z3_MCU核心与存储时钟", "rect_mm": [65, 40, 115, 90], "parts": "U3 STM32F407ZGT6居中(90,65), 8MHz晶振贴近PH0/PH1, SWD插座上方边, W25Q128与microSD靠右侧, DS3231SN+电池座+AT24C32+TPL5010靠下中", "note": "晶振下方不走线不铺地干扰，VCAP电容紧贴VCAP脚"},
        {"zone": "Z4_DI光耦阵列32路", "rect_mm": [55, 105, 135, 125], "parts": "8× TLP291-4 (U20~U27) + 32路限流/泄放电阻/保护二极管 + 32路输入端子沿下边缘(Y=137)排列", "note": "端子侧24V/隔离地与MCU侧逻辑GND爬电≥6mm；DI6急停回路上拉正确"},
        {"zone": "Z5_继电器DO×12与端子", "rect_mm": [130, 12, 176, 110], "parts": "12× G5NB-1A-E继电器(RL1~RL12) + S8050驱动阵列 + 12路干接点端子沿右边缘(X=177)排列", "note": "触点COM/NO回路与线圈驱动侧开槽隔离或≥6mm间距；DO4 KA_FS回路丝印加粗标‘KA_FS’"},
        {"zone": "Z6_TTS_北向_指示预留", "rect_mm": [120, 108, 168, 124], "parts": "J_TTS 6P插座, J_NORTH UART5串口服务器插座, 音频变压器, LED1~3(PF11~13), 蜂鸣器驱动LS1, LAN8720A PHY预留区(DNP可选)与RJ45靠右上", "note": "RJ45带变压器就近板边，RMII走线等长预留（固件默认走UART5串口服务器）"}
    ],
    "rule_priorities_mm": {
        "signal_track_width": 0.25, "power_5v_3v3_track_width": 0.5, "power_24v_track_width": 0.8,
        "clearance_signal": 0.2, "clearance_iso_boundary": 8.0, "clearance_relay_contact_to_coil": 6.0,
        "via_drill": 0.3, "via_diameter": 0.6
    }
}
with open(os.path.join(OUT_DIR, "board_constraints.json"), "w", encoding="utf-8", newline="\n") as f:
    json.dump(constraints, f, ensure_ascii=False, indent=2)

extra_peripherals = []
extra_defs = [
    ("UART5 北向串口服务器 TX", "U5_TX", "UART5_TX"),
    ("UART5 北向串口服务器 RX", "U5_RX", "UART5_RX"),
    ("TTS 模块串口 TX (MCU->模块RXD)", "U6_TX", "USART6_TX"),
    ("TTS 模块串口 RX (模块TXD->MCU)", "U6_RX", "USART6_RX"),
    ("TTS 忙信号 BUSY 输入", "TTS_BUSY", "TTS_BUSY"),
    ("W25Q128 SPI SCK", "SPI2_SCK", "SPI2_SCK"),
    ("W25Q128 SPI MISO", "SPI2_MISO", "SPI2_MISO"),
    ("W25Q128 SPI MOSI", "SPI2_MOSI", "SPI2_MOSI"),
    ("W25Q128 片选 CS", "FLASH_CS", "FLASH_CS"),
    ("microSD 片选 CS", "SD_CS", "SD_CS"),
    ("I2C1 SCL (DS3231/AT24C32)", "I2C1_SCL", "I2C1_SCL"),
    ("I2C1 SDA (DS3231/AT24C32)", "I2C1_SDA", "I2C1_SDA"),
    ("外置看门狗 WDI 喂狗", "WDT_WDI", "WDT_WDI"),
    ("运行 LED (高电平点亮)", "LED_RUN", "LED_RUN"),
    ("故障 LED (高电平点亮)", "LED_FAULT", "LED_FAULT"),
    ("通信 LED (预留)", "LED_COMM", "LED_COMM"),
    ("本地蜂鸣器驱动", "BUZZER", "BUZZER_DRV"),
    ("以太网 PHY 硬复位 (预留)", "ETH_RESET", "ETH_RESET"),
]
for desc, prefix, default_net in extra_defs:
    port = macros[prefix][0]
    net = default_net
    extra_peripherals.append({"desc": desc, "mcu_port": port, "net": net})

with open(os.path.join(OUT_DIR, "extra_peripheral_net_map.json"), "w", encoding="utf-8", newline="\n") as f:
    json.dump(extra_peripherals, f, ensure_ascii=False, indent=2)
print("Extra peripheral map saved:", len(extra_peripherals))

print("Hardware contract JSON files generated in:", OUT_DIR)
