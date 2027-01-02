#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Step 3: Generate short net-named stubs from real pin geometry, run exact geometric
intersection & pin-collision checks offline, write wires via official Source API,
export real EDA netlist and reconcile pin-by-pin with expected nets.
"""
import json
import os
import tempfile
import time

from lc_cli import invoke_js

HERE = os.path.dirname(os.path.abspath(__file__))
MB_DIR = os.path.dirname(HERE)
SESSION_ID = os.environ.get("LC_SESSION", "11bbf56e-1e07-416b-a7b9-203816da5656")

plan = json.load(open(os.path.join(MB_DIR, "sch_plan.json"), encoding="utf-8"))
proj_info = json.load(open(os.path.join(MB_DIR, "project_info.json"), encoding="utf-8"))
placed_pins = json.load(open(os.path.join(MB_DIR, "placed_pins.json"), encoding="utf-8"))

PROJECT_ID = proj_info["projectUuid"]
SCH_NAME = proj_info["schName"]
PAGE_NAME = {p: proj_info["pages"][p]["name"] for p in plan["pages"]}
DES_TO_PAGE = {c["designator"]: c["page"] for c in plan["components"]}
PINMAP_BY_DES = {c["designator"]: c["pinMap"] for c in plan["components"]}


def resolve_net_for_pin(pin_map, pin):
    # Priority: pinName first, then pinNumber (all our pinMaps use letter keys or consistent numeric pins)
    if pin["pinName"] in pin_map:
        return pin_map[pin["pinName"]]
    if str(pin["pinNumber"]) in pin_map:
        return pin_map[str(pin["pinNumber"])]
    return None


# Collect all nets and verify uppercase-fold uniqueness
all_nets = set()
for pm in PINMAP_BY_DES.values():
    for n in pm.values():
        if n:
            all_nets.add(n)
upper_list = [n.upper() for n in all_nets]
if len(upper_list) != len(set(upper_list)):
    seen = {}
    dups = []
    for n in all_nets:
        u = n.upper()
        if u in seen and seen[u] != n:
            dups.append((seen[u], n))
        seen[u] = n
    raise SystemExit(f"Net names collide when uppercased (would short in EDA!): {dups}")
print(f"Net-name uppercase-fold check passed: {len(all_nets)} distinct nets (no case-fold collisions).")


def make_stub(pin, length):
    x, y = pin["x"], pin["y"]
    bb = pin.get("bodyBBox") or {"minX": x - 10, "maxX": x + 10, "minY": y - 10, "maxY": y + 10}
    cx = (bb["minX"] + bb["maxX"]) / 2.0
    cy = (bb["minY"] + bb["maxY"]) / 2.0
    side = pin.get("side", "")
    dx, dy = 0.0, 0.0
    if side == "left":
        dx = -length if x <= cx else length
    elif side == "right":
        dx = length if x >= cx else -length
    elif side == "top":
        dy = -length if y <= cy else length
    elif side == "bottom":
        dy = length if y >= cy else -length
    else:
        dx = -length if x <= cx else length
    # Snap endpoint to integer (or .5 if pin was .5) cleanly: keep exact if near integer
    x2, y2 = x + dx, y + dy
    if abs(x2 - round(x2)) < 1e-6:
        x2 = int(round(x2))
    if abs(y2 - round(y2)) < 1e-6:
        y2 = int(round(y2))
    return [x, y, x2, y2]


def sgn(v):
    return 1 if v > 0 else (-1 if v < 0 else 0)


def on_seg(px, py, x1, y1, x2, y2):
    return min(x1, x2) - 1e-6 <= px <= max(x1, x2) + 1e-6 and min(y1, y2) - 1e-6 <= py <= max(y1, y2) + 1e-6


def seg_cross(s1, s2):
    """Exact integer-scaled segment intersection (incl endpoints & collinear overlap)."""
    ax1, ay1, ax2, ay2 = [int(round(v * 2)) for v in s1]
    bx1, by1, bx2, by2 = [int(round(v * 2)) for v in s2]

    def cross(x1, y1, x2, y2, x3, y3):
        return (x2 - x1) * (y3 - y1) - (y2 - y1) * (x3 - x1)

    d1 = cross(ax1, ay1, ax2, ay2, bx1, by1)
    d2 = cross(ax1, ay1, ax2, ay2, bx2, by2)
    d3 = cross(bx1, by1, bx2, by2, ax1, ay1)
    d4 = cross(bx1, by1, bx2, by2, ax2, ay2)

    if ((d1 > 0 and d2 < 0) or (d1 < 0 and d2 > 0)) and ((d3 > 0 and d4 < 0) or (d3 < 0 and d4 > 0)):
        return True
    if d1 == 0 and on_seg(bx1 / 2, by1 / 2, ax1 / 2, ay1 / 2, ax2 / 2, ay2 / 2):
        return True
    if d2 == 0 and on_seg(bx2 / 2, by2 / 2, ax1 / 2, ay1 / 2, ax2 / 2, ay2 / 2):
        return True
    if d3 == 0 and on_seg(ax1 / 2, ay1 / 2, bx1 / 2, by1 / 2, bx2 / 2, by2 / 2):
        return True
    if d4 == 0 and on_seg(ax2 / 2, ay2 / 2, bx1 / 2, by1 / 2, bx2 / 2, by2 / 2):
        return True
    return False


def point_hits_seg(px, py, seg):
    x1, y1, x2, y2 = seg
    if abs(x1 - x2) < 1e-6 and abs(y1 - y2) < 1e-6:
        return abs(px - x1) < 1e-6 and abs(py - y1) < 1e-6
    if abs((px - x1) * (y2 - y1) - (py - y1) * (x2 - x1)) < 1e-6 and on_seg(px, py, x1, y1, x2, y2):
        return True
    return False


# Build desired pin->net per component and stub list with adaptive lengths
stub_items = []  # dicts with des, pinNumber, net, line, length
pin_lookup = {}  # (des, pinNumber) -> pin

for des, pins in placed_pins.items():
    if not isinstance(pins, list):
        raise SystemExit(f"Pins missing for {des}: {pins}")
    pin_map = PINMAP_BY_DES[des]
    for p in pins:
        pin_lookup[(des, str(p["pinNumber"]))] = p
        net = resolve_net_for_pin(pin_map, p)
        if net:
            stub_items.append({
                "des": des, "pinNumber": str(p["pinNumber"]), "pinName": p["pinName"],
                "net": net, "page": DES_TO_PAGE[des], "L": 25.0, "line": make_stub(p, 25.0)
            })

print(f"Total net-assigned stubs to draw: {len(stub_items)}")

# Geometric conflict resolution per page: different-net wire-wire intersections or hitting foreign pins
for page in plan["pages"]:
    page_stubs = [s for s in stub_items if s["page"] == page]
    page_pins_all = [(k, p["x"], p["y"], resolve_net_for_pin(PINMAP_BY_DES[k[0]], p)) for k, p in pin_lookup.items() if DES_TO_PAGE[k[0]] == page]

    for attempt_len in (25.0, 12.0, 8.0, 5.0):
        for s in page_stubs:
            p = pin_lookup[(s["des"], s["pinNumber"])]
            s["line"] = make_stub(p, attempt_len)
            s["L"] = attempt_len

        conflicts = 0
        for i in range(len(page_stubs)):
            a = page_stubs[i]
            for j in range(i + 1, len(page_stubs)):
                b = page_stubs[j]
                if a["net"] == b["net"]:
                    continue
                if seg_cross(a["line"], b["line"]):
                    conflicts += 1
        # Check stubs hitting foreign pins (other than own start point) with different net
        pin_hits = 0
        for s in page_stubs:
            x1, y1 = s["line"][0], s["line"][1]
            for (des_p, pn_p), px, py, pnet in page_pins_all:
                if des_p == s["des"] and pn_p == s["pinNumber"]:
                    continue
                if pnet == s["net"]:
                    continue
                if point_hits_seg(px, py, s["line"]):
                    pin_hits += 1
        print(f"  Page {page} L={attempt_len}: cross-net wire intersections={conflicts}, foreign-pin hits={pin_hits}")
        if conflicts == 0 and pin_hits == 0:
            break
    if conflicts != 0 or pin_hits != 0:
        raise SystemExit(f"Geometric stub conflicts remain on page {page}: {conflicts}, {pin_hits}")

expected_pin_nets = {}
for s in stub_items:
    expected_pin_nets.setdefault(s["des"], {})[str(s["pinNumber"])] = s["net"].upper()
json.dump(expected_pin_nets, open(os.path.join(MB_DIR, "expected_pin_nets.json"), "w", encoding="utf-8"), indent=1)

# Write wires in batches per page
JS_WIRE_BATCH = r"""
const ws = __CLI__.args.wires;
const projId = __CLI__.args.projectId;
const schName = __CLI__.args.schName;
const pageName = __CLI__.args.pageName;
let okCnt = 0;
const errs = [];
for (const w of ws) {
  try {
    const r = await eda.sch_SourcePrimitiveWire.add({
      projectId: projId, schematicName: schName, pageName: pageName,
      line: w.line, net: w.net
    });
    if (r && r.ok) okCnt++;
    else errs.push(r);
  } catch (e) {
    errs.push(String(e && e.message || e));
  }
}
return { okCnt, errs };
"""

tmp_dir = os.path.join(tempfile.gettempdir(), "c4f7n_sch_build")
os.makedirs(tmp_dir, exist_ok=True)

total_wire_ok = 0
total_wire_err = []
for page in plan["pages"]:
    p_stubs = [{"line": s["line"], "net": s["net"]} for s in stub_items if s["page"] == page]
    pname = PAGE_NAME[page]
    W = 250
    for st in range(0, len(p_stubs), W):
        chunk = p_stubs[st:st + W]
        bf = os.path.join(tmp_dir, f"wires_{page}_{st}.js")
        with open(bf, "w", encoding="utf-8") as f:
            f.write(JS_WIRE_BATCH)
        r = invoke_js(SESSION_ID, bf, is_file=True, args_obj={"wires": chunk, "projectId": PROJECT_ID, "schName": SCH_NAME, "pageName": pname}, timeout_ms=240000)
        total_wire_ok += r.get("okCnt", 0)
        if r.get("errs"):
            total_wire_err.extend(r["errs"][:10])
    print(f"Wrote wires on {page}: cumulative OK={total_wire_ok}")

print(f"Wire write summary: total OK={total_wire_ok}, total errors={len(total_wire_err)}")
if total_wire_err:
    print("Wire error samples:", total_wire_err[:5])
    raise SystemExit("Aborting before netlist verification due to wire write errors.")

# Export full schematic netlist from EDA and reconcile pin-by-pin
JS_NETLIST = r"""
const firstUuid = __CLI__.args.firstPageUuid;
const tabId = await eda.dmt_EditorControl.openDocument(firstUuid);
if (eda.dmt_EditorControl.activateDocument) {
  try { await eda.dmt_EditorControl.activateDocument(tabId || firstUuid); } catch(e) {}
}
await eda.dmt_EditorControl.waitForDocumentReady(firstUuid, 30000);
await new Promise(r => setTimeout(r, 3000));
const s = await eda.sch_Netlist.getNetlist('JLCEDA');
return s;
"""
netlist_str = invoke_js(SESSION_ID, JS_NETLIST, is_file=False, args_obj={"firstPageUuid": proj_info["pages"]["01_Power"]["uuid"]}, timeout_ms=180000)
if isinstance(netlist_str, dict):
    netlist_str = json.dumps(netlist_str, ensure_ascii=False)
json.dump(json.loads(netlist_str), open(os.path.join(MB_DIR, "netlist_verified.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

nj = json.loads(netlist_str)
actual_by_des = {}
dnp_props = {}
for comp_id, comp in (nj.get("components") or {}).items():
    props = comp.get("props") or {}
    des = props.get("Designator")
    if not des:
        continue
    pins_map = {}
    for pn, pinfo in (comp.get("pinInfoMap") or {}).items():
        pins_map[str(pn)] = str(pinfo.get("net") or "").upper()
    actual_by_des[des] = pins_map
    dnp_props[des] = props.get("Convert to PCB")

print("Netlist components count:", len(actual_by_des))
mismatches = []
checked_cnt = 0
for des, pmap in expected_pin_nets.items():
    apm = actual_by_des.get(des, {})
    for pn, exp_net in pmap.items():
        checked_cnt += 1
        act_net = apm.get(pn, "")
        if act_net != exp_net.upper():
            mismatches.append({"des": des, "pin": pn, "expected": exp_net.upper(), "actual": act_net})

extra_connected = []
for des, apm in actual_by_des.items():
    expm = expected_pin_nets.get(des, {})
    for pn, anet in apm.items():
        if anet and pn not in expm:
            extra_connected.append((des, pn, anet))

dnp_yes = [d for d in dnp_props if any(c["designator"] == d and c["dnp"] for c in plan["components"]) and str(dnp_props[d]).lower() not in ("no", "false", "0")]

print(f"=== PIN-BY-PIN RECONCILIATION: checked {checked_cnt} assigned pins ===")
print(f"Mismatches: {len(mismatches)} | Unexpected connected pins: {len(extra_connected)} | DNP still converting to PCB: {len(dnp_yes)}")
if mismatches[:25]:
    print("Sample mismatches:", json.dumps(mismatches[:25], ensure_ascii=False, indent=1))
if extra_connected[:15]:
    print("Sample extra connected:", extra_connected[:15])
if dnp_yes:
    print("DNP devices with Convert to PCB != no:", dnp_yes[:20], "sample prop value:", dnp_props.get(dnp_yes[0]))

report = {
    "checkedAssignedPins": checked_cnt,
    "mismatches": mismatches,
    "unexpectedConnectedCount": len(extra_connected),
    "unexpectedConnectedSample": extra_connected[:30],
    "dnpStillConvertToPcb": dnp_yes,
    "wiresWrittenOk": total_wire_ok
}
json.dump(report, open(os.path.join(MB_DIR, "netlist_reconcile_report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
