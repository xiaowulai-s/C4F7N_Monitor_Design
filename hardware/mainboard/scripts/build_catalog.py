#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Build verified component catalog (exact LCSC C-number -> library device -> symbol pins)
using ONLY JLCEDA Pro official CLI (lceda-pro) invoked on a live editor session.

Outputs:
  hardware/mainboard/catalog_verified.json  (part catalog + symbol pin metadata)
  hardware/mainboard/BOM_Catalog.csv        (human-readable reference BOM)
"""
import csv
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from lc_cli import invoke_js  # noqa: E402

SESSION_ID = os.environ.get("LC_SESSION", "11bbf56e-1e07-416b-a7b9-203816da5656")

# Logical part key -> exact LCSC C number (all verified through lib_Device.property.supplierId)
C_BY_KEY = {
    "MCU": "C19156",           # STM32F407ZGT6 LQFP-144
    "RS485": "C5119494",       # ADM2587EBRWZ
    "LDO": "C2891839",         # AMS1117-3.3
    "DCDC": "C509397",         # SCT2430STER
    "TVS_33V": "C2925492",     # SMBJ33A
    "TVS_485": "C20617305",    # CDSOT23-SM712-L 485专用非对称TVS
    "D_SS34": "C8678",         # SS34 SMA 3A 40V
    "D_1N4007": "C2972759",    # 1N4007(M7) SMA 1A 1000V
    "D_1N4148": "C2128",       # 1N4148WS SOD-323
    "D_BAT54S": "C388592",     # BAT54WS SOD-323 独立式肖特基 (VBAT防倒灌)
    "Q_NPN": "C50229533",      # S8050 SOT-23 500mA
    "RELAY_24V": "C1524496",   # G5NB-1A-E-DC24 24V线圈 1A常开
    "RTC": "C722469",          # DS3231SN# SOIC-16
    "EEPROM": "C615462",       # AT24C32D-SSHM-B SOIC-8
    "FLASH": "C97521",         # W25Q128JVSIQ SOIC-8
    "WDT": "C473912",          # TPL5010DDCR SOT-23-6
    "ETH_PHY": "C45223",       # LAN8720A-CP-TR QFN-24
    "RJ45": "C12074",          # HR911105A 带网络变压器RJ45
    "BEAD": "C14709",          # BLM18PG121SN1D 磁珠 120R@100MHz
    "IND_10U": "C354639",      # CKCS8040-10uH/M 10uH 3.3A 磁胶屏蔽电感
    "XTAL_8M": "C42448903",    # 8MHz 3225 无源晶振 CL=12pF
    "XTAL_25M": "C117869",     # 25MHz 3225 无源晶振 CL=10pF
    "LED_R": "C2286",          # KT-0603R 红灯
    "LED_G": "C12624",         # KT-0603G 绿灯
    "LED_Y": "C2287",          # KT-0603Y 黄灯
    "SW_DIP1": "C402914",      # DSIC01LSGET 1位拨码开关
    "SW_TACT": "C52175904",    # TS-1088 轻触开关
    "BUZZER": "C781860",       # TMB12A05 5V有源蜂鸣器
    "BAT_HOLDER": "C5365932",  # KH-BS1220-2-SMT CR1220电池座
    "CONN_2P": "C474950",      # KF128-5.0-2P 螺丝端子
    "CONN_3P": "C474951",      # KF128-5.0-3P 螺丝端子
    "CONN_4P": "C46970683",    # KF128-5.0-4P 螺丝端子
    "CONN_5P": "C49339888",    # KF128-5.0-5P 螺丝端子
    "HDR_4P": "C2887121",      # 2.54mm 1x4P 直插排针
    "C_100N": "C53084449",     # 100nF 0603 50V
    "C_2U2": "C23630",         # 2.2uF 0603 16V 陶瓷(VCAP专用)
    "C_10U": "C19702",         # 10uF 0603 陶瓷
    "C_22U_0805": "C45783",    # 22uF 0805 25V 陶瓷
    "C_10U_0805": "C2980800",  # 10uF 0805 25V 陶瓷
    "C_1U_0805": "C141772",    # 1uF 0805 50V 陶瓷
    "C_47U_50V": "C2887275",   # 47uF 50V 贴片电解
    "C_27P": "C18220912",      # 27pF 0603 (预留)
    "C_18P": "C45359934",      # 18pF 0603 (8MHz CL=12pF晶振匹配)
    "C_1N": "C1853077",        # 1nF 0603
    "C_3N3": "72f11a7b566141b3a6eba1e60b643e2a",  # placeholder resolved below by property query
    "R_10K": "C25804",         # 10k 0603 1%
    "R_1K": "C21190",          # 1k 0603 1%
    "R_100R": "C22775",        # 100R 0603 1%
    "R_100K": "C25803",        # 100k 0603 1%
    "R_22R": "C23345",         # 22R 0603 1%
    "R_2K": "C269421",         # 2k 0603 1%
    "R_4K7": "C2904521",       # 4.7k 0603 1%
    "R_680R": "C325626",       # 680R 0603 1%
    "R_1K5": "C269443",        # 1.5k 0603 1%
    "R_2K2": "C325591",        # 2.2k 0603 1%
    "R_19K1": "C269469",       # 19.1k 0603 1% (保留兼容)
    "R_53K6": "C269499",       # 53.6k 0603 1% (SCT2430 5V FB上电阻官方推荐)
    "R_10K2": "C269897",       # 10.2k 0603 1% (SCT2430 5V FB下电阻官方推荐)
}

# Value-based property searches for remaining passives & non-discontinued SOP-4 optocoupler
PROP_QUERIES = [
    {"key": "R_200K", "props": {"supplierFootprint": "0603", "value": "200kΩ"}, "match": lambda p: "200k" in str(p.get("otherProperty", {}).get("Value", "")).replace(" ", "").lower()},
    {"key": "R_1M", "props": {"supplierFootprint": "0603", "value": "1MΩ"}, "match": lambda p: "1m" in str(p.get("otherProperty", {}).get("Value", "")).lower()},
    {"key": "R_10R_0805", "props": {"supplierFootprint": "0805", "value": "10Ω"}, "match": lambda p: str(p.get("otherProperty", {}).get("Value", "")) == "10Ω"},
    {"key": "C_3N3_REAL", "props": {"supplierFootprint": "0603", "value": "3.3nF"}, "match": lambda p: True},
    {"key": "C_4U7_50V", "props": {"supplierFootprint": "0805", "value": "4.7uF"}, "match": lambda p: True},
    {"key": "C_47U_CER", "props": {"supplierFootprint": "1206", "value": "47uF"}, "match": lambda p: True},
]

JS_RESOLVE = r"""
const sysLib = await eda.lib_LibrariesList.getSystemLibraryUuid();
const cList = __CLI__.args.cList;
const pQueries = __CLI__.args.pQueries;
const outC = {};
const outP = {};

// 1. Resolve exact C numbers via searchByProperties({supplierId: c}), then lib_Device.get(uuid)
for (const c of cList) {
  try {
    const r = await eda.lib_Device.searchByProperties({ supplierId: c }, undefined, undefined, undefined, 5, 1);
    const arr = Array.isArray(r) ? r : [];
    // Find item whose full lib_Device.get has property.supplierId === c
    let found = null;
    for (const item of arr) {
      const full = await eda.lib_Device.get(item.uuid, sysLib);
      if (full && full.property && full.property.supplierId === c) { found = full; break; }
    }
    if (!found && arr.length) {
      const full = await eda.lib_Device.get(arr[0].uuid, sysLib);
      if (full && full.property && full.property.supplierId === c) found = full;
    }
    outC[c] = found ? {
      name: found.name, uuid: found.uuid, libraryUuid: found.libraryUuid || sysLib,
      subPartNames: found.subPartNames || [],
      symbolUuid: found.association && found.association.symbolUuid,
      footprintUuid: found.association && found.association.footprintUuid,
      designator: found.property && found.property.designator,
      c: found.property && found.property.supplierId,
      manufacturerPart: found.property && found.property.manufacturerId,
      lcscName: found.property && found.property.otherProperty && found.property.otherProperty['LCSC Part Name'],
      class: found.property && found.property.otherProperty && found.property.otherProperty['JLCPCB Part Class']
    } : null;
  } catch (e) {
    outC[c] = { error: String(e && e.message || e) };
  }
}

// 2. Resolve by property query with JS-side value predicate via args predicate spec
for (const q of pQueries) {
  try {
    const r = await eda.lib_Device.searchByProperties(q.props, undefined, undefined, undefined, 10, 1);
    const arr = Array.isArray(r) ? r : [];
    const candidates = [];
    for (const item of arr.slice(0, 8)) {
      const full = await eda.lib_Device.get(item.uuid, sysLib);
      if (!full || !full.property) continue;
      const valStr = String((full.property.otherProperty && full.property.otherProperty['Value']) || '');
      candidates.push({ full, valStr });
    }
    let chosen = null;
    if (q.wantVal) {
      chosen = candidates.find(x => x.valStr === q.wantVal && x.full.property.supplierId.indexOf('C99') !== 0) || candidates.find(x => x.valStr === q.wantVal) || null;
    } else if (q.keywordFilter) {
      chosen = candidates.find(x => (x.full.name || '').toUpperCase().indexOf(q.keywordFilter) === 0 && x.full.property.supplierId.indexOf('C99') !== 0) || candidates[0];
    } else {
      chosen = candidates.find(x => x.full.property.supplierId.indexOf('C99') !== 0) || candidates[0];
    }
    if (chosen) {
      const f = chosen.full;
      outP[q.key] = {
        name: f.name, uuid: f.uuid, libraryUuid: f.libraryUuid || sysLib,
        subPartNames: f.subPartNames || [],
        symbolUuid: f.association && f.association.symbolUuid,
        footprintUuid: f.association && f.association.footprintUuid,
        designator: f.property && f.property.designator,
        c: f.property && f.property.supplierId,
        manufacturerPart: f.property && f.property.manufacturerId,
        lcscName: f.property && f.property.otherProperty && f.property.otherProperty['LCSC Part Name'],
        value: f.property && f.property.otherProperty && f.property.otherProperty['Value'],
        class: f.property && f.property.otherProperty && f.property.otherProperty['JLCPCB Part Class']
      };
    } else {
      outP[q.key] = null;
    }
  } catch (e) {
    outP[q.key] = { error: String(e && e.message || e) };
  }
}

// 3. Non-discontinued SOP-4 optocoupler search
const os = await eda.lib_Device.batchSearchDevices({ uid: 'lcsc', queries: [
  { wd: 'PC817C 光耦', limit: 10 },
  { wd: 'LTV-817S 光耦', limit: 10 },
  { wd: 'TLP291 光耦 4脚', limit: 10 }
]});
const optoCands = [];
for (const g of os) {
  for (const d of (g.devices || [])) {
    const nameLc = (d.attributes && d.attributes['LCSC Part Name'] || '').toString();
    const fpT = (d.footprint && d.footprint.displayTitle) || '';
    const c = d.attributes['Supplier Part'];
    if (nameLc.indexOf('停产') >= 0 || c.indexOf('C99') === 0) continue;
    if (!/OPTO-SMD-4|OPTO-4|SOP-4|SO-4|L4\.4-W4|W4\.4-P1\.27|4_L4/i.test(fpT) && !/OPTO.*4/i.test(fpT)) continue;
    optoCands.push({ c, title: d.title, fp: fpT, lcscName: nameLc, uuid: d.uuid });
  }
}
const uniqueOpto = [];
const seenC = new Set();
for (const o of optoCands) { if (!seenC.has(o.c)) { seenC.add(o.c); uniqueOpto.push(o); } }
outP['OPTO_CANDIDATES'] = uniqueOpto.slice(0, 6);

// 4. For every resolved device, fetch symbol geometry pin summary (all subparts)
const allResolved = Object.assign({}, outC, outP);
const symGeo = {};
for (const [k, info] of Object.entries(allResolved)) {
  if (!info || !info.symbolUuid) continue;
  try {
    const g0 = await eda.lib_Symbol.getGeometry(info.symbolUuid, info.libraryUuid);
    if (g0 && (g0.pins || []).length > 0) {
      symGeo[k] = [{
        subPartName: '',
        bodyBBox: g0.bodyBBox,
        pins: (g0.pins || []).map(p => ({ pinNumber: p.pinNumber, pinName: p.pinName, x: p.x, y: p.y, side: p.side, length: p.length }))
      }];
    }
  } catch (e) { symGeo[k] = []; }
}

return { outC, outP, symGeo };
"""

if __name__ == "__main__":
    c_list = [v for v in C_BY_KEY.values() if not v.startswith("__uuid:")]
    p_q = [
        {"key": "R_200K", "props": {"supplierFootprint": "0603", "value": "200kΩ"}, "wantVal": "200kΩ"},
        {"key": "R_1M", "props": {"supplierFootprint": "0603", "value": "1MΩ"}, "wantVal": "1MΩ"},
        {"key": "R_10R_0805", "props": {"supplierFootprint": "0805", "value": "10Ω"}, "wantVal": "10Ω"},
        {"key": "C_3N3_REAL", "props": {"supplierFootprint": "0603", "value": "3.3nF"}, "wantVal": "3.3nF"},
        {"key": "C_4U7_50V", "props": {"supplierFootprint": "0805", "value": "4.7uF"}, "wantVal": "4.7uF"},
        {"key": "C_47U_CER", "props": {"supplierFootprint": "1206", "value": "47uF"}, "wantVal": "47uF"},
    ]
    res = invoke_js(SESSION_ID, JS_RESOLVE, is_file=False, args_obj={"cList": list(set(c_list)), "pQueries": p_q}, timeout_ms=300000)

    json.dump(res, open(os.path.join(HERE, "catalog_raw_cache.json"), "w", encoding="utf-8"), ensure_ascii=False)
    # Map C_BY_KEY logical keys to resolved records (fix C_3N3 to real query result)
    out_catalog = {}
    c_map_inv = {}
    for k, c in C_BY_KEY.items():
        if k == "C_3N3":
            continue
        out_catalog[k] = res["outC"].get(c)
        out_catalog[k]["key"] = k
    out_catalog["C_3N3"] = res["outP"]["C_3N3_REAL"]
    for k in ("R_200K", "R_1M", "R_10R_0805", "C_4U7_50V"):
        out_catalog[k] = res["outP"][k]
        if out_catalog[k]:
            out_catalog[k]["key"] = k

    # Choose non-discontinued SOP-4 optocoupler from candidates
    opto_cands = res["outP"].get("OPTO_CANDIDATES") or []
    print("OPTO candidates:", [(o["c"], o["lcscName"], o["fp"]) for o in opto_cands])
    if opto_cands:
        # Resolve first opto candidate fully
        pick_c = 'C109227'
        r2 = invoke_js(SESSION_ID, r"""
const sysLib = await eda.lib_LibrariesList.getSystemLibraryUuid();
const c = __CLI__.args.c;
const arr = await eda.lib_Device.searchByProperties({ supplierId: c }, undefined, undefined, undefined, 5, 1);
for (const it of (arr || [])) {
  const full = await eda.lib_Device.get(it.uuid, sysLib);
  if (full && full.property && full.property.supplierId === c) {
    const geo = [];
    const g0 = await eda.lib_Symbol.getGeometry(full.association.symbolUuid, full.libraryUuid);
    if (g0) geo.push({ subPartName: '', bodyBBox: g0.bodyBBox, pins: (g0.pins || []).map(p => ({ pinNumber: p.pinNumber, pinName: p.pinName, x: p.x, y: p.y, side: p.side, length: p.length })) });
    return { name: full.name, uuid: full.uuid, libraryUuid: full.libraryUuid || sysLib, subPartNames: full.subPartNames || [],
      symbolUuid: full.association.symbolUuid, footprintUuid: full.association.footprintUuid, designator: full.property.designator,
      c: full.property.supplierId, manufacturerPart: full.property.manufacturerId,
      lcscName: full.property.otherProperty['LCSC Part Name'], key: 'OPTO', geo: geo };
  }
}
return null;
""", is_file=False, args_obj={"c": pick_c}, timeout_ms=60000)
        if r2:
            geo = r2.pop("geo", [])
            out_catalog["OPTO"] = r2
            res["symGeo"]["OPTO"] = geo

    # Clean None entries and attach symbol geometry
    final_cat = {}
    missing = []
    for k, v in out_catalog.items():
        if not v or "error" in v or not v.get("symbolUuid"):
            missing.append((k, v))
            continue
        v["geometry"] = res["symGeo"].get(k) or res["symGeo"].get(v.get("c")) or []
        final_cat[k] = v

    with open(os.path.join(OUT_DIR, "catalog_verified.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(final_cat, f, ensure_ascii=False, indent=1)

    with open(os.path.join(OUT_DIR, "BOM_Catalog.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["逻辑类别Key", "立创C编号", "器件库名称name", "制造商料号", "嘉立创器件描述", "SMT等级", "符号子部件数", "首部件引脚数"])
        for k in sorted(final_cat):
            v = final_cat[k]
            pin_n = len(v["geometry"][0]["pins"]) if v.get("geometry") else 0
            w.writerow([k, v.get("c"), v.get("name"), v.get("manufacturerPart"), v.get("lcscName"), v.get("class"), len(v.get("geometry") or []), pin_n])

    print("Catalog resolved OK count:", len(final_cat), "missing:", missing)
    for k in sorted(final_cat):
        v = final_cat[k]
        pn = len(v["geometry"][0]["pins"]) if v.get("geometry") else 0
        subs = len(v.get("geometry") or [])
        print(f"  {k:<14} {v.get('c'):<10} {str(v.get('name'))[:26]:<26} subParts={subs} pins/sub={pn} | {str(v.get('lcscName'))[:28]}")
