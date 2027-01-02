# 项目记忆文档（Project Memory）

> **文档性质**：跨会话 / 跨人员 / 换电脑接手本项目的“长期记忆”。记录需求本源、安全底线、用户明确偏好、环境硬约束、已锁定技术决策、踩坑排障历史、已验证基线与剩余待办。  
> **配套阅读**：实操接线与上手指南见 `docs/Handover_Document.md`（项目交接文档），总目录导航见 `README.md`。  
> **最后更新**：2027-01-02（覆盖主控 PCB 正式画板完成、HMI 三页组态交付、探头 STM32G0 固件开发方案完成后的最新状态）  
> **GitHub 仓库**：`https://github.com/xiaowulai-s/C4F7N_Monitor_Design`（分支 `main`，**当前为 Public 公开仓库**）  
> **维护规则**：后续每完成一个阶段性交付或推翻某项技术决策，同步更新本文档；**不要凭记忆修改硬件接线或协议数字，先查源码与本文件注明的核对来源**。

---

## 1. 项目定义与原始需求（User Requirements）

为**电力行业（GIS / 开关室等全氟异丁腈绝缘气体设备场所）**设计一套 **C₄F₇N（全氟异丁腈）泄漏报警监控系统**，软硬件全套落地。用户原始提出的 5 项功能诉求：

1. **红外传感器**：感应人员进入被监控室内 → 自动语音播报当前 **C₄F₇N 浓度和 O₂ 浓度**，并**开启室内风机排风**；
2. **风机控制器 + 主控制机**：风机可由现场控制器**手动或自动**打开排风扇，主控参与控制；
3. **报警灯**：当 **C₄F₇N 浓度超出规定值**，**或 O₂ 浓度低于规定值**时**声光报警**；
4. **主控制机**：控制所有配件的工作；
5. **传感器探头**：内置全氟异丁腈传感器和氧气传感器，监控气体浓度并上报主控。

后续演进中用户追加的关键指令：
- 整理为 Markdown 方案文档 → 补充软硬件选型及详细设计 → 输出风机二次原理图（CAD/图片）、控制板原理图符号清单、完整 Keil / STM32CubeIDE 工程代码；
- 项目所有文件放入**独立英文目录**方便换机继续开发；添加中文注释；全量推送 GitHub；
- 制定开发计划表 → 检查固件完成度 → 先完成主控 PCB 画板与 HMI 三页组态（**画板明确只用嘉立创官方 CLI，不用第三方 easyeda-agent**）；
- 输出探头 STM32G0 固件开发方案，并要求持续维护项目记忆与交接文档。

---

## 2. 领域物理事实与安全底线（不可妥协）

1. **C₄F₇N 是“重气”**：分子量约 195，蒸气密度约为空气的 **6.7 倍**。泄漏后沉积在地面、电缆沟、设备底部并置换氧气。  
   → 探头安装在**距地 0.3～0.6 m**（重点在 GIS 间隔下部、设备下方、门内低位），**严禁装在 1.5m 或天花板**；通风必须**“下排上补”**（排风口下沿距地 ≤0.3～0.5m，上部百叶自然补风），事故排风换气次数参考 **n ≥ 12 次/h**（Q = n×V），排风引至室外通风良好、远离新风入口和人员停留处并防倒灌。
2. **缺氧窒息比气体毒性更致命**：C₄F₇N 本身低毒、不燃，但大量泄漏置换 O₂ 导致无色无味窒息。  
   → O₂ 监测与联锁优先；门外必须装声光警示与“先通风、后进入”提示，防止盲目施救。
3. **检测原理不能选错**：C₄F₇N 电离能高且不可燃，**PID 光离子化和催化燃烧探头基本无效**，必须用 **NDIR 非分散红外**（订货写明 C₄F₇N 标定版本，不能买普通甲烷/可燃气体红外模组）；O₂ 用**电化学原电池**（推荐长寿命无铅型）。若介质含 CO₂ 或关注电弧分解物，可扩展 CO₂（NDIR）/ HF（电化学）通道。
4. **参考报警阈值**（代码与 HMI 默认值，现场须按最新 MSDS、国标与电网企业标准确认）：
   - C₄F₇N：一级 **150 ppm**（参考 Novec 4710 8h TWA OEL），二级 **300 ppm**，恢复 **120 ppm**；
   - O₂：一级欠氧 **19.5 %VOL**，二级严重欠氧 **18.0 %VOL**，恢复 **19.8 %VOL**（放大 10 倍存整型：`195 / 180 / 198`）。
5. **安全联锁自治与失效保护（Fail-safe）**：
   - 核心联锁必须在本地 MCU 硬件上闭环，**不依赖触摸屏、上位机、网络或云端**；
   - 采用 **KA_FS 励磁保持故障安全回路**：KA_FS（**MY4N-GS DC24V，4PDT**，装于风机箱本地由箱内 T1 电源供电）常态吸合使其常闭触点断开；一旦报警、主控死机、主控断电或外部控制线断线，KA_FS 释放 → NC 触点闭合 → 自动档下风机立即启动；
   - **KA_FS 继电器本体与线圈电源放风机箱**，主控 DO4 只提供**无源干接点**串在 KA_FS 线圈供电回路里（板端 `J19:1~2` 串接风机箱 `XT1:1~XT1:2`），主控整机失电、烧坏或断线都自然失电强排；
   - **人员信号“只开不停”**：人员进入信号只用于触发语音播报和预排风，**绝不能单独作为停止排风的条件**（普通 PIR/红外对射测不到静止检修人员；预通风靠最小运行延时 + 浓度回落条件退出）；
   - 报警中的风机**禁止远程停止**（返回 Modbus 异常码 04，写 `0x0107=2`）；消音按钮只消声音，**不灭红灯、不停风机**；探头断线/预热/超量程绝不能当成“浓度恢复正常”。

---

## 3. 当前项目进度快照（截至 2027-01-02，务必以此为准而非早期描述）

| 领域 | 当前完成度 | 已落地内容 | 未完成 / 未验证边界 |
|---|---|---|---|
| 总体方案与选型文档 | ~95% | `docs/Design_Specification.md`（选型到具体品牌型号、电路级设计、IO/Modbus 点表、BOM） | 报警阈值需业主按 MSDS/企标最终签字确认（M0 门禁） |
| 风机二次原理图 | 100%（图面） | `drawings/` 2 页 A3（DXF R12 可编辑 + 高清 PNG 中文 + SVG）+ `docs/Fan_Schematic_Legend_CN.md` 代号图例 | DXF 未在本机 AutoCAD 内实测打开（本机未装 AutoCAD），已按标准 R12 结构生成并出 PNG 目视核对 |
| **主控板原理图与 PCB** | **~90%（设计完成，未打样实测）** | 用**嘉立创官方 CLI** 在 EasyEDA Pro 4.1.148 完成：10 页原理图（410 器件，其中 **396 上板**、**14 以太网预留器件 DNP 不转 PCB**）；上板 **1071 引脚网表逐脚对账 0 错配**；**240×180mm 四层板**布局 **0 重叠 0 越界**、布通后嘉立创原生 **DRC passed（0 违规、0 未连接飞线）**；已导出 Gerber zip（17 文件）、BOM（数量合计=396）、坐标文件、`.epro2` 原生工程和 DSN/SES | **尚未打样投板，未贴片上电实测**。叠层为 4 个信号铜层布线 + 顶/底 GND 铺铜（未做成“内层 1 整层 GND + 内层 2 电源”经典平面叠层）；直插端子/部分继电器需插件焊接；RS485 隔离带建议下单备注隔离槽或复核爬电 ≥6～8mm。详见 `hardware/mainboard/README_PCB_Design_and_Order.md` |
| 主控固件（STM32F407） | **~85%～88%** | `firmware/` 完整 Keil ARMCC V5 / STM32CubeIDE / Makefile 工程；23 个 `.c` 约 3547 行，GBK 中文注释；ARMCC V5.06 实测 0 错误 0 警告；PC 测试 **11 场景 107 断言全过**；`release/` 有已验证 hex/axf/map 与 SHA256 | 审计（`docs/Firmware_Completion_Audit.md`）发现的缺口**未修**：P0 参数写无密码权限校验（仅靠魔法字 `0x5A5A`）；P1 探头标定直发串口抢总线且盲写事件不回读结果、无 RTC 写时间/校时接口、无 SOE 历史寄存器映射、探头槽位配置未参数化存 Flash。板载以太网未接 LwIP（北向走 UART5 串口服务器） |
| HMI 三页组态 | **~70%（组态资料与模拟器完成，原生工程未建）** | `hmi/HMI_Tags_Modbus.csv`（118 个标签，含 4x 换算地址与单位/量程）、`docs/HMI_Screen_Config_Guide.md`（800×480 主监控/风机控制/参数设置三页逐像素坐标、按钮脚本、三级密码、MCGS 与威纶通具体步骤）、`hmi/HMI_Simulator.html`（1:1 可交互模拟器，`hmi/test_hmi_sim.js` **25 断言全过**）+ 三页静态截图 | **本机未安装 MCGS（昆仑通态）或威纶通 EasyBuilder**，闭源原生 `.MCE/.emtp` 工程尚未生成，需在装有对应软件的电脑上按指南照坐标建立（约 2～4 人日） |
| 探头端 STM32G0 固件 | **~10%（方案完成，代码 0%）** | `docs/Probe_Firmware_Plan.md` 完整开发方案（协议与主控逐字节对齐、硬件引脚规划、非阻塞标定 FSM、气压/温度补偿、双槽存储、主从共测与排期） | `probe_firmware/` 代码尚未编写；配套主控标定 4 处小补丁未打（见本文 §8） |
| 探头硬件 PCB、风机箱实物与现场安装 | **0%** | 探头有选型与电路设计原则；风机箱有完整二次图纸与 BOM | 探头原理图/PCB 未画；风机控制箱未装配实物；现场安装标定与 13 项传动验收未做 |

**与总开发计划（`docs/Development_Plan.md`）的进度关系**：
- 总计划基线为 **16 周：2027-01-04 ～ 2027-04-23**，春节 2027-02-06（厂休约 02-05～02-12）。原计划 M1（01-22）完成主控 PCB 投板。
- **当前主控 PCB 画板已于 2027-01-02 提前完成**，比总计划 M1 提前约 3 周！如果立即下单长交期的 **C₄F₇N NDIR 模组和标准气瓶**并提交主控板打样（注意 PCBA 插件焊接交期），进度可大幅领先春节风险窗口。
- 人力假设：3 人并行小组（硬件 1、嵌入式 1、HMI/测试 1）；单人全栈独立开发约需 22～24 周。

---

## 4. 用户偏好与工作环境硬约束（长期有效，后续必须遵守）

### 4.1 用户明确表达的规则

1. **语言与交付风格**：全程简体中文交流；喜欢“具体型号选型 + 电路级细节 + 可直接编译的真实工程文件”，不喜欢泛泛而谈；用户会亲自在本机 Keil 编译验证并贴回日志。
2. **所有本项目文件集中在独立英文目录**：`C4F7N_Monitor_Design`（仓库根目录）。所有**目录名与文件名使用纯英文 ASCII**（不要中文文件名，Keil 也不支持中文路径）；**所有工程文件用相对路径**，不绑定本机盘符。换机放置路径也不要带中文（如 `D:\Projects\C4F7N_Monitor_Design\`）。
3. **画板只用嘉立创官方 CLI，不用第三方 `easyeda-agent`**：
   - 用户明确拒绝第三方开源 `easyeda-agent`（其 CLI、daemon 和 `.eext` 连接器插件）。之前启动过的第三方 daemon 已停用，连接器**未安装**。
   - **官方执行入口**：`C:\Software\LCEDA\lceda-pro\lceda-pro.exe`（版本 `4.1.148.7025a4ca`）。
   - **官方文档位置（本机自带，权威依据）**：`C:\Software\LCEDA\lceda-pro\docs\cli-for-ai.md`、`easyeda-cli.md`、`easyeda-format.md`；API 查询用 `lceda-pro.exe doc api [--class-name X] [--method-name Y]`，写 JS 前先查签名不要猜参数。
4. **中文源码编码必须为 GBK（ANSI 936）**：
   - `firmware/`（以及将来 `probe_firmware/`）下所有含中文注释或中文汉字字符串的 `.c/.h` 文件**一律用 GBK 编码保存**（用户 Keil ARMCC V5 默认按 GBK 解析源码；UTF-8 中文某些汉字尾字节恰好是 `0x22` 或 `0x5C`，会吞掉引号或转义字符）。
   - 项目 `.md` 文档和 Python/JS 脚本用 UTF-8，`HMI_Tags_Modbus.csv` 用 **UTF-8 BOM**（供 Excel 直接打开）。
   - 修改 GBK `.c/.h` 的安全方式：用 Python 以 `encoding='gbk'` 读写；若用默认按 UTF-8 处理的文本工具改，必须立即转回 GBK 并用 Keil ARMCC 实测编译验证。
5. **Git 提交与公开仓库保密红线**：
   - 远程仓库：`https://github.com/xiaowulai-s/C4F7N_Monitor_Design.git`，分支 `main`，保留 GitHub 初始 `Initial commit` 线性历史（**不强推**）。凭据已存在 Windows 凭据管理器（账号 `xiaowulai-s`）。
   - **该仓库当前为 Public（公开）仓库**！绝对禁止提交：
     - Keil 构建日志 `*.htm`（如 `.build_log.htm`——**里面含有用户电脑的 Keil License 序列号 `LIC=...`**）；
     - 个人本地配置 `*.uvguix.*`、`*.uvoptx`；编译中间目录 `Objects/`、`build/`、`Debug/`、`firmware/Release/` 及 `*.o`、`*.d`、`*.lst`；
     - WorkBuddy 图片预览缓存 `*.miora`；Token/密码/证书。
   - `.gitignore` 写目录规则时注意 **Git for Windows 目录名不区分大小写**：曾因写 `Release/` 把根目录归档目录 `release/` 也忽略了，后来改成精确锚定 `firmware/Release/`。根目录 `release/` 和 `dist/` 是有意入库的归档目录。
   - `.gitattributes` 已锁定：`*.c/.h/.s/.ld` 与 `Makefile`、`*.sh` 等强制 **LF 换行**（`.bat` 用 CRLF），防止 Windows `core.autocrlf=true` 把 Makefile 或链接脚本转坏；`*.hex` 设为 **binary**（保持 `.hex` 字节与 `RELEASE_NOTES.md` 中记录的 SHA256 完全一致）。
6. **推送 GitHub 网络策略：动态判断，不固定死**：
   - 本机环境变量常带有本地代理 `http://127.0.0.1:5583`，但**直连 GitHub 与走 5583 代理哪个可用会随时间变化**（有时直连通而 5583 未开 `ECONNREFUSED`；有时直连被重置而 5583 通）。
   - **正确做法**：先测直连 `git -c http.proxy= -c https.proxy= ls-remote ...`；通就 `unset` 所有代理环境变量并带 `-c http.proxy= -c https.proxy=` 直连推送；不通再测 `127.0.0.1:5583` TCP 端口，端口活着再走该代理推送。
   - 推送后必须用 `git ls-remote --heads origin main` 比对本地 `git rev-parse HEAD` 的 **SHA 完全一致**才算成功；重要节点再全新克隆验证。
7. **不代用户乱动其桌面 GUI 软件或其他个人工程**：用户原有的其他 EDA 工程目录绝不删除或覆盖。

### 4.2 本机开发环境事实（Windows x64，中文区域代码页 936）

| 工具 | 路径 / 版本 | 状态与用途 |
|---|---|---|
| Keil MDK (ARMCC) | uVision V5.43.1.0，装在 `C:\Software\KeilC51`；编译器 **ARMCC V5.06 update 6 build 750** | `armcc.exe`、`armasm.exe`、`armlink.exe`、`fromelf.exe` 均在 `C:\Software\KeilC51\ARM\ARMCC\Bin\` 下，已实测命令行全量编译链接生成 `.axf/.hex`（工程使用 MicroLIB） |
| 嘉立创 EDA 专业版 | `C:\Software\LCEDA\lceda-pro\lceda-pro.exe`（**4.1.148**） | 官方 CLI 与 GUI 同体；画板会话运行在 **半离线模式（`HALF_OFFLINE`，未登录立创账号）**，已实测可批量搜索立创官方系统库（`uid:'lcsc'`）器件并下载符号封装、建本地工程、导出 `.epro2`、BOM、坐标和 Gerber。本地 `.eprj3` 工程保存在 `C:\Software\LCEDA\LCEDA_online_project\C4F7N_MainCtrl_RevA\`（跨机传递统一用仓库里的 `.epro2`，不依赖该绝对路径） |
| Java / Freerouting | JDK 在 `C:\Software\JDK`；Freerouting CLI **v2.6.0** 官方 Windows 单文件版 | 主控 PCB 布线用 `freerouting-cli.exe`（下载包在临时目录，用完已清理；DSN/SES 已归档在 `hardware/mainboard/routing/`） |
| 编译/脚本工具 | MinGW `gcc`（支持 `-m32` 语法检查）、`python`（含 PIL）、`node`、Edge 浏览器 | Edge 无头模式（`--headless --screenshot=...`）可用于把 HTML 模拟器截图成 PNG 做版面检查 |
| 未安装的软件 | AutoCAD、MCGS（昆仑通态）、威纶通 EasyBuilder | 不要声称已用这些软件保存过对应原生格式文件 |

---

## 5. 已锁定技术决策与理由（非经评审不要推翻）

### 5.1 主控固件架构（与代码一致的事实）

- **MCU**：`STM32F407ZGT6`（LQFP144，168MHz，1MB Flash，192KB SRAM）。早期 LQFP100 引脚不够，升级 LQFP144 后 32DI/12DO/多串口/I²C/SPI 全部零冲突，引脚定义锁定在 `firmware/BSP/Inc/bsp_pinmap.h`。
- **调度模型**：**裸机超级循环 + TIM6 1ms 时基 + 非阻塞任务时间片**（主循环 `App_Task10ms()` / 100ms 安全控制步进），**不是 FreeRTOS**，也不用 ST HAL 库（自带精简寄存器头 `stm32f407_min.h`，零外部库依赖解压即编）。`App/` 纯逻辑通过 `PlatformOps_t` 回调与硬件解耦。
- **RS-485 驱动**：主控 4 路隔离 485 用 **ADM2587EBRWZ**（带 DE/RE 脚），DE 拉低放在 **`USART_TC`（最后一位移出完成）中断**里做，**绝不在 `TXE` 拉低**（否则最后一个字节还在移位寄存器里，提前释放总线会截掉 CRC）。
- **存储分区**：
  - 内部 Flash **代码区限制在前 768KB（`0x08000000 ~ 0x080BFFFF`）**，参数双备份放在**扇区 10（`0x080C0000`）与扇区 11（`0x080E0000`）**（后 256KB 保护区），分散加载 `firmware/STM32F407_C4F7N.sct` 为 `ER_IROM1 0x08000000 0x000C0000`、RAM `RW_IRAM1 0x20000000 0x00020000`（`.uvprojx` 中 `useFile=0` 手动绑定 `.sct`）。**严禁把 IROM 改回 1MB**！
  - 保存参数擦 Flash 前会先**释放 KA_FS（让风机排风）并闭合风机命令**，Flash 擦写停顿约 1～2s，保证停顿期间现场依然排风。
  - SOE 事件存 **W25Q128 SPI Flash（SPI2：PB13 SCK、PB14 MISO、PB15 MOSI、PG7 `FLASH_CS`）**，内部 RAM 有事件队列可读最近记录；参数 A/B 双扇区 + Magic/CRC + 序号原子提交，损坏回退默认参数。
- **看门狗时间**：内部 IWDG 约 20s（LSI 离散性约 21～32s），外部 TPL5010 定时电阻 `R_EXT = 16.9kΩ` 约 30s（与 Flash 扇区擦除 1～2s 停顿兼容，不能改太短）。
- **报警滤波与快慢双通道**：3 点中值滤波 + α=0.35 一阶低通供慢通道（持续 `ton_s` 默认 3s 报警）；**快通道只在 `sample_seq` 新样本到达时判断原始值 `raw`**（连续 2 个新样本超快阈即报，既防大泄漏延迟又防单点毛刺）。
- **关键安全实现（实测正确）**：
  - `HardFault_Handler` / `Error_Handler` 直接操作 **PG0（DO4 KA_FS）与 PG1～PG4（DO5～DO8 风机启动）** 释放 KA_FS 并吸合风机启动命令后停喂狗等复位——已核对这 5 个端口与 `DO_PIN_TABLE_INIT` **完全一致**；
  - DO4（板载继电器 RL4，输出端子 **J19**）逻辑：固件输出 `1`（继电器吸合、干接点闭合）代表“运行允许/正常待机（让外部 KA_FS 线圈得电吸合）”，报警或故障时输出 `0`（触点断开，外部 KA_FS 失电强排）；
  - DI 逻辑换算在 `bsp_gpio.c`：`biz = active_high ? lvl : !lvl`，30ms 消抖。光耦输出侧 10kΩ 上拉到 +3V3、光耦导通时 MCU 引脚 `lvl=0`，所以 `active_high=0` 的常规 DI **外部干接点闭合时 `read_di = 1`**；只有 **DI6（急停，`active_high=1`）** 逻辑相反：正常 NC 闭合时 `read_di=0`，**急停拍下或线路断开时 `read_di=1` 触发告警**（这条曾被文档写反，现已在代码与文档双重核准）。

### 5.2 主控通信契约（源码实测值，HMI 和北向都以此为准）

- **串口映射与波特率**（`main.c` 调 `BSP_UART_InitAll(PROBE_MODBUS_BAUD=19200, TTS_BAUD=9600)`，非 TTS 口全部为 **19200 8N1**）：
  - `PORT_BUS0 = 0`（USART1：PA9/PA10，DE=PA8）→ 探头总线 Bus0（默认站号 1、2、3）→ 板端 **J3**
  - `PORT_BUS1 = 1`（USART2：PD5/PD6，DE=PD4）→ 探头总线 Bus1（默认站号 1、2、3）→ 板端 **J4**
  - `PORT_BUS2 = 2`（USART3：PB10/PB11，DE=PD11，注意 DE 在 PD11）→ 探头总线 Bus2（备用扩展，默认未启用槽位）→ 板端 **J5**
  - `PORT_HMI_RTU = 3`（UART4：PC10/PC11，DE=PD12）→ **HMI 触摸屏总线**（主控做 Modbus-RTU **从站**，**站号固定 1**，19200 8N1）→ 板端 **J6**
  - `PORT_NORTH_TCP = 4`（UART5：PC12/PD2，无 RS485 DE，TTL 电平）→ **北向 Modbus-TCP 报文流（MBAP 格式）** → 经板端 **J30** 接外部串口服务器桥接以太网；**串口服务器必须设为“透明传输（Transparent）+ TCP Server 模式”**，严禁用 Modbus TCP/RTU 协议转换网关模式（固件自己解析 MBAP 头，网关若做协议转换会剥掉 MBAP 头导致通信失败）。固件要求 MBAP `protocol id = 0`，**Unit ID 不限制**（`mb_handle_pdu` 里 `(void)func_unit_id`）。
  - `PORT_TTS_UART = 5`（USART6：PC6/PC7，9600 bps）→ TTS 语音模块（SYN6658/XFS5152，板端 **J29**，BUSY 接 `PC8` 高电平=播报中；汉字字符串已是 GBK 编码直接匹配）。
- **探头总线轮询策略**：单帧超时 `150ms`，单探头正常间隔 `450ms`，连续失败 `5` 次判离线 `Q_FAULT`，离线探头按 **3s 降频重试**（防止一只坏探头拖慢同总线健康探头的 1s 内刷新）。
- **HMI 侧 Modbus 规约**：
  - 支持功能码 **03（读保持寄存器）、06（写单寄存器）、16/0x10（连续写多寄存器）**；
  - FC03 单次读取数量限制 **≤120 个寄存器**（`count>120` 返回异常码 03）；读取未映射的空洞地址**返回 0 不报错**（HMI 分组轮询可以连续块读，只要单次不超过 120 个）；
  - **探头槽位数据在主控侧的映射（16 槽，每槽 8 个寄存器，起始 `base = i*8`）**：`base+0~1` C₄F₇N Float32，`base+2~3` O₂ Float32（**高低字顺序 ABCD**，由 `float_to_regs` 核实），`base+4` 设备状态字 `dev_status`，`base+5` 在线状态（0 正常/1 离线故障/2 预热/3 未启用），`base+6` 温度 ×10（INT16），`base+7` 高字节轮询错误次数+低字节质量码；
  - **参数保存两步法**：先写暂存区 `0x0300~0x0312`（19 个参数），再写提交寄存器 **`0x031F` = `0x5A5A`（十进制 23103）**。交叉阈值/回差关系错误或魔法字错误返回**异常码 03**；成功返回正常 06 应答。部分参数越界存在静默钳制逻辑（详见审计报告）；
  - **`0x0107` 只记录 `0x0200` 控制命令（1 远程强排、2 远程停风、3 消音、4 人数清零、5 取消消音）的结果（1 成功 / 2 安全拒绝 / 3 参数错误），不记录参数保存结果！** HMI 确认参数保存成功的方法：写保存 → **延时 2.5s**（避开 1～2s Flash 擦写停顿）→ 回读 `0x0300~0x0312` 比对。HMI 驱动超时必须设 **≥5000ms**，并关闭组态软件默认的“通信错误弹窗”（报警时按停风被拒返回异常码 04 是正常安全行为，界面用自己的红字横幅提示）；
  - **标定请求寄存器**：先写 `0x0204` = 目标槽位序号（**0 基槽位下标 0～15，不是 Modbus 站号！**）、`0x0205` = 标气浓度值、`0x0206` = 模式（现有仅允许 1 零点 / 2 跨度），再向 `0x0207` 写任意触发值启动 `Ctrl_RequestCalib`。

### 5.3 主控 PCB RevA 电路与画板修正（已按原厂 datasheet 落地）

- **SCT2430 降压（24V→5V）**：Vref=0.8V，FB 分压采用手册 5V 推荐值 **53.6kΩ / 10.2kΩ**；补上原方案漏掉的 **RT/CLK 频率设定电阻（200kΩ，约 500kHz）** 和 **COMP 补偿网络**，BOOT-SW 接 0.1µF 电容；
- **ADM2587E 隔离 RS-485**：半双工接法为 **Y(13) 与 A(18) 并接为总线 A、Z(15) 与 B(17) 并接为总线 B**，**VISOOUT(12) 必须外部连接到 VISOIN(19)**；RE#(5) 与 DE(6) 短接接 MCU DE；
- **外部看门狗 TPL5010（U44）**：喂狗脚是 **`DONE`（pin 4，接 PB12）**，没有早期设想的 `WDI` 脚；`R_EXT = 16.9kΩ`（R133），超时约 30s，与内部 IWDG 20s 分层配合避免内部 Flash 擦除误复位；
- **G5NB-1A-E-DC24 继电器（RL1～RL12，24V 线圈）**：**1、4 脚为线圈，2（COM）、3（NO）为一组常开触点**；板上继电器触点直接引到 `J16～J27`（**纯无源干接点**，不在板内短接 24V）；
- **LQFP144 细节**：`PDR_ON(143)` 接 +3V3（否则上电可能不复位），`VCAP_1/VCAP_2` 各接 2.2µF 电容到 GND（严禁接电源）；二极管/LED 连线按符号引脚名 `A/K` 而非固定脚号（不同 C 编号条目的脚号极性标注有正反之分）；
- **其他板载器件事实**：以太网预留页 14 个器件（含 **RJ45 = J7**，所以上板连接器编号从 J6 直接跳到 J8，不是漏画）设 `Convert to PCB = no`；板载 AT24C32（**U43**）画在 I²C1（PB8/PB9，RTC DS3231SN 为 U42）上但**当前固件未读写 U43**（预留扩展）；板上有 W25Q128 SPI Flash（U41）**没有贴 microSD 卡座**（PG8/SD_CS 留空）；RTC 电池接口 **J28**（1=VBAT，2=GND）通过 BAT54 二极管 D51（阳极接 +3V3、阴极接 VBAT）隔离——主电源在时由 3.3V 经二极管供 VBAT、**无给电池充电回路**，J28 外接 CR1220 纽扣电池盒正负极安全不反充。

### 5.4 探头端 STM32G0 方案关键决策（详见 `docs/Probe_Firmware_Plan.md`）

- MCU 定为 **`STM32G071KBT6`（LQFP32，128KB Flash / 36KB RAM，Cortex-M0+ 无 FPU）**——Keil 编译用 `--cpu=Cortex-M0+`（别照抄 F407 的 `Cortex-M4.fp.sp`）。LQFP32 无独立 VBAT 引脚，标定周期按累计运行小时持久化到外部存储。
- 探头 Modbus-RTU 从站：默认 **19200 8N1**，**必须原生应答 FC03 读 `0x0000` 起 6 个寄存器**（Float32 ABCD ppm + Float32 ABCD O₂ + UINT16 `PST` 状态字 + INT16 温度×10），应答 ≤20ms（主控硬超时 150ms），DE 在 TC 中断释放，HardFault 先拉低 DE（DE 脚硬件加 10kΩ 下拉）。
- **探头与主控耦合的 4 条核心规则（已读源码证实）**：
  1. **绝不用“不应答”来报故障**——只要活着就正常回 03，用状态字区分；否则连续 5 次超时主控判离线并触发故障排风。
  2. **`PST_OVER`（`0x0008`）是主控两通道共用质量码**——置它会让 C₄F₇N 和 O₂ 两路都直接报一二级报警！所以 `PST_OVER` **只允许 C₄F₇N 真超量程（≥1000ppm 或模组溢出）时置位**，O₂ 故障用 `PST_FAULT`（`0x0001`）。
  3. **标定期间必须防误报缺氧/泄漏**：通 N₂ 标 O₂ 零点或通 300ppm 标气标 C₄F₇N 时若不设保护，主控会触发二级报警。利用主控 `Q_WARMUP`“**暂停新报警累计、绝不清除已锁存报警、且不触发故障排风**”的特性，标定期间及标定后 **120s 吹扫保护窗**内状态字置 **`PST_WARMUP | PST_CAL`（`0x0004 | 0x0080 = 0x0084`）**。若传感器本身硬件故障，仍保留 `PST_FAULT` 不掩盖。
  4. **O₂ 电化学测的是氧分压**：海拔约 1500m（气压约 84.5kPa）不补偿气压会把 20.9% 空气读成约 17.4% 造成误报缺氧！探头标配 **BMP280（I²C `0x76`）**做气压补偿，跨度标定自动记录当地基准气压 `P_ref`；另外**关闭 NDIR 的 ABC 自动基线校准**防止慢性微漏本底被拉成零点。
- 探头存储用**外部 EEPROM（AT24C32）或 FRAM（FM24CL04B）A/B 双槽 + CRC + 序号**，运行期间**严禁擦 MCU 内部 Flash**（单 Bank 擦除停顿导致 485 丢字节被判离线）；正常测量时**严禁因为 O₂ 读数为 0 自行置 `PST_FAULT`**（真缺氧时必须按浓度报警）。

---

## 6. 踩坑与排障全记录（后续开发引以为戒）

1. **UTF-8 中文源码让 Keil ARMCC V5 报几十个 `missing closing quote`**：日志中文变成 `璇锋敞鎰忥紝...`。根因是中文 Windows 下 ARMCC 按 GBK 解码 UTF-8 吞掉 `"`。**解决**：源码统一 GBK，GCC 测试/Makefile 同步加 `-finput-charset=GBK -fexec-charset=GBK`。副产品收益：字符串编进固件后就是 GBK 字节流，正好喂给 SYN6658 TTS 芯片（若模块被设成 UTF-8 需同步改 `TTS_CODEC_PARAM`）。
2. **`app_platform.c: NULL is undefined`**：ARMCC 的 `<stdint.h>` 不定义 `NULL`，在 `app_platform.h` 补 `#include <stddef.h>`。
3. **Keil 链接报 `Scatter Error` 和 `L6031U: Could not open ... .\Objects\STM32F407_C4F7N.sct`**：
   - 反直觉 XML 字段：`.uvprojx` 里 **`<useFile>1</useFile>` 代表勾选“Use Memory Layout from Target Dialog（自动生成 .sct 到 Objects）”**，**`<useFile>0</useFile>` 才是手动指定 `<ScatterFile>`**（曾写反导致 Keil 去 `Objects` 找未生成的 `.sct`）；
   - Keil（UV4.exe）开着工程时，**内存保存旧配置，外部改 `.uvprojx` 不生效，关闭 Keil 时还可能把旧配置写回覆盖磁盘文件**！改 `.uvprojx` 前必须先 `tasklist` 确认无 `UV4.exe`（关闭 Keil 时若提示保存工程更改点“否”），或在 Keil 界面 `Alt+F7 → Linker` 里手动改。
4. **命令行手动调 `armasm` 链接报 `__initial_sp` / 堆未定义**：Keil GUI 勾选 MicroLIB 时会自动传宏 `__MICROLIB`。命令行 `armasm.exe` 汇编启动文件必须加 **`--predefine "__MICROLIB SETA 1"`**，并与编译/链接库的 `--library_type=microlib` 一致。`tools/build_keil_release.py` 已封装好正确命令。
5. **公开仓库防泄密与 Git 换行符坑**：`.build_log.htm` 含 `LIC=` License 序列号 → 永久 gitignore `*.htm` 并在提交前扫描敏感关键字；`.gitignore` 的 `Release/` 在 Windows 误屏蔽根目录 `release/` → 改精确路径 `firmware/Release/`；`.gitattributes` 强制源码/Makefile/LD/SH 为 LF、`.hex` 为 binary（保证克隆下来的 hex SHA256 与说明一致）；推送前动态测直连/代理。
6. **测试与脚本工具链自身的教训**：
   - Mock 虚拟探头早期 CRC 写错位置多发 2 字节导致主控丢帧判离线，修好 Mock 后通过——反证了固件 Modbus CRC/帧长校验严格有效；
   - **自检脚本 `tools/verify_package.py` 第 4 步会扫描 `.md`、`.py`、`.c` 等文件中的本机路径字面量**：正则为 `[A-Za-z]:[\\/]+Demo` 或 `C4F7N_Monitor_Design` 紧跟 `/firmware`（反斜杠同理）。**所以在 Markdown 文档里写路径一律用相对路径（如 `firmware/App/...`），不要写带盘符的本机 Demo 绝对路径，也不要把仓库文件夹名直接拼上 `firmware` 目录写成带盘符或绝对式的路径串**；
   - Windows Git Bash 双引号字符串里的反引号 `` ` `` 会被 shell 当命令替换吃掉 → 写 Markdown 一律用 `Write`/`Edit` 工具，不要塞进 bash 双引号命令里；
   - 一次性中文注释注入脚本漏包 `/* ... */` 产生裸中文行导致预处理污染（当时已全用 ARMCC 实测修干净）→ 相关一次性脚本已移入 `tools/migration_archive/` 归档，**严禁在当前源码上重复运行**。
7. **嘉立创官方 CLI 调用细节**：`lceda-pro.exe` 标准输出可能夹带一行 `Most NODE_OPTIONs ...` 的 Node 提示——解析 JSON 信封要从第一个 `{` 字符开始截取，并检查顶层 `ok` 字段；传参 `--args` 走命令行有 Windows 32KB 长度上限（`WinError 206`），大数据写临时 `.js` 用 `--code-file` 传。
8. **嘉立创官方 CLI 画板关键经验（已验证）**：
   - `eda` 命名空间为小写开头（`eda.dmt_Project`、`eda.sch_SourcePrimitiveComponent`、`eda.pcb_Document`）；部分内部 Source 类在 `doc api` 公开索引里查不到，可用 `Object.getOwnPropertyNames(Object.getPrototypeOf(obj))` 反射真实方法名；
   - `LIB_Device.batchSearchDevices` 传 `'C2128'` 这类纯 C 号关键词是**模糊搜索**（会搜出型号含 c2128 的其他芯片）！精确按 C 号或料号查用 **`lib_Device.searchByProperties({ supplierId: 'C...' })` 或 `{ partNumber: ... }`**，再用 `lib_Device.get(uuid, sysLib)` 拿 `name`、`libraryUuid`、`subPartNames`；用 `lib_Symbol.getGeometry` 获取真实引脚名/脚号/坐标（单部件器件省略 `subPartName` 参数，传带 `.1` 后缀的名字会静默失败返回空）；
   - 原理图 `wire.add` 直接指定 `net` 网络名：**同名网络跨位置、跨图页都会自动电气合并**，不必拉飞线。配合 `sch_SourcePin.getGeometry({ primitiveId })` 引脚坐标画短引线、离线线段相交检查后写入，上板 1071 引脚网表 100% 对账通过；
   - **建板与导入变更的正确顺序**：游离原理图 + 游离 PCB 调 `importChanges` 会返回 `false`！必须先 **`dmt_Board.createBoard(schematicUuid)`** 把原理图绑到 Board，再 **`dmt_Pcb.createPcb(boardName)`** 在该 Board 名下建 PCB（默认 `createPcb()` 不传 `boardName` 会建游离 PCB），打开 PCB 并 `waitForDocumentReady` 后调 `pcb_Document.importChanges(schUuid)`；
   - `PCB_PrimitiveLine.create` 只能在铜层画线（板框层 `11` 画线失败），**板框与铺铜用 `pcb_MathPolygon.createPolygon(['R', x, y, w, h, 0, 0])`**；注意 `['R', x, y, w, h]` 的 `(x,y)` 锚点是**矩形上边（maxY）**方向——画完用 `pcb_Primitive.getPrimitivesBBox` 实测回读并做差值修正最稳妥；`pcb_PrimitivePour.create` 参数按 `doc api` 查全再传（参数少传返回 null）；导出文件用 `sys_FileSystem.saveFileToFileSystem(路径, File对象)` 直接写盘不弹对话框。
9. **自动布线与 SES 导入的两个大坑**：
   - 嘉立创内置标准自动布线（`startAutoRouting`）极慢（3 个网络 180s 才 5%），改用 **导出 DSN → Freerouting CLI v2.6.0 → 导入 SES** 只用 5 分 46 秒即 **100% 布通、0 unrouted、0 violations**。参数用 `--router.autorouter.max_passes=10 --router.optimizer.enabled=false`：**关闭美化优化阶段很关键**——开着它会多跑最多 40 轮一个多小时且不生成 `.ses`（`.ses` 只在进程正常退出时写出，绝不能强杀进程）；
   - `importAutoRouteSesFile` 默认按 **EDA 默认线宽 10mil** 画线，而 DSN 按 **7mil** 规划间隙，导入后瞬间爆出 507 条 `Safe Spacing`！**解决**：把铜走线 `lineWidth` 统一改为 **6mil**，清理 SES 导入带来的**零长度（<0.05mil）退化线段**（零长线会引发 DRC `No Connection` 假报错）、去掉同坐标重叠过孔、信号过孔外径改 **20mil（0.508mm）**，重铺 GND 铜后原生 DRC 降到 **`totalCount = 0`（passed）、`ratlinesItems = 0`**。

---

## 7. 已验证基线与回归标准（后续改动不得低于此标准）

1. **主控固件**：
   - PC 测试（MinGW GCC，GBK 参数）：**11 个测试场景、107 条断言全部 PASS，0 失败，零编译警告**；
   - Keil ARMCC V5.06（build 750）：23 个 `.c` + 1 个启动汇编全量编译链接 **0 错误 0 警告**；
   - 最新 `release/` 构建尺寸（`python tools/build_keil_release.py` 可复现）：`Code = 18196 B，RO-data = 1652 B，RW-data = 104 B，ZI-data = 21424 B`（Flash 远低于 768KB 保护线），`release/RELEASE_NOTES.md` 记录精确尺寸与 hex 的 SHA256。
2. **HMI 模拟器**：`node hmi/test_hmi_sim.js` → JS 语法检查通过，**25 条断言全部 PASS，0 failed**。
3. **一键自检与打包**：仓库根目录 `python tools/verify_package.py` → 末尾 `ALL PACKAGE CHECKS PASSED!`（末尾测试汇总为 `Summary: 107 assertions passed, 0 failed.`）；`python tools/package_zip.py` → 生成便携 `dist/C4F7N_Monitor_Design_Package.zip`。
4. **主控 PCB RevA**（`hardware/mainboard/verification_summary.json` 机器可读存档）：
   - 上板 396 器件、1071 引脚网表对账 0 错配；布局 EDA 真实 bbox 重叠 0、越界 0；原生 DRC `state=passed`、`totalCount=0`、`ratlinesItems=0`；BOM 数量合计=396；Gerber zip 17 个文件 CRC 完整；`.epro2` 可正常解包并含 10 页原理图与 PCB 数据。

---

## 8. 当前未完成事项（Backlog，按建议优先级排序）

### P0 — 影响安全或马上要动手的前置工作
1. **长交期物料立即下单 + 主控板打样评审提交（建议立即执行）**：
   - C₄F₇N NDIR 模组（写明 C₄F₇N 0～1000 ppm 定制标定 + 确认 UART 协议手册，货期常 4～8 周）；
   - C₄F₇N 标准气瓶（N₂ 平衡，如 250～300 ppm 有证标气 + 减压阀/流量计/PTFE 管/标定罩）与高纯 N₂（99.999%）；
   - 主控板 RevA 提交打样贴片（直插端子与继电器确认插件焊接方式；决定 RS485 隔离槽工艺备注）。
2. **主控固件 P0 权限保护 + P1 缺口 + 标定配套小补丁（合并一次改完并扩测试）**：
   - P0：参数写（`0x0300` 区及提交）增加**密码会话解锁机制**，不能只靠固定魔法字 `0x5A5A`；北向口（UART5）是否允许写参数设开关或默认只读（远程只许监视 + 远程强排风）。**改完后必须同步更新 `docs/HMI_Screen_Config_Guide.md`、`hmi/HMI_Simulator.html` 与 `hmi/HMI_Tags_Modbus.csv` 的保存流程和测试**，保持文档/模拟器/固件三方一致！
   - P1 标定协同（见 `docs/Probe_Firmware_Plan.md` §5.4）：① `app_types.h` 补 `PST_CAL = 0x0080u`；② `Ctrl_RequestCalib` 放开 `mode` 为 `1～5`（1/2 C₄F₇N 零点/跨度，3 O₂ 零点，4 O₂ 跨度 `0x0121` 单位 0.1%，5 取消）并调整参数校验；③ `Probe_SendWriteReg` 改为**投入对应总线轮询状态机队列**（匹配 06 回显、超时重试），不再绕过状态机直写串口；④ 下发标定后周期读探头 `0x0122` 真实结果，按结果写 SOE 并把状态/结果码暴露给 HMI 寄存器（如 `0x0208`）；
   - P1 RTC 校时：新增 `BSP_RTC_SetTime`（写 DS3231）及 Modbus 校时寄存器，解决新 DS3231 出厂时间不准导致 SOE 年份错乱；
   - P1 SOE 查询：把现有 `Event_GetLatest()` RAM 事件队列映射到 Modbus 可读寄存器区（低成本先支持 HMI 历史报警页），有余力再做 W25Q128 历史 Flash 分页读取；
   - P1 探头槽位配置参数化存 Flash（当前默认写死 Bus0 站号 1～3、Bus1 站号 1～3 共 6 只，`Probe_SetSlotConfig` 无 Modbus 配置入口）；
   - 小项：参数越界超硬限时返回异常码 03（替代静默钳制）；`NMI_Handler` 先断 KA_FS 再停住。

### P1 — 并行推进的产品化工作
3. **探头端 STM32G0 固件编码实现**：严格按 `docs/Probe_Firmware_Plan.md` 在 `probe_firmware/` 下建完整 Keil + CubeIDE + Makefile 工程（GBK 中文注释、纯 C99 App 层），优先在 PC 上把 `co_sim_master_probe.c`（直接链接主控 `svc_probe.c` + `modbus_rtu.c` 与探头 `App/`）跑通 ≥200 条断言，再写 STM32G071 BSP。
4. **原生触摸屏工程组态**：在装有昆仑通态（MCGS）或威纶通（EasyBuilder）的电脑上，按 `docs/HMI_Screen_Config_Guide.md` 坐标与 `hmi/HMI_Tags_Modbus.csv` 建三页画面，保存 `.MCE` 或 `.emtp` 工程到 `hmi/` 归档（选型最终定一种屏）。做实机测试：密码权限、驱动超时 ≥5000ms、关闭通信错误弹窗。后续加“标定页/弹窗”时，`0x0204` 填 **0 基槽位序号**而非站号，并显示新增标定进度/结果寄存器。
5. **探头原理图与 PCB 设计**：用**嘉立创官方 CLI** 在 EasyEDA Pro 中画探头板（STM32G071KBT6、SHT30、BMP280、外部 EEPROM/FRAM、OLED 插座、CA-IS3092W 隔离 485、电源保护与 O₂ 前端/数字模组接口），画板前用 CubeMX 复核引脚电平容忍度与 5V NDIR 模组接口。

### P2 — 打样回来后的硬件与系统验证
6. **主控首板安全上电与台架联调**（严格按 `README_PCB_Design_and_Order.md` 第 7 节与交接文档第 4～6 节）：空板限流上电测 5V/3.3V/VCAP（约 1.2V）→ SWD 烧录 hex → 不接 380V 只接指示灯/继电器测 KA_FS 与各联锁 → 台架 13 项传动试验 + **168 小时老化**（通过打 Tag `v1.1.0`）。批量工业抗干扰版本建议优化叠层为“内层 1 完整 GND + 内层 2 电源平面”并加正式隔离铣槽。需要 SD 卡导出 CSV 时再挂 FatFs 到 SPI2（当前板无 SD 卡座，需改板或外接）。
7. **现场施工与验收**（M7/M8）：复核探头离地 0.3～0.6m 和下部排风；标准气瓶现场标定 + 13 项传动试验签字移交；移交密码信封与备件；报警阈值按业主最新 MSDS/企标确认。

---

## 9. 仓库结构与标准收尾流程速记

- 顶层目录：
  - `docs/`：全部 Markdown 文档（UTF-8）；
  - `drawings/`：风机二次原理图（DXF/PNG/SVG）；
  - `firmware/`：主控 STM32F407ZGT6 固件（GBK `.c/.h`）；`release/`：预编译固件 hex/axf/map 与 SHA256；
  - `hmi/`：标签 CSV、HTML 模拟器、测试脚本、三页截图；
  - `hardware/mainboard/`：主控 `.epro2` 工程、Gerber/BOM/坐标制造包、`routing/` DSN/SES、预览图、验证 JSON、`scripts/`、`README_PCB_Design_and_Order.md`；
  - `tools/`：自检、打包、Release 构建、HMI 点表与硬件契约生成脚本（`tools/migration_archive/` 仅 Git 留档不进便携 zip）；
  - `dist/`：便携打包 zip。
- 每次重要交付后的标准收尾四步：
  1. `python tools/verify_package.py`（必须全过）；
  2. 若涉及固件二进制变更，`python tools/build_keil_release.py` 刷新 `release/`（更新尺寸与 SHA256）；
  3. `python tools/package_zip.py` 重打便携包；
  4. `git add` → 敏感信息扫描 → `git commit` → 测试直连/代理后推送 → `ls-remote` 校验远端 SHA 一致。
