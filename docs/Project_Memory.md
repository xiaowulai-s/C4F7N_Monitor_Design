# 项目记忆文档（Project Memory）

> **文档定位**：记录本项目的业务目标、用户偏好、硬性环境约束、已锁定的架构决策及其原因、踩坑与排障历史、已验证基线指标和未完成事项。
> 供后续接手的工程师以及 AI 编程助手快速恢复上下文，避免推翻已验证的正确设计或重复踩坑。
>
> - 最近更新：2027-01-01
> - 当前版本基线：v1.0.0（主控固件完整实现，Keil ARMCC V5.06 编译链接 0 错 0 警，PC 单元测试 107 断言全通过）
> - GitHub 仓库：`https://github.com/xiaowulai-s/C4F7N_Monitor_Design`（默认分支 `main`）
> - 配套交接操作手册见：`docs/Handover_Document.md`

---

## 1. 项目一句话定义与原始需求

为电力行业（GIS 气体绝缘开关室、含全氟异丁腈绝缘介质的配电室、电缆沟及低洼设备间）设计一套 **“C₄F₇N 气体泄漏 + 缺氧检测 + 人员感知 + 语音播报 + 强制排风 + 声光告警”本地安全联锁监控系统**，并完成软硬件选型、原理图、CAD 图纸与主控制机固件开发。

用户最初提出的五项原始功能需求（任何迭代都不得丢失）：

1. **红外传感器**：感应人员进入被监控室，自动播报当前全氟异丁腈浓度和氧气浓度信息，并开启室内风机排风。
2. **风机控制器**：由主控制机控制，支持手动或自动打开排风扇。
3. **报警灯**：当全氟异丁腈浓度超出规定值，或氧气浓度低于规定值时，进行声光报警。
4. **主控制机**：控制所有配件的工作。
5. **传感器探头**：内置全氟异丁腈传感器和氧气传感器，监控气体浓度并上报主控制机。

---

## 2. 领域物理事实与安全底线（不可妥协的设计前提）

1. **重气低位沉积**：全氟异丁腈（C₄F₇N）蒸气密度约为空气的 **6.7 倍**，泄漏后沉积在地面、设备底部和电缆沟，置换空气造成缺氧。
   - 探头必须安装在**距地 0.3～0.6 m**（严禁装在 1.5 m 呼吸带或屋顶）；
   - 通风必须**“下排上补”**（排风口下沿距地 ≤0.3～0.5 m，上部百叶自然补风），排风引至室外人员不常停留处，防回流短路。
2. **检测原理不能选错**：C₄F₇N 必须用 **NDIR 红外原理**（**禁用 PID 光离子化**，全氟化物电离能高，PID 基本无响应）；O₂ 用**电化学原理**（优先无铅长寿命，如 City 5FO）。若介质含 CO₂ 或关注电弧分解物，可扩展 CO₂（NDIR）和 HF（电化学）通道。
3. **缺氧比气体浓度更直接致命**：
   - C₄F₇N 默认一级报警 **150 ppm**、二级 **300 ppm**（150 ppm 参考厂商 Novec 4710 的 8h TWA OEL，工程投运前必须按最新 MSDS 及国网/南网企业标准复核）；
   - O₂ 一级（欠氧）**19.5 %VOL**、二级（严重欠氧）**18.0 %VOL**，恢复回差至 >19.8 %VOL。
4. **人员信号“只开不停”**：普通红外对射/PIR 检测不到静止不动或蹲姿检修的人员。**人员存在信号只能用于触发进入播报和预排风，绝不能单独作为停止排风的条件**；配置毫米波存在检测时也只是辅助判据，默认采用固定延时+浓度安全条件退出预排风。
5. **安全闭环本地自治**：联锁逻辑必须在主控本地实时执行 + **KA_FS 硬线失电保护回路**兜底，绝不依赖触摸屏、上位机、云端或网络在线。
6. **故障安全的方向性**：探头断线/预热/超量程**不能**被当成“浓度恢复正常”；已锁存的报警在断线时保持不复归；超量程直接按二级处理；风机命令必须校验 KM 运行反馈，防止“假启动”。

---

## 3. 用户偏好与工作环境硬约束（长期有效）

### 3.1 用户明确表达的偏好

- **语言**：全程使用**简体中文**交流；文档、代码注释均使用中文。
- **目录与编码规范**：项目所有文件集中存放在独立的英文目录 **`C4F7N_Monitor_Design`** 下，方便换机继续开发；目录名、文件名统一用**纯英文 ASCII**；所有工程配置与脚本使用**相对路径**，不绑定具体盘符。
- **交付偏好**：喜欢“可直接落地的具体型号选型 + 电路级细节 + 可直接编译的真实工程文件”，不喜欢泛泛而谈的原理堆砌；会实际在本机用 Keil 编译验证并把报错日志贴回来。
- **版本管理**：代码与资料托管在 GitHub：`https://github.com/xiaowulai-s/C4F7N_Monitor_Design.git`（账号 `xiaowulai-s`）。

### 3.2 当前主力开发机环境事实

- OS：Windows（简体中文区域设置，系统 ANSI 代码页为 **936 / GBK**）。
- Keil MDK：uVision V5.43.1.0，安装于 `C:\Software\KeilC51`；编译器 **ARMCC V5.06 update 6 (build 750)**，汇编器 `armasm`、链接器 `armlink`、HEX 工具 `fromelf` 均在 `C:\Software\KeilC51\ARM\ARMCC\Bin` 下。
- 其他工具链：MinGW `gcc` 可用（用于跑 PC 单元测试）、Python 3 可用、Git for Windows 可用；本机有 Node.js。
- **网络代理注意**：环境变量中存在 `HTTP_PROXY=http://127.0.0.1:5583`、`HTTPS_PROXY=http://127.0.0.1:5583`。执行 `git fetch/push/ls-remote` 访问 GitHub 时，应**清空代理环境变量并使用 `git -c http.proxy= -c https.proxy=` 直连**；直连 `github.com:443` 已验证稳定可达。
- GitHub 凭据已保存在 Windows 凭据管理器（`git credential fill` 可非交互取出），推送无需手动输入密码。
- **GitHub 仓库可见性**：当前为 **Public（公开仓库）**，提交任何文件前必须检查是否含个人 License、密钥、本机私有路径。

---

## 4. 已锁定的关键架构与选型决策（含决策原因，勿随意推翻）

| 决策项 | 最终方案 | 原因 / 教训 |
|---|---|---|
| **主控 MCU** | **STM32F407ZGT6（LQFP144，1MB Flash，168 MHz）** | 早期 LQFP100（VGT6）引脚不够：RMII 以太网、多路串口与 SD/SPI 冲突；LQFP144 后所有外设引脚零冲突，引脚定义锁定在 `firmware/BSP/Inc/bsp_pinmap.h` |
| **运行架构** | **裸机 10ms 超级循环（superloop）+ TIM6 1ms 硬件时基 + UART 中断环形缓冲**，无 RTOS、无 HAL 库依赖 | 零外部代码依赖，解压即编；时序确定、静态内存分配无堆碎片；`App/` 纯逻辑通过 `PlatformOps_t` 回调与硬件解耦，后续要包 FreeRTOS 任务也很容易（见固件指南 7.2 节） |
| **隔离 RS-485** | **ADM2587EBRWZ**（带 DE/RE 方向控制脚，自带隔离电源） | 与 `bsp_uart.c` 的“TXE 发字节、**TC 发送完成中断**拉低 DE”时序严格匹配。不要换无 DE 脚的自动收发模块而不改驱动 |
| **RS-485 DE 切换细节** | TXE 中断里发完最后一字节只清 `tx_active` 候选，真正拉低 DE 放在 **TC 标志中断** | 若在 TXE 拉低 DE，移位寄存器最后一位还没发完就被截断，从站收不到完整 CRC |
| **KA_FS 故障安全继电器** | **欧姆龙 MY4N-GS（4PDT 4 组转换触点）DC24V**，装于**风机箱内**由本地小开关电源 T1 供电；主控 **DO4 输出无源干接点**串入其线圈供电回路 | 4 台风机需要 4 组独立常闭触点（MY2N-GS 只有 2PDT 不够用）；继电器放风机箱本地供电后，即使主控整箱烧毁、DC24V 断掉或信号电缆被剪断，KA_FS 都失电释放，NC 触点闭合硬线启动全部风机 |
| **KA_FS 逻辑真值** | 固件 `DO4 = 1` → KA_FS 吸合（其 NC 触点断开，允许风机正常待机）；`DO4 = 0` → KA_FS 释放（NC 闭合，强制全部风机自动回路运行） | 释放条件：泄漏报警、吹扫期、探头故障触发的安全排风、远程强制排风、上电预排风期；MCU 复位/死机/断电由硬件自动释放 |
| **报警滤波与快慢双通道** | **3 点中值滤波 + α=0.35 一阶低通**供慢通道（`th1` 持续 `ton_s` 默认 3 s 报警）；**快通道只在 `sample_seq` 新样本到达时判断原始值 `raw`**：连续 2 个新样本 ≥ `1.15 × th1`（且 ≥ `1.05 × th1` 迟滞窗口内）即报 | 早期快通道判滤波值，实测 400 ppm 大泄漏被滤波惯性拖慢十几秒；PC 测试抓出后改为新样本原始值判定，实测 400 ppm 约 1.2 s 报警，160 ppm 短脉冲干扰不误报 |
| **探头总线与离线策略** | 3 路探头 RS-485 总线（USART1/2/3）@19200 8N1；连续失败 `PROBE_OFFLINE_THRESHOLD=5` 次判离线；离线探头 **3 s 降频重试**（`PROBE_OFFLINE_RETRY_MS`） | 防止个别探头损坏/断线拖慢在线探头轮询周期（要求在线探头整轮 <1 s，已有专门单元测试守住此指标） |
| **Flash 分区与参数保护** | IROM 代码上限 **768 KB（0x08000000～0x080BFFFF）**；**扇区 10（0x080C0000）与扇区 11（0x080E0000）**做参数 A/B 双备份（Magic=`0x43344637` 'C4F7'，带版本号与 CRC）；W25Q128（SPI2）循环存 SOE 事件 | STM32F4 扇区 10/11 各 128 KB，划在代码区之外防误擦；双备份先写新槽再废旧槽，写一半掉电不丢参数。**严禁把 `.sct` 的代码区改回 1024 KB** |
| **参数修改方式** | Modbus 两步提交：先写暂存区寄存器（0x0300 起）→ 向提交寄存器写魔法字触发校验保存；命令对象号先写 `0x0201` 再写命令字到 `0x0200` | 防止上位机分帧写入半截参数就立即生效；带合法性检查（回差、阈值上下限、角色权限） |
| **看门狗时间** | 内部 IWDG 约 21～32 s（LSI 离散性），外置 TPL5010 建议超时 **≥15 s** | STM32F4 单 Bank Flash 擦除 128KB 扇区时 CPU 停顿可达 1～2 s，看门狗太短会在保存参数时误复位。`Error_Handler` 和 `HardFault_Handler` 先释放 KA_FS、吸合 4 路风机 KA 并停喂狗等复位 |
| **六路串口分工** | USART1/2/3 = 3 路探头总线（带 DE）；UART4 = HMI 触摸屏 Modbus-RTU 从站（带 DE，波特率 19200）；UART5 = **北向 Modbus-TCP**（接外部串口转以太网透传模块，默认 19200）；USART6 = TTS 语音芯片（SYN6658/XFS5152 @9600，PC8 接 BUSY 状态脚） | 北向默认走串口服务器免写 TCP/IP 协议栈；`comm_north.c` 实现了完整 Modbus-TCP MBAP 流式拆包与响应封装 |
| **DO 输出分配（12 路）** | DO1 室内红色声光、DO2 门外红色声光、DO3 黄色故障灯/蜂鸣、DO4 KA_FS 干接点、DO5～DO8 风机启动干接点 KA1～KA4、DO9 总气体报警远传干接点、DO10 总故障远传干接点、DO11 门禁联动（L2 可选）、DO12 功放使能/备用 | 定义在 `app_controller.c` 顶部 `DO_I_*` 宏；现场接线按此表 |

---

## 5. 串口与核心外设引脚速记（详见 `bsp_pinmap.h`）

- USART1（探头总线 0）：PA9(TX) / PA10(RX) / PA8(DE)
- USART2（探头总线 1）：PD5(TX) / PD6(RX) / PD4(DE)
- USART3（探头总线 2）：PB10(TX) / PB11(RX) / PD11(DE)（注意 TX/RX 在 PB、DE 在 PD）
- UART4（HMI Modbus-RTU）：PC10(TX) / PC11(RX) / PD12(DE)
- UART5（北向 Modbus-TCP 接串口服务器）：PC12(TX) / PD2(RX)，无 DE
- USART6（TTS）：PC6(TX) / PC7(RX)，BUSY 输入 PC8（高电平表示正在播报）
- I2C1：PB8(SCL) / PB9(SDA)（挂 DS3231 RTC、AT24C32 等）
- SPI2：PB13(SCK) / PB14(MISO) / PB15(MOSI)；W25Q128 CS=PG7；SD 卡 CS=PG8
- 看门狗喂狗 WDI：PB12；LED：PF11 运行闪烁、PF12 故障常亮、PF13 通信；本地蜂鸣器：PF14；以太网 PHY 复位预留：PG15

---

## 6. 踩坑与排障历史（血泪教训，后续开发务必避免重蹈）

### 坑 1：UTF-8 中文源码导致 Keil ARMCC V5 大面积“缺右引号”报错

- **现象**：`error: #8: missing closing quote`、`#18: expected a ")"`，日志中文变成 `璇锋敞鎰忥紝...`。
- **根因**：源文件保存为 UTF-8，而中文 Windows 下 ARMCC V5 按系统 ANSI（GBK）解析多字节字符，某些汉字第二个字节恰好是 `0x22`（`"`）或 `0x5C`（`\`），吞掉字符串结束引号。
- **最终解决方案**：
  1. `firmware/` 下全部 46 个 `.c` / `.h` 文件统一保存为 **GBK 编码**（Keil 里直接编辑保存即为 GBK）；
  2. GCC/Makefile/CubeIDE/测试脚本统一加 `-finput-charset=GBK -fexec-charset=GBK`；
  3. 附带收益：编进固件的字符串常量就是 GBK 字节流，与 SYN6658 默认 GBK 输入直接匹配（若 TTS 模块被设成 UTF-8 编码，需改 `app_config.h` 的 `TTS_CODEC_PARAM`）。
- **红线**：永远不要用 UTF-8 覆盖保存这些 `.c`/`.h` 文件！AI 助手的 `Edit`/`Write` 工具默认按 UTF-8 写文件，**修改含中文的 GBK 源文件时必须通过 Python 脚本以 `encoding='gbk'` 读写**，或先转 UTF-8 编辑完再无损转回 GBK。

### 坑 2：`app_platform.c: NULL is undefined`

- **根因**：ARMCC 的 `<stdint.h>` 不像 GCC 那样顺带定义 `NULL`。
- **修复**：`App/Inc/app_platform.h` 已显式 `#include <stddef.h>`。任何用到 `NULL` 的纯 C 模块都应包含 `<stddef.h>`。

### 坑 3：Keil 链接报 `Scatter Error` 和 `L6031U: Could not open scatter description file .\Objects\STM32F407_C4F7N.sct`

- **根因 1（XML 语义反直觉）**：Keil `.uvprojx` 的 `<LDads>` 中，**`<useFile>0</useFile>` 才是“手动指定 Scatter File”**（对应界面上**取消勾选** `Use Memory Layout from Target Dialog`）；`<useFile>1</useFile>` 反而是“由 Target 页内存范围自动生成 `.sct` 到 `Objects` 目录”。我们一度把 `useFile` 写成 `1`，Keil 就无视 `<ScatterFile>` 非要去 `Objects` 找它自己没生成出来的文件。
- **根因 2（Keil GUI 缓存覆盖）**：用户 Keil（UV4.exe）一直开着时，在外部磁盘上改 `.uvprojx`，**Keil 根本不会重新读取**，仍然用内存里的旧配置编译；甚至在用户关闭 Keil 时把旧配置写回覆盖磁盘文件。这就是当时磁盘文件明明改对了、用户 Rebuild 三次报错却一模一样的原因。
- **正确做法**：
  - 改 `.uvprojx` 前先确认 `tasklist` 中无 `UV4.exe`，改完后让用户重新打开工程；
  - 或指导用户在 `Options for Target (Alt+F7)` 界面直接改：Linker 页取消勾选 `Use Memory Layout from Target Dialog` 并选 `.\STM32F407_C4F7N.sct`；同时 Target 页填好 IRAM1=`0x20000000` Size=`0x20000`、IROM1=`0x8000000` Size=`0xC0000`。
- **附带产物**：`firmware/STM32F407_C4F7N.sct` 和 `Objects/` 下的正确 `.sct` 均已就位。

### 坑 4：命令行手动调 `armasm` 链接报 `__initial_sp` / 堆栈符号未定义

- **根因**：Keil GUI 勾选 `Use MicroLIB` 时会自动给汇编器传预定义宏 `__MICROLIB`，手动在命令行调 `armasm` 若漏掉 `--predefine "__MICROLIB SETA 1"`，启动文件会走标准库堆栈初始化分支，引用 MicroLIB 链接时不存在的符号。
- **修复**：命令行汇编启动文件必须带 `--predefine "__MICROLIB SETA 1"`，链接器带 `--library_type=microlib`。

### 坑 5：公开仓库防泄密 —— Keil 编译日志含 License 序列号

- **发现**：uVision 生成的 `.build_log.htm`（无论在 `Objects/` 还是误输出到 `firmware/` 根目录）的 HTML 头部包含用户的 **Keil License `LIC=...` 序列号**和用户名。
- **处理**：本项目托管的是 **GitHub 公开仓库**，已通过 `.gitignore` 忽略所有 `*.htm` / `*.build_log.htm` / `.uvguix.*` / `.uvoptx`，并在归档清理时删除了根目录误生成的日志文件。今后任何提交前都应扫描 `LIC=`、`ghp_`、`C:\Users\` 等敏感关键字。

### 坑 6：测试与工具链自身的教训

- **Mock 帧格式坑**：早期 PC 测试里虚拟探头应答帧把数据写到第 14 字节却把 CRC 写到 17/18 字节（多发 2 字节垃圾），导致固件判 CRC 错全部丢弃、报探头故障。修复 Mock 后通过——**这反过来证明了固件的 Modbus CRC 与帧长校验是严格有效的**。
- **脚本转义坑**：Windows Git Bash 双引号字符串里的反引号 `` ` `` 会被 shell 当作命令替换吃掉，导致写入 Markdown 的反引号代码丢失。**写 Markdown 一律用 `Write` / `Edit` 工具**，不要塞进 bash 双引号命令里。
- **注释注入教训**：用 Python 脚本给源码批量插入中文注释时，纯中文说明行若漏包 `/* ... */` 会变成裸文本导致预处理污染。**本项目已全量用 ARMCC 实测 0 错 0 警修复完毕，相关一次性脚本已归档至 `tools/migration_archive/`，切勿在现在的源码上重复运行。**
- **自检脚本正则坑**：`tools/verify_package.py` 第 4 步会扫描包括 `.md` 在内的文本文件，禁止出现本机特定盘符目录字面量以及 `C4F7N_Monitor_Design` 紧跟 `/firmware` 的绝对式路径。**所以在 Markdown 文档里写路径请用相对路径（如 `firmware/App/...`），不要写带盘符的本机绝对路径。**

---

## 7. 已验证基线与回归标准（后续改动不得低于此标准）

### 7.1 编译验证基线

- **编译器**：Keil ARMCC V5.06 update 6 (build 750)，参数 `--c99 --gnu --cpu=Cortex-M4.fp.sp --library_type=microlib -O1 -DSTM32F407xx`（Keil GUI 默认已勾选 Use MicroLIB）。
- **结果**：23 个 C 源文件 + 1 个 ARMCC 启动汇编全部 **0 Error、0 Warning**，`armlink` 链接成功，`fromelf` 输出 Intel HEX 正常。
- **资源占用（MAP 实测）**：以 `python tools/build_keil_release.py` 可复现的 `release/` 基线为准：
  - `Code = 18196 B`，`RO-data = 1652 B`（Flash 合计约 19.3 KB，远在 768 KB 限制内；此前开启 `--callgraph` 等详细链接分析参数时测得 Code 约 21.4 KB，属链接器优化策略差异）
  - `RW-data = 104 B`，`ZI-data = 21424 B`（SRAM 合计约 21 KB，在 128 KB SRAM 内余量充足）
  - 精确 SHA256 与加载区间见 `release/RELEASE_NOTES.md`

### 7.2 自动化测试基线

- **PC 仿真单元测试**（`firmware/Tests_PC/test_suite.c` + `mock_platform.c`）：**11 个测试场景、107 条断言全部 PASS**（MinGW GCC `-Wall -Wextra` 零警告）。
- 覆盖场景：① 上电 60s 吹扫与参数默认值；② 人员进入触发浓度播报与防频繁重复、预排风退出条件；③ 快通道大泄漏 1.2s 内报警 vs 瞬时干扰不误报；④ O₂ 二级报警升级与撤离语音优先；⑤ 消音不灭灯不停风、北向远程禁停安全排风返回异常码 `0x04`；⑥ 60s 恢复延时 + 10min 吹扫完整时序；⑦ 探头断线触发安全排风且离线降频不影响在线探头 <1s 刷新；⑧ 风机 SA 手动位告警、10s 无 KM 运行反馈判启动失败；⑨ 语音优先级抢占与 BUSY 保护；⑩ 参数两步提交、越界拒绝、检修闭锁；⑪ HMI Modbus-RTU 从站读写与 CRC 错误帧拦截（具体编号以 `test_suite.c` 内 11 个 `test_*` 函数为准）。
- **自检命令**：在仓库根目录运行 `python tools/verify_package.py`，最后输出 `ALL PACKAGE CHECKS PASSED!` 才算通过。
- **一键生成发布固件**：在已装 Keil ARMCC V5 的电脑上运行 `python tools/build_keil_release.py`（自动探测 Keil 目录，或用 `--keil-root` 指定），会直接从源码编译、链接并把 `hex`/`axf`/`map` 和带 SHA256 的说明写入 `release/`（临时编译文件放在系统临时目录，跑完自动清理，不污染工程目录）。

---

## 8. 当前进度边界与未完成事项（Backlog）

### 8.1 已完成

- 系统总体方案、报警阈值体系、通风量与布点设计、BOM 选型（`docs/Design_Specification.md`）；
- 风机控制箱二次控制原理图与三相主回路图（DXF + PNG + SVG，含 XT1/XT2/XT3 端子排，`drawings/`）；
- 主控板原理图符号清单与 LQFP144 引脚网络表（`docs/Schematic_Symbol_List.md`，可直接用于 AD / 嘉立创 EDA 画图）；
- 主控制机完整固件（Keil + CubeIDE + Makefile 三工程配置，中文注释齐全，GBK 编码）与 PC 仿真测试；
- 可用预编译固件归档于 `release/`（HEX / AXF / MAP）以及便携 zip 包（`dist/`）。

### 8.2 尚未完成 / 必须实机验证的事项（接手后重点）

1. **未画 PCB**：主控板目前只有原理图符号清单与网络表，尚未在 Altium Designer / 嘉立创 EDA 中绘制正式原理图和 PCB。投板前需硬件工程师复核安规爬电距离（AC220V 与 SELV 隔离间距 ≥6mm/8mm）、继电器触点容量（DO 切换接触器线圈需外配中间继电器 KA，不要直接用板载小信号触点带 AC220V 大感抗负载而不加 RC/压敏吸收）与散热。
2. **探头端固件未开发**：复合探头（STM32G0 + C₄F₇N NDIR UART 模组 + O₂ 电化学前端 + Modbus-RTU 从站）目前只有主控侧的寄存器协议约定（见 `docs/Firmware_Guide.md` 4.3 节），探头嵌入式程序需另行编写。
3. **HMI 组态工程未做**：触摸屏画面工程（MCGS `.MCE` 或威纶通 `.emtp`）尚未制作，点表与组态步骤已写在固件指南第 5 节，计划完成后放入新建的 `hmi/` 目录。
4. **板载 RJ45 以太网未接协议栈**：原理图符号清单中有 LAN8720A 位置（复位脚 PG15），但当前固件北向 Modbus-TCP 走的是 **UART5 接外部串口服务器透传**（免网络协议栈，立即可用）。若要用板载 RJ45 直连，需移植 LwIP，并在 TCP socket 收发回调处调用 `comm_north.c` 的帧处理接口。
5. **SD 卡文件导出未接 FatFs**：SPI2 与 SD_CS（PG8）引脚已预留，但当前 SOE 存在 W25Q128 SPI Flash 中，尚未接 FatFs 文件系统导出 CSV。
6. **未做硬件在环（HIL）与标气实机联调**：所有逻辑验证均在 PC 仿真与编译层面完成。首次上板需按 `docs/Firmware_Guide.md` 第 9 节顺序做台架调试、风机箱不带负荷/带负荷传动试验、NDIR 标气标定（标气流量典型 0.5 L/min），并核对 TTS 编码参数与 ppm 英文发音效果。
7. **报警阈值合规确认**：150 ppm / 300 ppm 为参考值，正式工程投运前须按最新 MSDS、GB/T 50493、GB 12358 及电网企业标准确认定值，并在 HMI 权限管理下修改（修改会写 SOE 日志）。

---

## 9. 目录归档与 Git 管理约定

- **Git 仓库**：`https://github.com/xiaowulai-s/C4F7N_Monitor_Design.git`，主分支 `main`。
- **入库内容**：全部 Markdown 文档、图纸（DXF/PNG/SVG）、固件全部源码/启动文件/链接脚本/IDE 工程文件、测试源码、`release/` 下的预编译固件、`dist/` 下的便携 zip 包、`tools/` 下全部脚本（含 `tools/migration_archive/` 历史留档子目录——随 Git 完整归档备查，但便携 zip 包中不包含它以防用户误运行）。
- **不入库内容（见 `.gitignore`）**：`Objects/`、`build/` 等编译缓存目录，`*.o`/`*.d`/`*.crf`/`*.lst`/`*.dep` 中间文件，含 License 的 `*.htm` 构建日志，Keil 个人配置 `*.uvguix.*`/`*.uvoptx`，WorkBuddy 看图缓存 `*.miora`，Python `__pycache__/`。
- **换行符保护**：仓库根目录配有 `.gitattributes`（统一 `text eol=lf`，仅 `.bat` 用 CRLF，图片/zip/axf 标为 binary），防止 Windows `core.autocrlf=true` 把 `.ld` 链接脚本、`Makefile`、`.sh` 脚本转成 CRLF 导致跨平台构建失败，同时保证 GBK 编码源码不被破坏。
- **修改源码后的标准动作**：
  1. 用 GBK 编码修改源码（勿改代码逻辑以外的注释编码格式）；
  2. 跑 `python tools/verify_package.py` 确认 107 断言全过且无硬编码路径；
  3. 用 Keil Rebuild 生成新固件（确认 0 错 0 警），把 `hex` / `axf` / `map` 更新到 `release/`；
  4. 运行 `python tools/package_zip.py` 重新生成便携 zip；
  5. `git add -A && git commit && git -c http.proxy= -c https.proxy= push`（推送前清空 `HTTP_PROXY/HTTPS_PROXY` 环境变量）。
