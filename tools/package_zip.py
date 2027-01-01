#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Package the whole design folder into dist/C4F7N_Monitor_Design_Package.zip
with an ASCII-only root folder name inside the archive (safe on any OS).

Rules:
- Skips local build caches (Objects, build, Listings, __pycache__), dist itself,
  one-shot migration_archive scripts, Keil UI settings and ALL .htm build logs
  (which contain local Keil License serial numbers) and .miora preview caches.
- Includes release/ prebuilt binaries (.hex/.axf/.map) and RELEASE_NOTES.md.
- Enforces pure ASCII paths inside the zip so it can be unzipped anywhere.
"""
import os
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PKG_NAME = os.path.basename(ROOT)
DIST_DIR = os.path.join(ROOT, "dist")
ZIP_PATH = os.path.join(DIST_DIR, PKG_NAME + "_Package.zip")

SKIP_DIRS = {
    "dist", "build", "Debug", "Release", "Objects", "Listings",
    "__pycache__", "migration_archive", ".git",
}
# Skip these extensions everywhere (unless in release/ whitelist below)
SKIP_EXT = {
    ".exe", ".o", ".d", ".elf", ".crf", ".dep", ".lst", ".lnp", ".bak",
    ".uvoptx", ".miora", ".htm", ".pyc",
}
RELEASE_ALLOWED_EXT = {".hex", ".axf", ".map", ".md"}


def should_skip(full, rel, fn):
    ext = os.path.splitext(fn)[1].lower()
    in_release = rel.startswith("release" + os.sep) or rel.startswith("release/")
    if in_release:
        return ext not in RELEASE_ALLOWED_EXT
    if ext in SKIP_EXT or ext in (".hex", ".axf", ".map"):
        return True
    if fn.startswith(".uvguix.") or fn.startswith(".uvgui."):
        return True
    if fn in ("Linker", ".DS_Store", "Thumbs.db"):
        return True
    return False


def main():
    files_to_add = []
    for r, dirs, files in os.walk(ROOT):
        dirs[:] = sorted([d for d in dirs if d not in SKIP_DIRS])
        for fn in sorted(files):
            full = os.path.join(r, fn)
            rel = os.path.relpath(full, ROOT)
            if should_skip(full, rel, fn):
                continue
            rel_posix = rel.replace("\\", "/")
            arc = PKG_NAME + "/" + rel_posix
            if not arc.isascii():
                raise SystemExit("Non-ASCII path found, rename to ASCII first: " + arc)
            files_to_add.append((full, arc))

    os.makedirs(DIST_DIR, exist_ok=True)
    with zipfile.ZipFile(ZIP_PATH, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for full, arc in files_to_add:
            zf.write(full, arcname=arc)

    # Sanity check: zip must not leak license-bearing htm logs or non-ASCII names
    with zipfile.ZipFile(ZIP_PATH, "r") as zf:
        names = zf.namelist()
        assert all(n.isascii() for n in names)
        assert not any(n.endswith(".htm") or "/Objects/" in n or "migration_archive" in n for n in names)
        must_have = [
            PKG_NAME + "/README.md",
            PKG_NAME + "/docs/Project_Memory.md",
            PKG_NAME + "/docs/Handover_Document.md",
            PKG_NAME + "/release/STM32F407_C4F7N.hex",
            PKG_NAME + "/release/STM32F407_C4F7N.axf",
            PKG_NAME + "/release/RELEASE_NOTES.md",
            PKG_NAME + "/firmware/STM32F407_C4F7N.uvprojx",
            PKG_NAME + "/firmware/STM32F407_C4F7N.sct",
        ]
        for m in must_have:
            assert m in names, "Missing required archive member: " + m

    size_kb = os.path.getsize(ZIP_PATH) / 1024.0
    print("Packaged %d files into: %s (%.1f KB)" % (len(files_to_add), ZIP_PATH, size_kb))
    print("Archive self-check OK: ASCII-only, no license logs/Objects, docs & release binaries included.")


if __name__ == "__main__":
    main()
