/**
 * 文件名称：syscalls_min.c
 * 功能说明：GNU newlib 最小系统调用桩（仅在 GCC 编译时有效，Keil ARMCC 编译为空文件）。
 * 所属项目：电力行业全氟异丁腈（C4F7N）泄漏报警监控系统 - 主控制机固件
 * 编码说明：本文件采用 GBK (ANSI 936) 编码保存。在 Keil 中可直接编辑保存；
 *           若用 VS Code 编辑，请按 GB2312/GBK 打开并保存，切勿另存为 UTF-8。
 */
/*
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
