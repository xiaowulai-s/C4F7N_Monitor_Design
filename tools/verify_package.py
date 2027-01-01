#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Verify integrity & portability of the C4F7N design package (run anytime, especially after moving PCs):
1. Parse Keil .uvprojx, .project, .cproject XML.
2. Verify every referenced source file exists and NO C source file is omitted from Keil project.
3. Verify Makefile C source list matches filesystem.
4. Scan all text/code/project files for hardcoded machine-specific absolute drive paths.
5. Run host unit tests if a C compiler is available and assert exit code 0.
"""
import os
import re
import subprocess
import sys
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FW = os.path.join(ROOT, "firmware")

errors = []
warnings = []


def check(cond, msg):
    if cond:
        print("  [OK]", msg)
    else:
        print("  [ERR]", msg)
        errors.append(msg)


print("=== 1. XML validity & Keil project completeness ===")
uv_path = os.path.join(FW, "STM32F407_C4F7N.uvprojx")
tree = ET.parse(uv_path)
uvroot = tree.getroot()
uv_files = []
for fp in uvroot.iter("FilePath"):
    rel = fp.text.replace(".\\", "").replace("\\", "/")
    uv_files.append(rel)
    check(os.path.isfile(os.path.join(FW, rel)), "uvprojx source exists: " + rel)

expected_c = []
for sub in ("Core/Src", "BSP/Src", "App/Src"):
    for f in sorted(os.listdir(os.path.join(FW, sub))):
        if f.endswith(".c"):
            expected_c.append(sub + "/" + f)

for c in expected_c:
    check(c in uv_files, "C source included in Keil project: " + c)

check("Startup_Keil/startup_stm32f407xx_keil.s" in uv_files, "Keil ARMCC startup included")
check(not any("Startup_GCC" in x for x in uv_files), "GCC startup NOT compiled by Keil")

print("=== 2. CubeIDE .project / .cproject XML & include paths ===")
ET.parse(os.path.join(FW, ".project"))
ct = ET.parse(os.path.join(FW, ".cproject")).getroot()
inc_text = ET.tostring(ct, encoding="unicode")
for d in ("Core/Inc", "BSP/Inc", "App/Inc"):
    check(d in inc_text and os.path.isdir(os.path.join(FW, d)), "CubeIDE include path valid: " + d)
check("Startup_Keil|Tests_PC" in inc_text, "CubeIDE sourceEntries excludes Keil startup and Tests_PC")
check(os.path.isfile(os.path.join(FW, "STM32F407ZGTx_FLASH.ld")), "CubeIDE linker script exists")
check(os.path.isfile(os.path.join(FW, "Startup_GCC/startup_stm32f407xx.s")), "GCC startup exists")

print("=== 3. Makefile sources ===")
with open(os.path.join(FW, "Makefile"), "r", encoding="utf-8") as f:
    mk = f.read()
for c in expected_c:
    check(c in mk, "Makefile includes " + c)

print("=== 4. Portability: no hardcoded absolute paths ===")
bad_patterns = re.compile(r"([A-Za-z]:[\\/]+De" r"mo|C4F7N_Monitor_Design[\\/]fir" r"mware)")
checked_files = 0
hardcoded_hits = []
for r, dirs, files in os.walk(ROOT):
    dirs[:] = [d for d in dirs if d not in ("build", "Debug", "Release", "Objects", "Listings")]
    for fn in files:
        if fn.lower().endswith((".c", ".h", ".s", ".py", ".ld", ".md", ".project", ".cproject", ".uvprojx", "makefile")) or fn == "Makefile":
            p = os.path.join(r, fn)
            with open(p, "r", encoding="utf-8", errors="ignore") as f:
                content = f.read()
            checked_files += 1
            if bad_patterns.search(content):
                hardcoded_hits.append(p)
for h in hardcoded_hits:
    print("  hardcoded candidate ->", h)
check(len(hardcoded_hits) == 0, "No hardcoded machine paths in %d files" % checked_files)

print("=== 5. Host unit tests execution ===")
run_sh = os.path.join(FW, "Tests_PC", "run_tests.sh")
try:
    proc = subprocess.run(["bash", run_sh], capture_output=True, timeout=120)
    out_txt = (proc.stdout or b"").decode("utf-8", errors="replace")
    err_txt = (proc.stderr or b"").decode("utf-8", errors="replace")
    sys.stdout.buffer.write(out_txt.encode("utf-8", errors="replace"))
    if err_txt.strip():
        sys.stdout.buffer.write(("\n" + err_txt).encode("utf-8", errors="replace"))
    sys.stdout.flush()
    check(proc.returncode == 0, "Host unit tests pass (returncode=0)")
except Exception as exc:
    check(False, "Could not run host tests: " + str(exc))

print("====================================================")
if warnings:
    for w in warnings:
        print("WARNING:", w)
if errors:
    print("VERIFY FAILED: %d error(s)." % len(errors))
    sys.exit(1)
print("ALL PACKAGE CHECKS PASSED! Ready to migrate to another PC.")
