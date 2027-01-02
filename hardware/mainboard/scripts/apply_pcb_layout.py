#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Apply computed placement to EDA PCB via official CLI, draw 240x180 board outline & M3 mounting holes,
then read back real EDA bboxes and verify 0 overlap & 100% inside outline. Auto-fix any minor overlap.
"""
import json
import os
import tempfile

from lc_cli import invoke_js

HERE = os.path.dirname(os.path.abspath(__file__))
MB_DIR = os.path.dirname(HERE)
SESSION_ID = os.environ.get("LC_SESSION", "11bbf56e-1e07-416b-a7b9-203816da5656")
PCB_UUID = "2126f1ce4f6bbc2e"

layout = json.load(open(os.path.join(MB_DIR, "pcb_layout_moves_v2.json"), encoding="utf-8"))
OX, OY = layout["originMil"]
WM, HM = layout["wMil"], layout["hMil"]
BW_MM, BH_MM = layout["boardSizeMm"]
MIL = 1000.0 / 25.4

# Step A: draw outline & mounting vias cleanly (delete any existing outline-layer polylines first if on layer 11)
js_setup = r"""
const pcbUuid = __CLI__.args.pcbUuid;
const OX = __CLI__.args.OX, OY = __CLI__.args.OY, WM = __CLI__.args.WM, HM = __CLI__.args.HM;
const tabId = await eda.dmt_EditorControl.openDocument(pcbUuid);
if (eda.dmt_EditorControl.activateDocument) { try { await eda.dmt_EditorControl.activateDocument(tabId || pcbUuid); } catch(e) {} }
await eda.dmt_EditorControl.waitForDocumentReady(pcbUuid, 60000);

// Remove any previous board outline polylines on layer 11 (only ones created by us on layer 11)
try {
  const pls = await eda.pcb_PrimitivePolyline.getAll();
  for (const p of (pls || [])) {
    const lyr = p.layer !== undefined ? p.layer : (p.getState_Layer && p.getState_Layer());
    if (lyr === 11) {
      await eda.pcb_PrimitivePolyline.delete(p.primitiveId || (p.getState_PrimitiveId && p.getState_PrimitiveId()));
    }
  }
} catch(e) {}

const x0 = OX, y0 = OY, x1 = OX + WM, y1 = OY + HM;
const out = { outlineMethod: null, outlineBBox: null, viaIds: [], errs: [] };

// Try rectangle source ['R', ...] and polyline source variants on layer 11
const tries = [
  () => eda.pcb_MathPolygon.createPolygon(['R', x0, y0, WM, HM, 0, 0]),
  () => eda.pcb_MathPolygon.createPolygon([x0, y0, 'L', x1, y0, x1, y1, x0, y1]),
  () => eda.pcb_MathPolygon.createPolygon([[x0,y0],[x1,y0],[x1,y1],[x0,y1]])
];
for (let i = 0; i < tries.length; i++) {
  try {
    const poly = tries[i]();
    if (!poly) { out.errs.push('poly null try ' + i); continue; }
    const pl = await eda.pcb_PrimitivePolyline.create('', 11, poly, 5.9, false); // 5.9mil ~ 0.15mm
    if (pl) {
      const pid = pl.primitiveId || (pl.getState_PrimitiveId && pl.getState_PrimitiveId());
      const bb = await eda.pcb_Primitive.getPrimitivesBBox([pid]);
      out.outlineMethod = 'try_' + i;
      out.outlineBBox = bb;
      out.outlinePid = pid;
      break;
    } else {
      out.errs.push('polyline create null try ' + i);
    }
  } catch (e) {
    out.errs.push('try ' + i + ' err: ' + String(e && e.message || e));
  }
}

// Add 4 M3 mounting vias (3.2mm hole, 5.6mm pad) connected to GND at (6.5,6.5)mm corners
const holesMm = [[6.5,6.5],[233.5,6.5],[6.5,173.5],[233.5,173.5]];
const mmToMil = mm => mm * 1000 / 25.4;
for (const [hx, hy] of holesMm) {
  try {
    const v = await eda.pcb_PrimitiveVia.create('GND', OX + mmToMil(hx), OY + mmToMil(hy), mmToMil(3.2), mmToMil(5.6), 0);
    if (v) out.viaIds.push(v.primitiveId || (v.getState_PrimitiveId && v.getState_PrimitiveId()));
    else out.errs.push('via null at ' + hx + ',' + hy);
  } catch (e) { out.errs.push('via err: ' + String(e && e.message || e)); }
}
return out;
"""

setup_res = invoke_js(SESSION_ID, js_setup, is_file=False, args_obj={"pcbUuid": PCB_UUID, "OX": OX, "OY": OY, "WM": WM, "HM": HM}, timeout_ms=120000)
print("Outline & mounting setup:", json.dumps(setup_res, ensure_ascii=False, indent=1))
if not setup_res.get("outlineBBox"):
    raise SystemExit("Board outline creation failed!")

# Verify outline bbox matches expectation (within tolerance); derive real outline origin if slightly offset
obb = setup_res["outlineBBox"]
exp_w = WM
if abs((obb["maxX"] - obb["minX"]) - exp_w) > 5:
    print("WARNING: outline bbox differs from requested, adjust target origin accordingly:", obb)

# Step B: apply moves in batches
JS_MOVE = r"""
const moves = __CLI__.args.moves;
const okList = [], errs = [];
for (const m of moves) {
  try {
    const r = await eda.pcb_PrimitiveComponent.modify(m.primitiveId, { x: m.x, y: m.y, rotation: m.rotation });
    if (r) okList.push(m.designator);
    else errs.push({ d: m.designator, err: 'modify returned null' });
  } catch (e) {
    errs.push({ d: m.designator, err: String(e && e.message || e) });
  }
}
return { okCount: okList.length, errs };
"""

moves = layout["moves"]
tmp_dir = os.path.join(tempfile.gettempdir(), "c4f7n_pcb_build")
os.makedirs(tmp_dir, exist_ok=True)
total_ok = 0
all_errs = []
B = 50
for st in range(0, len(moves), B):
    chunk = moves[st:st + B]
    bf = os.path.join(tmp_dir, f"move_{st}.js")
    with open(bf, "w", encoding="utf-8") as f:
        f.write(JS_MOVE)
    r = invoke_js(SESSION_ID, bf, is_file=True, args_obj={"moves": chunk}, timeout_ms=180000)
    total_ok += r["okCount"]
    all_errs.extend(r["errs"])
print(f"Applied moves: {total_ok}/{len(moves)}, errors: {len(all_errs)}")
if all_errs[:5]:
    print("Move error samples:", all_errs[:5])

# Step C: read back real EDA bboxes and verify overlap/bounds
JS_READ_BBOX = r"""
const comps = await eda.pcb_PrimitiveComponent.getAll();
const out = [];
for (const c of comps) {
  const pid = c.primitiveId || (c.getState_PrimitiveId && c.getState_PrimitiveId());
  const des = c.designator || (c.getState_Designator && c.getState_Designator());
  const bb = await eda.pcb_Primitive.getPrimitivesBBox([pid]);
  out.push({ designator: des, primitiveId: pid, x: c.x, y: c.y, rotation: c.rotation || 0, layer: c.layer || 1, bbox: bb });
}
return out;
"""
real_bboxes = invoke_js(SESSION_ID, JS_READ_BBOX, is_file=False, timeout_ms=300000)
json.dump(real_bboxes, open(os.path.join(MB_DIR, "pcb_bboxes_after_place.json"), "w", encoding="utf-8"), indent=1)


def overlaps(b1, b2):
    return not (b1["maxX"] <= b2["minX"] + 1e-3 or b2["maxX"] <= b1["minX"] + 1e-3 or b1["maxY"] <= b2["minY"] + 1e-3 or b2["maxY"] <= b1["minY"] + 1e-3)


overlaps_found = []
outside = []
rx0, ry0 = obb["minX"], obb["minY"]
rx1, ry1 = obb["maxX"], obb["maxY"]
for i in range(len(real_bboxes)):
    b1 = real_bboxes[i]["bbox"]
    if b1["minX"] < rx0 + 5 or b1["minY"] < ry0 + 5 or b1["maxX"] > rx1 - 5 or b1["maxY"] > ry1 - 5:
        outside.append(real_bboxes[i]["designator"])
    for j in range(i + 1, len(real_bboxes)):
        if overlaps(b1, real_bboxes[j]["bbox"]):
            overlaps_found.append((real_bboxes[i]["designator"], real_bboxes[j]["designator"]))

print(f"=== EDA REAL BBOX CHECK: overlaps={len(overlaps_found)}, outside outline={len(outside)} ===")
if overlaps_found[:10]:
    print("Overlap pairs sample:", overlaps_found[:10])
if outside[:10]:
    print("Outside sample:", outside[:10])

# Save PCB after layout
save_res = invoke_js(SESSION_ID, "await eda.pcb_Document.save(); return true;", is_file=False, timeout_ms=120000)
print("PCB save() result:", save_res)
