#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Generate complete 10-page schematic placement & net-connection plan for C4F7N main controller board.
All MCU GPIO nets match firmware/BSP/Inc/bsp_pinmap.h and DI/DO contract JSONs 100%.
Pin map resolution rule (in EDA after placing & reading pin.getGeometry):
  for each pin p of component:
    if p.pinName in pinMap -> net = pinMap[p.pinName]
    elif str(p.pinNumber) in pinMap -> net = pinMap[str(p.pinNumber)]
    else -> unconnected (no wire drawn).
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
MB_DIR = os.path.dirname(HERE)

catalog = json.load(open(os.path.join(MB_DIR, "catalog_verified.json"), encoding="utf-8"))
di_map = json.load(open(os.path.join(MB_DIR, "di_channel_net_map.json"), encoding="utf-8"))
do_map = json.load(open(os.path.join(MB_DIR, "do_channel_net_map.json"), encoding="utf-8"))

PAGES = [
    "01_Power",
    "02_MCU_Core",
    "03_RS485_x4",
    "04_Ethernet_DNP",
    "05_DI_1_16",
    "06_DI_17_32",
    "07_DO_1_6",
    "08_DO_7_12",
    "09_MEM_RTC_WDG",
    "10_TTS_North_IO",
]

components = []
counters = {"R": 0, "C": 0, "U": 0, "D": 0, "Q": 0, "J": 0, "L": 0, "FB": 0, "F": 0, "Y": 0, "RL": 0, "SW": 0, "BT": 0, "LED": 0, "LS": 0}


def next_des(prefix):
    counters[prefix] = counters.get(prefix, 0) + 1
    return f"{prefix}{counters[prefix]}"


def add_comp(page, key, prefix=None, pin_map=None, dnp=False, group_id=None, custom_des=None):
    des = custom_des or next_des(prefix or default_prefix(key))
    comp = {
        "designator": des,
        "partKey": key,
        "page": page,
        "rotation": 0,
        "mirror": False,
        "dnp": dnp,
        "pinMap": pin_map or {},
        "group": group_id or "",
    }
    components.append(comp)
    return comp


def default_prefix(key):
    if key.startswith("R_"):
        return "R"
    if key.startswith("C_"):
        return "C"
    if key in ("DCDC", "LDO", "MCU", "RS485", "EEPROM", "FLASH", "RTC", "WDT", "ETH_PHY"):
        return "U"
    if key == "OPTO":
        return "U"
    if key.startswith("D_") or key.startswith("TVS"):
        return "D"
    if key == "Q_NPN":
        return "Q"
    if key.startswith("CONN_"):
        return "J"
    if key == "HDR_4P" or key == "HDR_5P":
        return "J"
    if key == "IND_10U":
        return "L"
    if key == "BEAD":
        return "FB"
    if key == "PPTC":
        return "F"
    if key.startswith("XTAL"):
        return "Y"
    if key == "RELAY_24V":
        return "RL"
    if key in ("SW_DIP1", "SW_TACT"):
        return "SW"
    if key.startswith("LED_"):
        return "LED"
    return "U"


# Capacitor / resistor helpers (2-pin parts use pinNumber '1','2' -> pinName '1','2' same)
def cap(page, key, n1, n2, group=""):
    return add_comp(page, key, "C", {"1": n1, "2": n2}, group_id=group)


def res(page, key, n1, n2, group=""):
    return add_comp(page, key, "R", {"1": n1, "2": n2}, group_id=group)


# ================= PAGE 01: POWER =================
PG = "01_Power"
g = "PWR_IN"
# DC24V input terminal J1 (2P): pin1 +24V_RAW, pin2 GND
add_comp(PG, "CONN_2P", "J", {"1": "+24V_RAW", "2": "GND"}, group_id=g)
# PPTC F1 input protection: pin1 +24V_RAW, pin2 +24V_FUSED
add_comp(PG, "PPTC", "F", {"1": "+24V_RAW", "2": "+24V_FUSED"}, group_id=g)
# Anti-reverse SS34: A -> +24V_FUSED, K -> VIN_24V_PROT (pinName A/K!)
add_comp(PG, "D_SS34", "D", {"A": "+24V_FUSED", "K": "VIN_24V_PROT"}, group_id=g)
# TVS SMBJ33A: C (cathode) -> VIN_24V_PROT, A (anode) -> GND
add_comp(PG, "TVS_33V", "D", {"C": "VIN_24V_PROT", "A": "GND"}, group_id=g)
# Pi filter L1 + ceramic caps 4.7uF 50V on both sides (non-polarized, safe at 27.6V float)
add_comp(PG, "IND_10U", "L", {"1": "VIN_24V_PROT", "2": "VIN_DCDC"}, group_id=g)
cap(PG, "C_4U7_50V", "VIN_24V_PROT", "GND", g)
cap(PG, "C_4U7_50V", "VIN_DCDC", "GND", g)
cap(PG, "C_100N", "VIN_DCDC", "GND", g)

# SCT2430 buck U2 -> +5V_SYS @ 500kHz, Vout=0.8*(1+53.6k/10.2k)=5.004V
g = "BUCK_5V"
add_comp(PG, "DCDC", "U", {
    "BOOT": "SW_24_5",   # placeholder replaced below for BOOT net
}, group_id=g)
# fix DCDC pinMap explicitly (BOOT pin1 -> BOOT_24_5, SW pin8 -> SW_24_5; BOOT cap between BOOT_24_5 and SW_24_5)
components[-1]["pinMap"] = {
    "BOOT": "BOOT_24_5",
    "VIN": "VIN_DCDC",
    "EN": "VIN_DCDC",
    "RT/CLK": "RT_CLK_5V",
    "FB": "FB_5V",
    "COMP": "COMP_5V",
    "GND": "GND",
    "SW": "SW_24_5",
    "EP": "GND",
}
cap(PG, "C_100N", "BOOT_24_5", "SW_24_5", g)            # C_boot 0.1uF BOOT-SW
res(PG, "R_200K", "RT_CLK_5V", "GND", g)                # R_RT 200k -> 500kHz
# COMP network: R_comp (20k) from COMP_5V to COMP_C_5V, C_comp (3.3nF) from COMP_C_5V to GND
res(PG, "R_20K", "COMP_5V", "COMP_C_5V", g)
cap(PG, "C_3N3", "COMP_C_5V", "GND", g)
# Feedback divider R_up 53.6k (+5V_SYS -> FB_5V), R_dn 10.2k (FB_5V -> GND)
res(PG, "R_53K6", "+5V_SYS", "FB_5V", g)
res(PG, "R_10K2", "FB_5V", "GND", g)
# Power inductor SW_24_5 -> +5V_SYS
add_comp(PG, "IND_10U", "L", {"1": "SW_24_5", "2": "+5V_SYS"}, group_id=g)
# Input & output ceramic bulk caps
cap(PG, "C_4U7_50V", "VIN_DCDC", "GND", g)
cap(PG, "C_22U_0805", "+5V_SYS", "GND", g)
cap(PG, "C_22U_0805", "+5V_SYS", "GND", g)
cap(PG, "C_100N", "+5V_SYS", "GND", g)

# Relay coil supply fused branch: VIN_24V_PROT -> PPTC F2 -> +24V_RELAY
add_comp(PG, "PPTC", "F", {"1": "VIN_24V_PROT", "2": "+24V_RELAY"}, group_id="PWR_RELAY")
cap(PG, "C_4U7_50V", "+24V_RELAY", "GND", "PWR_RELAY")

# LDO AMS1117-3.3: pin3 VIN (+5V_SYS), pin1 ADJ(GND) -> GND, pin2 & pin4 VOUT -> +3V3
g = "LDO_3V3"
add_comp(PG, "LDO", "U", {"3": "+5V_SYS", "1": "GND", "2": "+3V3", "4": "+3V3"}, group_id=g)
cap(PG, "C_10U_0805", "+5V_SYS", "GND", g)
cap(PG, "C_100N", "+5V_SYS", "GND", g)
cap(PG, "C_22U_0805", "+3V3", "GND", g)
cap(PG, "C_100N", "+3V3", "GND", g)

# ================= PAGE 02: MCU CORE =================
PG = "02_MCU_Core"
g = "MCU_CORE"
mcu_pins = {}
# All VDD -> +3V3, all VSS -> GND, PDR_ON -> +3V3
mcu_pins["VDD"] = "+3V3"
mcu_pins["VSS"] = "GND"
mcu_pins["PDR_ON"] = "+3V3"
mcu_pins["VSSA"] = "GND"
mcu_pins["VDDA"] = "VDDA_3V3"
mcu_pins["VREF+"] = "VDDA_3V3"
mcu_pins["VBAT"] = "VBAT"
mcu_pins["VCAP_1"] = "VCAP1"
mcu_pins["VCAP_2"] = "VCAP2"
mcu_pins["NRST"] = "NRST"
mcu_pins["BOOT0"] = "BOOT0"
mcu_pins["PH0"] = "OSC_IN_8M"
mcu_pins["PH1"] = "OSC_OUT_8M"

# Map all used peripheral pins from firmware contract JSONs (MCU port -> semantic net)
extra_map = json.load(open(os.path.join(MB_DIR, "extra_peripheral_net_map.json"), encoding="utf-8"))
for e in extra_map:
    if e["mcu_port"] in ("PG8", "PG15"):
        continue  # microSD socket & onboard ETH PHY not populated on this PCB -> leave MCU pins NC
    mcu_pins[e["mcu_port"]] = e["net"]
for r in json.load(open(os.path.join(MB_DIR, "rs485_uart_net_map.json"), encoding="utf-8")):
    mcu_pins[r["mcu_tx_port"]] = r["net_tx"]
    mcu_pins[r["mcu_rx_port"]] = r["net_rx"]
    mcu_pins[r["mcu_de_port"]] = r["net_de"]
for d in di_map:
    mcu_pins[d["mcu_port"]] = f"DI{d['di_num']}_MCU"
for d in do_map:
    mcu_pins[d["mcu_port"]] = f"DO{d['do_num']}_MCU"
# SWD pins
mcu_pins["PA13"] = "SWDIO"
mcu_pins["PA14"] = "SWCLK"
# PB2 (BOOT1) -> pulldown
mcu_pins["PB2"] = "BOOT1_PB2"

add_comp(PG, "MCU", "U", mcu_pins, group_id=g)

# VCAP caps (2.2uF ceramic ONLY to GND, never power!)
cap(PG, "C_2U2", "VCAP1", "GND", g)
cap(PG, "C_2U2", "VCAP2", "GND", g)
# VDD decoupling caps 10x 100nF + 1uF
for _ in range(10):
    cap(PG, "C_100N", "+3V3", "GND", "MCU_DECAP")
cap(PG, "C_1U_0805", "+3V3", "GND", "MCU_DECAP")
# VDDA bead filter + 1uF/100nF
add_comp(PG, "BEAD", "FB", {"1": "+3V3", "2": "VDDA_3V3"}, group_id="MCU_VDDA")
cap(PG, "C_1U_0805", "VDDA_3V3", "GND", "MCU_VDDA")
cap(PG, "C_100N", "VDDA_3V3", "GND", "MCU_VDDA")
# NRST RC + pullup 10k
res(PG, "R_10K", "+3V3", "NRST", "MCU_RST")
cap(PG, "C_100N", "NRST", "GND", "MCU_RST")
# Reset tact switch parallel NRST-GND (pins 1, 2)
add_comp(PG, "SW_TACT", "SW", {"1": "NRST", "2": "GND"}, group_id="MCU_RST")
# BOOT0 & PB2 pulldowns 10k
res(PG, "R_10K", "BOOT0", "GND", "MCU_BOOT")
res(PG, "R_10K", "BOOT1_PB2", "GND", "MCU_BOOT")
# 8MHz crystal + two 18pF caps (matched for CL=12pF crystal)
add_comp(PG, "XTAL_8M", "Y", {"1": "OSC_IN_8M", "2": "OSC_OUT_8M"}, group_id="MCU_XTAL")
cap(PG, "C_18P", "OSC_IN_8M", "GND", "MCU_XTAL")
cap(PG, "C_18P", "OSC_OUT_8M", "GND", "MCU_XTAL")
# SWD 5P header: 1 +3V3, 2 SWDIO, 3 SWCLK, 4 NRST, 5 GND
add_comp(PG, "HDR_5P", "J", {"1": "+3V3", "2": "SWDIO", "3": "SWCLK", "4": "NRST", "5": "GND"}, group_id="MCU_SWD")

# ================= PAGE 03: RS485 x4 =================
PG = "03_RS485_x4"
rs485_cfgs = json.load(open(os.path.join(MB_DIR, "rs485_uart_net_map.json"), encoding="utf-8"))
for k in range(1, 5):
    cfg = rs485_cfgs[k - 1]
    gid = f"RS485_CH{k}"
    ntx = cfg["net_tx"]  # e.g. USART1_TX / UART4_TX
    nrx = cfg["net_rx"]
    nde = cfg["net_de"]
    vcc_iso = f"VISO_{k}"
    gnd_iso = f"GND_ISO_{k}"
    a_int = f"RS{k}_A_INT"
    b_int = f"RS{k}_B_INT"
    a_bus = f"RS485_{k}_A"
    b_bus = f"RS485_{k}_B"

    # ADM2587E (pins verified from real symbol):
    # 1,3,9,10 GND1; 2,8 VCC; 4 RxD; 5 RE#; 6 DE; 7 TxD;
    # 11,14,16,20 GND2; 12 VISOOUT; 19 VISOIN; 13 Y + 18 A half-duplex A; 15 Z + 17 B half-duplex B
    pm = {
        "2": "+3V3", "8": "+3V3",
        "1": "GND", "3": "GND", "9": "GND", "10": "GND",
        "4": nrx, "7": ntx, "5": nde, "6": nde,
        "11": gnd_iso, "14": gnd_iso, "16": gnd_iso, "20": gnd_iso,
        "12": vcc_iso, "19": vcc_iso,
        "13": a_int, "18": a_int,
        "15": b_int, "17": b_int,
    }
    add_comp(PG, "RS485", "U", pm, group_id=gid)
    # Decoupling logic & isolated sides
    cap(PG, "C_100N", "+3V3", "GND", gid)
    cap(PG, "C_10U_0805", "+3V3", "GND", gid)
    cap(PG, "C_100N", vcc_iso, gnd_iso, gid)
    cap(PG, "C_10U_0805", vcc_iso, gnd_iso, gid)
    # Series 10 Ohm pulse resistors to bus pins
    res(PG, "R_10R_0805", a_int, a_bus, gid)
    res(PG, "R_10R_0805", b_int, b_bus, gid)
    # Fail-safe bias 680R: pullup A to VISO_k, pulldown B to GND_ISO_k
    res(PG, "R_680R", vcc_iso, a_bus, gid)
    res(PG, "R_680R", b_bus, gnd_iso, gid)
    # SM712 485 TVS (pins 1,2 on A/B, pin3 GND_ISO)
    add_comp(PG, "TVS_485", "D", {"1": a_bus, "2": b_bus, "3": gnd_iso}, group_id=gid)
    # Termination 120R + 1P DIP switch series between A and B
    res(PG, "R_120", a_bus, f"TERM_SW_{k}", gid)
    add_comp(PG, "SW_DIP1", "SW", {"1": f"TERM_SW_{k}", "2": b_bus}, group_id=gid)
    # 3P terminal: 1 A, 2 B, 3 GND_ISO
    add_comp(PG, "CONN_3P", "J", {"1": a_bus, "2": b_bus, "3": gnd_iso}, group_id=gid)

# ================= PAGE 04: ETHERNET (schematic reserve, DNP / no PCB import) =================
PG = "04_Ethernet_DNP"
g = "ETH_DNP"
# PHY LAN8720A (25 pins verified from symbol):
# 1 VDD2A, 4 XTAL2, 5 XTAL1/CLKIN, 6 VDDCR, 9 VDDIO, 10 RXER/PHYAD0, 11 CRS_DV, 12 MDIO, 13 MDC,
# 14 nINT/REFCLKO, 15 nRST, 16 TXEN, 17 TXD0, 18 TXD1, 19 VDD1A, 20 TXN, 21 TXP, 22 RXN, 23 RXP, 24 RBIAS, 25 EP,
# 2 LED2/nINTSEL, 3 LED1/REGOFF, 7 RXD1, 8 RXD0
# Local internal nets (prefix ETHR_) so they don't create single-pin PCB nets on MCU (all DNP anyway)
epm = {
    "1": "ETHR_3V3A", "19": "ETHR_3V3A", "9": "ETHR_3V3", "6": "ETHR_VDDCR",
    "2": "ETHR_3V3",   # LED2/nINTSEL pulled high -> nINT mode (note: board reserve only)
    "3": "GND",        # LED1/REGOFF pulled low -> internal 1.2V LDO enabled
    "10": "GND",       # PHYAD0 pull-down -> PHY address 0x00
    "11": "ETHR_CRS_DV", "12": "ETHR_MDIO", "13": "ETHR_MDC",
    "14": "ETHR_REFCLKO", "15": "ETHR_NRST",
    "16": "ETHR_TXEN", "17": "ETHR_TXD0", "18": "ETHR_TXD1",
    "20": "ETHR_TXN", "21": "ETHR_TXP", "22": "ETHR_RXN", "23": "ETHR_RXP",
    "24": "ETHR_RBIAS", "25": "GND",
    "4": "ETHR_XTAL2", "5": "ETHR_XTAL1",
    "7": "GND", "8": "GND",
}
add_comp(PG, "ETH_PHY", "U", epm, dnp=True, group_id=g)
# PHY power decoupling
for n1, n2 in [("ETHR_VDDCR", "GND"), ("ETHR_VDDCR", "GND"), ("ETHR_3V3", "GND"), ("ETHR_3V3A", "GND"), ("ETHR_3V3", "GND")]:
    cap(PG, "C_100N", n1, n2, g)
cap(PG, "C_10U", "ETHR_VDDCR", "GND", g)
# RBIAS 12.1k -> use 10k placeholder? Use 12k exact not in catalog -> use R_10K note (reserve only)
res(PG, "R_10K", "ETHR_RBIAS", "GND", g)
# Reset RC pullup
res(PG, "R_10K", "ETHR_3V3", "ETHR_NRST", g)
cap(PG, "C_100N", "ETHR_NRST", "GND", g)
# 25MHz crystal + caps on XTAL1/XTAL2
add_comp(PG, "XTAL_25M", "Y", {"OSC1": "ETHR_XTAL1", "OSC2": "ETHR_XTAL2", "1": "ETHR_XTAL1", "3": "ETHR_XTAL2", "2": "GND", "4": "GND"}, dnp=True, group_id=g)
cap(PG, "C_18P", "ETHR_XTAL1", "GND", g)
cap(PG, "C_18P", "ETHR_XTAL2", "GND", g)
# RJ45 HR911105A (pins by pinName where named, pinNumber otherwise)
rj_pm = {
    "TD+": "ETHR_TXP", "TD-": "ETHR_TXN", "RD+": "ETHR_RXP", "RD-": "ETHR_RXN",
    "SH1": "CHASSIS_GND", "SH2": "CHASSIS_GND",
    "9": "GND", "10": "GND", "11": "GND", "12": "GND", "4": "GND", "5": "GND", "7": "GND",
}
add_comp(PG, "RJ45", "J", rj_pm, dnp=True, group_id=g)

# ================= PAGES 05 & 06: DI x32 =================
# Pinout of OPTO (LTV-817S SOP-4): 1=Anode, 2=Cathode, 3=Emitter, 4=Collector
for half_idx, (pg, start_ch, end_ch) in enumerate([("05_DI_1_16", 1, 16), ("06_DI_17_32", 17, 32)]):
    for ch in range(start_ch, end_ch + 1):
        gid = f"DI{ch}"
        n_in = f"DI{ch}_IN"
        n_led = f"DI{ch}_LED"
        n_mcu = f"DI{ch}_MCU"
        # Optocoupler
        add_comp(pg, "OPTO", "U", {"1": n_led, "2": "GND", "3": "GND", "4": n_mcu}, group_id=gid)
        # Limit resistor 2.2k from DI_IN to LED anode
        res(pg, "R_2K2", n_in, n_led, gid)
        # Protection diode 1N4148WS: K (cathode) -> n_led (anode side of opto LED), A (anode) -> GND (pinName matched!)
        add_comp(pg, "D_1N4148", "D", {"K": n_led, "A": "GND"}, group_id=gid)
        # Pull-up resistor 10k from n_mcu to +3V3
        res(pg, "R_10K", n_mcu, "+3V3", gid)
        # Filter cap 1nF from n_mcu to GND
        cap(pg, "C_1N", n_mcu, "GND", gid)
        # Every 4 channels share one 5P screw terminal: pin1 +24V (supply for dry contacts), pin2..5 four DI signals
        if (ch - 1) % 4 == 0:
            c1 = ch
            add_comp(pg, "CONN_5P", "J", {
                "1": "VIN_24V_PROT",
                "2": f"DI{c1}_IN",
                "3": f"DI{c1+1}_IN",
                "4": f"DI{c1+2}_IN",
                "5": f"DI{c1+3}_IN",
            }, group_id=f"DI_TERM_{c1}")

# ================= PAGES 07 & 08: DO Relay x12 =================
# Relay G5NB pins: 1 & 4 coil, 2 & 3 NO contacts; Q_NPN pins by name B, C, E; diode by name A, K; LED by name A, K
for pg, start_do, end_do in [("07_DO_1_6", 1, 6), ("08_DO_7_12", 7, 12)]:
    for dnum in range(start_do, end_do + 1):
        gid = f"DO{dnum}"
        n_mcu = f"DO{dnum}_MCU"
        n_base = f"DO{dnum}_BASE"
        n_coil = f"DO{dnum}_COIL"
        n_led = f"DO{dnum}_LED"
        n_com = f"DO{dnum}_COM"
        n_no = f"DO{dnum}_NO"
        # Base resistor 1k from MCU net to base
        res(pg, "R_1K", n_mcu, n_base, gid)
        # Base pull-down 10k to GND (fail-safe off)
        res(pg, "R_10K", n_base, "GND", gid)
        # NPN S8050: B -> base, E -> GND, C -> coil low
        add_comp(pg, "Q_NPN", "Q", {"B": n_base, "E": "GND", "C": n_coil}, group_id=gid)
        # Relay coil between +24V_RELAY (pin1) and n_coil (pin4); contacts pin2 COM & pin3 NO
        add_comp(pg, "RELAY_24V", "RL", {"1": "+24V_RELAY", "4": n_coil, "2": n_com, "3": n_no}, group_id=gid)
        # Flyback diode: K -> +24V_RELAY, A -> coil low
        add_comp(pg, "D_1N4007", "D", {"K": "+24V_RELAY", "A": n_coil}, group_id=gid)
        # Action LED: A (anode) via 4.7k resistor from +24V_RELAY, K (cathode) -> coil low (lights when Q on)
        add_comp(pg, "LED_R", "LED", {"A": n_led, "K": n_coil}, group_id=gid)
        res(pg, "R_4K7", "+24V_RELAY", n_led, gid)
        # Terminal: one CONN_2P per relay dry contact (COM=pin1, NO=pin2), cleanest labeling
        add_comp(pg, "CONN_2P", "J", {"1": n_com, "2": n_no}, group_id=gid + "_TERM")

# ================= PAGE 09: MEM RTC WDG =================
PG = "09_MEM_RTC_WDG"
g = "SPI_FLASH"
# W25Q128 SOIC-8: 1 CS#, 2 DO(MISO), 3 IO2(/WP pull +3V3), 4 GND, 5 DI(MOSI), 6 CLK, 7 IO3(/HOLD pull +3V3), 8 VCC
add_comp(PG, "FLASH", "U", {
    "1": "FLASH_CS", "2": "SPI2_MISO", "3": "+3V3", "4": "GND",
    "5": "SPI2_MOSI", "6": "SPI2_SCK", "7": "+3V3", "8": "+3V3"
}, group_id=g)
cap(PG, "C_100N", "+3V3", "GND", g)
res(PG, "R_10K", "+3V3", "FLASH_CS", g)  # CS pull-up

g = "RTC_EEPROM"
# DS3231SN SOIC-16: 16 SCL, 15 SDA, 14 VBAT, 13 GND, 2 VCC; others NC (unconnected)
add_comp(PG, "RTC", "U", {"16": "I2C1_SCL", "15": "I2C1_SDA", "14": "VBAT", "13": "GND", "2": "+3V3"}, group_id=g)
cap(PG, "C_100N", "+3V3", "GND", g)
# AT24C32D SOIC-8: 1 A0,2 A1,3 A2,4 GND,5 SDA,6 SCL,7 WP,8 Vcc
add_comp(PG, "EEPROM", "U", {"1": "GND", "2": "GND", "3": "GND", "4": "GND", "5": "I2C1_SDA", "6": "I2C1_SCL", "7": "GND", "8": "+3V3"}, group_id=g)
cap(PG, "C_100N", "+3V3", "GND", g)
res(PG, "R_4K7", "I2C1_SCL", "+3V3", g)
res(PG, "R_4K7", "I2C1_SDA", "+3V3", g)
# External CR1220 battery pack via 2P screw terminal (pin1 VBAT '+', pin2 GND '-') + Schottky anti-backfeed from +3V3
add_comp(PG, "CONN_2P", "J", {"1": "VBAT", "2": "GND"}, group_id="VBAT_IN")
add_comp(PG, "D_BAT54S", "D", {"K": "VBAT", "A": "+3V3"}, group_id="VBAT_IN")

g = "EXT_WDG"
# TPL5010 SOT-23-6: 1 VDD, 2 GND, 3 DELAY/M_RST (R to GND), 4 DONE (wdi pulse), 5 WAKE (NC), 6 RSTn (open-drain to NRST)
add_comp(PG, "WDT", "U", {"1": "+3V3", "2": "GND", "3": "WD_DELAY", "4": "WDT_WDI", "6": "NRST"}, group_id=g)
res(PG, "R_16K9", "WD_DELAY", "GND", g)  # ~30s watchdog interval
cap(PG, "C_100N", "+3V3", "GND", g)

# ================= PAGE 10: TTS NORTH IO =================
PG = "10_TTS_North_IO"
g = "TTS_IF"
# TTS 5P terminal: 1 +3V3, 2 GND, 3 MCU_USART6_TX(PC6 -> TTS RXD), 4 MCU_USART6_RX(PC7 <- TTS TXD), 5 TTS_BUSY(PC8)
# Use extra_peripheral_net_map net names for PC6/PC7/PC8 (USART6_TX / USART6_RX / TTS_BUSY)
ep_net_by_port = {e["mcu_port"]: e["net"] for e in extra_map}
add_comp(PG, "CONN_5P", "J", {
    "1": "+3V3", "2": "GND",
    "3": ep_net_by_port["PC6"], "4": ep_net_by_port["PC7"], "5": ep_net_by_port["PC8"]
}, group_id=g)

g = "NORTH_IF"
# UART5 4P header: 1 +3V3, 2 GND, 3 UART5_TX(PC12), 4 UART5_RX(PD2)
add_comp(PG, "HDR_4P", "J", {
    "1": "+3V3", "2": "GND",
    "3": ep_net_by_port["PC12"], "4": ep_net_by_port["PD2"]
}, group_id=g)

# Status LEDs (high-active GPIO -> R 1k -> LED A -> LED K -> GND, per pinName A/K)
for label, key, mcu_net in [("LED_RUN", "LED_G", ep_net_by_port["PF11"]), ("LED_FLT", "LED_R", ep_net_by_port["PF12"]), ("LED_COM", "LED_Y", ep_net_by_port["PF13"])]:
    gid = label
    n_a = f"{label}_A"
    add_comp(PG, key, "LED", {"A": n_a, "K": "GND"}, group_id=gid)
    res(PG, "R_1K", mcu_net, n_a, gid)

# Local buzzer driver: Q_BZ NPN, R_b 1k from PF14 net (BUZZER_DRV) to base, R_pd 10k pulldown; buzzer pin1 +5V_SYS, pin2 BZ_DRV; flyback diode K->+5V_SYS, A->BZ_DRV
g = "BUZZER_DRV"
n_bz_in = ep_net_by_port["PF14"]
n_bz_base = "BZ_BASE"
n_bz_c = "BZ_COIL_LOW"
res(PG, "R_1K", n_bz_in, n_bz_base, g)
res(PG, "R_10K", n_bz_base, "GND", g)
add_comp(PG, "Q_NPN", "Q", {"B": n_bz_base, "E": "GND", "C": n_bz_c}, group_id=g)
add_comp(PG, "BUZZER", "LS", {"1": "+5V_SYS", "2": n_bz_c}, group_id=g)
add_comp(PG, "D_1N4007", "D", {"K": "+5V_SYS", "A": n_bz_c}, group_id=g)


# All components on Ethernet DNP page are not imported into PCB
for c in components:
    if c["page"] == "04_Ethernet_DNP":
        c["dnp"] = True

# Net connectivity audit: every net assigned on MCU pins must connect to >=2 non-DNP pins (or >=2 pins overall)
from collections import defaultdict
net_members = defaultdict(list)
for c in components:
    for k_sel, net in c["pinMap"].items():
        net_members[net].append((c["designator"], k_sel, c["dnp"]))

single_mcu_nets = []
for m_net in mcu_pins.values():
    mem = net_members.get(m_net, [])
    active_mem = [x for x in mem if not x[2]]
    if len(active_mem) < 2:
        single_mcu_nets.append((m_net, mem))
print("MCU nets with <2 active PCB endpoints (must be empty):", single_mcu_nets)
assert not single_mcu_nets, f"Single-ended MCU nets found: {single_mcu_nets}"

# Sanity checks on catalog keys and duplicate designators
des_seen = set()
for c in components:
    assert c["partKey"] in catalog, f"Missing partKey {c['partKey']}"
    assert c["designator"] not in des_seen, f"Duplicate designator {c['designator']}"
    des_seen.add(c["designator"])

# Summary of PCB (non-DNP) components by type for review
pcb_comps = [c for c in components if not c["dnp"]]
page_counts = {p: sum(1 for c in components if c["page"] == p) for p in PAGES}
print("Total components (incl DNP):", len(components), "PCB components (non-DNP):", len(pcb_comps))
print("Per page counts:", json.dumps(page_counts, ensure_ascii=False))

with open(os.path.join(MB_DIR, "sch_plan.json"), "w", encoding="utf-8", newline="\n") as f:
    json.dump({"pages": PAGES, "components": components}, f, ensure_ascii=False, indent=1)
print("Saved sch_plan.json")
