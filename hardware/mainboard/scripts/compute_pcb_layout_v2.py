#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Structured per-channel PCB layout v2 on 240x180 mm board.
Guarantees zero AABB overlap offline, tight channel clustering, straight clean corridors.
"""
import json
import os
import math

HERE = os.path.dirname(os.path.abspath(__file__))
MB_DIR = os.path.dirname(HERE)

comps = json.load(open(os.path.join(MB_DIR, "pcb_comps_bbox.json"), encoding="utf-8"))
plan = json.load(open(os.path.join(MB_DIR, "sch_plan.json"), encoding="utf-8"))
plan_by_des = {c["designator"]: c for c in plan["components"] if not c["dnp"]}

MIL = 1000.0 / 25.4
BW, BH = 240.0, 180.0

info = {}
for c in comps:
    des = c["designator"]
    bb = c["bbox"]
    w = (bb["maxX"] - bb["minX"]) / MIL
    h = (bb["maxY"] - bb["minY"]) / MIL
    cx, cy = (bb["minX"] + bb["maxX"]) / 2.0, (bb["minY"] + bb["maxY"]) / 2.0
    info[des] = {"w": w, "h": h, "ox": (c["x"] - cx) / MIL, "oy": (c["y"] - cy) / MIL, "pid": c["primitiveId"]}

placed = {}
occupied = []  # padded boxes


def rot_dims(w, h, ox, oy, rot):
    r = rot % 360
    if r == 90:
        return h, w, -oy, ox
    if r == 270:
        return h, w, oy, -ox
    return w, h, ox, oy


def bbox_at(des, cx, cy, rot):
    d = info[des]
    w2, h2, _, _ = rot_dims(d["w"], d["h"], d["ox"], d["oy"], rot)
    return (cx - w2 / 2, cy - h2 / 2, cx + w2 / 2, cy + h2 / 2)


def overlaps(b1, b2, tol=0.0):
    return not (b1[2] + tol <= b2[0] or b2[2] + tol <= b1[0] or b1[3] + tol <= b2[1] or b2[3] + tol <= b1[1])


def can_place(des, cx, cy, rot, pad=1.2, edge=2.2):
    bb = bbox_at(des, cx, cy, rot)
    if bb[0] < edge or bb[1] < edge or bb[2] > BW - edge or bb[3] > BH - edge:
        return False
    pbb = (bb[0] - pad / 2, bb[1] - pad / 2, bb[2] + pad / 2, bb[3] + pad / 2)
    for o in occupied:
        if overlaps(pbb, o):
            return False
    return True


def place_at(des, cx, cy, rot=0, pad=1.2, force=False):
    bb = bbox_at(des, cx, cy, rot)
    pbb = (bb[0] - pad / 2, bb[1] - pad / 2, bb[2] + pad / 2, bb[3] + pad / 2)
    if not force:
        for o in occupied:
            if overlaps(pbb, o):
                raise RuntimeError(f"Overlap at {des} ({cx:.1f},{cy:.1f},rot={rot}) bb={tuple(round(v,2) for v in bb)}")
    placed[des] = (cx, cy, rot)
    occupied.append(pbb)


def find_slot(des, ax, ay, rots=(0, 90), pad=1.3):
    # Candidate points: spiral square grid near anchor (step 2mm), prefer exact (ax,ay) then expanding rings
    pts = [(ax, ay)]
    for r in [2, 4, 6, 8, 10, 13, 16, 20, 24, 28, 34, 40, 48, 58]:
        coords_1d = [ax + k * r / max(1, int(r / 3)) for k in range(-int(r / 3), int(r / 3) + 1)]
        # ring points at radius r
        ring = []
        kmax = max(8, int(8 * r / 6))
        for k in range(kmax):
            ang = 2 * math.pi * k / kmax
            ring.append((ax + r * math.cos(ang), ay + r * math.sin(ang)))
        pts.extend(ring)
    # Deduplicate rounded candidates and sort by distance to (ax, ay)
    uniq = {}
    for x, y in pts:
        key = (round(x, 1), round(y, 1))
        uniq[key] = key
    sorted_pts = sorted(uniq.values(), key=lambda p: (p[0] - ax) ** 2 + (p[1] - ay) ** 2)
    for r in rots:
        for x, y in sorted_pts:
            if can_place(des, x, y, r, pad):
                return (x, y, r)
    raise RuntimeError(f"No free slot found for {des} near ({ax:.1f},{ay:.1f})")


def grp_num(g):
    import re
    m = re.findall(r"\d+", g)
    return int(m[-1]) if m else 0


des_by_group = {}
for des, c in plan_by_des.items():
    des_by_group.setdefault(c["group"], []).append(des)

# 1. Board edge terminals
top_groups = sorted([g for g in des_by_group if g.startswith("DI_TERM_") and grp_num(g) <= 13], key=grp_num)[:4]
bot_groups = sorted([g for g in des_by_group if g.startswith("DI_TERM_") and grp_num(g) > 13], key=grp_num)[:4]
edge_xs = [60.0, 90.0, 120.0, 150.0]
for gn, x in zip(top_groups, edge_xs):
    place_at(des_by_group[gn][0], x, BH - 8.2, 0, pad=1.4)
for gn, x in zip(bot_groups, edge_xs):
    place_at(des_by_group[gn][0], x, 8.2, 0, pad=1.4)

rs_groups = sorted([g for g in des_by_group if g.startswith("RS485_CH")], key=grp_num)
left_ys = [136.0, 112.0, 88.0, 64.0]
for gn, ly in zip(rs_groups, left_ys):
    jdes = [d for d in des_by_group[gn] if plan_by_des[d]["partKey"] == "CONN_3P"][0]
    place_at(jdes, 8.8, ly, 90, pad=1.4)

pwr_j = [d for d in des_by_group["PWR_IN"] if plan_by_des[d]["partKey"] == "CONN_2P"][0]
place_at(pwr_j, 8.5, 36.0, 90, pad=1.4)

do_term_ys = {}
for dnum in range(1, 13):
    jdes = des_by_group[f"DO{dnum}_TERM"][0]
    ty = 160.0 - (dnum - 1) * (140.0 / 11.0)
    do_term_ys[dnum] = ty
    place_at(jdes, BW - 8.8, ty, 90, pad=1.4)

# Mounting hole keepouts added AFTER fixed terminals? Add now only as obstacle for slot finder:
holes_mm = [(6.5, 6.5), (BW - 6.5, 6.5), (6.5, BH - 6.5), (BW - 6.5, BH - 6.5)]
for hx, hy in holes_mm:
    occupied.append((hx - 5.5, hy - 5.5, hx + 5.5, hy + 5.5))

# 2. Relays & per-channel driver slots aligned 1:1 with DO terminals
for dnum in range(1, 13):
    ty = do_term_ys[dnum]
    rdes = [d for d in des_by_group[f"DO{dnum}"] if plan_by_des[d]["partKey"] == "RELAY_24V"][0]
    place_at(rdes, 211.0, ty, 0, pad=1.3, force=False)
    # 6 driver parts in fixed 3-col x 2-row mini grid to the left of relay
    others = [d for d in des_by_group[f"DO{dnum}"] if d != rdes]
    # Order for neat placement: Q, D_fly, R_base, R_pd, LED, R_led
    others.sort(key=lambda d: {"Q": 0, "D": 1, "LED": 2}.get(d[0].rstrip("0123456789") if not d.startswith("LED") else "LED", 3))
    # Better explicit key ordering by partKey
    pk_order = {"Q_NPN": 0, "D_1N4007": 1, "R_1K": 2, "R_10K": 3, "LED_R": 4, "R_4K7": 5}
    others.sort(key=lambda d: pk_order.get(plan_by_des[d]["partKey"], 9))
    slot_xs = [176.5, 185.5, 194.5]
    slot_ys = [ty - 3.0, ty + 3.0]
    slots = [(sx, sy) for sy in slot_ys for sx in slot_xs]
    for d, (sx, sy) in zip(others, slots):
        assert can_place(d, sx, sy, 0, pad=1.0), f"Driver slot conflict for {d} at ({sx},{sy})"
        place_at(d, sx, sy, 0, pad=1.0)

# 3. DI 16 channels near top terminals & 16 near bottom terminals: structured channel slots
def place_di_bank(channels, y_bases):
    # channels: list of 16 ch numbers; y_bases: (row0_ybase, row1_ybase)
    for idx, ch in enumerate(channels):
        row = idx // 8
        col = idx % 8
        x_c = 44.0 + col * 16.0  # 8 cols at 44..156 (pitch 16mm)
        yb = y_bases[row]
        gid = f"DI{ch}"
        udes = [d for d in des_by_group[gid] if plan_by_des[d]["partKey"] == "OPTO"][0]
        place_at(udes, x_c, yb + 6.0, 90, pad=1.1)
        # Remaining 4 parts: R_2K2 (limit), D_1N4148 (protect), R_10K (pullup), C_1N (filter)
        pmap_pos = {
            "R_2K2": (x_c - 4.0, yb - 3.0),
            "D_1N4148": (x_c + 4.0, yb - 3.0),
            "R_10K": (x_c - 4.0, yb - 9.0),
            "C_1N": (x_c + 4.0, yb - 9.0),
        }
        for d in [d for d in des_by_group[gid] if d != udes]:
            pk = plan_by_des[d]["partKey"]
            tx, ty2 = pmap_pos[pk]
            assert can_place(d, tx, ty2, 0, pad=1.0), f"DI bank overlap for {d} at ({tx},{ty2})"
            place_at(d, tx, ty2, 0, pad=1.0)


place_di_bank(list(range(1, 17)), (148.0, 122.0))   # y occupied ~ 112..157 (top terminals bottom at ~166)
place_di_bank(list(range(17, 33)), (40.0, 64.0))    # y occupied ~ 28..73 (bottom terminals top at ~13.6)

# 4. MCU in central corridor (x center 106, y center 96)
mcu_des = [d for d, c in plan_by_des.items() if c["partKey"] == "MCU"][0]
mcu_cx, mcu_cy = 106.0, 96.0
place_at(mcu_des, mcu_cx, mcu_cy, 0, pad=2.0)

# Surrounding MCU passives clustered closely around MCU on left/right/below banks
mcu_rest = []
for gname in ("MCU_CORE", "MCU_DECAP", "MCU_VDDA", "MCU_RST", "MCU_BOOT", "MCU_XTAL", "MCU_SWD"):
    mcu_rest.extend(des_by_group[gname])
mcu_rest = [d for d in mcu_rest if d != mcu_des]

# SWD header on top of MCU
swd_des = [d for d in mcu_rest if plan_by_des[d]["partKey"] == "HDR_5P"][0]
_swsp = find_slot(swd_des, 106.0, 112.0, rots=(0, 90), pad=1.3); place_at(swd_des, _swsp[0], _swsp[1], _swsp[2], pad=1.3)
mcu_rest = [d for d in mcu_rest if d != swd_des]

# Reset tact switch on left of MCU lower corner
sw_tact = [d for d in mcu_rest if plan_by_des[d]["partKey"] == "SW_TACT"][0]
sw_spot = find_slot(sw_tact, 87.0, 76.0, rots=(0, 90), pad=1.3)
place_at(sw_tact, sw_spot[0], sw_spot[1], sw_spot[2], pad=1.3)
mcu_rest = [d for d in mcu_rest if d != sw_tact]

# Decoupling & filter caps: place alternately left/right/below near MCU edges
caps_mcu = [d for d in mcu_rest if plan_by_des[d]["partKey"].startswith("C_")]
other_mcu = [d for d in mcu_rest if d not in caps_mcu]
cap_anchors = [(87.5, 94.0), (124.5, 94.0), (95.0, 80.5), (118.0, 80.5)]
for idx, d in enumerate(caps_mcu):
    ax, ay = cap_anchors[idx % len(cap_anchors)]
    spot = find_slot(d, ax, ay, rots=(90, 0), pad=1.2)
    place_at(d, spot[0], spot[1], spot[2], pad=1.2)

# Crystal near PH0/PH1 (left lower side of MCU) and remaining R/bead around bottom
for d in sorted(other_mcu, key=lambda d: (0 if plan_by_des[d]["partKey"] == "XTAL_8M" else 1, -(info[d]["w"]*info[d]["h"]))):
    if plan_by_des[d]["partKey"] == "XTAL_8M":
        ax, ay = (92.0, 79.0)
    else:
        ax, ay = (108.0, 79.0)
    spot = find_slot(d, ax, ay, rots=(0, 90), pad=1.2)
    place_at(d, spot[0], spot[1], spot[2], pad=1.2)

# 5. Power circuits in central corridor left (x=20..70, y=76..114), avoiding left RS485 caps zone (RS485 zone above y=114, left x<60; check collisions via find_slot)
for d in [d for d in plan_by_des if d not in placed and plan_by_des[d]["group"] in ("PWR_IN", "BUCK_5V", "LDO_3V3", "PWR_RELAY")]:
    # Larger power parts first
    pass
pwr_rest = [d for d in plan_by_des if d not in placed and plan_by_des[d]["group"] in ("PWR_IN", "BUCK_5V", "LDO_3V3", "PWR_RELAY")]
pwr_rest.sort(key=lambda d: -(info[d]["w"] * info[d]["h"]))
for d in pwr_rest:
    spot = find_slot(d, 40.0, 92.0, rots=(0, 90), pad=1.4)
    place_at(d, spot[0], spot[1], spot[2], pad=1.4)

# 6. RS485 remaining passives near each RS485 chip (chip positions anchored near left terminals x=32)
# First place 4 RS485 ICs at fixed positions next to their terminals (x=32, y aligned with left_ys)
for k in range(1, 5):
    udes = [d for d in des_by_group[f"RS485_CH{k}"] if plan_by_des[d]["partKey"] == "RS485"][0]
    # find slot near (32, left_ys[k-1])
    spot = find_slot(udes, 32.0, left_ys[k - 1], rots=(0, 90), pad=1.5)
    place_at(udes, spot[0], spot[1], spot[2], pad=1.5)

rs_rest = []
for k in range(1, 5):
    kn = k
    # group names RS485_CH1..4
    gname = f"RS485_CH{k}"
    for d in des_by_group[gname]:
        if d not in placed:
            rs_rest.append(d)
rs_rest.sort(key=lambda d: -(info[d]["w"] * info[d]["h"]))
for d in rs_rest:
    k = int(plan_by_des[d]["group"][-1])
    # anchor near its RS485 chip's placed position
    udes = [u for u in des_by_group[f"RS485_CH{k}"] if plan_by_des[u]["partKey"] == "RS485"][0]
    ux, uy, _ = placed[udes]
    spot = find_slot(d, ux, uy, rots=(0, 90), pad=1.3)
    place_at(d, spot[0], spot[1], spot[2], pad=1.3)

# 7. Remaining groups: MEM/RTC/WDG/TTS/North/LED/Buzzer -> central-right corridor (x=134..168, y=75..114) and free spaces nearby
remaining = [d for d in plan_by_des if d not in placed]
zone_anchor = {
    "SPI_FLASH": (138.0, 104.0),
    "RTC_EEPROM": (140.0, 94.0),
    "VBAT_IN": (140.0, 84.0),
    "EXT_WDG": (152.0, 104.0),
    "TTS_IF": (160.0, 96.0),
    "NORTH_IF": (152.0, 86.0),
    "LED_RUN": (146.0, 78.0),
    "LED_FLT": (152.0, 78.0),
    "LED_COM": (158.0, 78.0),
    "BUZZER_DRV": (156.0, 82.0),
}
remaining.sort(key=lambda d: -(info[d]["w"] * info[d]["h"]))
for d in remaining:
    g = plan_by_des[d]["group"]
    ax, ay = zone_anchor.get(g, (150.0, 92.0))
    spot = find_slot(d, ax, ay, rots=(0, 90), pad=1.3)
    place_at(d, spot[0], spot[1], spot[2], pad=1.3)

# ---- Verify offline ----
assert set(placed.keys()) == set(plan_by_des.keys()), "Missing components in placement!"
boxes = {d: bbox_at(d, placed[d][0], placed[d][1], placed[d][2]) for d in placed}
dl = sorted(boxes.keys())
ov = 0
for i in range(len(dl)):
    for j in range(i + 1, len(dl)):
        if overlaps(boxes[dl[i]], boxes[dl[j]]):
            ov += 1
            print("OVERLAP:", dl[i], boxes[dl[i]], dl[j], boxes[dl[j]])
print(f"Offline verification: placed={len(placed)}, overlaps={ov}")
assert ov == 0

# Convert to EDA mil target positions
OX, OY = 10000.0, 10000.0
moves = []
for d, (cx, cy, rot) in placed.items():
    dd = info[d]
    w2, h2, oxr, oyr = rot_dims(dd["w"], dd["h"], dd["ox"], dd["oy"], rot)
    ax = OX + cx * MIL + oxr * MIL
    ay = OY + cy * MIL + oyr * MIL
    moves.append({"designator": d, "primitiveId": dd["pid"], "x": round(ax, 2), "y": round(ay, 2), "rotation": rot})

json.dump({"originMil": [OX, OY], "wMil": BW * MIL, "hMil": BH * MIL, "moves": moves},
          open(os.path.join(MB_DIR, "pcb_layout_moves_v2.json"), "w", encoding="utf-8"), indent=1)
print("Saved v2 layout moves:", len(moves))
