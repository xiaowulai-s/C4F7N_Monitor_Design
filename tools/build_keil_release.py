#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Build release firmware (.axf / .hex / .map + RELEASE_NOTES.md) from command line
using Keil ARMCC V5 toolchain, without opening uVision GUI.

- Compiles all App/Src, BSP/Src, Core/Src C files with microlib + C99 flags.
- Assembles Startup_Keil/startup_stm32f407xx_keil.s with __MICROLIB predefine.
- Links with firmware/STM32F407_C4F7N.sct and converts to Intel HEX via fromelf.
- Uses a temporary directory outside the project (auto-cleaned on exit).
- Outputs reproducible artifacts + SHA256 checksums into release/.

Usage:
  python tools/build_keil_release.py
  python tools/build_keil_release.py --keil-root "C:\\Software\\KeilC51"
"""
import argparse
import datetime
import hashlib
import os
import re
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FW = os.path.join(ROOT, "firmware")
RELEASE_DIR = os.path.join(ROOT, "release")
TARGET_NAME = "STM32F407_C4F7N"

INCLUDE_DIRS = ["Core/Inc", "BSP/Inc", "App/Inc"]


def find_keil_root(user_root):
    candidates = []
    if user_root:
        candidates.append(user_root)
    env_root = os.environ.get("KEIL_ROOT")
    if env_root:
        candidates.append(env_root)
    candidates.extend([
        r"C:\Software\KeilC51",
        r"C:\Keil_v5",
        r"C:\Keil",
        r"D:\Keil_v5",
    ])
    for base in candidates:
        armcc = os.path.join(base, "ARM", "ARMCC", "Bin", "armcc.exe")
        if os.path.isfile(armcc):
            return base
    raise SystemExit(
        "Keil ARMCC V5 toolchain not found. Pass --keil-root <MDK安装目录> or set env KEIL_ROOT."
    )


def run(cmd):
    p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    text = (p.stdout or b"").decode("gbk", errors="replace")
    return p.returncode, text


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--keil-root", default=None, help="Keil MDK root dir containing ARM/ARMCC/Bin")
    args = ap.parse_args()

    keil_root = find_keil_root(args.keil_root)
    bin_dir = os.path.join(keil_root, "ARM", "ARMCC", "Bin")
    armcc = os.path.join(bin_dir, "armcc.exe")
    armasm = os.path.join(bin_dir, "armasm.exe")
    armlink = os.path.join(bin_dir, "armlink.exe")
    fromelf = os.path.join(bin_dir, "fromelf.exe")

    c_files = []
    for sub in ("App/Src", "BSP/Src", "Core/Src"):
        sub_dir = os.path.join(FW, sub)
        for fn in sorted(os.listdir(sub_dir)):
            if fn.endswith(".c"):
                c_files.append(os.path.join(sub_dir, fn))

    os.makedirs(RELEASE_DIR, exist_ok=True)
    common_c_flags = [
        "--c99", "--gnu", "--cpu=Cortex-M4.fp.sp", "--library_type=microlib",
        "-O1", "-DSTM32F407xx",
    ] + [arg for d in INCLUDE_DIRS for arg in ("-I", os.path.join(FW, d))]

    with tempfile.TemporaryDirectory(prefix="c4f7n_rel_") as tmp:
        objs = []
        warnings = []
        print("=== Compiling %d C sources with ARMCC ===" % len(c_files))
        for src in c_files:
            obj = os.path.join(tmp, os.path.splitext(os.path.basename(src))[0] + ".o")
            rc, out = run([armcc] + common_c_flags + ["-c", src, "-o", obj])
            if rc != 0 or "Error" in out:
                print("FAILED compiling:", src)
                print(out)
                sys.exit(1)
            for line in out.splitlines():
                if "warning" in line.lower():
                    warnings.append(line.strip())
            objs.append(obj)

        s_obj = os.path.join(tmp, "startup_stm32f407xx_keil.o")
        rc, out = run([
            armasm, "--cpu", "Cortex-M4.fp.sp",
            "--predefine", "__MICROLIB SETA 1",
            os.path.join(FW, "Startup_Keil", "startup_stm32f407xx_keil.s"),
            "-o", s_obj,
        ])
        if rc != 0:
            print("Assembler failed:\n" + out)
            sys.exit(1)
        objs.append(s_obj)

        axf = os.path.join(RELEASE_DIR, TARGET_NAME + ".axf")
        hex_file = os.path.join(RELEASE_DIR, TARGET_NAME + ".hex")
        map_file = os.path.join(RELEASE_DIR, TARGET_NAME + ".map")
        sct = os.path.join(FW, "STM32F407_C4F7N.sct")

        print("=== Linking with armlink ===")
        rc, out = run([
            armlink, "--cpu=Cortex-M4.fp.sp", *objs,
            "--library_type=microlib", "--strict",
            "--scatter", sct,
            "--map", "--info", "summarysizes", "--info", "sizes", "--info", "totals",
            "--list", map_file, "-o", axf,
        ])
        print(out.strip())
        if rc != 0:
            print("Link failed.")
            sys.exit(1)

        rc, out = run([fromelf, "--i32combined", "--output=" + hex_file, axf])
        if rc != 0:
            print("fromelf failed:\n" + out)
            sys.exit(1)

    map_txt = open(map_file, "r", encoding="ascii", errors="ignore").read()
    exec_regions = [
        ln.strip() for ln in map_txt.splitlines()
        if ("Execution Region" in ln or "Load Region" in ln)
    ]

    sha_hex = sha256_of(hex_file)
    sha_axf = sha256_of(axf)
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    notes = f"""# 预编译固件发布说明（release/）

本目录固件由脚本 `tools/build_keil_release.py` 直接从当前 `firmware/` 源码调用 Keil 原版 ARMCC 工具链编译链接生成，未经过手工修改。

- **生成时间**：{now}
- **工具链路径**：`{keil_root}`
- **编译器**：ARMCC V5.06 (microlib, C99, `-O1`, `--cpu=Cortex-M4.fp.sp`)
- **分散加载文件**：`firmware/STM32F407_C4F7N.sct`（IROM 限制 768 KB，RW/ZI 在 0x20000000 共 128 KB）
- **编译警告数**：{len(warnings)}

## 文件清单与 SHA256

| 文件 | 用途 | SHA256 |
|---|---|---|
| `STM32F407_C4F7N.hex` | Intel HEX 格式，可直接用 STM32CubeProgrammer / ST-Link 烧录 | `{sha_hex}` |
| `STM32F407_C4F7N.axf` | ELF/DWARF 调试文件，可用于 Keil Debug 或 fromelf 反汇编分析 | `{sha_axf}` |
| `STM32F407_C4F7N.map` | 链接内存映射表，用于核对函数地址与 RAM/Flash 占用 | 见目录内文件 |

## 内存分区核对

```text
{chr(10).join(exec_regions)}
```

## 重新生成方法

```bash
python tools/build_keil_release.py --keil-root "你的Keil安装目录"
```

> 注意：若直接用 uVision GUI 打开工程编译，编译产物在 `firmware/Objects/` 下；本目录 `release/` 下的文件仅在执行上述发布脚本时更新。
"""
    with open(os.path.join(RELEASE_DIR, "RELEASE_NOTES.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write(notes)

    print("=== Release artifacts written to:", RELEASE_DIR, "===")
    print("Warnings count:", len(warnings))
    print("HEX SHA256:", sha_hex)


if __name__ == "__main__":
    main()
