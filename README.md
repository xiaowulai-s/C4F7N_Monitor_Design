# 全氟异丁腈（C₄F₇N）泄漏报警监控系统 —— 完整设计交付包

> **GitHub 在线仓库**：`https://github.com/xiaowulai-s/C4F7N_Monitor_Design`（分支 `main`，含预编译固件 `release/` 与便携压缩包 `dist/`）
>
> **换机一键克隆**（请选择纯英文路径目录下执行）：
> ```bash
> git clone https://github.com/xiaowulai-s/C4F7N_Monitor_Design.git
> ```
> **新人接手请先读两份文档**：
> - 📘 **[项目交接文档](docs/Handover_Document.md)**：最新交接基线（含主控 RevA 画板成果）、30 分钟冒烟验证、主控端子针号级接线与风机箱 XT 对接表、Modbus 点表、12 条开发红线与风险声明
> - 📙 **[项目记忆文档](docs/Project_Memory.md)**：原始需求与安全底线、当前各模块真实进度快照、用户硬约束（官方 CLI/GBK/ASCII）、架构决策与嘉立创 CLI 踩坑全记录、Backlog

本目录包含该监控系统的**全部设计文档、CAD 图纸、原理图符号清单、完整固件工程源码与已验证固件**。
为了方便**换电脑继续开发**，整个目录满足以下可移植性设计：

1. **路径全部纯英文（ASCII）**：所有文件夹和文件名不含中文，支持 Keil uVision、Git、各类编译工具在任意系统路径下直接运行。
2. **零硬编码绝对路径**：所有工程文件、脚本和代码均使用相对路径（相对于脚本自身位置定位），把整个文件夹随便复制到 C 盘、D 盘、U 盘或另一台电脑的任意位置都不会失效。
3. **零外部代码依赖**：固件自带精简 CMSIS 寄存器头文件与 GCC / Keil 两套启动文件，不依赖联网下载 STM32CubeF4 HAL 库，也不需要安装 FreeRTOS。
4. **附一键自检脚本**：`python tools/verify_package.py` 可自动检查工程完整性并运行单元测试。

> **搬运方法**：直接整体复制 `C4F7N_Monitor_Design` 这个文件夹到 U 盘 / 移动硬盘 / 新电脑（或解压 `dist/C4F7N_Monitor_Design_Package.zip`），即可在新电脑上无缝继续开发。
> **重要**：粘贴到新电脑后，**上一级父目录也不要包含中文**（Keil MDK 不支持中文路径），建议放在 `D:\Projects\C4F7N_Monitor_Design\` 或 `C:\Work\C4F7N_Monitor_Design\` 下。

---


> **源码中文注释说明**：`firmware/` 下全部 46 个 `.c` / `.h` 源文件已统一补齐中文注释（含文件功能说明、结构体字段、宏、报警与风机状态机原理说明），且全部采用 **GBK 编码**保存。已使用本机 Keil ARMCC V5.06 (build 750) 全量编译 + 汇编 + 链接实测通过（0 错误 0 警告），并生成最新 `STM32F407_C4F7N.hex`。

## 1. 目录结构与交付物索引

| 路径 | 内容说明 |
|---|---|
| `README.md` | 本文件：总览、快速开始与换机指南 |
| `docs/Handover_Document.md` | **项目交接文档**（2027-01-02 更新）：最新进度结论、交付索引、工具物料、30 分钟冒烟验证、**主控板 J 端子针号级接线与 XT1/XT2/XT3 对接表**、完整 DI/DO 表、Modbus 点表、12 条开发红线与已知风险声明 |
| `docs/Project_Memory.md` | **项目记忆文档**（2027-01-02 更新）：原始需求与安全底线、各模块完成度快照、用户硬约束（官方 CLI、GBK、纯英文路径）、主控/PCB/HMI/探头协议关键决策、踩坑排障（含嘉立创 CLI 与 SES 导入）与优先级 Backlog |
| `docs/Development_Plan.md` | **开发计划表**：16 周基线排期（含春节停工缓冲与长交期备料策略）、M0～M8 里程碑门禁、WBS 工时与验收标准分解表、采购货期表、风险应对与 Git 协作规范（含 Mermaid 甘特图） |
| `docs/Firmware_Completion_Audit.md` | **固件完成度审计报告**：基于源码交叉核查与实测编译测试的各模块完成度、P0/P1/P2 级缺口与缺陷（含文件行号）、测试盲区与整改工时估算 |
| `docs/Probe_Firmware_Plan.md` | **探头端 STM32G0 固件开发方案**：STM32G071KBT6 硬件资源与引脚约束、与主控源码逐字节对齐的 Modbus 协议/状态字表、标定期间防误报缺氧/泄漏机制与吹扫保护、非阻塞标定状态机与容差保护、气压/温度补偿、双槽 EEPROM/FRAM 掉电保护、主从共测策略、主控配套小补丁清单与排期 |
| `release/` | **已验证预编译固件**：Keil ARMCC V5.06 实测生成的 `STM32F407_C4F7N.hex`（直接烧录）、`.axf`（调试符号）、`.map` 及 `RELEASE_NOTES.md`（尺寸、SHA256 校验值） |
| `.gitignore` | Git 忽略规则（忽略编译产物、Keil 临时文件，方便用 Git 管理源码并推送到私有仓库换机开发） |
| `docs/Design_Specification.md` | **主设计方案文档**：《电力行业全氟异丁腈泄漏报警监控系统软硬件选型及详细设计方案》（已同步最新 MCU 型号、4PDT 继电器、滤波与快通道参数） |
| `docs/Schematic_Symbol_List.md` | **控制板原理图符号清单**：10 张原理图分页建议、符号/封装库命名、每个电路单元的器件型号/参数/封装/引脚网络连接、STM32F407ZGT6(LQFP144) 完整端口分配表、DI/DO 与风机端子对照、投板检查清单 |
| `docs/Fan_Schematic_Legend_CN.md` | **风机图纸中文说明与代号图例**：解释为什么 DXF 用英文代号（防乱码），逐支路原理讲解、全部电气符号中文对照、XT1/XT2/XT3 接线方法与现场试车顺序 |
| `docs/Firmware_Guide.md` | **固件编译与二次开发指南**：Keil / STM32CubeIDE / Makefile 三种编译烧录详细步骤、寄存器点表、触摸屏（MCGS/威纶通）组态方法、北向 Modbus-TCP 接入方式、标定指令与 SOE 存储格式 |
| `drawings/Fan_Control_Schematic_Sheet1.*` | **第 1 张风机图纸**：`.dxf`（AutoCAD R12 可编辑）+ `.png`（高清中文图）+ `.svg`（矢量图），二次控制回路原理图（手动/自动、自锁、KA、KA_FS 故障安全回路、声光指示、无源反馈） |
| `drawings/Fan_Control_Schematic_Sheet2.*` | **第 2 张风机图纸**：`.dxf` + `.png` + `.svg`，三相主回路（4 台）、KA_FS 本地电源与线圈控制回路、RC 吸收器、XT1/XT2/XT3 端子排接线表 |
| `docs/HMI_Screen_Config_Guide.md` | **HMI 三页组态配置说明书**：主监控/风机控制/参数设置逐像素坐标、变量绑定、按钮动作序列、密码权限、MCGS 与威纶通驱动及超时（≥5000ms）详细设置 |
| `hmi/` | **HMI 组态交付包**：`HMI_Tags_Modbus.csv`（118 标签库）、`HMI_Simulator.html`（可在浏览器直接操作的三页高保真模拟器，内置真实点表与状态机）、`test_hmi_sim.js`（25 断言测试）、`screenshots/`（三页效果截图） |
| `hardware/mainboard/` | **主控板画板投板成果**（嘉立创官方 `lceda-pro` CLI 绘制）：10 页原理图（上板 396 器件网表与固件 100% 对账）+ **240×180mm 四层 PCB（原生 DRC 0 违规、0 未布通）**，含**可直接上传下单的 Gerber zip、BOM（.csv/.xlsx）、贴片坐标 CSV**（在 `manufacturing/`）、原生工程 **`C4F7N_MainCtrl_RevA.epro2`**、正反面 Gerber 预览图及《README_PCB_Design_and_Order.md》下单与电路修正说明 |
| `firmware/` | **完整 Keil / STM32CubeIDE 固件工程**（STM32F407ZGT6），核心逻辑经 PC 测试验证（107 断言全通过） |
| `firmware/STM32F407_C4F7N.uvprojx` | Keil uVision 5 工程文件（直接双击打开按 F7 编译） |
| `firmware/.project`、`firmware/.cproject` | STM32CubeIDE / Eclipse CDT 工程文件 |
| `firmware/Makefile` | GNU `arm-none-eabi-gcc` 命令行编译脚本 |
| `tools/gen_drawings.py` | 图纸生成脚本：一键重新生成全部 DXF / SVG / PNG 图纸（需要 Python 3 + Pillow，仅改图时用） |
| `tools/gen_startup.py` | GCC / Keil 启动文件生成脚本（按官方 98 项向量表生成） |
| `tools/gen_ide_projects.py` | Keil `.uvprojx`、CubeIDE `.project/.cproject` 与 Makefile 自动扫描生成脚本 |
| `tools/verify_package.py` | **换机完整性自检脚本**（检查 XML 合法性、源文件无遗漏、无硬编码路径、自动跑单元测试） |
| `dist/` | 打包好的便携 zip 压缩包（用于直接拷到 U 盘带走） |

---

## 2. 换机继续开发所需工具清单

| 要做什么 | 需要在新电脑安装什么 | 必需性 |
|---|---|---|
| **看图纸（不改图）** | 任意图片查看器（打开 `.png`）或浏览器（打开 `.svg`） | 直接可看，零安装 |
| **改 CAD 图纸（.dxf）** | AutoCAD、中望 CAD、浩辰 CAD（或免费开源 LibreCAD） | 按需 |
| **编译烧录固件（Keil 路线）** | Keil MDK-ARM v5（ARMCC V5.06 或 V6）+ `Keil.STM32F4xx_DFP` 器件包 + ST-Link 驱动 | 与 CubeIDE 二选一 |
| **编译烧录固件（CubeIDE 路线）** | ST 官方 **STM32CubeIDE**（自带 `arm-none-eabi-gcc` 编译器与 GDB） | 与 Keil 二选一 |
| **一键重生成图纸/工程/自检** | Python 3（重新生成 PNG 图纸需要 `pip install Pillow`，DXF/SVG 不需要 Pillow） | 可选（文件已生成好） |
| **在电脑上跑核心逻辑单元测试** | 任意 C 编译器：Windows 下 MinGW `gcc`；Linux/macOS 下自带 `gcc`/`clang` | 可选（测试不烧硬件） |
| **用 Git 管理代码换机协作** | Git（本包根目录已附 `.gitignore`，可在新目录 `git init` 后提交到私有仓库） | 可选 |

---

## 3. 快速开始（在新电脑上三步上手）

### 第 1 步：自检包完整性并跑核心逻辑测试
如果你电脑装有 Python 3 和 gcc（可选，不装也不影响看图纸和用 Keil 编译）：
```bash
cd <本目录所在路径>/C4F7N_Monitor_Design
python tools/verify_package.py
```
看到最后一行 `ALL PACKAGE CHECKS PASSED!` 即说明工程文件完整、路径可移植、107 条核心逻辑断言全部通过。

### 第 2 步：查看与编辑图纸
- 直接双击打开 `drawings/Fan_Control_Schematic_Sheet1.png` 和 `Sheet2.png` 查看高清中文图纸；
- 用 CAD 软件打开同目录下的 `.dxf` 进行编辑，遇到英文代号查 `docs/Fan_Schematic_Legend_CN.md`；
- 若修改了 `tools/gen_drawings.py` 想重新出图：运行 `python tools/gen_drawings.py`。

### 第 3 步：打开固件工程编译烧录
- **Keil 用户**：直接用 uVision 打开 `firmware/STM32F407_C4F7N.uvprojx`，按 `F7` 编译（若提示 DFP 包版本差异，选择本机已安装版本即可）；
  - **源码编码红线（Keil ARMCC V5 必看）**：`firmware` 下含中文的 `.c` / `.h` 源文件已全部统一为 **GBK（ANSI 936）编码**保存（符合中文 Windows 下 ARMCC V5 的默认多字节解析规则，同时编进程序的字符串也是 GBK 字节流，直接匹配国产 TTS 芯片 GBK 编码输入）。**编辑这些文件时切勿用 VS Code 等工具以 UTF-8 编码覆盖保存**！VS Code 查看/修改时请点右下角编码 → `Reopen with Encoding` → `GB2312/GBK` 打开，修改后用 `Save with Encoding` → `GB2312/GBK` 保存。若在非中文系统区域设置的电脑上编译，需在 Keil `Options -> C/C++ -> Misc Controls` 加上 `--multibyte_chars`。
  - **分散加载文件**：工程已显式绑定 `firmware/STM32F407_C4F7N.sct`（将代码限制在 768KB 保护区，RW/ZI 放在 0x20000000 共 128KB SRAM），编译输出位于 `firmware/Objects/STM32F407_C4F7N.axf` 并自动生成同名 `.hex` 文件；若提示 DFP 包版本差异，选择本机已安装版本即可。
- **STM32CubeIDE 用户**：导入 `firmware/` 目录工程（或直接 `make`），详细步骤见 `docs/Firmware_Guide.md` 第 3 节；
- **画电路板**：打开 `docs/Schematic_Symbol_List.md`，按其中的器件位号、参数、封装和 `bsp_pinmap.h` 端口网络表在 Altium Designer 或嘉立创 EDA 中绘制原理图与 PCB。

---

> **Keil 若报 L6031U 找不到 .sct 或 Scatter Error**：打开 `Options for Target (Alt+F7) -> Linker`，**取消勾选 `Use Memory Layout from Target Dialog`**，然后在 `Scatter File` 输入框中填入 `.\STM32F407_C4F7N.sct` 后重新 Rebuild 即可。（Keil 工程 XML 中 `<useFile>0</useFile>` 才代表手动指定 `.sct`，最新版工程文件已改好。）

## 4. 已验证结论与关键工程决策记录（便于换机接续开发时不走弯路）

后续继续开发的同学请务必了解以下已验证的事实与刻意设计，避免误改：

1. **MCU 从 LQFP100 改为 LQFP144（STM32F407ZGT6）**：LQFP100 的 RMII 以太网脚位（PB11/12/13、PA7）与多路串口/SD 卡 SPI 冲突，换 LQFP144 后全部外设引脚零冲突，引脚表已锁定在 `bsp_pinmap.h`。
2. **主控隔离 485 选 ADM2587EBRWZ**：选型明确要求带外部 **DE/RE 硬件收发方向控制脚**，与 `bsp_uart.c` 使用“TXE 发数、TC 拉低 DE”的时序完全匹配。不要换成内置自动流控且无 DE 引脚的串口模块而不改固件逻辑。
3. **KA_FS 继电器用 4PDT 的 `MY4N-GS` 而不是 2PDT 的 `MY2N-GS`**：4 台独立接触器需要 4 组独立常闭触点；KA_FS 继电器本体装在**风机箱内**由本地 T1 开关电源供电，主控 DO4 只输出一对无源干接点串入其线圈回路——这样主控整箱烧毁断电时 KA_FS 依然释放启动全部风机。
4. **快通道报警必须用“原始值 raw + 独立新样本计数”**：开发中实测发现若快通道用低通滤波后的慢值，大泄漏报警会被滤波延迟拖慢十秒以上。现实现为 3 点中值+α=0.35 低通给慢通道用，快通道在每次 `sample_seq` 新样本到达时判断原始值（连续 2 个新样本超 `1.15×th1`），实测 400 ppm 下 1.2 s 内可靠报警，而 160 ppm 短脉冲干扰不报警。
5. **断线/预热不清除已锁存报警；超量程直接按二级处理**：避免探头断线被误判为“浓度恢复正常”而停风机。
6. **消音只消声音，不灭红灯、不停排风**：符合工业报警安全规范；北向远程停风机在报警/吹扫/故障排风时返回 Modbus 异常码 `04` 拒绝执行。
7. **Flash 擦写停顿与看门狗匹配**：STM32F4 单 Bank 内部 Flash 擦除扇区时 CPU（含中断）会停顿约 1～2 秒，因此**内部 IWDG 和外置 TPL5010 超时时长都必须 ≥15 s**（内部 IWDG 已设约 21～32 s），否则保存参数时会误复位！
8. **参数存储扇区保护**：代码链接范围限制在 Flash 前 **768 KB（0x08000000～0x080BFFFF）**，扇区 10（0x080C0000）和扇区 11（0x080E0000）专门做参数 A/B 双备份（新槽写成功前绝不动旧槽），**不要随意把链接长度改回 1024K**。
9. **串口 485 超时重试不拖累在线探头**：离线探头按 3 s 间隔降频重试，在线探头轮询周期仍保持 <1 s（已有专门测试用例验证）。

---

## 5. 后续建议继续开发的方向（Todo）

- 使用 Altium Designer / 嘉立创 EDA 按 `Schematic_Symbol_List.md` 绘制正式原理图与 PCB，并出 PCB 投板；
- 制作探头端固件（STM32G0 + C₄F₇N NDIR 模组 UART 读取 + 电化学 O₂ 前端/模组，实现 `0x0000` 寄存器表与 Modbus-RTU 从站，参考 `docs/Firmware_Guide.md` 4.3 节）；
- 在 MCGS / 威纶通组态软件中按 `docs/Firmware_Guide.md` 第 5 节做好 HMI 界面工程文件（`.MCE` / `.emtp`）并补入 `hmi/` 子目录；
- 如需直接用以太网 RJ45 接入站端，移植 LwIP 调用现成的 `North_ProcessTcpFrame()` 接口（代码只需在传输回调处桥接）；如需导出 CSV 到 SD 卡，引入 FatFs（见 `Firmware_Guide.md` 7.1 节）；
- 实物联调后使用标气标定，并核对 TTS 编码字节参数（`app_config.h` 中 `TTS_CODEC_PARAM`，若芯片配置为 UTF-8 编码需按手册改为对应值）与 ppm 英文发音（可改 `TTS_UNIT_PPM` 宏为中文单位）。
