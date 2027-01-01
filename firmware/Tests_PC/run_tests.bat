@echo off
REM One-click host unit test build & run on Windows (MinGW gcc in PATH).
REM Keil note: all paths in this package are pure ASCII and relative for easy PC migration.
setlocal
set SCRIPT_DIR=%~dp0
pushd "%SCRIPT_DIR%.."
set OUT_EXE=Tests_PC\test_runner.exe
gcc -std=c99 -finput-charset=GBK -fexec-charset=GBK -Wall -Wextra -O2 -IApp/Inc -ITests_PC App/Src/*.c Tests_PC/mock_platform.c Tests_PC/test_suite.c -o "%OUT_EXE%"
if errorlevel 1 (
    echo [ERROR] Build failed. Please make sure MinGW gcc is in PATH.
    popd
    exit /b 1
)
"%OUT_EXE%"
set RC=%errorlevel%
popd
exit /b %RC%
