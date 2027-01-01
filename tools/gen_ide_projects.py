#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Generate Keil uVision5 project (.uvprojx), STM32CubeIDE (.project/.cproject) and Makefile
by scanning actual firmware source files. All paths are RELATIVE so the folder can be
moved to any drive/machine.
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FW = os.path.join(ROOT, "firmware")


def rel_files(subdir, ext):
    full = os.path.join(FW, subdir)
    return sorted([f for f in os.listdir(full) if f.endswith(ext)])


def gen_uvprojx():
    groups = [
        ("Core", ["Core\\Src\\" + f for f in rel_files("Core/Src", ".c")]),
        ("BSP", ["BSP\\Src\\" + f for f in rel_files("BSP/Src", ".c")]),
        ("App", ["App\\Src\\" + f for f in rel_files("App/Src", ".c")]),
        ("Startup", ["Startup_Keil\\startup_stm32f407xx_keil.s"]),
    ]
    g_xml = []
    for gname, files in groups:
        f_entries = []
        for fp in files:
            ftype = "2" if fp.lower().endswith(".s") else "1"
            fname = os.path.basename(fp)
            f_entries.append(
                "            <File>\n"
                "              <FileName>" + fname + "</FileName>\n"
                "              <FileType>" + ftype + "</FileType>\n"
                "              <FilePath>.\\" + fp + "</FilePath>\n"
                "            </File>"
            )
        g_xml.append(
            "        <Group>\n"
            "          <GroupName>" + gname + "</GroupName>\n"
            "          <Files>\n" + "\n".join(f_entries) + "\n          </Files>\n"
            "        </Group>"
        )

    xml = """<?xml version="1.0" encoding="UTF-8" standalone="no" ?>
<Project xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:noNamespaceSchemaLocation="project_projx.xsd">
  <SchemaVersion>2.1</SchemaVersion>
  <Header>### uVision Project, (C) Keil Software</Header>
  <Targets>
    <Target>
      <TargetName>STM32F407_C4F7N</TargetName>
      <ToolsetNumber>0x4</ToolsetNumber>
      <ToolsetName>ARM-ADS</ToolsetName>
      <pCCUsed>5060750::V5.06 update 7 (build 960)::\\ARMCC</pCCUsed>
      <uAC6>0</uAC6>
      <TargetOption>
        <TargetCommonOption>
          <Device>STM32F407ZGTx</Device>
          <Vendor>STMicroelectronics</Vendor>
          <PackID>Keil.STM32F4xx_DFP.2.17.0</PackID>
          <PackURL>https://www.keil.com/pack/</PackURL>
          <Cpu>IRAM(0x20000000,0x20000) IROM(0x8000000,0xC0000) CPUTYPE("Cortex-M4") FPU2 CLOCK(8000000) ELITTLE</Cpu>
          <OutputDirectory>.\\Objects\\</OutputDirectory>
          <OutputName>STM32F407_C4F7N</OutputName>
          <CreateExecutable>1</CreateExecutable>
          <CreateLib>0</CreateLib>
          <CreateHexFile>1</CreateHexFile>
          <DebugInformation>1</DebugInformation>
          <FlashUtilSpec></FlashUtilSpec>
          <StartupFile></StartupFile>
          <FlashDriverDll>UL2CM3(-S0 -C0 -P0 -FD20000000 -FC1000 -FN1 -FF0STM32F4xx_1024 -FS08000000 -FL100000 -FP0($$Device:STM32F407ZGTx$CMSIS\\Flash\\STM32F4xx_1024.FLM))</FlashDriverDll>
          <DeviceId>0</DeviceId>
          <RegisterFile>$$Device:STM32F407ZGTx$Drivers\\CMSIS\\Device\\ST\\STM32F4xx\\Include\\stm32f4xx.h</RegisterFile>
          <MemoryEnv></MemoryEnv>
          <Cmp></Cmp>
          <Asm></Asm>
          <Linker></Linker>
          <OHString></OHString>
          <InfinionOptionDll></InfinionOptionDll>
          <SLE66CMisc></SLE66CMisc>
          <SLE66AMisc></SLE66AMisc>
          <SLE66CMisc2></SLE66CMisc2>
          <SLE66CMisc3></SLE66CMisc3>
          <SLE66CMisc4></SLE66CMisc4>
          <SLE66AMisc2></SLE66AMisc2>
          <SLE66AMisc3></SLE66AMisc3>
          <SLE66AMisc4></SLE66AMisc4>
          <SLE66AMisc5></SLE66AMisc5>
          <SLE66CMisc5></SLE66CMisc5>
          <SLE66CMisc6></SLE66CMisc6>
          <SLE66CMisc7></SLE66CMisc7>
          <SLE66CMisc8></SLE66CMisc8>
          <SLE66CMisc9></SLE66CMisc9>
          <SLE66AMisc6></SLE66AMisc6>
          <SLE66AMisc7></SLE66AMisc7>
          <SLE66AMisc8></SLE66AMisc8>
          <SLE66AMisc9></SLE66AMisc9>
          <SLE66CMisc10></SLE66CMisc10>
          <SLE66AMisc10></SLE66AMisc10>
          <SLE66CMisc11></SLE66CMisc11>
          <SLE66AMisc11></SLE66AMisc11>
          <SLE66CMisc12></SLE66CMisc12>
          <SLE66AMisc12></SLE66AMisc12>
          <SLE66CMisc13></SLE66CMisc13>
          <SLE66AMisc13></SLE66AMisc13>
          <SLE66CMisc14></SLE66CMisc14>
          <SLE66AMisc14></SLE66AMisc14>
          <SLE66CMisc15></SLE66CMisc15>
          <SLE66AMisc15></SLE66AMisc15>
          <CallbackFilePath></CallbackFilePath>
        </TargetCommonOption>
        <CommonProperty>
          <UseCPPCompiler>0</UseCPPCompiler>
          <RVCTCodeConst>0</RVCTCodeConst>
          <RVCTZI>0</RVCTZI>
          <RVCTOtherData>0</RVCTOtherData>
          <ModuleSelection>0</ModuleSelection>
          <IncludeInBuild>1</IncludeInBuild>
          <AlwaysBuild>0</AlwaysBuild>
          <GenerateAssemblyFile>0</GenerateAssemblyFile>
          <AssembleAssemblyFile>0</AssembleAssemblyFile>
          <PublicsOnly>0</PublicsOnly>
          <StopOnExitCode>3</StopOnExitCode>
          <CustomArgument></CustomArgument>
          <IncludeLibraryModules></IncludeLibraryModules>
          <ComprImg>1</ComprImg>
        </CommonProperty>
        <DllOption>
          <SimDllName>SARMCM3.DLL</SimDllName>
          <SimDllArguments>-MPU -REMAP -CortexM4</SimDllArguments>
          <SimDlgDll>DCM.DLL</SimDlgDll>
          <SimDlgArguments>-pCM4</SimDlgArguments>
          <TargetDllName>SARMCM3.DLL</TargetDllName>
          <TargetDllArguments>-MPU -REMAP -CortexM4</TargetDllArguments>
          <TargetDlgDll>TCM.DLL</TargetDlgDll>
          <TargetDlgArguments>-pCM4</TargetDlgArguments>
        </DllOption>
        <DebugOption>
          <OPTHX>
            <HexSelection>1</HexSelection>
            <HexRangeLowAddress>0</HexRangeLowAddress>
            <HexRangeHighAddress>0</HexRangeHighAddress>
            <HexOffset>0</HexOffset>
            <Oh166RecLen>16</Oh166RecLen>
          </OPTHX>
        </DebugOption>
        <Utilities>
          <Flash1>
            <UseTargetDll>1</UseTargetDll>
            <UseExternalTool>0</UseExternalTool>
            <RunIndependent>0</RunIndependent>
            <UpdateFlashBeforeDebugging>1</UpdateFlashBeforeDebugging>
            <Capability>1</Capability>
            <DriverSelection>-1</DriverSelection>
          </Flash1>
          <bUseTDR>1</bUseTDR>
          <Flash2>BIN\\UL2CM3.DLL</Flash2>
          <Flash3>""</Flash3>
          <Flash4></Flash4>
          <pFcarmOut></pFcarmOut>
          <pFcarmGrp></pFcarmGrp>
          <pFcArmRoot></pFcArmRoot>
          <FcArmLst>0</FcArmLst>
        </Utilities>
        <TargetArmAds>
          <ArmAdsMisc>
            <GenerateListings>0</GenerateListings>
            <asHll>1</asHll>
            <asAsm>1</asAsm>
            <asMacX>1</asMacX>
            <asSyms>1</asSyms>
            <asFals>1</asFals>
            <asDbgD>1</asDbgD>
            <asForm>1</asForm>
            <asForm2>1</asForm2>
            <asForm3>1</asForm3>
            <asList>0</asList>
            <asXref>0</asXref>
            <asNexp>0</asNexp>
            <rvctLoc>0</rvctLoc>
            <CadsLoc>0</CadsLoc>
            <useUlib>1</useUlib>
            <uSurpInc>0</uSurpInc>
            <useXO>0</useXO>
            <ClangAsOpt>1</ClangAsOpt>
            <VariousControls>
              <MiscControls></MiscControls>
              <Define></Define>
              <Undefine></Undefine>
              <IncludePath></IncludePath>
            </VariousControls>
          </ArmAdsMisc>
          <Cads>
            <interw>1</interw>
            <Optim>1</Optim>
            <oTime>0</oTime>
            <SplitLS>0</SplitLS>
            <OneElfS>1</OneElfS>
            <Strict>0</Strict>
            <EnumInt>0</EnumInt>
            <PlainCh>0</PlainCh>
            <Ropi>0</Ropi>
            <Rwpi>0</Rwpi>
            <wLevel>2</wLevel>
            <uThumb>0</uThumb>
            <uSurpInc>0</uSurpInc>
            <uC99>1</uC99>
            <uGnu>0</uGnu>
            <useXO>0</useXO>
            <v6Lang>3</v6Lang>
            <v6LangP>3</v6LangP>
            <vShortEn>1</vShortEn>
            <vShortWch>1</vShortWch>
            <v6Lto>0</v6Lto>
            <v6WtE>0</v6WtE>
            <v6Rtti>0</v6Rtti>
            <VariousControls>
              <MiscControls>--gnu</MiscControls>
              <Define>STM32F407xx</Define>
              <Undefine></Undefine>
              <IncludePath>.\\Core\\Inc;.\\BSP\\Inc;.\\App\\Inc</IncludePath>
            </VariousControls>
          </Cads>
          <Aads>
            <interw>1</interw>
            <Ropi>0</Ropi>
            <Rwpi>0</Rwpi>
            <thumb>0</thumb>
            <SplitLS>0</SplitLS>
            <SwStkChk>0</SwStkChk>
            <NoWarn>0</NoWarn>
            <uSurpInc>0</uSurpInc>
            <useXO>0</useXO>
            <ClangAsOpt>1</ClangAsOpt>
            <uNoFPU>0</uNoFPU>
            <VariousControls>
              <MiscControls></MiscControls>
              <Define></Define>
              <Undefine></Undefine>
              <IncludePath></IncludePath>
            </VariousControls>
          </Aads>
          <LDads>
            <umfTarg>1</umfTarg>
            <Ropi>0</Ropi>
            <Rwpi>0</Rwpi>
            <noStLib>0</noStLib>
            <RepFail>1</RepFail>
            <useFile>0</useFile>
            <TextAddressRange>0x08000000</TextAddressRange>
            <DataAddressRange>0x20000000</DataAddressRange>
            <pXoBase></pXoBase>
            <ScatterFile>.\\STM32F407_C4F7N.sct</ScatterFile>
            <IncludeLibs></IncludeLibs>
            <IncludeLibsPath></IncludeLibsPath>
            <Misc></Misc>
            <LinkerInputFile></LinkerInputFile>
            <DisabledWarnings></DisabledWarnings>
          </LDads>
        </TargetArmAds>
      </TargetOption>
      <Groups>
""" + "\n".join(g_xml) + """
      </Groups>
    </Target>
  </Targets>
</Project>
"""
    path = os.path.join(FW, "STM32F407_C4F7N.uvprojx")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(xml)
    print("Wrote Keil project:", path)

    sct = (
        "; Scatter file for STM32F407ZGT6 (Keil ARMCC)\r\n"
        "; Flash code limited to 768 KB (sectors 0..9); sectors 10 & 11 reserved for parameter dual-backup.\r\n"
        "LR_IROM1 0x08000000 0x000C0000  {\r\n"
        "    ER_IROM1 0x08000000 0x000C0000  {\r\n"
        "        *.o (RESET, +First)\r\n"
        "        *(InRoot$$Sections)\r\n"
        "        .ANY (+RO)\r\n"
        "        .ANY (+XO)\r\n"
        "    }\r\n"
        "    RW_IRAM1 0x20000000 0x00020000  {\r\n"
        "        .ANY (+RW +ZI)\r\n"
        "    }\r\n"
        "}\r\n"
    )
    with open(os.path.join(FW, "STM32F407_C4F7N.sct"), "w", encoding="ascii", newline="") as f:
        f.write(sct)
    print("Wrote Keil scatter file: STM32F407_C4F7N.sct")


def gen_cubeide():
    project = """<?xml version="1.0" encoding="UTF-8"?>
<projectDescription>
  <name>STM32F407_C4F7N</name>
  <comment>STM32F407ZGT6 C4F7N Leakage Monitor Firmware</comment>
  <projects>
  </projects>
  <buildSpec>
    <buildCommand>
      <name>org.eclipse.cdt.managedbuilder.core.genmakebuilder</name>
      <triggers>clean,full,incremental,</triggers>
      <arguments>
      </arguments>
    </buildCommand>
    <buildCommand>
      <name>org.eclipse.cdt.managedbuilder.core.ScannerConfigBuilder</name>
      <triggers>full,incremental,</triggers>
      <arguments>
      </arguments>
    </buildCommand>
  </buildSpec>
  <natures>
    <nature>org.eclipse.cdt.core.cnature</nature>
    <nature>org.eclipse.cdt.managedbuilder.core.managedBuildNature</nature>
    <nature>org.eclipse.cdt.managedbuilder.core.ScannerConfigNature</nature>
  </natures>
</projectDescription>
"""
    with open(os.path.join(FW, ".project"), "w", encoding="utf-8", newline="\n") as f:
        f.write(project)

    cproject = """<?xml version="1.0" encoding="UTF-8" standalone="no"?>
<?fileVersion 4.0.0?><cproject storage_type_id="org.eclipse.cdt.core.XmlProjectDescriptionStorage">
  <storageModule moduleId="org.eclipse.cdt.core.settings">
    <cconfiguration id="com.st.stm32cube.ide.mcu.gnuarm.config.elf.debug">
      <storageModule buildSystemId="org.eclipse.cdt.managedbuilder.core.configurationDataProvider" id="com.st.stm32cube.ide.mcu.gnuarm.config.elf.debug" moduleId="org.eclipse.cdt.core.settings" name="Debug">
        <externalSettings/>
        <extensions>
          <extension id="org.eclipse.cdt.core.ELF" point="org.eclipse.cdt.core.BinaryParser"/>
          <extension id="org.eclipse.cdt.core.GASErrorParser" point="org.eclipse.cdt.core.ErrorParser"/>
          <extension id="org.eclipse.cdt.core.GCCErrorParser" point="org.eclipse.cdt.core.ErrorParser"/>
          <extension id="org.eclipse.cdt.core.GLDErrorParser" point="org.eclipse.cdt.core.ErrorParser"/>
        </extensions>
      </storageModule>
      <storageModule moduleId="cdtBuildSystem" version="4.0.0">
        <configuration artifactExtension="elf" artifactName="${ProjName}" buildProperties="" cleanCommand="rm -rf" description="" id="com.st.stm32cube.ide.mcu.gnuarm.config.elf.debug" name="Debug" parent="org.eclipse.cdt.build.core.emptycfg">
          <folderInfo id="com.st.stm32cube.ide.mcu.gnuarm.config.elf.debug.folder" name="/" resourcePath="">
            <toolChain id="com.st.stm32cube.ide.mcu.gnuarm.toolchain" name="MCU ARM GCC" superClass="org.eclipse.cdt.build.core.prefbase.toolchain" unusedChildren="">
              <option id="gcc.optimize.option.level" name="Optimization Level" superClass="gnu.c.compiler.option.optimization.level" value="gnu.c.optimization.level.size" valueType="enumerated"/>
              <targetPlatform archList="all" binaryParser="org.eclipse.cdt.core.ELF" id="com.st.stm32cube.ide.mcu.gnuarm.targetplatform" isAbstract="false" osList="all" superClass="org.eclipse.cdt.build.core.prefbase.targetPlatform"/>
              <builder buildPath="${workspace_loc:/STM32F407_C4F7N}/Debug" id="com.st.stm32cube.ide.mcu.gnuarm.builder" keepEnvironmentInBuildfile="false" managedBuildOn="true" name="Gnu Make Builder" parallelBuildOn="true" parallelizationNumber="optimal" superClass="org.eclipse.cdt.build.core.settings.default.builder"/>
              <tool id="gnu.c.compiler" name="GCC C Compiler" superClass="gnu.c.compiler">
                <option defaultValue="-finput-charset=GBK -fexec-charset=GBK" id="gnu.c.compiler.option.misc.other" name="Other flags" superClass="gnu.c.compiler.option.misc.other" value="-finput-charset=GBK -fexec-charset=GBK" valueType="string"/>
                <option defaultValue="gnu.c.compiler.exe.debug.none" id="gnu.c.compiler.option.debug.level" name="Debug Level" superClass="gnu.c.compiler.option.debug.level" valueType="enumerated"/>
                <option IS_BUILTIN_EMPTY="false" IS_VALUE_EMPTY="false" id="gnu.c.compiler.option.include.paths" name="Include paths (-I)" superClass="gnu.c.compiler.option.include.paths" valueType="includePath">
                  <listOptionValue builtIn="false" value="&quot;${workspace_loc:/${ProjName}/Core/Inc}&quot;"/>
                  <listOptionValue builtIn="false" value="&quot;${workspace_loc:/${ProjName}/BSP/Inc}&quot;"/>
                  <listOptionValue builtIn="false" value="&quot;${workspace_loc:/${ProjName}/App/Inc}&quot;"/>
                </option>
                <inputType id="gnu.c.compiler.input.c" name="C Source" superClass="gnu.c.compiler.input.c"/>
              </tool>
              <tool id="gnu.assembler" name="GCC Assembler" superClass="gnu.assembler">
                <inputType id="cdt.managedbuild.tool.gnu.assembler.input" name="Assembly" superClass="cdt.managedbuild.tool.gnu.assembler.input"/>
              </tool>
              <tool id="gnu.c.linker" name="GCC C Linker" superClass="gnu.c.linker">
                <option defaultValue="" id="gnu.c.linker.option.scriptfile" name="Script file (-T)" superClass="gnu.c.linker.option.scriptfile" value="STM32F407ZGTx_FLASH.ld" valueType="string"/>
                <option IS_BUILTIN_EMPTY="false" IS_VALUE_EMPTY="false" id="gnu.c.linker.option.libs" name="Libraries (-l)" superClass="gnu.c.linker.option.libs" valueType="libs"/>
              </tool>
            </toolChain>
          </folderInfo>
          <sourceEntries>
            <entry excluding="Startup_Keil|Tests_PC|docs|tools|drawings" flags="VALUE_WORKSPACE_PATH|RESOLVED" kind="sourcePath" name=""/>
          </sourceEntries>
        </configuration>
      </storageModule>
      <storageModule moduleId="org.eclipse.cdt.core.externalSettings"/>
    </cconfiguration>
  </storageModule>
  <storageModule moduleId="cdtBuildSystem" version="4.0.0">
    <project id="STM32F407_C4F7N.null.12345" name="STM32F407_C4F7N"/>
  </storageModule>
</cproject>
"""
    with open(os.path.join(FW, ".cproject"), "w", encoding="utf-8", newline="\n") as f:
        f.write(cproject)
    print("Wrote CubeIDE .project / .cproject")


def gen_makefile():
    c_srcs = []
    for sub in ("Core/Src", "BSP/Src", "App/Src"):
        for fn in rel_files(sub, ".c"):
            c_srcs.append(sub + "/" + fn)
    s_srcs = ["Startup_GCC/startup_stm32f407xx.s"]

    mk = """# GNU Arm Embedded Toolchain Makefile for STM32F407ZGT6
# Requires arm-none-eabi-gcc in PATH (bundled inside STM32CubeIDE plugins).
# Usage:
#   make            -> build build/STM32F407_C4F7N.elf / .hex / .bin
#   make clean      -> remove build outputs
# If arm-none-eabi-gcc is not in PATH, invoke with:
#   make CROSS_COMPILE="C:/ST/STM32CubeIDE_.../plugins/.../bin/arm-none-eabi-"

TARGET = STM32F407_C4F7N
BUILD_DIR = build
CROSS_COMPILE ?= arm-none-eabi-
CC = $(CROSS_COMPILE)gcc
OBJCOPY = $(CROSS_COMPILE)objcopy
SIZE = $(CROSS_COMPILE)size

C_SOURCES = \\
""" + " \\\n".join("  " + s for s in c_srcs) + """

ASM_SOURCES = Startup_GCC/startup_stm32f407xx.s

INCLUDES = -ICore/Inc -IBSP/Inc -IApp/Inc
MCU_FLAGS = -mcpu=cortex-m4 -mthumb -mfpu=fpv4-sp-d16 -mfloat-abi=hard
CFLAGS = $(MCU_FLAGS) $(INCLUDES) -DSTM32F407xx -std=c99 -finput-charset=GBK -fexec-charset=GBK -O2 -Wall -Wextra -ffunction-sections -fdata-sections -fno-common
LDFLAGS = $(MCU_FLAGS) -TSTM32F407ZGTx_FLASH.ld -Wl,--gc-sections -Wl,-Map=$(BUILD_DIR)/$(TARGET).map,--cref -lc -lm -lnosys

OBJECTS = $(patsubst %.c,$(BUILD_DIR)/%.o,$(C_SOURCES))
OBJECTS += $(patsubst %.s,$(BUILD_DIR)/%.o,$(ASM_SOURCES))

all: $(BUILD_DIR)/$(TARGET).elf $(BUILD_DIR)/$(TARGET).hex $(BUILD_DIR)/$(TARGET).bin

$(BUILD_DIR)/%.o: %.c
	@mkdir -p $(dir $@)
	$(CC) $(CFLAGS) -c $< -o $@

$(BUILD_DIR)/%.o: %.s
	@mkdir -p $(dir $@)
	$(CC) $(MCU_FLAGS) -x assembler -c $< -o $@

$(BUILD_DIR)/$(TARGET).elf: $(OBJECTS)
	$(CC) $(OBJECTS) $(LDFLAGS) -o $@

$(BUILD_DIR)/$(TARGET).hex: $(BUILD_DIR)/$(TARGET).elf
	$(OBJCOPY) -O ihex $< $@

$(BUILD_DIR)/$(TARGET).bin: $(BUILD_DIR)/$(TARGET).elf
	$(OBJCOPY) -O binary $< $@

size: $(BUILD_DIR)/$(TARGET).elf
	$(SIZE) $<

clean:
	rm -rf $(BUILD_DIR)

.PHONY: all clean size
"""
    # Note on -lc: linking newlib requires symbols like _sbrk; since code never calls malloc/stdio file IO,
    # add tiny syscall stubs in Core/Src/syscalls_min.c to guarantee link with -nostdlib or -lc.
    mk = mk.replace("-Wl,-Map=$(BUILD_DIR)/$(TARGET).map,--cref -lc -lm -lnosys",
                    "-Wl,-Map=$(BUILD_DIR)/$(TARGET).map,--cref -lnosys -lc -lm")
    with open(os.path.join(FW, "Makefile"), "w", encoding="utf-8", newline="\n") as f:
        f.write(mk)
    print("Wrote Makefile with %d C files" % len(c_srcs))


def gen_syscalls_min():
    code = """/*
 * Minimal newlib syscall stubs for bare-metal GNU linking (arm-none-eabi-gcc / STM32CubeIDE).
 * Keil ARMCC uses its own retarget model, so this whole file compiles as an empty unit under Keil.
 */
#if !defined(__CC_ARM) && !defined(__ARMCC_VERSION)

#include <sys/stat.h>
#include <sys/types.h>
#include <stddef.h>
#include <errno.h>

static char s_heap_pool[1024];
static size_t s_heap_used = 0u;

void *_sbrk(ptrdiff_t incr)
{
    if (incr < 0) return (void *)-1;
    size_t need = (size_t)incr;
    if (s_heap_used + need > sizeof(s_heap_pool)) {
        errno = ENOMEM;
        return (void *)-1;
    }
    void *p = &s_heap_pool[s_heap_used];
    s_heap_used = (s_heap_used + need + 3u) & ~(size_t)3u;
    return p;
}

int _close(int file) { (void)file; return -1; }
int _fstat(int file, struct stat *st) { (void)file; if (st) st->st_mode = S_IFCHR; return 0; }
int _isatty(int file) { (void)file; return 1; }
int _lseek(int file, int ptr, int dir) { (void)file; (void)ptr; (void)dir; return 0; }
int _read(int file, char *ptr, int len) { (void)file; (void)ptr; (void)len; return 0; }
int _write(int file, char *ptr, int len) { (void)file; (void)ptr; return len; }
int _getpid(void) { return 1; }
int _kill(int pid, int sig) { (void)pid; (void)sig; errno = EINVAL; return -1; }
void _exit(int status) { (void)status; for (;;) {} }

#endif /* !Keil ARMCC */
"""
    path = os.path.join(FW, "Core", "Src", "syscalls_min.c")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(code)
    print("Wrote syscalls_min.c")


if __name__ == "__main__":
    gen_syscalls_min()
    gen_uvprojx()
    gen_cubeide()
    gen_makefile()
