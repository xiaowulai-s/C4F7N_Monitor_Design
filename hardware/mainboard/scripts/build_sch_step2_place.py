#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Step 2: Place all schematic components via official Source API in batches,
then read back exact pin geometry (absolute x, y, pinName, pinNumber, side, bodyBBox)
for every placed component and persist to placed_pins.json.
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
catalog = json.load(open(os.path.join(MB_DIR, "catalog_verified.json"), encoding="utf-8"))

PROJECT_ID = proj_info["projectUuid"]
SCH_NAME = proj_info["schName"]


def rel_pin_bbox(part_key):
    g = catalog[part_key]["geometry"][0]
    bb = g["bodyBBox"]
    xs = [p["x"] for p in g["pins"]] + [bb["minX"], bb["maxX"]]
    ys = [p["y"] for p in g["pins"]] + [bb["minY"], bb["maxY"]]
    return min(xs), max(xs), min(ys), max(ys)


# Compute coordinates per page using group-aware shelf packing
coords = {}
for page in plan["pages"]:
    page_comps = [c for c in plan["components"] if c["page"] == page]
    # Stable sort by group so functional parts stay close together
    page_comps.sort(key=lambda c: (c["group"], c["partKey"], c["designator"]))

    cursor_x = 140.0
    cursor_y = 180.0
    row_h = 0.0
    max_x_page = 2400.0

    for c in page_comps:
        rx0, rx1, ry0, ry1 = rel_pin_bbox(c["partKey"])
        # Special large space for MCU (144 pins)
        if c["partKey"] == "MCU":
            cw = (rx1 - rx0) + 220.0
            ch = (ry1 - ry0) + 120.0
        else:
            cw = max(135.0, (rx1 - rx0) + 130.0)
            ch = max(105.0, (ry1 - ry0) + 110.0)

        if cursor_x + cw > max_x_page and cursor_x > 200:
            cursor_x = 140.0
            cursor_y += row_h + 25.0
            row_h = 0.0

        # Anchor position so that pin bbox center sits at cell center (rounded to 10 grid)
        ax = round((cursor_x + cw / 2.0 - (rx0 + rx1) / 2.0) / 10.0) * 10
        ay = round((cursor_y + ch / 2.0 - (ry0 + ry1) / 2.0) / 10.0) * 10

        coords[c["designator"]] = {"x": ax, "y": ay, "page": page}
        cursor_x += cw
        if ch > row_h:
            row_h = ch

    max_y = max(v["y"] for v in coords.values() if v["page"] == page)
    print(f"Page {page}: {len(page_comps)} comps, estimated bottom y ~ {cursor_y + row_h:.0f} (max anchor y={max_y})")

json.dump(coords, open(os.path.join(MB_DIR, "placement_coords.json"), "w", encoding="utf-8"), indent=1)

# Build placement jobs
jobs = []
for c in plan["components"]:
    pkey = c["partKey"]
    info = catalog[pkey]
    pos = coords[c["designator"]]
    pname = proj_info["pages"][pos["page"]]["name"]
    props = {}
    if c.get("dnp"):
        props["Convert to PCB"] = "no"
        props["Add into BOM"] = "no"
    jobs.append({
        "designator": c["designator"],
        "partKey": pkey,
        "name": info["name"],
        "libraryUuid": info["libraryUuid"],
        "pageName": pname,
        "x": pos["x"], "y": pos["y"],
        "rotation": 0, "mirror": False,
        "dnp": bool(c.get("dnp")),
        "properties": props,
    })

JS_PLACE_BATCH = r"""
const jobs = __CLI__.args.jobs;
const projId = __CLI__.args.projectId;
const schName = __CLI__.args.schName;
const results = [];
for (const j of jobs) {
  try {
    const opts = {
      projectId: projId, schematicName: schName, pageName: j.pageName,
      libraryUuid: j.libraryUuid, name: j.name,
      x: j.x, y: j.y, rotation: j.rotation, mirror: j.mirror, designator: j.designator
    };
    if (j.properties && Object.keys(j.properties).length) opts.properties = j.properties;
    const r = await eda.sch_SourcePrimitiveComponent.add(opts);
    results.push({ designator: j.designator, ok: !!(r && r.ok), value: r && r.value ? r.value : null, error: r && r.error ? r.error : null });
  } catch (e) {
    results.push({ designator: j.designator, ok: false, error: String(e && (e.stack || e.message) || e) });
  }
}
return results;
"""

tmp_dir = os.path.join(tempfile.gettempdir(), "c4f7n_sch_build")
os.makedirs(tmp_dir, exist_ok=True)

placed_ids = {}
all_errors = []

BATCH = 35
for start in range(0, len(jobs), BATCH):
    batch = jobs[start:start + BATCH]
    bfile = os.path.join(tmp_dir, f"place_{start:04d}.js")
    with open(bfile, "w", encoding="utf-8") as f:
        f.write(JS_PLACE_BATCH)
    res = invoke_js(SESSION_ID, bfile, is_file=True, args_obj={"jobs": batch, "projectId": PROJECT_ID, "schName": SCH_NAME}, timeout_ms=180000)
    ok_cnt = 0
    for r in res:
        if r.get("ok") and r.get("value") and r["value"].get("primitiveId"):
            placed_ids[r["designator"]] = {"primitiveId": r["value"]["primitiveId"], "partKey": next(j["partKey"] for j in batch if j["designator"] == r["designator"])}
            ok_cnt += 1
        else:
            all_errors.append(r)
    print(f"Placed batch {start}..{start+len(batch)-1}: OK {ok_cnt}/{len(batch)} (total placed={len(placed_ids)})")

json.dump(placed_ids, open(os.path.join(MB_DIR, "placed_ids.json"), "w", encoding="utf-8"), indent=1)
print("Total placement errors:", len(all_errors))
if all_errors[:5]:
    print("Sample errors:", json.dumps(all_errors[:5], ensure_ascii=False))

# Wait for Source persistence to settle, then read pin geometries
JS_PINS_BATCH = r"""
const ids = __CLI__.args.items;
const projId = __CLI__.args.projectId;
const schName = __CLI__.args.schName;
const out = {};
for (const it of ids) {
  try {
    if (eda.sch_SourceDocument && eda.sch_SourceDocument.waitForPersistReady) {
      // checked once outside loop
    }
    const g = await eda.sch_SourcePin.getGeometry({ projectId: projId, schematicName: schName, pageName: it.pageName, primitiveId: it.primitiveId });
    if (g && g.ok && Array.isArray(g.value)) {
      out[it.designator] = g.value.map(p => ({
        pinId: p.pinId, pinNumber: String(p.pinNumber), pinName: p.pinName,
        x: p.x, y: p.y, side: p.side, bodyBBox: p.bodyBBox
      }));
    } else {
      out[it.designator] = { error: g && g.error ? g.error : 'EMPTY' };
    }
  } catch (e) {
    out[it.designator] = { error: String(e && e.message || e) };
  }
}
return out;
"""

time.sleep(3.0)
# Optional global persist wait
try:
    invoke_js(SESSION_ID, "if (eda.sch_SourceDocument && eda.sch_SourceDocument.waitForPersistReady) { try { await eda.sch_SourceDocument.waitForPersistReady({ projectId: __CLI__.args.projectId }); } catch(e) {} }\nreturn true;", is_file=False, args_obj={"projectId": PROJECT_ID}, timeout_ms=60000)
except Exception:
    pass

pin_items = []
for des, info in placed_ids.items():
    page = next(c["page"] for c in plan["components"] if c["designator"] == des)
    pname = proj_info["pages"][page]["name"]
    pin_items.append({"designator": des, "pageName": pname, "primitiveId": info["primitiveId"]})

placed_pins = {}
PINS_BATCH = 40
for start in range(0, len(pin_items), PINS_BATCH):
    batch = pin_items[start:start + PINS_BATCH]
    bfile = os.path.join(tmp_dir, f"pins_{start:04d}.js")
    with open(bfile, "w", encoding="utf-8") as f:
        f.write(JS_PINS_BATCH)
    res = invoke_js(SESSION_ID, bfile, is_file=True, args_obj={"items": batch, "projectId": PROJECT_ID, "schName": SCH_NAME}, timeout_ms=180000)
    placed_pins.update(res)
    print(f"Read pins batch {start}: cumulative {len(placed_pins)}")

json.dump(placed_pins, open(os.path.join(MB_DIR, "placed_pins.json"), "w", encoding="utf-8"), indent=1)
err_pins = {k: v for k, v in placed_pins.items() if isinstance(v, dict) and "error" in v}
print("Done placing. Total components with pins OK:", len(placed_pins) - len(err_pins), "pin errors:", len(err_pins))
if err_pins:
    print("Pin error sample:", list(err_pins.items())[:5])
