#!/usr/bin/env sh
# One-click host unit test build & run on Linux / macOS / Git Bash (gcc or clang in PATH)
set -e
SCRIPT_DIR="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
FW_DIR="$(dirname "$SCRIPT_DIR")"
cd "$FW_DIR"
CC_BIN="${CC:-gcc}"
"$CC_BIN" -std=c99 -finput-charset=GBK -fexec-charset=GBK -Wall -Wextra -O2 -IApp/Inc -ITests_PC App/Src/*.c Tests_PC/mock_platform.c Tests_PC/test_suite.c -o Tests_PC/test_runner_host
./Tests_PC/test_runner_host
