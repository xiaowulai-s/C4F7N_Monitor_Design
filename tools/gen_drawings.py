#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Generate A3 electrical schematics in DXF (AutoCAD R12), SVG and high-res PNG
from one shared geometric primitive model.

Coordinate convention in model: x right (mm), y DOWN (mm), A3 landscape 420x297.
DXF export flips Y (y_dxf = 297 - y). All texts use Chinese on PNG/SVG and pure
ASCII codes on DXF to guarantee zero font-encoding issues in any CAD software.
"""
import math
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "drawings")

INK = "#111111"
BLUE = "#1a3f8b"
RED = "#b02020"
GRAY = "#444444"


def is_cjk(s):
    return any(ord(ch) > 127 for ch in s)


class Drawing:
    def __init__(self, title_cn, title_en, dwg_no, sheet_no):
        self.prims = []
        self.title_cn = title_cn
        self.title_en = title_en
        self.dwg_no = dwg_no
        self.sheet_no = sheet_no

    def line(self, x1, y1, x2, y2, w=0.3, color=INK, layer="WIRE"):
        self.prims.append(("line", float(x1), float(y1), float(x2), float(y2), w, color, layer))

    def poly(self, pts, w=0.3, color=INK, layer="WIRE"):
        for i in range(len(pts) - 1):
            self.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], w, color, layer)

    def dline(self, x1, y1, x2, y2, w=0.25, dash=2.2, gap=1.4, color=GRAY):
        length = math.hypot(x2 - x1, y2 - y1)
        if length <= 1e-6:
            return
        dx = (x2 - x1) / length
        dy = (y2 - y1) / length
        pos = 0.0
        while pos < length:
            end = min(pos + dash, length)
            self.line(x1 + dx * pos, y1 + dy * pos, x1 + dx * end, y1 + dy * end, w, color, "DASH")
            pos += dash + gap

    def rect(self, x, y, w, h, lw=0.3, color=INK, dashed=False):
        if dashed:
            self.dline(x, y, x + w, y)
            self.dline(x + w, y, x + w, y + h)
            self.dline(x + w, y + h, x, y + h)
            self.dline(x, y + h, x, y)
        else:
            self.line(x, y, x + w, y, lw, color)
            self.line(x + w, y, x + w, y + h, lw, color)
            self.line(x + w, y + h, x, y + h, lw, color)
            self.line(x, y + h, x, y, lw, color)

    def circle(self, cx, cy, r, lw=0.3, color=INK, fill=False):
        self.prims.append(("circle", float(cx), float(cy), float(r), lw, color, bool(fill)))

    def node(self, x, y):
        self.circle(x, y, 0.85, lw=0.2, color=INK, fill=True)

    def text(self, x, y, s, size=3.0, anchor="c", en=None, color=INK, bold=False):
        if en is None:
            en = s if not is_cjk(s) else "C4F7N SYSTEM"
        self.prims.append(("text", float(x), float(y), str(s), float(size), anchor, str(en), color, bold))


# ---------------------------------------------------------------------------
# Electrical symbol library (horizontal branch symbols along y, vertical main
# circuit symbols along x)
# ---------------------------------------------------------------------------
def h_contact(d, cx, cy, kind="NO", top="", bot="", button=False, estop=False, highlight=False):
    xL, xR = cx - 9, cx + 9
    d.line(xL, cy, cx - 3, cy, 0.3)
    d.line(cx - 3, cy, cx + 3, cy, 0.001, INK)  # anchor placeholder not drawn (see below)
    d.prims.pop()
    d.line(cx - 3, cy - 2.5, cx - 3, cy + 2.5, 0.45)
    d.line(cx + 3, cy - 2.5, cx + 3, cy + 2.5, 0.45)
    d.line(cx + 3, cy, xR, cy, 0.3)
    if kind == "NO":
        d.line(cx - 3, cy + 1.6, cx + 2.0, cy - 1.4, 0.4)
    else:
        d.line(cx - 3, cy, cx + 3, cy, 0.45)
        d.line(cx - 0.8, cy - 2.2, cx + 0.8, cy + 2.2, 0.4)
    if button or estop:
        d.line(cx - 4.2, cy - 4.0, cx + 4.2, cy - 4.0, 0.4)
        d.line(cx, cy - 4.0, cx, cy - 2.9, 0.35)
    if estop:
        d.line(cx - 5.0, cy - 6.2, cx + 5.0, cy - 6.2, 0.8)
        d.line(cx, cy - 6.2, cx, cy - 4.0, 0.4)
    if highlight:
        d.rect(cx - 11, cy - 7.5 if not estop else cy - 9.5, 22, 17.5, lw=0.25, color=RED, dashed=True)
    if top:
        d.text(cx, cy - 5.5 if not (button or estop) else cy - (9.5 if estop else 7.8), top, size=3.0, bold=True)
    if bot:
        d.text(cx, cy + 6.2, bot, size=2.5, color=GRAY)


def h_coil(d, cx, cy, name, sub="A1-A2 / AC220V"):
    d.line(cx - 12, cy, cx - 7.5, cy, 0.3)
    d.rect(cx - 7.5, cy - 4.2, 15, 8.4, lw=0.4)
    d.text(cx, cy + 1.15, name, size=3.4, bold=True)
    d.line(cx + 7.5, cy, cx + 12, cy, 0.3)
    d.text(cx, cy + 7.5, sub, size=2.3, color=GRAY)


def h_lamp(d, cx, cy, name, sub="", color=INK):
    d.line(cx - 9, cy, cx - 4.2, cy, 0.3)
    d.circle(cx, cy, 4.2, lw=0.35)
    r = 2.8
    d.line(cx - r, cy - r, cx + r, cy + r, 0.28)
    d.line(cx - r, cy + r, cx + r, cy - r, 0.28)
    d.line(cx + 4.2, cy, cx + 9, cy, 0.3)
    if name:
        d.text(cx, cy - 5.8, name, size=3.0, bold=True)
    if sub:
        d.text(cx, cy + 7.2, sub, size=2.5, color=color)


def h_buzzer(d, cx, cy, name="HA", sub="故障蜂鸣器"):
    d.line(cx - 9, cy, cx - 4.5, cy, 0.3)
    d.circle(cx, cy, 4.5, lw=0.35)
    d.text(cx, cy + 1.15, "B", size=3.5, bold=True)
    d.line(cx + 4.5, cy, cx + 9, cy, 0.3)
    if name:
        d.text(cx, cy - 6.2, name, size=3.0, bold=True)
    if sub:
        d.text(cx, cy + 7.4, sub, size=2.5, color=GRAY)


def h_fuse(d, cx, cy, label="FU1", bot="2A"):
    d.line(cx - 9, cy, cx + 9, cy, 0.3)
    d.rect(cx - 5.5, cy - 2.4, 11, 4.8, lw=0.35)
    d.line(cx - 5.5, cy, cx + 5.5, cy, 0.3)
    d.text(cx, cy - 4.5, label, size=2.9, bold=True)
    d.text(cx, cy + 6.0, bot, size=2.4, color=GRAY)


def h_breaker(d, cx, cy, label="QF", bot=""):
    d.line(cx - 10, cy, cx - 3, cy, 0.35)
    d.line(cx - 3, cy - 2.4, cx - 3, cy + 2.4, 0.4)
    d.line(cx + 3, cy - 2.4, cx + 3, cy + 2.4, 0.4)
    d.line(cx - 3, cy + 1.5, cx + 2.5, cy - 2.2, 0.4)
    d.line(cx - 1.4, cy - 3.2, cx + 1.2, cy - 1.0, 0.32)
    d.line(cx + 3, cy, cx + 10, cy, 0.35)
    d.text(cx, cy - 5.2, label, size=3.0, bold=True)
    if bot:
        d.text(cx, cy + 6.2, bot, size=2.4, color=GRAY)


def v_contact(d, x, y, kind="NO"):
    # y is top of symbol; total height 11 mm
    d.line(x, y, x, y + 2.5, 0.3)
    d.line(x - 1.7, y + 2.5, x + 1.7, y + 2.5, 0.4)
    d.line(x - 1.7, y + 8.5, x + 1.7, y + 8.5, 0.4)
    if kind == "NO":
        d.line(x, y + 8.5, x - 2.1, y + 3.9, 0.38)
    else:
        d.line(x, y + 8.5, x, y + 2.5, 0.4)
    d.line(x, y + 8.5, x, y + 11, 0.3)


def v_breaker(d, x, y, label):
    d.line(x, y, x, y + 2, 0.35)
    d.line(x, y + 9, x - 2.3, y + 3.2, 0.38)
    d.line(x - 0.9, y + 2.6, x + 0.9, y + 4.4, 0.28)
    d.line(x + 0.9, y + 2.6, x - 0.9, y + 4.4, 0.28)
    d.line(x, y + 9, x, y + 11, 0.35)
    d.text(x + 4.5, y + 6.5, label, size=2.6, anchor="l", bold=True)


def v_heater(d, x, y, label):
    d.line(x, y, x, y + 2.5, 0.3)
    d.rect(x - 1.5, y + 2.5, 3.0, 10, lw=0.35)
    d.poly([(x - 1.5, y + 4.5), (x + 1.5, y + 6.2), (x - 1.5, y + 8.2), (x + 1.5, y + 10.0)], w=0.28)
    d.line(x, y + 12.5, x, y + 15, 0.3)
    d.text(x + 3.5, y + 8, label, size=2.4, anchor="l", color=GRAY)


def ground_sym(d, x, y):
    d.line(x, y - 4, x, y, 0.35)
    d.line(x - 4, y, x + 4, y, 0.4)
    d.line(x - 2.7, y + 1.4, x + 2.7, y + 1.4, 0.4)
    d.line(x - 1.3, y + 2.8, x + 1.3, y + 2.8, 0.4)


def draw_frame(d):
    # Outer sheet border and inner frame (A3: 420x297, binding margin 20mm)
    d.rect(3, 3, 414, 291, lw=0.25)
    d.rect(20, 10, 392, 279, lw=0.7)
    # Zone rulers
    for i in range(8):
        x = 20 + (392 / 8) * i
        xm = x + (392 / 16)
        d.text(xm, 8.5, str(i + 1), size=2.6)
        if i > 0:
            d.line(x, 3, x, 10, 0.25)
            d.line(x, 289, x, 294, 0.25)
    for j, letter in enumerate("ABCD"):
        ym = 10 + (279 / 4) * (j + 0.5)
        d.text(11.5, ym + 1, letter, size=2.8)
        if j > 0:
            d.line(3, 10 + (279 / 4) * j, 20, 10 + (279 / 4) * j, 0.25)

    # Title block (x=222..412, y=266..289)
    tx, ty, tw, th = 222, 266, 190, 23
    d.rect(tx, ty, tw, th, lw=0.5)
    d.line(tx, ty + 7, tx + tw, ty + 7, 0.3)
    d.line(tx, ty + 15, tx + tw, ty + 15, 0.3)
    d.line(tx + 118, ty, tx + 118, ty + 23, 0.3)
    d.line(tx + 152, ty + 7, tx + 152, ty + 15, 0.3)
    d.text(tx + 3, ty + 5.1, "全氟异丁腈(C4F7N)泄漏报警监控系统", size=3.4, anchor="l", en="C4F7N MONITORING SYSTEM", bold=True)
    d.text(tx + 3, ty + 12.6, d.title_cn, size=3.6, anchor="l", en=d.title_en, bold=True)
    d.text(tx + 3, ty + 20.4, "设计: WorkBuddy   校对: ____   审核: ____", size=2.6, anchor="l", en="DESIGN / CHECK / APPROVAL")
    d.text(tx + 121, ty + 5.1, "图号 Dwg No.:", size=2.4, anchor="l", en="Dwg No.")
    d.text(tx + 121, ty + 12.2, d.dwg_no, size=3.1, anchor="l", bold=True)
    d.text(tx + 155, ty + 5.1, "比例 Scale", size=2.3, anchor="l", en="Scale")
    d.text(tx + 155, ty + 12.2, "1:1 (A3)", size=2.9, anchor="l")
    d.text(tx + 121, ty + 20.4, "日期: 2027-01-01", size=2.5, anchor="l", en="Date: 2027-01-01")
    d.text(tx + 155, ty + 20.4, "第%d页/共2页" % d.sheet_no, size=2.5, anchor="l", en="Sheet %d/2" % d.sheet_no)


def build_sheet1():
    d = Drawing(
        "风机二次控制回路原理图（1# 风机组，2#～4# 相同）",
        "FAN SECONDARY CONTROL SCHEMATIC",
        "C4F7N-EL-02", 1,
    )
    draw_frame(d)
    d.text(216, 17, "风机二次控制回路原理图（1# 风机组，2#～4# 回路相同）", size=4.6, en="FAN SECONDARY CONTROL SCHEMATIC", bold=True)

    # Raw bus L (x=30), protected bus L' (x=150), neutral bus N (x=398)
    d.line(30, 26, 30, 224, 0.8, layer="BUS")
    d.text(30, 23.5, "L (AC220V)", size=2.8, en="L")
    d.line(398, 26, 398, 224, 0.8, layer="BUS")
    d.text(398, 23.5, "N (AC220V)", size=2.8, en="N")

    # Common protection branch at y=34: L -> FU1 -> SB0 -> FR1 -> L'
    y0 = 34
    d.line(30, y0, 45, y0, 0.35)
    h_fuse(d, 54, y0, "FU1", "2A")
    d.line(63, y0, 80, y0, 0.35)
    h_contact(d, 89, y0, "NC", top="SB0 急停", bot="11-12 NC", estop=True)
    d.line(98, y0, 115, y0, 0.35)
    h_contact(d, 124, y0, "NC", top="FR1 热继", bot="95-96 NC")
    d.line(133, y0, 150, y0, 0.35)
    d.line(150, y0, 150, 224, 0.7, layer="BUS")
    d.node(150, y0)
    d.text(150, 229.5, "L'", size=3.2, en="L'")
    d.text(90, 58, "公共保护后母线 L'", size=2.8, color=GRAY, en="PROTECTED BUS L'")

    # ---------------- Branch A: Manual mode (y=62, parallel y=77) ----------------
    yA = 62
    d.line(150, yA, 163, yA, 0.35)
    h_contact(d, 172, yA, "NO", top="SA (手动)", bot="13-14")
    d.line(181, yA, 194, yA, 0.35)
    h_contact(d, 203, yA, "NC", top="SB2 停止", bot="21-22 NC", button=True)
    d.line(212, yA, 220, yA, 0.35)
    # Parallel block: x=220 to x=262, y=yA (62) and y=yP (78)
    yP = 78
    d.line(220, yA, 232, yA, 0.3)
    h_contact(d, 241, yA, "NO", top="SB1 启动", bot="13-14", button=True)
    d.line(250, yA, 262, yA, 0.3)
    d.line(220, yA, 220, yP, 0.3)
    d.line(220, yP, 232, yP, 0.3)
    h_contact(d, 241, yP, "NO", top="", bot="KM1自锁 13-14")
    d.line(250, yP, 262, yP, 0.3)
    d.line(262, yA, 262, yP, 0.3)
    d.line(262, yA, 338, yA, 0.35)
    h_coil(d, 350, yA, "KM1")
    d.line(362, yA, 398, yA, 0.35)

    # ---------------- Branch B: Auto KA command (y=104) ----------------
    yB = 104
    d.line(150, yB, 163, yB, 0.35)
    h_contact(d, 172, yB, "NO", top="SA (自动)", bot="23-24")
    d.line(181, yB, 214, yB, 0.35)
    h_contact(d, 223, yB, "NO", top="KA 主控启动", bot="无源干接点 NO")
    d.line(232, yB, 278, yB, 0.35)
    # Vertical merge line x=278 from yA down to yC
    d.line(278, yA, 278, 136, 0.35, color=BLUE)
    d.node(278, yA)
    d.node(278, yB)
    d.text(283, 96, "自动支路汇合", size=2.4, anchor="l", color=BLUE, en="AUTO MERGE")

    # ---------------- Branch C: Auto Fail-safe KA_FS (y=136) ----------------
    yC = 136
    d.line(150, yC, 163, yC, 0.35)
    h_contact(d, 172, yC, "NO", top="SA (自动)", bot="33-34")
    d.line(181, yC, 214, yC, 0.35)
    h_contact(d, 223, yC, "NC", top="KA_FS 安全", bot="11-12 NC", highlight=True)
    d.line(232, yC, 278, yC, 0.35)
    d.node(278, yC)
    d.text(236, 150, "失电/断线/报警时闭合", size=2.4, anchor="l", color=RED, en="FAIL-SAFE NC")

    # ---------------- Signal lamp branches ----------------
    # D: Run lamp HR (y=162)
    yD = 162
    d.line(150, yD, 206, yD, 0.3)
    h_contact(d, 215, yD, "NO", top="KM1", bot="43-44")
    d.line(224, yD, 261, yD, 0.3)
    h_lamp(d, 270, yD, "HR", "红色运行灯", color=INK)
    d.line(279, yD, 398, yD, 0.3)
    # E: Stop lamp HG (y=182)
    yE = 182
    d.line(150, yE, 206, yE, 0.3)
    h_contact(d, 215, yE, "NC", top="KM1", bot="21-22 NC")
    d.line(224, yE, 261, yE, 0.3)
    h_lamp(d, 270, yE, "HG", "绿色停止灯", color=INK)
    d.line(279, yE, 398, yE, 0.3)
    # F: Fault lamp HY + buzzer HA (y=203 & y=216)
    yF = 203
    yF2 = 216
    d.line(150, yF, 191, yF, 0.3)
    h_contact(d, 200, yF, "NO", top="FR1 故障", bot="97-98")
    d.line(209, yF, 234, yF, 0.3)
    h_lamp(d, 244, yF, "HY", "黄色故障灯", color=INK)
    d.line(253, yF, 398, yF, 0.3)
    # buzzer parallel branch (between x=234 and x=310 on y=yF to y=yF2)
    d.line(230, yF, 230, yF2, 0.3)
    d.node(230, yF)
    d.line(230, yF2, 261, yF2, 0.3)
    h_buzzer(d, 270, yF2, "HA", "")
    d.line(279, yF2, 310, yF2, 0.3)
    d.line(310, yF2, 310, yF, 0.3)
    d.node(310, yF)

    # ---------------- Notes box (left-bottom free area x=26..145, y=94..224) ----------------
    d.rect(25, 94, 121, 129, lw=0.3, color=GRAY)
    d.text(85.5, 101.5, "技术说明 NOTES", size=3.2, bold=True, en="TECHNICAL NOTES")
    notes = [
        "1. SA为LW5D-16凸轮万能转换开关(手动/停止/自动)，",
        "   配6组独立触点：13-14手动、23-24与33-34自动、",
        "   43-44手动位反馈、53-54自动位反馈(至XT2)。",
        "2. SB1/SB2为非自锁按钮，SB0为自锁蘑菇急停钮。",
        "3. KM1自锁回路仅在SA手动支路内(汇合点左侧)，",
        "   自动回路停止命令发出后KM1不会因自锁而保持。",
        "4. KA_FS为4PDT中间继电器(MY4N-GS DC24V)，装于",
        "   风机箱内，常态由主控DO4干接点接通其DC24V线",
        "   圈电源吸合(NC断开)。报警、主控死机/断电或连",
        "   线断开时KA_FS释放，11-12闭合自动启动风机。",
        "5. KA(KA1～KA4)装于主控箱，其无源干接点引至本",
        "   箱自动启动回路(分别对应主控DO5～DO8)。",
        "6. 每台KM线圈并RC吸收器(0.1uF+100Ω/630V)。",
        "7. SB2瞬时停止仅在手动档有效；持续停止应置SA",
        "   停止档或拍急停SB0，严禁报警时人为停排风。",
    ]
    yy = 108
    for n in notes:
        d.text(28, yy, n, size=2.45, anchor="l", en="NOTE")
        yy += 4.1

    # ---------------- Dry-contact feedback box (y=232..261) ----------------
    d.rect(25, 232, 372, 29, lw=0.3, color=BLUE)
    d.text(28, 237.6, "送主控无源干接点反馈区（引至 XT2 端子排，接主控 DC24V 光耦 DI，严禁接入任何 AC220V 强电！）",
           size=2.75, anchor="l", color=BLUE, en="DRY CONTACT FEEDBACK TO MCU DI - NO AC220V")
    items = [
        (66, "KM1", "NO", "53-54", "XT2:1~2 运行(→DI11)", "RUN -> DI11"),
        (155, "FR1", "NO", "97-98*", "XT2:3~4 故障(→DI12)", "FAULT -> DI12"),
        (244, "SA", "NO", "53-54", "XT2:5~6 自动位(→DI9)", "AUTO FB -> DI9"),
        (333, "SB0", "NC", "21-22", "XT2:7~8 急停(→DI6)", "ESTOP -> DI6"),
    ]
    for cx, nm, kd, cd, lbl, enlbl in items:
        yb = 249
        d.circle(cx - 18, yb, 1.3, lw=0.3)
        d.circle(cx + 18, yb, 1.3, lw=0.3)
        d.line(cx - 16.7, yb, cx - 9, yb, 0.3)
        h_contact(d, cx, yb, kd, top=nm, bot=cd)
        d.line(cx + 9, yb, cx + 16.7, yb, 0.3)
        d.text(cx, 258.5, lbl, size=2.45, en=enlbl)

    # Extra legend notes in blank area to the left of the title block
    d.text(26, 270, "补充说明：", size=2.8, anchor="l", bold=True, en="ADDITIONAL NOTES:")
    d.text(26, 276, "① 接触器 KM 辅助触点不够用时装顶部辅助触点模块 LADN22C（2NO+2NC），分开供电/指示/反馈触点。", size=2.35, anchor="l", en="AUX CONTACTS")
    d.text(26, 281.5, "② 反馈区端子 XT2 只接无源触点两端，另一端由主控提供隔离 DC24V 电源，严禁引入 AC220V。", size=2.35, anchor="l", en="NO DRY CONTACT ONLY")
    d.text(26, 287, "③ SA自动位53-54→XT2:5~6(DI9)、手动位43-44→XT2:9~10(DI10)，两路都接才能准确判别三档。", size=2.35, anchor="l", en="SA DI9 & DI10 REQUIRED")
    return d


def draw_table(d, x, y, w, title, headers, rows, col_ws, row_h=5.4, fs=2.45):
    total_h = row_h * (2 + len(rows))
    d.rect(x, y, w, total_h, lw=0.35)
    d.text(x + w / 2, y + row_h * 0.72 + 0.6, title, size=2.8, en="TERMINAL TABLE", bold=True)
    d.line(x, y + row_h, x + w, y + row_h, 0.3)
    d.line(x, y + row_h * 2, x + w, y + row_h * 2, 0.3)
    cx = x
    for cw in col_ws[:-1]:
        cx += cw
        d.line(cx, y + row_h, cx, y + total_h, 0.25)
    for j, htext in enumerate(headers):
        cx0 = x + sum(col_ws[:j])
        d.text(cx0 + 1.8, y + row_h * 1.72, htext, size=fs, anchor="l", en="COL")
    for i, row in enumerate(rows):
        yy = y + row_h * (2 + i) + row_h * 0.72
        d.line(x, y + row_h * (3 + i), x + w, y + row_h * (3 + i), 0.2, color=GRAY)
        for j, cell in enumerate(row):
            cx0 = x + sum(col_ws[:j])
            en_cell = cell if not is_cjk(cell) else cell.encode("ascii", "ignore").decode() or "SIG"
            d.text(cx0 + 1.8, yy, cell, size=fs - 0.1, anchor="l", en=en_cell)
    return y + total_h


def build_sheet2():
    d = Drawing(
        "风机主回路、故障安全电源与端子排接线图",
        "MAIN CIRCUIT, FAIL-SAFE PSU & TERMINALS",
        "C4F7N-EL-03", 2,
    )
    draw_frame(d)
    d.text(216, 17, "风机主回路、KA_FS 故障安全电源及端子排接线图", size=4.6, en="MAIN CIRCUIT & TERMINALS", bold=True)

    # 3-phase bus bars
    bus_y = [25, 30, 35]
    names = ["L1", "L2", "L3"]
    for yy, nm in zip(bus_y, names):
        d.line(45, yy, 392, yy, 0.6)
        d.text(39, yy + 1, nm, size=3.0, bold=True)
    # Main breaker QF0 symbol on incoming left vertical riser
    d.text(48, 23, "AC380V 三相五线制（总进线经 QF0 总断路器接入，PE 接保护接地排）", size=2.6, anchor="l", en="AC380V 3P")

    xs = [58, 138, 218, 298]
    d.line(30, 132, 310, 132, 0.4)
    ground_sym(d, 30, 136)
    d.text(26, 136, "PE", size=2.6, anchor="r", bold=True)
    for idx, x0 in enumerate(xs, start=1):
        # three phase vertical lines spaced by 7mm: x0-7, x0, x0+7
        xs_ph = [x0 - 7, x0, x0 + 7]
        for xp in xs_ph:
            d.line(xp, 35, xp, 43, 0.3)
            v_breaker(d, xp, 43, "")
            d.line(xp, 54, xp, 61, 0.3)
            v_contact(d, xp, 61, "NO")
            d.line(xp, 72, xp, 79, 0.3)
            v_heater(d, xp, 79, "")
            d.line(xp, 94, xp, 107, 0.3)
        # 3-pole mechanical linkage dashed lines
        d.dline(x0 - 7, 46, x0 + 7, 46, w=0.22, dash=1.2, gap=1.0)
        d.dline(x0 - 7, 65, x0 + 7, 65, w=0.22, dash=1.2, gap=1.0)
        d.text(x0 - 13, 50, "QF%d" % idx, size=2.7, anchor="r", bold=True)
        d.text(x0 - 13, 68, "KM%d" % idx, size=2.7, anchor="r", bold=True)
        d.text(x0 - 13, 88, "FR%d" % idx, size=2.7, anchor="r", bold=True)
        # Motor M
        d.circle(x0, 117, 10, lw=0.4)
        d.text(x0, 116.5, "M", size=4.2, bold=True)
        d.text(x0, 122.8, "3~", size=2.8)
        # PE branch to motor shell
        d.line(x0 - 12, 132, x0 - 12, 122, 0.35)
        d.line(x0 - 12, 122, x0 - 6.5, 122, 0.3)
        d.node(x0 - 12, 132)
        d.text(x0, 141, "%d# 事故排风机  AC380V" % idx, size=2.7, bold=True)

    d.text(394, 23, "至各支路断路器 QF1～QF4", size=2.4, anchor="r", color=GRAY, en="TO QF1-QF4")

    # Section A (x=25..214, y=146..209): KA_FS local DC24V power & coil circuit
    d.rect(25, 146, 190, 63, lw=0.35)
    d.text(120, 152.5, "故障安全继电器 KA_FS 本地供电与线圈控制回路（核心安全回路）", size=3.0, en="KA_FS LOCAL SUPPLY", bold=True)
    d.text(29, 161, "AC220V（取自 FU1 后）", size=2.4, anchor="l", en="AC220V")
    # PSU T1: left AC L/N in, right DC +24V / 0V out
    d.line(62, 166, 76, 166, 0.3)
    d.line(62, 176, 76, 176, 0.3)
    d.text(60, 167, "L", size=2.5, anchor="r")
    d.text(60, 177, "N", size=2.5, anchor="r")
    d.rect(76, 161, 32, 20, lw=0.35)
    d.text(92, 169.5, "T1", size=3.3, bold=True)
    d.text(92, 175.5, "AC/DC", size=2.3)
    d.text(92, 185.5, "开关电源 30W", size=2.2, color=GRAY)
    d.text(110, 162.5, "+24V", size=1.9, anchor="l", color=GRAY)
    d.text(110, 180.5, "0V", size=1.9, anchor="l", color=GRAY)
    # DC output positive loop: T1 right(+24V at 166) -> XT1:1 -> DO4 dry contact -> XT1:2 -> KA_FS coil -> XT1:3(0V return) -> T1 right(0V at 176)
    d.line(108, 166, 122, 166, 0.3)
    d.circle(123, 166, 1.2, lw=0.3)
    d.text(123, 162.5, "XT1:1", size=2.3)
    d.line(124.2, 166, 134, 166, 0.3)
    d.dline(134, 157, 134, 179, dash=1.8, gap=1.2, color=RED)
    d.dline(177, 157, 177, 179, dash=1.8, gap=1.2, color=RED)
    d.line(145, 163.5, 145, 168.5, 0.4)
    d.line(157, 163.5, 157, 168.5, 0.4)
    d.line(145, 167.3, 155, 165.3, 0.4)
    d.line(134, 166, 145, 166, 0.3)
    d.line(157, 166, 185, 166, 0.3)
    d.text(155, 161, "主控 DO4 干接点", size=2.5, color=RED, bold=True, en="MCU DO4 CONTACT")
    d.text(155.5, 182.8, "外部电缆", size=2.0, anchor="c", color=RED, en="EXT CABLE")
    d.circle(185, 166, 1.2, lw=0.3)
    d.text(185, 162.5, "XT1:2", size=2.3)
    d.line(186.2, 166, 192, 166, 0.3)
    d.rect(192, 161.5, 14, 9, lw=0.4)
    d.text(199, 167.5, "KA_FS", size=2.6, bold=True)
    # Return to XT1:3 (y=176) back to T1 0V terminal (108, 176)
    d.line(206, 166, 206, 176, 0.3)
    d.line(206, 176, 108, 176, 0.3)
    d.text(165, 173.4, "箱内 0V 回路（不经外部端子）", size=2.1, color=GRAY, en="INTERNAL 0V RETURN")
    d.text(30, 195, "KA_FS 四组独立常闭(NC)触点分配：11-12→KM1，21-22→KM2，31-32→KM3，41-42→KM4", size=2.3, anchor="l", en="NC CONTACTS")
    d.text(30, 201, "型号：MY4N-GS (DC24V, 4PDT)；风机>4台时并联第二只 KA_FS 线圈(同一DO4干接点控制)。", size=2.2, anchor="l", en="MY4N-GS")
    d.text(30, 206.5, "常态 DO4 闭合 KA_FS 吸合；报警/失电/断线/松脱时 KA_FS 释放自动启动事故风机。", size=2.2, anchor="l", color=RED, en="FAIL-SAFE LOGIC")

    # Section B (x=222..412, y=146..209): RC snubber & KA wiring mapping
    d.rect(222, 146, 190, 63, lw=0.35)
    d.text(317, 152.5, "KM 线圈 RC 浪涌吸收器及 2#～4# 自动启动命令接线", size=3.0, en="RC SNUBBER & KA WIRING", bold=True)
    # KM1 coil on left with parallel R and C branch below
    d.text(228, 169, "L'", size=2.5, anchor="r", bold=True)
    d.line(230, 167, 262, 167, 0.3)
    d.rect(262, 163, 14, 8, lw=0.4)
    d.text(269, 169, "KM1", size=3.0, bold=True)
    d.line(276, 167, 306, 167, 0.3)
    # RC parallel branch y=180
    d.line(258, 167, 258, 180, 0.3)
    d.line(258, 180, 266, 180, 0.3)
    d.rect(266, 177.5, 10, 5, lw=0.35)
    d.text(271, 176, "R 100Ω", size=2.2)
    d.line(276, 180, 286, 180, 0.3)
    # capacitor symbol
    d.line(286, 176.5, 286, 183.5, 0.45)
    d.line(288.5, 176.5, 288.5, 183.5, 0.45)
    d.text(287, 174.5, "C", size=2.2)
    d.line(288.5, 180, 300, 180, 0.3)
    d.line(300, 180, 300, 167, 0.3)
    d.line(306, 167, 314, 167, 0.3)
    d.text(314, 169, "N", size=2.5, anchor="l", bold=True)
    d.text(284, 191, "R=100Ω/2W", size=2.2)
    d.text(284, 196, "C=0.1µF/630V", size=2.2)
    d.text(228, 205.5, "RC 串后并接于每只接触器 A1-A2 线圈两端，抑制断开电弧浪涌。", size=2.2, anchor="l", en="RC SNUBBER")

    for idx in range(1, 5):
        d.text(322, 161 + (idx - 1) * 5.2, "%d# 风机 <- 主控 DO%d (KA%d) 干接点" % (idx, idx + 4, idx), size=2.35, anchor="l", en="%d# FAN <- DO%d" % (idx, idx + 4))
    d.text(322, 184, "KA1~KA4 中间继电器装在主控箱内(DC24V线圈)，", size=2.2, anchor="l", color=GRAY, en="KA1-KA4 LOCATION")
    d.text(322, 189, "其常开触点经 XT3 端子排引至本箱各支路。", size=2.2, anchor="l", color=GRAY, en="DRY CONTACT VIA XT3")
    d.text(322, 196, "二次配线：BVR 1.0mm²(控制)/1.5mm²(干线)，", size=2.15, anchor="l", color=GRAY, en="WIRE SPEC")
    d.text(322, 201, "交流红/白、直流蓝，PE 黄绿双色专用线。", size=2.15, anchor="l", color=GRAY, en="WIRE COLOR")

    # Section C: Terminal tables at bottom (y=211..264)
    r_x1 = [
        ("1~2", "KA_FS 线圈电源回路", "至主控箱 DO4 干接点"),
        ("3~4", "KA_FS 回路备用", "备用"),
        ("5~6", "KA_FS 第二只扩容线圈回路", "风机>4台时并联使用"),
        ("7~8", "PE 保护接地", "接主接地排 PE"),
    ]
    draw_table(d, 25, 211, 121, "XT1 端子排（电源与安全回路）", ["端子号", "功能", "外部去向"], r_x1, [18, 49, 54], row_h=5.2, fs=2.4)

    r_x2 = [
        ("1~2", "1#运行反馈 KM1(53-54)", "至主控 DI11 (无源)"),
        ("3~4", "1#故障反馈 FR1 独立触点", "至主控 DI12 (无源)"),
        ("5~6", "1#自动位 SA(53-54)", "至主控 DI9 (无源)"),
        ("7~8", "急停反馈 SB0(NC)", "至主控 DI6 (无源)"),
        ("9~10", "1#手动位 SA(43-44)", "至主控 DI10 (无源)"),
        ("11~24", "2#~4# 对应反馈", "见符号清单对照表"),
    ]
    draw_table(d, 150, 211, 121, "XT2 端子排（弱电反馈去主控）", ["端子号", "信号来源", "外部去向"], r_x2, [18, 53, 50], row_h=5.2, fs=2.4)

    r_x3 = [
        ("1~2", "1#启动命令 KA1 干接点", "来自主控 DO5 (KA1)"),
        ("3~4", "2#启动命令 KA2 干接点", "来自主控 DO6 (KA2)"),
        ("5~6", "3#启动命令 KA3 干接点", "来自主控 DO7 (KA3)"),
        ("7~8", "4#启动命令 KA4 干接点", "来自主控 DO8 (KA4)"),
        ("9~10", "KA_FS 回路电缆屏蔽", "主控侧单端接地"),
    ]
    draw_table(d, 275, 211, 137, "XT3 端子排（主控启动命令引入）", ["端子号", "信号说明", "外部去向"], r_x3, [18, 56, 63], row_h=5.2, fs=2.4)
    return d


# ---------------------------------------------------------------------------
# Exporters: DXF R12, SVG, PNG (Pillow)
# ---------------------------------------------------------------------------
def export_dxf(d, path):
    lines = []

    def emit(*vals):
        lines.extend(str(v) for v in vals)

    emit(0, "SECTION", 2, "HEADER", 9, "$ACADVER", 1, "AC1009", 9, "$EXTMIN", 10, 0, 20, 0, 9, "$EXTMAX", 10, 420, 20, 297, 0, "ENDSEC")
    emit(0, "SECTION", 2, "TABLES")
    # LTYPE table (CONTINUOUS only is enough because dashed are pre-segmented)
    emit(0, "TABLE", 2, "LTYPE", 70, 1)
    emit(0, "LTYPE", 2, "CONTINUOUS", 70, 0, 3, "Solid line", 72, 65, 73, 0, 40, 0.0)
    emit(0, "ENDTAB")
    # LAYER table
    layers = [("0", 7), ("BORDER", 7), ("WIRE", 7), ("BUS", 5), ("SYMBOL", 7), ("TEXT", 7), ("DASH", 8), ("SAFE", 1)]
    emit(0, "TABLE", 2, "LAYER", 70, len(layers))
    for name, col in layers:
        emit(0, "LAYER", 2, name, 70, 0, 62, col, 6, "CONTINUOUS")
    emit(0, "ENDTAB")
    # STYLE table
    emit(0, "TABLE", 2, "STYLE", 70, 1)
    emit(0, "STYLE", 2, "STANDARD", 70, 0, 40, 0.0, 41, 0.85, 50, 0.0, 71, 0, 42, 2.5, 3, "txt.shx", 4, "")
    emit(0, "ENDTAB")
    emit(0, "ENDSEC")
    # BLOCKS section (required in R12 structure, can be empty of BLOCK entities)
    emit(0, "SECTION", 2, "BLOCKS", 0, "ENDSEC")
    # ENTITIES
    emit(0, "SECTION", 2, "ENTITIES")

    def map_layer(layer, color):
        if color == RED or layer == "SAFE":
            return "SAFE"
        return layer if layer in ("0", "BORDER", "WIRE", "BUS", "SYMBOL", "TEXT", "DASH") else "WIRE"

    for p in d.prims:
        if p[0] == "line":
            _, x1, y1, x2, y2, w, color, layer = p
            ly = map_layer(layer, color)
            emit(0, "LINE", 8, ly, 10, round(x1, 4), 20, round(297 - y1, 4), 30, 0,
                 11, round(x2, 4), 21, round(297 - y2, 4), 31, 0)
        elif p[0] == "circle":
            _, cx, cy, r, lw, color, fill = p
            ly = map_layer("SYMBOL", color)
            emit(0, "CIRCLE", 8, ly, 10, round(cx, 4), 20, round(297 - cy, 4), 30, 0, 40, round(r, 4))
            if fill:
                # small solid square inside to emulate dot fill in R12 without hatch
                s = r * 0.85
                emit(0, "SOLID", 8, ly,
                     10, round(cx - s, 4), 20, round(297 - (cy - s), 4), 30, 0,
                     11, round(cx + s, 4), 21, round(297 - (cy - s), 4), 31, 0,
                     12, round(cx - s, 4), 22, round(297 - (cy + s), 4), 32, 0,
                     13, round(cx + s, 4), 23, round(297 - (cy + s), 4), 33, 0)
        elif p[0] == "text":
            _, x, y, s, size, anchor, en, color, bold = p
            t = en
            ly = "TEXT"
            # R12 TEXT baseline x/y with horizontal alignment (72: 0=left, 1=center, 2=right)
            halign = 1 if anchor == "c" else (2 if anchor == "r" else 0)
            emit(0, "TEXT", 8, ly, 10, round(x, 4), 20, round(297 - y, 4), 30, 0,
                 40, round(size, 3), 1, t, 50, 0, 41, 0.9, 7, "STANDARD", 72, halign,
                 11, round(x, 4), 21, round(297 - y, 4), 31, 0)
    emit(0, "ENDSEC", 0, "EOF")
    with open(path, "w", encoding="ascii", errors="replace", newline="\n") as f:
        f.write("\n".join(lines) + "\n")


def export_svg(d, path):
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<svg xmlns="http://www.w3.org/2000/svg" width="420mm" height="297mm" viewBox="0 0 420 297">',
           '<rect x="0" y="0" width="420" height="297" fill="#ffffff"/>']
    for p in d.prims:
        if p[0] == "line":
            _, x1, y1, x2, y2, w, color, layer = p
            out.append(f'<line x1="{x1:.3f}" y1="{y1:.3f}" x2="{x2:.3f}" y2="{y2:.3f}" stroke="{color}" stroke-width="{max(w,0.22):.3f}" stroke-linecap="square"/>')
        elif p[0] == "circle":
            _, cx, cy, r, lw, color, fill = p
            fc = color if fill else "none"
            out.append(f'<circle cx="{cx:.3f}" cy="{cy:.3f}" r="{r:.3f}" fill="{fc}" stroke="{color}" stroke-width="{lw:.3f}"/>')
        elif p[0] == "text":
            _, x, y, s, size, anchor, en, color, bold = p
            ta = {"l": "start", "c": "middle", "r": "end"}.get(anchor, "middle")
            fw = ' font-weight="bold"' if bold else ""
            safe = (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))
            out.append(f'<text x="{x:.3f}" y="{y:.3f}" font-family="Microsoft YaHei, SimHei, sans-serif" font-size="{size:.2f}" text-anchor="{ta}" fill="{color}"{fw}>{safe}</text>')
    out.append("</svg>")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(out) + "\n")


def export_png(d, path):
    from PIL import Image, ImageDraw, ImageFont
    scale = 10.0  # 10 px/mm -> 4200 x 2970 px
    W, H = int(420 * scale), int(297 * scale)
    img = Image.new("RGB", (W, H), "#ffffff")
    dr = ImageDraw.Draw(img)

    font_cache = {}

    def get_font(px, bold=False):
        px = max(12, int(px))
        key = (px, bold)
        if key not in font_cache:
            candidates = [
                "C:/Windows/Fonts/msyhbd.ttc" if bold else "C:/Windows/Fonts/msyh.ttc",
                "C:/Windows/Fonts/simhei.ttf",
                "C:/Windows/Fonts/simsun.ttc",
            ]
            for c in candidates:
                if os.path.exists(c):
                    font_cache[key] = ImageFont.truetype(c, px)
                    break
            else:
                font_cache[key] = ImageFont.load_default()
        return font_cache[key]

    for p in d.prims:
        if p[0] == "line":
            _, x1, y1, x2, y2, w, color, layer = p
            width = max(2, int(round(w * scale)))
            dr.line([(x1 * scale, y1 * scale), (x2 * scale, y2 * scale)], fill=color, width=width)
        elif p[0] == "circle":
            _, cx, cy, r, lw, color, fill = p
            box = [(cx - r) * scale, (cy - r) * scale, (cx + r) * scale, (cy + r) * scale]
            if fill:
                dr.ellipse(box, fill=color)
            else:
                dr.ellipse(box, outline=color, width=max(2, int(round(lw * scale))))
        elif p[0] == "text":
            _, x, y, s, size, anchor, en, color, bold = p
            fnt = get_font(size * scale * 0.98, bold)
            anc = {"l": "ls", "c": "ms", "r": "rs"}.get(anchor, "ms")
            dr.text((x * scale, y * scale), s, font=fnt, fill=color, anchor=anc)

    # Downscale slightly for crisp anti-aliased output (3374 x 2386 ~ 285 dpi)
    img = img.resize((3360, 2376), Image.Resampling.LANCZOS)
    img.save(path, dpi=(300, 300))


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    for idx, builder in [(1, build_sheet1), (2, build_sheet2)]:
        d = builder()
        base = os.path.join(OUT_DIR, f"Fan_Control_Schematic_Sheet{idx}")
        export_dxf(d, base + ".dxf")
        export_svg(d, base + ".svg")
        export_png(d, base + ".png")
        print(f"Generated Sheet{idx}: {len(d.prims)} primitives -> dxf/svg/png")


if __name__ == "__main__":
    main()
