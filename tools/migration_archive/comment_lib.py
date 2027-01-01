#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Comment injection helper that NEVER alters code tokens (only inserts pure comment lines
or trailing block comments), and always writes source files in strict GBK encoding
so Keil ARMCC V5 and Keil editor display Chinese comments properly.
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FW = os.path.join(ROOT, "firmware")

WARNINGS = []


def read_any_encoding(path):
    raw = open(path, "rb").read()
    if all(b < 128 for b in raw):
        return raw.decode("ascii")
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode("gbk")


def save_strict_gbk(path, text):
    # Normalize CRLF to LF for consistency, encode strictly in GBK (no '?' replacement allowed)
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    data = text.encode("gbk")
    open(path, "wb").write(data)


def wrap_comment_block(comment):
    """Ensure any comment text is wrapped in C block comment syntax /* ... */."""
    s = comment.strip()
    if s.startswith("/*") or s.startswith("//"):
        return s
    lines = s.split("\n")
    out = ["/* " + lines[0].strip()]
    for extra in lines[1:]:
        out.append(" * " + extra.strip())
    out.append(" */") if not out[-1].endswith("*/") else None
    # Merge closing cleanly into last line
    merged = out[:-1] + [out[-1] + " */"] if len(out) > 1 else ["/* " + s + " */"]
    return "\n".join(merged)


def insert_before(lines, anchor, comment):
    """
    Insert comment block immediately above the exact line matching anchor (line.strip() == anchor).
    Inherits leading indentation of the anchor line. Skips if already inserted right above.
    """
    comment = wrap_comment_block(comment)
    for idx, line in enumerate(lines):
        if line.strip() == anchor.strip():
            indent = line[: len(line) - len(line.lstrip())]
            new_block = [indent + c for c in comment.strip().split("\n")]
            # idempotency: if the exact first comment line already sits directly above, skip
            if idx > 0 and lines[idx - 1].strip() == new_block[-1].strip():
                return lines
            lines[idx:idx] = new_block
            return lines
    WARNINGS.append("Anchor NOT found for block comment: " + anchor[:60])
    return lines


def insert_after(lines, anchor, comment):
    """Insert comment block immediately AFTER an exact matching line."""
    for idx, line in enumerate(lines):
        if line.strip() == anchor.strip():
            indent = line[: len(line) - len(line.lstrip())]
            new_block = [indent + c for c in comment.strip().split("\n")]
            if idx + 1 < len(lines) and lines[idx + 1].strip() == new_block[0].strip():
                return lines
            lines[idx + 1: idx + 1] = new_block
            return lines
    WARNINGS.append("Anchor NOT found for after-block: " + anchor[:60])
    return lines


def inline_comment(lines, anchor, comment):
    """Append /* ... */ block comment to the end of an exact matching line."""
    tag = "/* " + comment + " */"
    for idx, line in enumerate(lines):
        if line.strip() == anchor.strip():
            if tag in line:
                return lines
            # strip trailing spaces then append aligned inline comment
            base = line.rstrip()
            pad = "  " if len(base) > 48 else (" " * max(2, 50 - len(base)))
            lines[idx] = base + pad + tag
            return lines
    WARNINGS.append("Anchor NOT found for inline comment: " + anchor[:60])
    return lines


def file_header_comment(rel_path, cn_desc):
    path = os.path.join(FW, rel_path.replace("/", os.sep))
    text = read_any_encoding(path)
    lines = text.split("\n")
    hdr = (
        "/**\n"
        " * 文件名称：" + os.path.basename(path) + "\n"
        " * 功能说明：" + cn_desc + "\n"
        " * 所属项目：电力行业全氟异丁腈（C4F7N）泄漏报警监控系统 - 主控制机固件\n"
        " * 编码说明：本文件采用 GBK (ANSI 936) 编码保存。在 Keil 中可直接编辑保存；\n"
        " *           若用 VS Code 编辑，请按 GB2312/GBK 打开并保存，切勿另存为 UTF-8。\n"
        " */"
    )
    # Skip adding duplicate header
    if ("文件名称：" + os.path.basename(path)) in text:
        save_strict_gbk(path, text)
        return
    # Ensure safe chars for GBK
    for ch in set(hdr):
        if ord(ch) > 127:
            try:
                ch.encode("gbk")
            except UnicodeEncodeError:
                raise RuntimeError("Unsupported GBK char in header: " + ch)
    full = hdr + "\n" + text
    save_strict_gbk(path, full)


def apply_to_file(rel_path, before_list=None, inline_list=None, after_list=None):
    path = os.path.join(FW, rel_path.replace("/", os.sep))
    lines = read_any_encoding(path).replace("\r\n", "\n").split("\n")
    for anchor, comment in (before_list or []):
        # Check if any comment line already exists directly above to keep idempotent
        first_c = comment.strip().split("\n")[0]
        skip_it = False
        for i, ln in enumerate(lines):
            if ln.strip() == anchor.strip() and i > 0 and lines[i - 1].strip() == first_c:
                skip_it = True
                break
        if not skip_it:
            lines = insert_before(lines, anchor, comment)
    for anchor, comment in (inline_list or []):
        lines = inline_comment(lines, anchor, comment)
    for anchor, comment in (after_list or []):
        lines = insert_after(lines, anchor, comment)
    save_strict_gbk(path, "\n".join(lines))
