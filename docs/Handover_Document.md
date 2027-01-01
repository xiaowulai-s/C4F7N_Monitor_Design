# 项目交接文档（Handover Document）

> **文档名称**：《电力行业全氟异丁腈（C₄F₇N）泄漏报警监控系统》项目交接文档
> **交接日期**：2027-01-01
> **当前交接版本**：v1.0.0（设计定型 + 主控固件全量实现 + ARMCC 实测编译通过 + PC 仿真测试 107 断言全通过）
> **GitHub 仓库**：`https://github.com/xiaowulai-s/C4F7N_Monitor_Design`（分支：`main`）
> **读者对象**：接手本项目继续硬件画板、探头开发、嵌入式调试与现场交付的工程师或团队。

---

## 1. 交接结论（一句话看懂项目到哪一步了）

本项目的**系统总体方案、器件选型、风机控制箱电气图纸（CAD 可编辑）、主控板原理图符号与引脚网络清单、主控制机完整嵌入式固件**均已完成并归档；固件已通过 Keil ARMCC V5.06 真实编译链接（0 错误 0 警告）和 PC 端 107 条自动化断言测试。

**尚未开展的工作**：主控 PCB 绘制与投板、探头端（STM32G0）固件编写、触摸屏 HMI 组态画面制作、板载以太网 LwIP 协议栈移植、以及实机标气联调与现场验收。接手后可直接从第 4 节环境搭建与第 8 节后续路线切入。

---

## 2. 如何获取代码与交付物总览

### 2.1 从 GitHub 克隆（推荐换机方式）

在纯英文路径下执行（例如先进入 `D:\Projects` 目录）：

```bash
git clone https://github.com/xiaowulai-s/C4F7N_Monitor_Design.git
cd C4F7N_Monitor_Design
```

- 仓库已包含全部设计文档、DXF/PNG/SVG 图纸、完整固件源码与 Keil/CubeIDE 工程文件，以及**已经编译好的固件**（在 `release/` 目录，无需装 Keil 也能直接拿去烧录）。
- 也可以用仓库根目录下已归档的便携压缩包 `dist/C4F7N_Monitor_Design_Package.zip`，解压后顶层文件夹即为 `C4F7N_Monitor_Design`。
- **路径红线**：克隆或解压的目标路径**整条路径都不要包含中文和空格**（Keil ARMCC 对中文路径会报错）。

### 2.2 交付物索引表

| 类别 | 位置（相对仓库根目录） | 说明 |
|---|---|---|
| 总览入口 | `README.md` | 项目总说明、快速开始、关键决策摘要 |
| **项目记忆文档** | `docs/Project_Memory.md` | 背景、用户偏好、架构决策原因、踩坑排障记录、已验证基线（**深入改动前必读**） |
| **项目交接文档** | `docs/Handover_Document.md` | 本文档：环境搭建、接线速查、编译烧录、二次开发规范、验收与后续路线 |
| 主设计方案 | `docs/Design_Specification.md` | 《软硬件选型及详细设计方案》：原理、阈值、选型型号、电路参数、Modbus 点表、BOM、传动试验 |
| 原理图符号清单 | `docs/Schematic_Symbol_List.md` | 画 PCB 直接照此建库连线：10 个分页单元、位号/封装/参数/网络标号、STM32F407ZGT6(LQFP144) 端口总表 |
| 风机图纸中文说明 | `docs/Fan_Schematic_Legend_CN.md` | DXF 图纸英文电气代号对照中文、逐支路讲解、XT1/XT2/XT3 端子排接线方法 |
| 固件开发指南 | `docs/Firmware_Guide.md` | 三种编译方式、点表、MCGS/威纶通 HMI 组态方法、北向两种接入方式、SOE 格式、标定指令 |
| 风机二次控制图 | `drawings/Fan_Control_Schematic_Sheet1.{dxf,png,svg}` | 手动/自动/停止、自锁、KA 与 KA_FS 并联、反馈干接点与指示灯回路 |
| 风机主回路图 | `drawings/Fan_Control_Schematic_Sheet2.{dxf,png,svg}` | 4 台三相主回路、KA_FS 本地电源与线圈回路、RC 吸收器、XT1/XT2/XT3 端子排表 |
| 主控固件工程 | `firmware/` | Keil（`.uvprojx`）、STM32CubeIDE（`.project`/`.cproject`）、命令行（`Makefile`）三工程齐备 |
| 预编译固件 | `release/` | 已验证的 `STM32F407_C4F7N.hex`（直接烧录）、`.axf`（调试符号文件）、`.map`（内存映射） |
| 便携压缩包 | `dist/C4F7N_Monitor_Design_Package.zip` | 一键拷 U 盘用的完整归档包 |
| 工具脚本 | `tools/` 顶层 | 图纸生成、启动文件生成、IDE 工程生成、一键自检、一键打包脚本（均可重复安全运行） |

---

## 3. 接手所需工具与物料清单

### 3.1 电脑软件环境

| 用途 | 软件与版本要求 | 是否必须 |
|---|---|---|
| 主控固件编译（路线 A，与原环境一致） | **Keil MDK-ARM 5** + **ARMCC V5.06 update 6**（或用 AC6 切换编译器版本）+ `Keil.STM32F4xx_DFP` 器件包 | 与路线 B 二选一 |
| 主控固件编译（路线 B，免费官方） | **STM32CubeIDE 1.12+**（自带 `arm-none-eabi-gcc`） | 与路线 A 二选一 |
| 固件烧录 | **STM32CubeProgrammer**（ST 官方免费）或 J-Link 烧录工具 | 必须（烧录时） |
| 命令行交叉编译（可选） | `arm-none-eabi-gcc` 加入 PATH，直接 `make` | 可选 |
| PC 单元测试与自检 | **Python 3.8+**、**MinGW gcc**（Windows）或系统 gcc（Linux/macOS） | 强烈推荐 |
| 串口调试 | USB 转 RS-485 转换器驱动、串口助手（如 SSCOM、XCOM，支持 HEX 收发）、**Modbus Poll**（模拟触摸屏/上位机） | 强烈推荐 |
| CAD 看图与改图 | 看 `.png` 直接双击；改 `.dxf` 用 AutoCAD / 中望 CAD / 浩辰 CAD / 免费 LibreCAD | 按需 |
| 画主控 PCB | Altium Designer 或嘉立创 EDA（专业版） | 画板时必需 |

### 3.2 硬件台架与现场物料

- **主控板烧录调试**：ST-Link V2/V3（SWD 四线：3.3V 参考、SWDIO、SWCLK、GND）或 J-Link。
- **电源**：DC24V 工业开关电源（台架调试先用 24V/3A，如明纬 NDR-120-24；整机按方案配 NDR-240-24 + DC UPS）。
- **模拟负载（台架阶段强烈建议）**：在接触器未进场前，用 **24V 指示灯或中间继电器线圈** 接在干接点输出上观察动作，**切勿在面包板或裸板上直接接 AC220V 接触器线圈**。
- **通信测试**：2～3 个 USB-RS485 转换器（同时监听探头总线和模拟 HMI 主机）。
- **探头与标气（联调阶段）**：C₄F₇N NDIR 探头（需先开发或采购符合 0x0000 寄存器协议的成品探头）、O₂ 探头；标定用**有证 C₄F₇N 标准气瓶（N₂ 平衡气）**、高纯氮气（O₂ 零点）、标气减压阀+流量计（典型 0.5 L/min）与标定罩。
- **北向以太网测试（可选）**：一个 RS232/RS485 转以太网串口服务器（如有人 USR-TCP232 系列，工作模式设为 **TCP Server / 透传**）。

---

## 4. 接手后 30 分钟跑通冒烟验证（DoD 检查）

### 第 1 步：不碰硬件，先在电脑上验证源码与测试

在仓库根目录（Git Bash 或终端）运行：

```bash
python tools/verify_package.py
```

它会自动完成：解析 `.uvprojx`/`.project`/`.cproject` XML → 核对 23 个 C 源文件无遗漏 → 检查 Makefile 源列表 → 扫描有无硬编码本机盘符路径 → 调用 `gcc` 编译并运行 PC 单元测试。
**通过标准**：最后打印 `ALL PACKAGE CHECKS PASSED!`，且测试汇总为 `Summary: 107 assertions passed, 0 failed.`（11 个场景全部 PASS）。

> 只想单独跑单元测试也可以：Windows CMD 双击或在终端执行 `firmware/Tests_PC/run_tests.bat`。

### 第 2 步：用 Keil 编译工程（或直接用现成 HEX）

1. 用 Keil uVision 双击打开 `firmware/STM32F407_C4F7N.uvprojx`。
2. 首次打开确认以下工程选项（仓库内 `.uvprojx` 已预置，若被 Keil 重新生成过请对照核对）：

   | 位置（Alt+F7 打开） | 正确设置值 |
   |---|---|
   | `Target` → IROM1 | Start = `0x8000000`，Size = `0xC0000`（768KB，后 256KB 留给参数扇区 10/11） |
   | `Target` → IRAM1 | Start = `0x20000000`，Size = `0x20000`（128KB） |
   | `Target` → Use MicroLIB | **勾选** |
   | `C/C++` → Include Paths | `Core/Inc`、`BSP/Inc`、`App/Inc` |
   | `Linker` → Use Memory Layout from Target Dialog | **取消勾选**（对应 XML `<useFile>0</useFile>`） |
   | `Linker` → Scatter File | `.\STM32F407_C4F7N.sct` |
   | `Output` → Create HEX File | **勾选**，Name of Executable = `STM32F407_C4F7N`，目录 `.\Objects\` |

3. 点 **Project → Rebuild all target files（或 F7）**。
   - 通过标准：`0 Error(s), 0 Warning(s)`，生成 `firmware/Objects/STM32F407_C4F7N.axf` 和 `.hex`。
   - 若报错 `L6031U ... .sct` 或 `Scatter Error`：99% 是 Keil 开着时外部改过工程文件导致配置未重载——**完全关闭 Keil（弹窗询问保存工程更改时点“否”）再重开**，或在 Linker 页手动按上表重选一次 `.sct`。
   - 若只是要烧录测试，**可直接使用 `release/STM32F407_C4F7N.hex`**，跳过编译。

### 第 3 步：烧录与最小系统上电观察（不接高压、不接探头）

1. 用 STM32CubeProgrammer 选 ST-Link 连接 MCU（STM32F407ZG），下载 `release/STM32F407_C4F7N.hex` 并复位运行。
2. 主控板供 DC24V（板载降压到 5V/3.3V），不接 6 只探头、风机接触器回路先不接强电（或风机 SA 旋钮置于“停止”档做观察）。
3. 正常应观察到：
   - 板上 PF11 运行 LED 约每 250ms 翻转闪烁；
   - **上电默认进入约 60s 吹扫预排风**：DO4（KA_FS 控制）断开释放、DO5～DO8 输出闭合；若探头未接入，约 5～10s 后因探头离线判定故障，黄灯（DO3）动作、PF12 故障灯亮、本地蜂鸣器响（可用 Modbus 写消音或按键消音，蜂鸣停但黄灯保持）；
   - 用 USB-RS485 接 **USART1**（PA9/PA10/PA8 DE，波特率 19200 8N1），串口助手能抓到主控以 01～06 等地址轮询读取 `0x0000` 起始 6 个寄存器的 Modbus 请求帧（功能码 `0x03`）。
   - 以上三点全部出现，说明时钟、GPIO、定时器时基、串口中断、Modbus 主站轮询、故障安全联锁全部工作正常。

---

## 5. 硬件接线与引脚分配速查

> 完整器件参数、封装和 LQFP144 全部网络连接查 `docs/Schematic_Symbol_List.md`；固件宏定义以 `firmware/BSP/Inc/bsp_pinmap.h` 为唯一权威源（改引脚必须三处同步：代码、符号清单、图纸）。

### 5.1 串口分配表

| 串口 | 引脚（TX / RX / DE） | 波特率（默认） | 外接对象与说明 |
|---|---|---|---|
| USART1（探头总线 0） | PA9 / PA10 / PA8 | 19200 8N1 | 隔离 RS-485（ADM2587EBRWZ），挂地址 1～6 等探头（见 `app_config.h` 总线分配） |
| USART2（探头总线 1） | PD5 / PD6 / PD4 | 19200 8N1 | 隔离 RS-485，第二路探头分组总线 |
| USART3（探头总线 2） | PB10 / PB11 / PD11 | 19200 8N1 | 隔离 RS-485，第三路探头分组总线（注意 DE 在 PD11 不在 PB 口） |
| UART4（HMI） | PC10 / PC11 / PD12 | 19200 8N1 | 隔离 RS-485，接触摸屏（主控做 Modbus-RTU **从站**，站号固定为 **1**，在 `app_controller.c` 的 `mb_slave_handle_rtu(1u, ...)` 处定义） |
| UART5（北向） | PC12 / PD2 / 无 | 19200 8N1 | TTL 接串口服务器转 RJ45，传输 Modbus-TCP（MBAP 流式解析） |
| USART6（TTS） | PC6 / PC7 / 无 | 9600 8N1 | 接 SYN6658 / XFS5152 TTS 模块；PC8 为 BUSY 输入（高电平=正在播音，由 TTS 模块 3.3V 电平驱动） |

### 5.2 存储、RTC、看门狗与其他引脚

- I2C1：PB8(SCL) / PB9(SDA) → DS3231SN RTC（U 盘级高精度时钟，带纽扣电池）与参数/校准 EEPROM（如有）。
- SPI2：PB13(SCK) / PB14(MISO) / PB15(MOSI) → W25Q128 SPI Flash（CS = PG7，存 SOE 事件循环日志）与 SD 卡（CS = PG8，文件系统未移植）。
- 外置看门狗喂狗：PB12（WDI 翻转输出，接 TPL5010 电路，超时周期要求 ≥15s）。
- 指示灯与蜂鸣器：PF11（运行灯闪烁）、PF12（故障灯）、PF13（通信灯预留）、PF14（本地蜂鸣器）。
- 以太网 PHY 复位（预留）：PG15（当前固件未驱动 LAN8720，仅预留 GPIO 宏 `ETH_RESET_PIN`）。
- SWD 调试口：PA13(SWDIO) / PA14(SWCLK)，VBAT 与 VCAP（LQFP144 两个 VCAP 脚各接 2.2µF 陶瓷电容到地）务必按符号清单接好，否则无法启动。

### 5.3 主控 DO 输出分配（继电器无源干接点，共 12 路）

定义位置：`firmware/App/Src/app_controller.c` 顶部 `DO_I_*` 宏。

| 端子号 | 宏名 | 功能 | 常态 / 动作逻辑 |
|---|---|---|---|
| DO1 | `DO_I_LEAK_IN` | 室内红色声光报警器 | 气体或 O₂ 一级/二级报警时闭合；消音不灭灯 |
| DO2 | `DO_I_LEAK_OUT` | 门外红色声光报警灯 | 同上（防止人员盲目进入） |
| DO3 | `DO_I_FAULT` | 黄色故障灯 / 故障蜂鸣器 | 探头离线/故障或风机未在自动位告警时闭合 |
| **DO4** | `DO_I_KA_FS` | **KA_FS 故障安全继电器线圈供电干接点** | **1 = 闭合（KA_FS 得电吸合，允许待机）；0 = 断开（KA_FS 释放，硬线强排全部风机）**。串入风机箱 `XT1:1 → 外部电缆 → 主控 DO4 → XT1:2` 回路 |
| DO5～DO8 | `DO_I_KA1` + i | 1#～4# 风机启动命令中间继电器（KA1～KA4）干接点 | 接至各风机自动启动回路（与 SA 自动档触点、KA_FS NC 触点配合） |
| DO9 | `DO_I_TOTAL_LEAK` | 总气体报警远传无源干接点 | 供站端辅控/消防远传硬接线采集 |
| DO10 | `DO_I_TOTAL_FAULT` | 总故障远传无源干接点 | 供远传采集系统故障 |
| DO11 | `DO_I_ACCESS` | 门禁联动输出（可选） | 二级报警且参数 `enable_door_lock_l2=1` 时闭合（**只允许限制外部人员进入，绝不可影响室内人员紧急逃生开门**） |
| DO12 | `DO_I_AMP_EN` | 音频功放使能 / 备用 | 预留给语音功放电源使能控制 |

### 5.3b 主控 DI 输入分配（DC24V 光耦隔离输入）

定义位置：`firmware/App/Src/app_controller.c` 顶部 `DI_I_*` 宏；所有去现场开关/按钮的输入请使用无源触点或 DC24V 干接点接入光耦回路。

| 输入点 | 宏名 | 功能说明 |
|---|---|---|
| DI1 | `DI_I_DOOR_OUT` | 门外红外对射信号（与门内对射配合判断“进/出”方向） |
| DI2 | `DI_I_DOOR_IN` | 门内红外对射信号 |
| DI3 | `DI_I_MMWAVE` | 24 GHz 毫米波人员存在传感器干接点（1=室内有人） |
| DI4 | `DI_I_MUTE_BTN` | 现场消音按钮（**上升沿触发切换消音/取消消音**，只停语音循环与本地蜂鸣器，不灭报警灯、不停风机） |
| DI5 | `DI_I_RESET_BTN` | 现场复位按钮（**上升沿触发取消消音**，恢复声光语音；报警锁存由浓度回差逻辑自动复归） |
| DI6 | `DI_I_ESTOP` | 风机箱急停状态反馈（**NC 常闭接法**：光耦导通正常时 `read_di` 返回 **0=无急停**；拍下急停或信号线断开时光耦截止，`active_high=1` 使 `read_di` 返回 **1=急停/断线故障**，触发黄灯、故障语音与 SOE 记录，断线保护天生有效） |
| DI7 | `DI_I_MAINT` | 检修闭锁钥匙开关（闭合投入检修闭锁，闭锁期间参数/远程操作受控并提示，声光/排风仍遵循安全逻辑） |
| DI8 | `DI_I_DOOR_MAG` | 门磁开关（可选） |
| DI9～DI12（1# 风机） | `DI_I_FAN_BASE + 0..3` | 依次对应：SA 自动位反馈（DI9）、SA 手动位反馈（DI10）、KM 运行反馈（DI11）、FR 故障反馈（DI12） |
| DI13～DI24（2#～4# 风机） | 依次类推，每组占 4 个 DI | 每组 4 个触点顺序同上：SA 自动位、SA 手动位、KM 运行、FR 故障 |
| DI25 | `DI_I_AC_LOSS` | 市电失电干接点（可选，1=市电丢失，用于 UPS 电池供电告警与记录） |

### 5.4 风机控制箱接线防触电与失效保护红线

1. **KA_FS 必须在风机箱内本地供电**（箱内 T1 AC220V 转 DC24V 小电源），主控只拉一对无源干接点过去（`XT1:1`、`XT1:2`），屏蔽线主控侧单端接地。切勿把主控的 DC24V 长距离拉到风机箱去给 KA_FS 供电（那样主控箱掉电时 KA_FS 也会因分压/压降异常或共地问题不可靠）。
2. **接触器 AC220V 辅助触点严禁直接接入主控 DC24V DI**：风机箱去主控的反馈（运行 KM、故障 FR、手/自动 SA 档位、急停 NC）一律使用**独立无源干接点**（需独立辅助触点模块如 `LADN22C` 或中间继电器隔离）。
3. **每接触器线圈并 RC 吸收器**（100Ω/2W + 0.1µF/630V 安规电容串联，接在 A1-A2 两端），主板继电器触点侧按图纸并压敏或续流保护。
4. **自锁只在手动支路**：KM 自锁辅助触点 `13-14` 只能并在手动启动按钮 `SB1` 两端（汇合点左侧），不能跨到自动回路上，否则自动停止命令失效。
5. **现场试车顺序**：先拆下主回路断路器下口或断开风机电机，只送控制电源验证 SA 三档、急停、KA_FS 断电自启、反馈灯与 DI 状态；确认逻辑 100% 正确后再送 380V 动力电点动试转向（下排风机风向必须朝室外排）。

---

## 6. 软件架构与二次开发地图

### 6.1 分层结构（核心逻辑与硬件完全解耦）

```
firmware/
├── Core/                   # 芯片入口与硬件回调桥接
│   ├── Src/main.c          # 初始化序列 + 10ms 超级循环（非阻塞）+ 运行/故障灯与本地蜂鸣器
│   ├── Src/stm32f4xx_it.c  # 中断服务函数：TIM6 1ms 时基、6 路 USART 收发中断、HardFault 安全兜底
│   ├── Src/bsp_platform.c  # 实现 PlatformOps_t 回调（读写 GPIO/DO、串口发送、SYN6658 组帧、毫秒时钟）
│   └── Src/syscalls_min.c  # newlib 最小桩（仅在非 __CC_ARM 即 GCC 下生效）
├── BSP/                    # 裸寄存器外设驱动（自带精简寄存器头 stm32f407_min.h，无需 ST HAL）
│   ├── Inc/bsp_pinmap.h    # 【引脚唯一定义处】所有 GPIO 端口/引脚号宏与 DI/DO 引脚表
│   ├── Inc/stm32f407_min.h # 精简 CMSIS/外设寄存器定义（Keil/GCC 通用）
│   └── Src/                # bsp_clock.c(PLL 168M+TIM6) / bsp_gpio.c(消抖) / bsp_uart.c(环形缓冲+TC切DE)
│                           # bsp_flash.c(内部Flash扇区10/11双备份 + SPI2 W25Q128 SOE) / bsp_periph.c(I2C RTC+看门狗)
├── App/                    # 【纯 C99 业务逻辑，零硬件寄存器依赖】
│   ├── Inc/app_platform.h  # PlatformOps_t 函数指针表接口
│   ├── Inc/app_config.h    # 全部可调默认阈值、时间参数、串口号、队列长度（中文注释）
│   ├── Inc/app_types.h     # 数据结构（探头通道、报警通道、风机组、参数、事件类型）
│   └── Src/
│       ├── app_controller.c# 总状态机与 100ms/1s 安全节拍引擎（联动矩阵、KA_FS、声光、消音、远程命令）
│       ├── svc_probe.c     # 探头非阻塞 Modbus 轮询、3点中值+α=0.35低通、离线判定与3s降频重试
│       ├── svc_alarm.c     # 单通道快慢双通道报警判定、回差恢复延时
│       ├── svc_person.c    # 红外对射进出方向识别、毫米波存在辅助、人员计数与进入事件
│       ├── svc_fan.c       # 4 组风机轮值均衡磨损、反馈超时校验、手/自动档位监测
│       ├── svc_voice.c     # 语音消息优先级队列（L2撤离 > L1报警 > 风机故障 > 普通故障 > 进入播报）
│       ├── app_param.c     # 参数默认值、范围校验与从寄存器/到寄存器映射
│       ├── modbus_rtu.c    # Modbus-RTU CRC16、帧构造与异常响应工具
│       ├── reg_map.c       # 内部寄存器映射表（HMI Modbus-RTU 从站 & 北向共用）
│       ├── comm_north.c    # Modbus-TCP MBAP 流式拆包解析与北向命令权限过滤
│       └── svc_event.c     # SOE 事件环形队列与落盘接口
├── Tests_PC/               # PC 仿真平台（虚拟探头、虚拟接触器延时反馈）与 test_suite.c 11 场景测试
├── Startup_Keil/           # ARMCC 启动汇编（Keil 编译它）
├── Startup_GCC/            # GCC 启动汇编（CubeIDE / Makefile 编译它，Keil 工程已排除）
├── STM32F407_C4F7N.sct     # Keil 分散加载文件（代码 768KB + RAM 128KB）
└── STM32F407ZGTx_FLASH.ld  # GCC 链接脚本（同样限定代码 768KB）
```

### 6.2 调度与执行时序（必读）

- **不是 RTOS**：`main.c` 采用**裸机超级循环**，主循环内不断调用 `BSP_UART_Poll()` 处理串口帧，每 10ms 执行一次 `App_Task10ms()`，每 250ms 刷新一次面板指示灯与本地蜂鸣器。严禁在 `App/` 或 `BSP_UART_Poll()` 调用链中写长时间阻塞延时（`while` 死等）！
- **串口收帧机制**：USART 中断把字节推入环形缓冲并更新 `last_rx_ms`；主循环 `BSP_UART_Poll()` 发现字节间隔 ≥5ms（`MODBUS_FRAME_GAP_MS`）即拼成一帧，调用 `App_OnSerialFrame(port, buf, len)` 分发处理。因此 **RS485 方向切换 DE 拉低在 TC 中断里做**，与 5ms 帧间隔配合稳定。
- **KA_FS 与风机指令双保险**：报警时不仅主控释放 KA_FS（靠硬线 NC 触点强启风机），同时软件也会把 `DO5～DO8`（KA1～KA4 启动干接点）吸合。两路并联在风机的自动启动支路里，任何一路有效风机都会启动。
- **北向通信边界**：`comm_north.c` 只负责 Modbus-TCP 协议帧解析与业务调用，字节流通过 `UART5` 收发。若日后要直接用以太网 RJ45（板载 LAN8720A），请保留 `comm_north.c` 的帧处理入口，把底层字节收发桥接到 LwIP 的 TCP PCB 接收/发送回调上即可（参考 `docs/Firmware_Guide.md` 第 6 节方式 2）。

---

## 7. 二次开发必须遵守的 10 条红线

1. **源码编码只能是 GBK（ANSI 936）**：`firmware/` 下 `.c`/`.h` 文件含中文注释与语音字符串，全部以 GBK 保存。用 VS Code 修改时请按 `GB2312/GBK` 重新打开、再按 `GB2312/GBK` 保存；用 AI 或 Python 脚本改文件时必须显式指定 `gbk` 读写，**严禁存成 UTF-8**。
2. **路径纯英文 ASCII**：文件夹、文件名（包括今后新增的源文件）一律用英文下划线命名，路径不含中文与空格；Keil 不支持中文路径。
3. **代码区不得超过 768KB**：严禁把 `.sct` 或 `.ld` 中的 IROM 大小改回 `0x100000`（1024KB）！扇区 10（`0x080C0000`）和扇区 11（`0x080E0000`）被参数双备份占用，代码溢出写进去会导致上电参数损坏或启动异常。
4. **不要给内部 Flash 参数扇区加大频繁自动写入**：Flash 寿命约 1 万次擦写。参数仅在用户确认提交时保存一次；实时数据存外部 W25Q128。
5. **看门狗超时不得小于 15s**：改 `BSP_IWDG_Init()` 参数或外置 TPL5010 定时电阻时必须考虑扇区擦除停顿（1～2s）余量。
6. **人员存在信号永不直接停风机**：不要为了让风机“智能启停”把 PIR/对射/毫米波信号改成“无人立即停排风”。如确需节能，必须在浓度安全 + 最小排风时间 + 延时吹扫全部满足后才停。
7. **修改引脚三处同步**：改 `bsp_pinmap.h` 时，必须同步更新 `docs/Schematic_Symbol_List.md` 和对应图纸/说明，否则画出来的板子固件跑不通。
8. **改默认值同步改测试与文档**：修改 `app_config.h` 的默认阈值（如 `th1`、`ton_s`、上电吹扫时间）后，先跑 `python tools/verify_package.py` 检查是否有测试断言依赖旧默认值，并同步修改 `docs/Design_Specification.md` 参数表。
9. **谨慎运行工程生成脚本**：`tools/gen_ide_projects.py` 会**全量重写** `.uvprojx`、`.project`、`.cproject` 和 `Makefile`。如果你已经在 Keil 界面里手动加了文件、改了编译优化等级或调试器设置，**先备份工程文件**，或把改动写回 `gen_ide_projects.py` 模板后再运行。
10. **不要运行归档的一次性迁移脚本**：`tools/migration_archive/` 下的 `patch_keil_and_gbk.py`、`add_comments_part*.py`、`comment_lib.py` 是开发过程中一次性做 UTF-8→GBK 转码和批量插注释用的历史脚本，**对当前已经是 GBK 且带注释的代码重复执行会造成破坏**，仅作过程留档参考。

---

## 8. 标定、验收测试与后续开发路线

### 8.1 已完成与待现场完成的测试清单

- **已完成（交付前实测）**：
  - PC 仿真自动化测试 11 个场景、107 条断言全部 PASS（覆盖报警、吹扫、闭锁、总线容错、语音抢占、Modbus 通信等，明细见 `docs/Firmware_Guide.md` 8.2 节）；
  - 本机 Keil ARMCC V5.06 (build 750) 全量编译、汇编、链接实测 0 错误 0 警告，已生成 `release/` 下 `.hex`/`.axf`/`.map`；
  - 包完整性与可移植性自检 `tools/verify_package.py` 全部通过。
- **待硬件到位后执行（现场验收必做）**：完整 13 项传动试验用例和步骤见 `docs/Design_Specification.md` 验收章节与 `docs/Firmware_Guide.md` 第 9 节上电顺序，重点包括：
  1. 用标气（或标准信号模拟+抽检实气）触发一级、二级阈值，核对声光、语音播报内容、风机自动启动、KM 反馈与 SOE 记录时间戳一致；
  2. 拔掉探头 RS-485 A/B 线、主控整机断电、拔掉 DO4 到 KA_FS 的两根信号线 → 验证 KA_FS 释放、风机在自动档立即硬线启动；
  3. 把风机箱 SA 旋钮打到“手动”或“停止”档触发模拟报警 → 验证主控报“风机未在自动位”语音/黄灯提示且不中断气体报警；
  4. 人员蹲在探头和 PIR 旁静止 15 分钟不动 → 验证系统绝不因“检测不到活动”而提前停风机；
  5. 标定操作：C₄F₇N 用 N₂ 平衡标准气瓶经流量计（典型 0.5 L/min）通入标定罩做跨度标定，高纯 N₂ 或洁净空气做零点（按所选 NDIR 模组手册）；O₂ 用洁净空气（20.9%VOL）标跨度、99.999% 高纯氮气标零点（探头端协议命令见 `docs/Firmware_Guide.md` 4.3 节，标定指令寄存器映射见 `reg_map.c`）。

### 8.2 建议开发路线（按推荐顺序）

1. **画主控 PCB 并投板打样**（最优先）：依据 `docs/Schematic_Symbol_List.md` 在嘉立创 EDA / AD 绘制。重点复核：电源三级防雷（GDT+压敏+TVS）、隔离 485 隔离带爬电 ≥6mm、AC220V 继电器区与 DC 弱电区物理隔离槽、四线风扇/接触器浪涌吸收、三防漆工艺与安装孔接地。
2. **开发复合探头固件**（STM32G0）：实现 Modbus-RTU 从站寄存器 `0x0000～0x0005`（C₄F₇N float、O₂ float、状态字、温度）及标定命令寄存器，保证与主控 `svc_probe.c` 的轮询帧格式兼容；开发时可用 USB-485 + Modbus Slave 先模拟探头给主控联调。
3. **制作触摸屏 HMI 工程**：按 `docs/Firmware_Guide.md` 第 5 节点表在 MCGS 或威纶通软件组态（主界面浓度大字显示+阈值色标、报警记录/SOE 查询页、参数设置密码页、风机手自动状态与手动启停按钮、消音/复位按钮），完成后新建 `hmi/` 目录归档工程源文件。
4. **按需扩展北向直连以太网与 SD 卡导出**：需要直接网线进辅控平台时移植 LwIP；需要现场 U 盘/SD 卡导出历史报表时引入 FatFs（挂 SPI2）。
5. **标气联调与企标定值确认**：实气标定探头精度，按业主最新 MSDS 和电网企业标准最终确认报警阈值定值，完成 13 项验收传动试验并签字归档。

---

## 9. 已知限制与风险声明（诚实交接）

| 风险/限制项 | 影响 | 规避与处理措施 |
|---|---|---|
| 固件尚未在真实 PCB 上跑过 | 首次上电可能遇到个别 GPIO 上下拉、晶振负载电容匹配、RS485 偏置或 TVS 焊接问题 | 严格按第 4 节第 3 步空载分步上电，先量 3.3V/5V/24V 再上芯片；用示波器/逻辑分析仪看 TX 和 DE 波形 |
| 板载 LAN8720A 暂未被固件驱动 | 直接插网线不通信 | 默认用 UART5 外接工业串口服务器（30～80 元成本，成熟可靠）；或在软件上移植 LwIP |
| C₄F₇N 专用 NDIR 模组需定制标定 | 通用可燃气体红外模组测不了 C₄F₇N | 采购时指定 smartGAS / N.E.T. / 四方光电等厂家的 **C₄F₇N 气体专用标定版本**，量程 0～1000 ppm，UART 数字输出；下单前索要该气体的标定曲线与交叉干扰说明 |
| DXF 采用英文代号标注 | 非电气专业人员直接看 DXF 可能不认识代号 | DXF 可用 AutoCAD 编辑且绝不因缺字体乱码；中文图直接看同目录高清 `.png`，代号含义查 `docs/Fan_Schematic_Legend_CN.md` |
| 公开仓库可见性 | 任何人均可查看仓库内容 | 仓库内无密钥与 License（已做脱敏扫描）；若后续涉及业主内部图纸或涉密参数，请在 GitHub `Settings → Danger Zone → Change repository visibility` 改为 Private |

---

## 10. 交接确认签字栏（线下/邮件归档用）

- **移交人（签字）**：________________  **日期**：____________
- **接收人（签字）**：________________  **日期**：____________
- **接收人已核对事项确认**：
  - [ ] 已成功克隆 GitHub 仓库并通过 `python tools/verify_package.py` 自检（107 断言全过）
  - [ ] 已在 Keil 中成功 Rebuild 工程（0 错误 0 警告）或直接验证 `release/` 固件烧录
  - [ ] 已知晓源码 **GBK 编码** 要求及 **768KB Flash 分区** 红线
  - [ ] 已理解 **KA_FS 励磁保持与本地供电** 原理及现场试车安全步骤
