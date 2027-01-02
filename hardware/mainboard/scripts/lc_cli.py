#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Thin helper around JLCEDA Pro official CLI (lceda-pro.exe).
Uses ONLY official built-in CLI (no third-party connector).
Usage in Python:
  from lc_cli import invoke_js, cli_json, LC_PATH
"""
import json
import os
import subprocess

LC_PATH = os.environ.get("LCEDA_PRO_EXE", r"C:\Software\LCEDA\lceda-pro\lceda-pro.exe")


def cli_json(args, timeout=120):
    p = subprocess.run([LC_PATH] + args, capture_output=True, timeout=timeout)
    raw_out = (p.stdout or b"").decode("utf-8", errors="ignore").strip()
    idx = raw_out.find("{")
    if idx < 0:
        idx = raw_out.find("[")
    if idx < 0:
        raise RuntimeError("Official CLI produced no JSON output. rc=%s stderr=%s raw=%s" % (
            p.returncode, (p.stderr or b"").decode("utf-8", errors="ignore")[-300:], raw_out[:300]))
    env = json.loads(raw_out[idx:])
    if not env.get("ok"):
        raise RuntimeError("Official CLI envelope ok=false: " + json.dumps(env.get("error"), ensure_ascii=False)[:800])
    return env["value"]


def invoke_js(session_id, code_path_or_str, is_file=True, args_obj=None, timeout_ms=120000):
    cmd = ["invoke", "--session", str(session_id), "--timeout", str(timeout_ms)]
    if is_file:
        cmd += ["--code-file", os.path.abspath(code_path_or_str)]
    else:
        cmd += ["--code", code_path_or_str]
    if args_obj is not None:
        cmd += ["--args", json.dumps(args_obj, ensure_ascii=False)]
    val = cli_json(cmd, timeout=int(timeout_ms / 1000) + 30)
    # Official CLI returns { result: ... } or value directly depending on version; normalize
    if isinstance(val, dict) and "result" in val and len(val) <= 3:
        return val["result"]
    return val
