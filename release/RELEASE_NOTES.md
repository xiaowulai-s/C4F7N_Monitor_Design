# 预编译固件发布说明（release/）

本目录固件由脚本 `tools/build_keil_release.py` 直接从当前 `firmware/` 源码调用 Keil 原版 ARMCC 工具链编译链接生成，未经过手工修改。

- **生成时间**：2027-01-01 23:17:40
- **工具链路径**：`C:\Software\KeilC51`
- **编译器**：ARMCC V5.06 (microlib, C99, `-O1`, `--cpu=Cortex-M4.fp.sp`)
- **分散加载文件**：`firmware/STM32F407_C4F7N.sct`（IROM 限制 768 KB，RW/ZI 在 0x20000000 共 128 KB）
- **编译警告数**：0

## 文件清单与 SHA256

| 文件 | 用途 | SHA256 |
|---|---|---|
| `STM32F407_C4F7N.hex` | Intel HEX 格式，可直接用 STM32CubeProgrammer / ST-Link 烧录 | `d9c63810ca6a05e4fb158c66cf0be04d001ce4d3db935584e9738b8701bd8e10` |
| `STM32F407_C4F7N.axf` | ELF/DWARF 调试文件，可用于 Keil Debug 或 fromelf 反汇编分析 | `5937af9c059d84bd1f97028518f707717281f3f57e47dcf98ba870affba00a7d` |
| `STM32F407_C4F7N.map` | 链接内存映射表，用于核对函数地址与 RAM/Flash 占用 | 见目录内文件 |

## 内存分区核对

```text
Load Region LR_IROM1 (Base: 0x08000000, Size: 0x00004df0, Max: 0x000c0000, ABSOLUTE)
Execution Region ER_IROM1 (Base: 0x08000000, Size: 0x00004d88, Max: 0x000c0000, ABSOLUTE)
Execution Region RW_IRAM1 (Base: 0x20000000, Size: 0x00005418, Max: 0x00020000, ABSOLUTE)
```

## 重新生成方法

```bash
python tools/build_keil_release.py --keil-root "你的Keil安装目录"
```

> 注意：若直接用 uVision GUI 打开工程编译，编译产物在 `firmware/Objects/` 下；本目录 `release/` 下的文件仅在执行上述发布脚本时更新。
