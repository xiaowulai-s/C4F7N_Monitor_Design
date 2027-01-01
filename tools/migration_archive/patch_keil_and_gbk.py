#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Fix for Keil MDK ARMCC V5.06 build reported errors:
1. Generate explicit Keil scatter file (.sct) and update .uvprojx with OutputName,
   OutputDirectory, CreateHexFile, useFile=1, ScatterFile, IROM=768K, Flash size 1MB.
2. Update Makefile, .cproject, run_tests.bat/sh with -finput-charset=GBK -fexec-charset=GBK
   because all non-ASCII .c/.h files in firmware are converted to GBK (ANSI 936) encoding.
3. Convert non-ASCII UTF-8 .c/.h source files to GBK strictly (no lossy replacement).
Run AFTER all text edits on .c/.h files are complete!
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FW = os.path.join(ROOT, "firmware")

# 1. Write Keil scatter file
sct = """; Scatter file for STM32F407ZGT6 (Keil ARMCC)
; Flash code limited to 768 KB (sectors 0..9); sectors 10 & 11 reserved for parameter dual-backup.
LR_IROM1 0x08000000 0x000C0000  {
    ER_IROM1 0x08000000 0x000C0000  {
        *.o (RESET, +First)
        *(InRoot$$Sections)
        .ANY (+RO)
        .ANY (+XO)
    }
    RW_IRAM1 0x20000000 0x00020000  {
        .ANY (+RW +ZI)
    }
}
"""
sct_path = os.path.join(FW, "STM32F407_C4F7N.sct")
with open(sct_path, "w", encoding="ascii", newline="\r\n") as f:
    f.write(sct)
print("Wrote scatter file:", sct_path)

# 2. Patch .uvprojx
uv = os.path.join(FW, "STM32F407_C4F7N.uvprojx")
xml = open(uv, "r", encoding="utf-8").read()

# Insert output config into TargetCommonOption right after <Vendor> line block start (after <Cpu> is safe)
target_old = '          <OutputDirectory></OutputDirectory>'
if target_old in xml:
    xml = xml.replace(target_old, '          <OutputDirectory>.\\Objects\\</OutputDirectory>')

# Replace empty OutputDirectory / add if absent right after <Cpu> line
import re
# Remove any empty existing Output tags to normalize
xml = re.sub(r'\s*<OutputDirectory>.*?</OutputDirectory>', '', xml, flags=re.S)
xml = re.sub(r'\s*<OutputName>.*?</OutputName>', '', xml, flags=re.S)
xml = re.sub(r'\s*<CreateExecutable>.*?</CreateExecutable>', '', xml, flags=re.S)
xml = re.sub(r'\s*<CreateHexFile>.*?</CreateHexFile>', '', xml, flags=re.S)

cpu_tag_re = re.compile(r'(<Cpu>.*?</Cpu>)', re.S)
output_block = (
    '\n          <OutputDirectory>.\\Objects\\</OutputDirectory>'
    '\n          <OutputName>STM32F407_C4F7N</OutputName>'
    '\n          <CreateExecutable>1</CreateExecutable>'
    '\n          <CreateLib>0</CreateLib>'
    '\n          <CreateHexFile>1</CreateHexFile>'
    '\n          <DebugInformation>1</DebugInformation>'
)
xml, n_sub = cpu_tag_re.subn(lambda m: m.group(1) + output_block, xml, count=1)
assert n_sub == 1, "Cpu tag not found in uvprojx"

# Flash driver: use 1MB flash range -FL100000
xml = xml.replace("-FS08000000 -FL080000", "-FS08000000 -FL100000")

# LDads: use our scatter file (lambda replacement avoids backslash escapes)
ldads_re = re.compile(r'(<LDads>.*?</LDads>)', re.S)
def fix_ldads(m):
    block = m.group(1)
    block = re.sub(r'(<useFile>)0(</useFile>)', lambda mm: mm.group(1) + '1' + mm.group(2), block)
    block = re.sub(r'(<ScatterFile>).*?(</ScatterFile>)', lambda mm: mm.group(1) + '.\\STM32F407_C4F7N.sct' + mm.group(2), block)
    return block
xml, n_ld = ldads_re.subn(fix_ldads, xml, count=1)
assert n_ld == 1, "LDads tag not found in uvprojx"

open(uv, "w", encoding="utf-8", newline="\n").write(xml)
print("Patched uvprojx: OutputName, HEX, ScatterFile -> .\\STM32F407_C4F7N.sct, Flash 1MB")

# 3. Patch Makefile / .cproject / run_tests scripts for GBK input charset
mk = os.path.join(FW, "Makefile")
mktxt = open(mk, "r", encoding="utf-8").read()
if "-finput-charset=GBK" not in mktxt:
    mktxt = mktxt.replace("-std=c99", "-std=c99 -finput-charset=GBK -fexec-charset=GBK")
open(mk, "w", encoding="utf-8", newline="\n").write(mktxt)

cpro = os.path.join(FW, ".cproject")
cptxt = open(cpro, "r", encoding="utf-8").read()
if "-finput-charset=GBK" not in cptxt:
    # Insert misc option for C compiler inside <tool id="gnu.c.compiler" ...>
    cptxt = cptxt.replace(
        '<option defaultValue="gnu.c.compiler.exe.debug.none"',
        '<option defaultValue="" id="gnu.c.compiler.option.misc.other" name="Other flags" superClass="gnu.c.compiler.option.misc.other" value="-finput-charset=GBK -fexec-charset=GBK" valueType="string"/>\n                <option defaultValue="gnu.c.compiler.exe.debug.none"',
        1,
    )
open(cpro, "w", encoding="utf-8", newline="\n").write(cptxt)

bat = os.path.join(FW, "Tests_PC", "run_tests.bat")
bt = open(bat, "r", encoding="ascii").read()
bt = bt.replace("-std=c99", "-std=c99 -finput-charset=GBK -fexec-charset=GBK")
open(bat, "w", encoding="ascii", newline="\r\n").write(bt)

sh = os.path.join(FW, "Tests_PC", "run_tests.sh")
stxt = open(sh, "r", encoding="ascii").read()
stxt = stxt.replace("-std=c99", "-std=c99 -finput-charset=GBK -fexec-charset=GBK")
open(sh, "w", encoding="ascii", newline="\n").write(stxt)
print("Updated Makefile, .cproject, run_tests.bat/sh with -finput-charset=GBK")

# 4. Convert non-ASCII UTF-8 .c/.h files to strict GBK encoding (idempotent: already-GBK files are skipped)
converted = []
for r, dirs, files in os.walk(FW):
    for fn in sorted(files):
        if fn.endswith((".c", ".h")):
            p = os.path.join(r, fn)
            raw = open(p, "rb").read()
            # Check if pure ASCII
            if all(b < 128 for b in raw):
                continue
            try:
                s = raw.decode("utf-8")
            except UnicodeDecodeError:
                # Already GBK encoded (or non-UTF8): verify GBK valid and skip re-encoding
                raw.decode("gbk")
                continue
            # strict gbk encode (raises if any unsupported char -> aborts before writing)
            gbk_bytes = s.encode("gbk")
            open(p, "wb").write(gbk_bytes)
            converted.append(os.path.relpath(p, FW))

print("Converted %d files from UTF-8 to GBK (strict, lossless):" % len(converted))
for c in converted:
    print("  -", c)
