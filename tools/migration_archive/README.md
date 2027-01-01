# 一次性历史迁移脚本存档（禁止重复执行！）

本文件夹内的脚本记录了开发过程中**只执行一次**的自动化改造过程，仅作为历史过程留档，**不要再次运行**：

| 脚本 | 当时的作用 | 为什么不能重跑 |
|---|---|---|
| `patch_keil_and_gbk.py` | 早期把含中文的 UTF-8 源文件批量转成 GBK，并修改 `.uvprojx`、Makefile 字符集参数 | 当前源码已经是 GBK，脚本按 UTF-8 解码会报错或破坏文件；其中 `.uvprojx` 的 `useFile` 写法也是旧版（后已单独修正为 `0`） |
| `comment_lib.py` | 批量插入中文注释的辅助函数库（被下面两个脚本依赖） | 仅作为上述两个脚本的依赖保留 |
| `add_comments_part1.py` | 给 `App/` 源码批量注入中文注释 | 注释已经全部注入完毕，重跑会产生大量重复注释 |
| `add_comments_part2.py` | 给 `BSP/`、`Core/` 与测试代码批量注入中文注释 | 同上 |

此外，本目录比项目根目录深两层，原脚本内的相对路径定位（`dirname(dirname(...))`）在本目录下也不指向工程根目录，进一步避免误运行。

**日常可重复安全运行的工具脚本都在上一级 `tools/` 目录**（`gen_drawings.py`、`gen_startup.py`、`gen_ide_projects.py`、`build_keil_release.py`、`verify_package.py`、`package_zip.py`）。
