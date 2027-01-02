#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Post-route pipeline using JLCEDA Pro official CLI:
1. Import Freerouting .ses into PCB (construct File in editor sandbox from text).
2. Save PCB.
3. Pour GND copper on Top & Bottom layers + rebuild copper regions.
4. Run native PCB_Drc + count remaining unrouted ratlines.
5. Export Gerber zip, BOM CSV, Pick&Place CSV to hardware/mainboard/manufacturing/.
"""
import json
import os
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
MB_DIR = os.path.dirname(HERE)
OUT_DIR = os.path.join(MB_DIR, "manufacturing")
sys.path.insert(0, HERE)
from lc_cli import invoke_js  # noqa: E402

SESSION_ID = os.environ.get("LC_SESSION", "11bbf56e-1e07-416b-a7b9-203816da5656")
PCB_UUID = "2126f1ce4f6bbc2e"


def step1_import_ses(ses_path):
    import tempfile
    ses_text = open(ses_path, "r", encoding="utf-8", errors="ignore").read()
    js_body = """
const pcbUuid = __CLI__.args.pcbUuid;
const tabId = await eda.dmt_EditorControl.openDocument(pcbUuid);
if (eda.dmt_EditorControl.activateDocument) { try { await eda.dmt_EditorControl.activateDocument(tabId || pcbUuid); } catch(e) {} }
await eda.dmt_EditorControl.waitForDocumentReady(pcbUuid, 60000);
await new Promise(r => setTimeout(r, 1500));

const f = new File([sesText], 'board.ses', { type: 'text/plain' });
const ok = await eda.pcb_Document.importAutoRouteSesFile(f);
await new Promise(r => setTimeout(r, 5000));
await eda.pcb_Document.save();

const lines = await eda.pcb_PrimitiveLine.getAll();
let trackCnt = 0;
for (const l of (lines || [])) {
  const lyr = l.layer !== undefined ? l.layer : (l.getState_Layer && l.getState_Layer());
  if (lyr === 1 || lyr === 2 || (lyr >= 15 && lyr <= 44)) trackCnt++;
}
const vias = await eda.pcb_PrimitiveVia.getAll();
return { importOk: ok, copperTrackCount: trackCnt, viaCount: vias ? vias.length : 0 };
"""
    js_final = "const sesText = " + json.dumps(ses_text) + ";\n" + js_body
    tf = os.path.join(tempfile.gettempdir(), "c4f7n_import_ses.js")
    with open(tf, "w", encoding="utf-8") as f:
        f.write(js_final)
    r = invoke_js(SESSION_ID, tf, is_file=True, args_obj={"pcbUuid": PCB_UUID}, timeout_ms=180000)
    print("SES import result:", r)
    return r


def step2_pour_gnd():
    # Create Top (1) & Bottom (2) GND pours slightly inset from board outline (OX=10000, OY=10000, W=240mm, H=180mm)
    OX, OY = 10000.0, 10000.0
    W = 240.0 * 1000 / 25.4
    H = 180.0 * 1000 / 25.4
    inset = 1.5 * 1000 / 25.4  # 1.5mm inset from board edge
    js = """
const args = __CLI__.args;
const x0 = args.OX + args.inset, y0 = args.OY + args.inset;
const x1 = args.OX + args.W - args.inset, y1 = args.OY + args.H - args.inset;
const out = { pours: [], errs: [] };
for (const lyr of [1, 2]) {
  try {
    const poly = eda.pcb_MathPolygon.createPolygon([x0, y0, 'L', x1, y0, x1, y1, x0, y1]);
    const p = await eda.pcb_PrimitivePour.create('GND', lyr, poly, 'solid');
    out.pours.push({ layer: lyr, ok: !!p });
  } catch (e) { out.errs.push('layer ' + lyr + ': ' + String(e && e.message || e)); }
}
try { await eda.pcb_PrimitivePour.rebuildAllCopperRegions(); } catch (e) { out.errs.push('rebuild: ' + String(e && e.message || e)); }
await new Promise(r => setTimeout(r, 5000));
await eda.pcb_Document.save();
return out;
"""
    r = invoke_js(SESSION_ID, js, is_file=False, args_obj={"OX": OX, "OY": OY, "W": W, "H": H, "inset": inset}, timeout_ms=240000)
    print("GND pour result:", r)
    return r


def step3_drc_and_unrouted():
    js = """
const out = {};
try {
  const chk = await eda.pcb_Drc.check(true, false, true);
  out.checkReturn = chk;
} catch (e) { out.checkErr = String(e && (e.stack || e.message) || e); }
try {
  const dr = await eda.pcb_Drc.getDrcResult();
  out.drcResult = dr ? JSON.parse(JSON.stringify(dr)) : null;
} catch (e) { out.drcErr = String(e && e.message || e); }
try {
  const rats = await eda.pcb_Document.getRatlines();
  out.ratlinesCount = Array.isArray(rats) ? rats.length : (rats ? Object.keys(rats).length : -1);
} catch (e) { out.ratErr = String(e && e.message || e); }
await eda.pcb_Document.save();
return out;
"""
    r = invoke_js(SESSION_ID, js, is_file=False, args_obj={}, timeout_ms=300000)
    json.dump(r, open(os.path.join(MB_DIR, "drc_report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    dr = r.get("drcResult") or {}
    print(f"DRC state={dr.get('state')}, totalCount={dr.get('totalCount')}, ratlines={r.get('ratlinesCount')}")
    if dr.get("groups"):
        print("DRC groups:", dr.get("groups"))
    viols = dr.get("violations") or []
    if viols:
        print("Sample violations:", json.dumps(viols[:5], ensure_ascii=False)[:1500])
    return r


def step4_export_manufacturing():
    os.makedirs(OUT_DIR, exist_ok=True)
    files = {
        "gerber": os.path.join(OUT_DIR, "C4F7N_MainCtrl_RevA_Gerber.zip").replace("\\", "/"),
        "bom_csv": os.path.join(OUT_DIR, "C4F7N_MainCtrl_RevA_BOM.csv").replace("\\", "/"),
        "cpl_csv": os.path.join(OUT_DIR, "C4F7N_MainCtrl_RevA_PickAndPlace.csv").replace("\\", "/"),
    }
    js = """
const f = __CLI__.args.files;
const out = {};
// Gerber with PTH, NPTH, drill table enabled
try {
  const gf = await eda.pcb_ManufactureData.getGerberFile('C4F7N_MainCtrl_RevA_Gerber.zip', false, 'mm', { integerNumber: 4, decimalNumber: 5 }, { metallicDrillingInformation: true, nonMetallicDrillingInformation: true, drillTable: true, flyingProbeTestingFile: true });
  if (gf) { await eda.sys_FileSystem.saveFileToFileSystem(f.gerber, gf); out.gerberSize = gf.size; }
} catch (e) { out.gerberErr = String(e && (e.stack || e.message) || e); }
// BOM CSV
try {
  const bf = await eda.pcb_ManufactureData.getBomFile('C4F7N_MainCtrl_RevA_BOM.csv', 'csv');
  if (bf) { await eda.sys_FileSystem.saveFileToFileSystem(f.bom_csv, bf); out.bomSize = bf.size; }
} catch (e) { out.bomErr = String(e && e.message || e); }
// Pick and place CSV (mm)
try {
  const pf = await eda.pcb_ManufactureData.getPickAndPlaceFile('C4F7N_MainCtrl_RevA_PickAndPlace.csv', 'csv', 'mm');
  if (pf) { await eda.sys_FileSystem.saveFileToFileSystem(f.cpl_csv, pf); out.cplSize = pf.size; }
} catch (e) { out.cplErr = String(e && e.message || e); }
return out;
"""
    r = invoke_js(SESSION_ID, js, is_file=False, args_obj={"files": files}, timeout_ms=240000)
    print("Manufacturing export:", r)
    for k, p in files.items():
        print(f"  {k} exists on disk: {os.path.isfile(p)}, size={os.path.getsize(p) if os.path.isfile(p) else 0}")
    gz = files["gerber"]
    if os.path.isfile(gz):
        try:
            z = zipfile.ZipFile(gz)
            bad = z.testzip()
            print("  Gerber ZIP valid:", bad is None, "entries:", len(z.namelist()), z.namelist())
        except Exception as e:
            print("  Gerber ZIP read warning (maybe not zip?):", e)
    return r


if __name__ == "__main__":
    ses = sys.argv[1] if len(sys.argv) > 1 else "board.ses"
    if not os.path.isfile(ses):
        raise SystemExit("SES file not found: " + ses)
    step1_import_ses(ses)
    step2_pour_gnd()
    step3_drc_and_unrouted()
    step4_export_manufacturing()
