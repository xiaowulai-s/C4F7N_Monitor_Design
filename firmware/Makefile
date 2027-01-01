# GNU Arm Embedded Toolchain Makefile for STM32F407ZGT6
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

C_SOURCES = \
  Core/Src/bsp_platform.c \
  Core/Src/main.c \
  Core/Src/stm32f4xx_it.c \
  Core/Src/syscalls_min.c \
  Core/Src/system_stm32f4xx.c \
  BSP/Src/bsp_clock.c \
  BSP/Src/bsp_flash.c \
  BSP/Src/bsp_gpio.c \
  BSP/Src/bsp_periph.c \
  BSP/Src/bsp_uart.c \
  App/Src/app_controller.c \
  App/Src/app_param.c \
  App/Src/app_platform.c \
  App/Src/app_util.c \
  App/Src/comm_north.c \
  App/Src/modbus_rtu.c \
  App/Src/reg_map.c \
  App/Src/svc_alarm.c \
  App/Src/svc_event.c \
  App/Src/svc_fan.c \
  App/Src/svc_person.c \
  App/Src/svc_probe.c \
  App/Src/svc_voice.c

ASM_SOURCES = Startup_GCC/startup_stm32f407xx.s

INCLUDES = -ICore/Inc -IBSP/Inc -IApp/Inc
MCU_FLAGS = -mcpu=cortex-m4 -mthumb -mfpu=fpv4-sp-d16 -mfloat-abi=hard
CFLAGS = $(MCU_FLAGS) $(INCLUDES) -DSTM32F407xx -std=c99 -finput-charset=GBK -fexec-charset=GBK -O2 -Wall -Wextra -ffunction-sections -fdata-sections -fno-common
LDFLAGS = $(MCU_FLAGS) -TSTM32F407ZGTx_FLASH.ld -Wl,--gc-sections -Wl,-Map=$(BUILD_DIR)/$(TARGET).map,--cref -lnosys -lc -lm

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
