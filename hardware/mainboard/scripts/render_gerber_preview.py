#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Self-contained RS-274X Gerber preview renderer (Pillow only, no external Gerber libs).
Supports: G01 linear interpolation, D01 draw, D02 move, D03 flash, D-codes aperture select,
C/R/O apertures with optional hole, G36/G37 polygon region fill, positive polarity (dark background).
Used to visually verify exported JLCEDA Gerber manufacturing files.
"""
import json
import math
import os
import re
import sys
import zipfile
from PIL import Image, ImageDraw


def parse_gerber(text, scale_px_per_mm):
    apertures = {}
    cur_ap = None
    cx = cy = 0.0
    fmt_int, fmt_dec = 4, 5
    unit_scale = 1.0  # coordinates stored in mm; inch multiplies by 25.4
    draws = []  # ('draw', x1, y1, x2, y2, ap_params) or ('flash', x, y, ap_params) or ('region', [(x,y)...])
    in_region = False
    region_pts = []

    # Join multi-line parameter blocks and normal commands
    tokens = []
    buf = ""
    for ch in text:
        if ch == "\n" or ch == "\r":
            continue
        if ch == "%":
            if buf.strip():
                tokens.append(buf.strip())
            buf = "%"
        elif ch == "*":
            buf += "*"
            tokens.append(buf.strip())
            buf = ""
            if tokens and tokens[-1].endswith("*"):
                pass
        else:
            buf += ch
    if buf.strip():
        tokens.append(buf.strip())

    # Simpler robust tokenizer: split by '*', handle '%' blocks
    raw_cmds = []
    b = ""
    for ch in text:
        if ch == "\n" or ch == "\r":
            continue
        b += ch
        if ch == "*":
            raw_cmds.append(b)
            b = ""

    x_mult = y_mult = 0.0

    def parse_ap_params(param_str):
        # param_str inside %ADD10C,0.2* -> after 'C,'
        ap_str = param_str.rstrip("*%")
        m = re.search(r"%ADD(\d+)([A-Za-z]),?(.*)$", ap_str + "*")
        return None

    # Use regex over cleaned string for apertures first (covers all standard apertures)
    clean = re.sub(r"\s+", "", text)
    for m in re.finditer(r"%ADD(\d+)([CROP]),?([^*]*)*%", clean):
        code = int(m.group(1))
        shape = m.group(2)
        nums = [float(v) for v in m.group(3).split("X") if v != ""]
        apertures[code] = (shape, nums)

    # Parse commands sequentially on clean string split by '*'
    segs = clean.split("*")
    cur_ap = 1
    fmt_dec = 5
    scale_u = 1.0  # to mm

    def cvt(v):
        # Decimal point present -> direct mm/inch value; else integer format
        if "." in str(v):
            return float(v) * scale_u
        iv = int(v)
        return (iv / (10 ** fmt_dec)) * scale_u

    i = 0
    while i < len(segs):
        s = segs[i]
        i += 1
        if not s or s == "%":
            continue
        s = s.strip("%")
        if s.startswith("MOMM"):
            scale_u = 1.0
            continue
        if s.startswith("MOIN"):
            scale_u = 25.4
            continue
        mfs = re.search(r"FS[A-Z0-9]*?(\d)(\d)", s)
        if mfs:
            fmt_dec = int(mfs.group(2))
            continue
        if s == "G36":
            in_region = True
            region_pts = []
            continue
        if s == "G37":
            if len(region_pts) >= 2:
                draws.append(("region", region_pts[:], cur_ap))
            in_region = False
            continue
        mad = re.match(r"^D(\d+)$", s)
        if mad and int(mad.group(1)) >= 10:
            cur_ap = int(mad.group(1))
            continue

        # Coordinate operation
        mx = re.search(r"X(-?\d+(?:\.\d+)?)", s)
        my = re.search(r"Y(-?\d+(?:\.\d+)?)", s)
        md = re.search(r"D0?([123])(?!\d)", s)
        if mx or my or md:
            nx = cvt(mx.group(1)) if mx else cx
            ny = cvt(my.group(1)) if my else cy
            dcode = int(md.group(1)) if md else (3 if in_region else 1)
            # D03 / D02 / D01
            if "D03" in s:
                draws.append(("flash", nx, ny, cur_ap))
            elif "D02" in s:
                if in_region:
                    if len(region_pts) >= 2:
                        draws.append(("region", region_pts[:], cur_ap))
                    region_pts = [(nx, ny)]
                cx, cy = nx, ny
                continue
            else:
                # D01 draw (explicit or modal when X/Y given)
                if "D01" in s or (mx or my):
                    if in_region:
                        if not region_pts:
                            region_pts = [(cx, cy)]
                        region_pts.append((nx, ny))
                    else:
                        draws.append(("draw", cx, cy, nx, ny, cur_ap))
            cx, cy = nx, ny
    return draws, apertures


def render_layer(gtext, size_px, view_box_mm, layer_colors, bg=(20, 24, 30)):
    x_min, y_min, x_max, y_max = view_box_mm
    scale = (size_px[0] - 60) / (x_max - x_min)
    img = Image.new("RGB", size_px, bg)
    draw = ImageDraw.Draw(img)

    def pxy(x, y):
        return (30 + (x - x_min) * scale, size_px[1] - 30 - (y - y_min) * scale)

    ap_draws, aps = parse_gerber(gtext, scale)

    def ap_color():
        return layer_colors.get("color", (200, 40, 40))

    col = ap_color()
    for item in ap_draws:
        kind = item[0]
        if kind == "draw":
            _, x1, y1, x2, y2, apc = item
            shape, nums = aps.get(apc, ("C", [0.2]))
            w_mm = nums[0] if nums else 0.2
            px1, py1 = pxy(x1, y1)
            px2, py2 = pxy(x2, y2)
            draw.line([px1, py1, px2, py2], fill=col, width=max(1, int(round(w_mm * scale))))
            if shape == "C":
                r = max(0.5, w_mm * scale / 2)
                draw.ellipse([px2 - r, py2 - r, px2 + r, py2 + r], fill=col)
        elif kind == "flash":
            _, fx, fy, apc = item
            shape, nums = aps.get(apc, ("C", [0.5]))
            pfx, pfy = pxy(fx, fy)
            if shape == "C":
                r = (nums[0] if nums else 0.5) * scale / 2
                draw.ellipse([pfx - r, pfy - r, pfx + r, pfy + r], fill=col)
            elif shape in ("R", "O"):
                w = (nums[0] if nums else 0.5) * scale
                h = (nums[1] if len(nums) > 1 else w) * scale
                draw.rectangle([pfx - w / 2, pfy - h / 2, pfx + w / 2, pfy + h / 2], fill=col)
        elif kind == "region":
            pts = [pxy(x, y) for x, y in item[1]]
            if len(pts) >= 3:
                draw.polygon(pts, fill=col)
    return img


def find_file(names, candidates):
    for pat in candidates:
        for n in names:
            if pat.lower() in n.lower():
                return n
    return None


if __name__ == "__main__":
    mdir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "manufacturing")
    zips = [os.path.join(mdir, f) for f in os.listdir(mdir) if f.lower().endswith(".zip")]
    if not zips:
        raise SystemExit("No Gerber zip found in " + mdir)
    zpath = max(zips, key=os.path.getmtime)
    print("Rendering Gerber from:", zpath)
    z = zipfile.ZipFile(zpath)
    names = z.namelist()
    print("Zip members:", names)

    def rd(n):
        return z.read(n).decode("utf-8", errors="ignore") if n else None

    f_top = find_file(names, [".gtl", "top_layer", "toplayer"])
    f_bot = find_file(names, [".gbl", "bottom_layer", "bottomlayer"])
    f_out = find_file(names, [".gko", ".gm1", "outline", "boardoutline"])
    f_sil = find_file(names, [".gto", "top_silkscreen", "topsilkscreen"])

    t_top = rd(f_top)
    t_bot = rd(f_bot)
    # Determine view box from board outline gerber coordinates (in mm)
    bbox = None
    if rd(f_out):
        coords = re.findall(r"X(-?\d+(?:\.\d+)?)Y(-?\d+(?:\.\d+)?)", re.sub(r"\s+", "", rd(f_out)))
        xs = [int(a) / 1e5 for a, b in coords if len(a.replace("-", "")) > 4]
        ys = [int(b) / 1e5 for a, b in coords if len(b.replace("-", "")) > 4]
        if xs and ys:
            bbox = (min(xs) - 3, min(ys) - 3, max(xs) + 3, max(ys) + 3)
    if not bbox:
        bbox = (0, 0, 240, 180)

    vb_w_mm = bbox[2] - bbox[0]
    W_px = 2000
    H_px = int(W_px * (bbox[3] - bbox[1]) / vb_w_mm)

    # Render top copper (red) + outline + silkscreen
    img_top = render_layer(t_top or "%FSLAX45Y45*%MOMM*%", (W_px, H_px), bbox, {"color": (220, 50, 50)}, bg=(18, 22, 28))
    if f_out:
        im_o = render_layer(rd(f_out), (W_px, H_px), bbox, {"color": (240, 240, 240)}, bg=(0, 0, 0))
        # composite non-bg pixels (outline white)
        import PIL.ImageChops as IC
        mask = im_o.convert("L").point(lambda p: 255 if p > 0 else 0)
        img_top.paste((240, 240, 240), mask=mask)
    if f_sil:
        im_s = render_layer(rd(f_sil), (W_px, H_px), bbox, {"color": (235, 235, 180)}, bg=(0, 0, 0))
        # simpler threshold on brightness of drawn elements (silk color has bright channels)
        px_s = im_s.load()
        mask_s = Image.new("L", (W_px, H_px), 0)
        ms = mask_s.load()
        for yy in range(0, H_px):
            for xx in range(0, W_px):
                r, g, b = px_s[xx, yy]
                if r > 100 or g > 100 or b > 80:
                    ms[xx, yy] = 255
        img_top.paste((240, 235, 190), mask=mask_s)
    p1 = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "Gerber_Top_Preview.png")
    img_top.save(p1)
    print("Saved", p1)

    if t_bot is not None:
        img_bot = render_layer(t_bot, (W_px, H_px), bbox, {"color": (50, 130, 235)}, bg=(18, 22, 28))
        if f_out:
            im_o = render_layer(rd(f_out), (W_px, H_px), bbox, {"color": (240, 240, 240)}, bg=(0, 0, 0))
            mask = im_o.convert("L").point(lambda p: 255 if p > 0 else 0)
            img_bot.paste((240, 240, 240), mask=mask)
        p2 = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "Gerber_Bottom_Preview.png")
        img_bot.save(p2)
        print("Saved", p2)
