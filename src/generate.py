#!/usr/bin/env python3
"""Generate the Car & Mechanic icon pack.

Every icon is drawn here as original SVG, then rendered to 144x144 PNG
(the size Elgato requires) with rsvg-convert.

Usage:  python3 src/generate.py                       # default (graphite) pack, in the repo
        python3 src/generate.py --theme blue --out DIR  # a colour theme, elsewhere
Writes: src/svg/*.svg (default only), icons/*.png|gif, icons.json, icon.png
"""
import json
import math
import os
import shutil
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SVG_DIR = os.path.join(ROOT, "src", "svg")
PNG_DIR = os.path.join(ROOT, "icons")
SIZE = 144  # Elgato: all icons must be 144 x 144 px

# ---------------------------------------------------------------- palette
W = "#e8edf2"      # main line colour
DIM = "#4a5866"    # secondary fill
DARK = "#0d131a"   # cut-outs (matches background)
AMBER = "#f5a524"
RED = "#ef4b45"
GREEN = "#2fcf7a"
BLUE = "#3d8fef"
CYAN = "#46c3ef"
FONT = "Inter"
STROKE = 0.7      # global stroke scale: fine, technical line work
ACCENTS = {AMBER, RED, GREEN, BLUE, CYAN}


# ---------------------------------------------------------------- primitives
def _fill(fill, solid=False):
    """Large fills are rendered as a light tint so icons read as line art."""
    if fill == DIM:
        return f'fill="{W}" fill-opacity="0.07"'
    if fill in ACCENTS and not solid:
        return f'fill="{fill}" fill-opacity="0.16"'
    return f'fill="{fill}"'


def p(d, c=W, w=6, fill="none", extra="", solid=False):
    return (f'<path d="{d}" stroke="{c}" stroke-width="{w * STROKE:.2f}" {_fill(fill, solid)} '
            f'stroke-linecap="round" stroke-linejoin="round" {extra}/>')


def circle(cx, cy, r, c=W, w=6, fill="none", solid=False):
    return (f'<circle cx="{cx}" cy="{cy}" r="{r}" stroke="{c}" '
            f'stroke-width="{w * STROKE:.2f}" {_fill(fill, solid)}/>')


def dot(cx, cy, r, fill=W):
    return f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{fill}"/>'


def rect(x, y, w_, h, rx=0, c=W, w=6, fill="none", solid=False):
    return (f'<rect x="{x}" y="{y}" width="{w_}" height="{h}" rx="{rx}" '
            f'stroke="{c}" stroke-width="{w * STROKE:.2f}" {_fill(fill, solid)} '
            f'stroke-linejoin="round"/>')


CAP_HEIGHT = 0.727  # Inter cap height, in em


def text(x, y, s, size=22, fill=W, weight="600", anchor="middle"):
    """Text whose capital letters are vertically centred on y.

    The baseline is computed from the font's cap height instead of relying
    on dominant-baseline, which renderers handle inconsistently.
    """
    baseline = y + size * CAP_HEIGHT / 2
    return (f'<text x="{x}" y="{baseline:.1f}" font-family="{FONT}" font-size="{size}" '
            f'font-weight="{weight}" fill="{fill}" text-anchor="{anchor}" letter-spacing="0.5">{s}</text>')


def arrow(x1, y1, x2, y2, c=W, w=6, head=11):
    a = math.atan2(y2 - y1, x2 - x1)
    hx1 = x2 - head * math.cos(a - 0.6)
    hy1 = y2 - head * math.sin(a - 0.6)
    hx2 = x2 - head * math.cos(a + 0.6)
    hy2 = y2 - head * math.sin(a + 0.6)
    return (p(f"M{x1} {y1} L{x2} {y2}", c, w) +
            p(f"M{hx1:.1f} {hy1:.1f} L{x2} {y2} L{hx2:.1f} {hy2:.1f}", c, w))


def g(content, transform):
    return f'<g transform="{transform}">{content}</g>'


def cog(cx, cy, r, teeth=8, c=AMBER):
    pts = []
    for i in range(teeth * 2):
        ang = math.pi * i / teeth
        rr = r if i % 2 == 0 else r * 0.72
        for k in (-0.22, 0.22):
            pts.append((cx + rr * math.cos(ang + k * math.pi / teeth),
                        cy + rr * math.sin(ang + k * math.pi / teeth)))
    d = "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in pts) + " Z"
    return p(d, c, 4, fill=c) + dot(cx, cy, r * 0.32, DARK)


# ---------------------------------------------------------------- shared parts
def car_side(dx=0, dy=0, s=1.0, body=W, fill=DIM):
    """Side view of a sedan facing right, ~96 px wide around (72,78)."""
    out = (
        p("M24 94 L24 80 Q24 70 36 68 L50 66 L60 54 Q64 50 72 50 L94 50 "
          "Q100 50 104 56 L112 66 Q120 68 120 78 L120 94 Z", body, 6, fill)
        + p("M64 58 L58 66 L80 66 L80 58 Z", body, 4, DARK)
        + p("M86 58 L86 66 L106 66 L100 58 Z", body, 4, DARK)
        + circle(44, 94, 11, body, 6, DARK) + circle(100, 94, 11, body, 6, DARK)
    )
    return g(out, f"translate({dx} {dy}) translate(72 78) scale({s}) translate(-72 -78)")


def telltale(inner, c=W):
    """Dashboard warning-light frame: circle flanked by two arcs."""
    return (circle(72, 72, 30, c, 6)
            + p("M32 40 Q16 72 32 104", c, 6)
            + p("M112 40 Q128 72 112 104", c, 6) + inner)


def person_side():
    """Seated occupant facing right (head, torso, legs) + seat."""
    return (p("M28 46 L36 98 L74 98", DIM, 8)
            + dot(46, 34, 10)
            + p("M44 52 L50 84 L76 84 L82 110", W, 9))


def windscreen(fill=DIM):
    return p("M24 44 Q72 28 120 44 L108 104 Q72 96 36 104 Z", W, 6, fill)


def seat_side():
    return (rect(40, 20, 26, 16, 7, W, 5, DIM)
            + p("M42 42 L64 42 L72 92 L50 92 Z", W, 6, DIM)
            + rect(50, 88, 58, 16, 8, W, 6, DIM)
            + p("M58 112 L102 112", W, 6))


def bulb(cx=72, cy=62, c=W, fill="none"):
    return (p(f"M{cx-14} {cy+18} Q{cx-28} {cy+4} {cx-26} {cy-8} "
              f"Q{cx-22} {cy-30} {cx} {cy-30} Q{cx+22} {cy-30} {cx+26} {cy-8} "
              f"Q{cx+28} {cy+4} {cx+14} {cy+18} Z", c, 6, fill)
            + p(f"M{cx-12} {cy+28} L{cx+12} {cy+28}", c, 6)
            + p(f"M{cx-8} {cy+38} L{cx+8} {cy+38}", c, 6))


def headlamp(fill):
    return p("M72 34 L72 110 Q28 110 28 72 Q28 34 72 34 Z", W, 6, fill)


def steering_ring():
    return circle(72, 72, 44, W, 10) + circle(72, 72, 13, W, 6, DIM)


def disc():
    out = circle(66, 78, 36, W, 6, DIM) + circle(66, 78, 13, W, 5, DARK)
    for i in range(5):
        a = 2 * math.pi * i / 5 - math.pi / 2
        out += dot(66 + 23 * math.cos(a), 78 + 23 * math.sin(a), 4, DARK)
    out += p("M78 30 A50 50 0 0 1 114 66", RED, 16)
    return out


def camera():
    return (rect(22, 56, 68, 46, 9, W, 6, DIM)
            + p("M90 70 L118 56 L118 102 L90 88 Z", W, 6, DIM)
            + circle(40, 38, 12) + circle(72, 38, 12)
            + dot(40, 79, 7, RED))


def engine(c=W):
    return (p("M38 58 L52 58 L52 48 L76 48 L76 58 L92 58 L100 68 L108 68 "
              "L108 94 L100 94 L92 104 L46 104 L38 96 Z", c, 6, DIM)
            + p("M56 38 L72 38 M64 38 L64 48", c, 6)
            + p("M38 70 L26 70 M26 60 L26 90", c, 6)
            + p("M108 74 L120 66 L120 98 L108 90", c, 6))


def traction(c=AMBER):
    return (g(car_side(body=c, fill="none"), "translate(0 -18)")
            + p("M40 96 Q28 104 40 112 Q52 120 40 128", c, 6)
            + p("M104 96 Q92 104 104 112 Q116 120 104 128", c, 6))


def map_icon():
    return (p("M24 42 L54 30 L90 42 L120 30 L120 104 L90 116 L54 104 L24 116 Z",
              W, 6, DIM)
            + p("M54 30 L54 104 M90 42 L90 116", W, 5)
            + p("M72 86 Q52 64 52 52 A20 20 0 0 1 92 52 Q92 64 72 86 Z",
                AMBER, 5, AMBER)
            + dot(72, 52, 7, DARK))


def spark_plug():
    return (rect(66, 14, 12, 14, 3, W, 5, DIM)
            + rect(60, 28, 24, 36, 8, W, 6, DIM)
            + rect(54, 64, 36, 16, 3, W, 6, DIM)
            + rect(62, 80, 20, 24, 2, W, 6, DIM)
            + p("M62 88 L82 88 M62 96 L82 96", W, 3)
            + p("M72 104 L72 114 L84 114", W, 6)
            + p("M98 98 L108 108 L102 112 L116 126", AMBER, 5))


def speedo():
    out = p("M38 104 A44 44 0 1 1 106 104", W, 7)
    for i in range(7):
        a = math.radians(140 + i * 43.3)
        x1, y1 = 72 + 33 * math.cos(a), 78 + 33 * math.sin(a)
        x2, y2 = 72 + 25 * math.cos(a), 78 + 25 * math.sin(a)
        out += p(f"M{x1:.1f} {y1:.1f} L{x2:.1f} {y2:.1f}", W, 4)
    out += p("M72 78 L98 52", AMBER, 7) + dot(72, 78, 9, AMBER)
    return out


def wiper_screen():
    return (windscreen()
            + p("M50 66 A40 40 0 0 1 92 50", CYAN, 4, extra='stroke-dasharray="2 9"')
            + p("M72 100 L94 50", W, 6) + dot(72, 100, 6))


# ---------------------------------------------------------------- icon glyphs
G = {}
G["ABS"] = telltale(text(72, 73, "ABS", 21, AMBER))
G["ESP"] = telltale(text(72, 73, "ESP", 21, AMBER))
G["Brake_Warning"] = telltale(text(72, 73, "!", 38, RED))
G["Parking_Brake"] = telltale(text(72, 73, "P", 34, RED))
G["Bulb_Failure"] = (p("M28 34 Q12 72 28 110", W, 6) + p("M116 34 Q132 72 116 110", W, 6)
                     + bulb(72, 66) + text(72, 60, "!", 26, AMBER))
G["Traction_Control"] = traction()
G["Battery"] = (rect(22, 44, 100, 66, 8, W, 6, DIM)
                + rect(34, 32, 18, 12, 2, W, 5, DIM) + rect(92, 32, 18, 12, 2, W, 5, DIM)
                + p("M34 76 L52 76 M43 67 L43 85", RED, 6)
                + p("M92 76 L110 76", W, 6))
G["Jumper_Cables"] = (p("M40 52 Q34 96 60 112 Q84 124 92 100", RED, 6)
                      + p("M100 52 Q112 92 96 110", W, 6)
                      + p("M30 20 L50 20 L46 52 L34 52 Z", RED, 5, RED)
                      + p("M90 20 L110 20 L106 52 L94 52 Z", W, 5, W)
                      + p("M36 30 L44 30 M96 30 L104 30", DARK, 3))
G["Airflow_Face_Feet"] = person_side() + arrow(124, 34, 76, 34) + arrow(124, 72, 96, 104)
G["Airflow_Feet"] = person_side() + arrow(124, 64, 96, 104)
G["Airflow_Face"] = person_side() + arrow(124, 34, 72, 34)
G["Air_Recirculation"] = (car_side(dy=10)
                          + p("M54 34 A18 18 0 1 1 90 34", CYAN, 6)
                          + p("M44 26 L54 36 L62 24", CYAN, 6))
G["Fresh_Air"] = (car_side(dy=10)
                  + p("M16 28 L64 28 Q76 28 78 40 L80 56", CYAN, 6)
                  + p("M72 48 L80 58 L88 48", CYAN, 6))
G["Airbag"] = person_side() + circle(94, 50, 22, AMBER, 5, AMBER)
G["Antenna"] = (p("M72 116 L72 46", W, 6) + p("M52 118 L92 118", W, 8) + dot(72, 42, 7)
                + p("M54 26 A26 26 0 0 0 54 58 M90 26 A26 26 0 0 1 90 58", CYAN, 5)
                + p("M40 14 A44 44 0 0 0 40 70 M104 14 A44 44 0 0 1 104 70", CYAN, 5))
G["Turn_Signal_Left"] = p("M24 72 L66 34 L66 56 L120 56 L120 88 L66 88 L66 110 Z", GREEN, 6, GREEN)
G["Turn_Signal_Right"] = p("M120 72 L78 34 L78 56 L24 56 L24 88 L78 88 L78 110 Z", GREEN, 6, GREEN)
G["Child_Seat"] = (p("M40 18 Q30 18 30 28 L34 90 Q36 106 54 106 L108 106 Q116 106 116 98 L116 92 "
                     "Q116 84 108 84 L64 84 Q58 84 58 78 L56 28 Q56 18 46 18 Z", W, 6, DIM)
                   + p("M42 112 L110 112 L102 124 L50 124 Z", W, 6, DIM)
                   + dot(70, 44, 10) + p("M68 58 L72 78 L98 78 L104 96", W, 8)
                   + p("M62 60 L76 80", AMBER, 6))
G["Background"] = ""
G["Brake"] = disc()
G["Camera"] = camera()
G["Car"] = (rect(46, 18, 52, 108, 22, W, 6, RED)
            + p("M54 46 Q72 38 90 46 L86 60 L58 60 Z", W, 4, DARK)
            + p("M58 98 L86 98 L90 108 Q72 114 54 108 Z", W, 4, DARK)
            + p("M46 52 L36 50 M98 52 L108 50", W, 6))
G["Chassis"] = (p("M56 24 L56 120 M88 24 L88 120", W, 7)
                + p("M56 40 L88 40 M56 72 L88 72 M56 104 L88 104", W, 5)
                + p("M56 40 L44 40 M88 40 L100 40 M56 104 L44 104 M88 104 L100 104", W, 5)
                + rect(28, 26, 16, 28, 5, W, 5, DIM) + rect(100, 26, 16, 28, 5, W, 5, DIM)
                + rect(28, 90, 16, 28, 5, W, 5, DIM) + rect(100, 90, 16, 28, 5, W, 5, DIM))
G["Seat_Heating"] = (g(seat_side(), "translate(-14 0)")
                     + p("M94 76 Q88 66 94 56 Q100 46 94 36", AMBER, 5)
                     + p("M108 76 Q102 66 108 56 Q114 46 108 36", AMBER, 5)
                     + p("M122 76 Q116 66 122 56 Q128 46 122 36", AMBER, 5))
G["Convertible"] = (p("M20 98 L20 82 Q20 74 30 74 L114 74 Q124 74 124 84 L124 98 Z", W, 6, DIM)
                    + p("M58 74 L70 50", W, 6)
                    + p("M84 74 L84 62 Q84 56 92 56 L96 56", W, 6)
                    + circle(42, 98, 11, W, 6, DARK) + circle(102, 98, 11, W, 6, DARK))
G["Door_Front"] = (p("M28 62 L58 30 L114 30 L114 112 L28 112 Z", W, 6, DIM)
                   + p("M44 62 L64 40 L104 40 L104 62 Z", W, 4, DARK)
                   + p("M88 78 L104 78", AMBER, 6))
G["Door_Rear"] = (p("M30 30 L90 30 L116 60 L116 112 L30 112 Z", W, 6, DIM)
                  + p("M40 40 L86 40 L104 62 L40 62 Z", W, 4, DARK)
                  + p("M44 78 L60 78", AMBER, 6))
G["Engine"] = engine()
G["Exhaust"] = (rect(22, 58, 70, 40, 18, W, 6, DIM)
                + p("M36 72 L78 72 M36 84 L78 84", W, 3)
                + p("M8 78 L22 78 M92 78 L108 78 Q116 78 116 70 L116 62", W, 7)
                + circle(112, 44, 7, "#8a97a4", 5) + circle(124, 24, 10, "#8a97a4", 5))
G["Fan_1"] = "".join(
    g(p("M72 66 Q50 44 58 24 Q72 16 86 24 Q94 44 72 66 Z", W, 5, DIM), f"rotate({a} 72 72)")
    for a in (0, 90, 180, 270)) + circle(72, 72, 12, W, 5, DIM)
G["Fan_2"] = (circle(72, 72, 48, W, 6)
              + "".join(g(p("M72 72 Q62 46 76 30 Q92 44 72 72 Z", W, 5, DIM),
                          f"rotate({a} 72 72)") for a in (0, 120, 240))
              + circle(72, 72, 10, W, 5, DIM))
G["Jerrycan"] = (p("M36 40 L82 40 L108 64 L108 118 L36 118 Z", W, 6, RED)
                 + p("M82 40 L94 26 L106 36 L96 50", W, 6)
                 + p("M48 40 L48 28 L74 28 L74 40", W, 6)
                 + p("M50 66 L94 108 M94 66 L50 108", W, 5))
G["Fuel_Canister"] = (p("M42 54 L58 38 L80 38 L80 28 L94 28 L94 40 L104 50 L104 118 L42 118 Z",
                        W, 6, DIM)
                      + p("M58 38 L58 54 L42 54", W, 5)
                      + p("M73 74 Q60 90 60 98 A13 13 0 0 0 86 98 Q86 90 73 74 Z", AMBER, 4, AMBER))
G["Fuel_Nozzle"] = (
    # nozzle head
    rect(30, 36, 70, 24, 10, W, 6, DIM)
    # spout: straight out, then angled down
    + p("M100 46 L114 46 Q119 46 121 51 L127 70", W, 8)
    # grip
    + p("M38 60 L34 98 Q33 108 43 108 L52 108 Q60 108 60 100 L62 60", W, 6, DIM)
    # trigger guard and lever
    + p("M62 80 L86 80 Q94 80 94 72 L94 60", W, 6)
    + p("M68 64 L82 70", AMBER, 6)
    # hose leaving the bottom of the grip
    + p("M46 108 Q46 126 66 126 L110 126", W, 6)
    # drop
    + p("M127 80 Q121 90 121 94 A6 6 0 0 0 133 94 Q133 90 127 80 Z", AMBER, 3, AMBER))
G["Fuel_Pump"] = (rect(30, 24, 52, 92, 7, W, 6, DIM)
                  + rect(40, 34, 32, 22, 3, W, 4, GREEN)
                  + p("M22 118 L92 118", W, 7)
                  + p("M82 52 L98 52 Q106 52 106 60 L106 92 Q106 100 114 100 Q122 100 122 92 L122 44 L112 34", W, 5)
                  + dot(56, 84, 6))
G["Gearbox_Automatic"] = (rect(38, 26, 18, 92, 9, W, 6, DIM) + dot(47, 72, 12)
                          + text(92, 34, "P", 20) + text(92, 58, "R", 20)
                          + text(92, 82, "N", 20) + text(92, 106, "D", 20, AMBER))
G["Gearbox_Manual"] = (p("M40 42 L40 102 M72 42 L72 102 M104 42 L104 102 M40 72 L104 72", W, 6)
                       + text(40, 26, "1", 17) + text(72, 26, "3", 17) + text(104, 26, "5", 17)
                       + text(40, 120, "2", 17) + text(72, 120, "4", 17) + text(104, 120, "R", 17, RED)
                       + dot(72, 72, 10, AMBER))
G["Gear_Shift_Indicator"] = (circle(72, 72, 46, W, 6, DIM)
                             + p("M50 50 L50 94 M72 50 L72 94 M94 50 L94 94 M50 72 L94 72", W, 7))
G["Gear_Lever"] = (p("M48 120 L58 90 L86 90 L96 120 Z", W, 6, DIM)
                   + p("M72 90 L72 52", W, 7) + circle(72, 36, 16, W, 6, DIM))
G["Gear_Lever_Sequential"] = (rect(36, 98, 72, 20, 6, W, 6, DIM)
                              + p("M72 98 L82 46", W, 7)
                              + rect(70, 18, 26, 30, 8, W, 6, DIM)
                              + text(118, 36, "+", 22, GREEN) + text(118, 80, "−", 22, RED))
G["Timing_Belt"] = (p("M44 44 L100 100", W, 54) + p("M44 44 L100 100", DARK, 42)
                    + circle(44, 44, 14, W, 5, DIM) + circle(100, 100, 18, W, 5, DIM)
                    + dot(44, 44, 4) + dot(100, 100, 5)
                    + circle(98, 46, 9, AMBER, 5, DARK))
G["Tools"] = (p("M34 110 L94 50", W, 11) + circle(100, 44, 16, W, 0, W)
              + g(rect(94, 22, 12, 22, 0, DARK, 0, DARK, solid=True), "rotate(45 100 44)")
              + p("M40 40 L86 86", W, 6) + p("M86 86 L110 110", AMBER, 15))
G["Horn"] = (p("M24 62 L54 62 L104 32 L104 112 L54 82 L24 82 Z", W, 6, DIM)
             + p("M114 58 Q122 72 114 86", AMBER, 5))
G["Horn_2"] = (circle(38, 72, 18, W, 6, DIM)
               + p("M56 64 L80 64 L112 44 L112 100 L80 80 L56 80 Z", W, 6, DIM)
               + p("M122 60 Q128 72 122 84", AMBER, 5))
G["Key"] = (circle(46, 50, 22, W, 6, DIM) + dot(40, 44, 6, DARK)
            + p("M62 66 L114 118", W, 10) + p("M90 94 L80 104 M104 108 L96 116", W, 7))
G["Key_Fob"] = (rect(42, 30, 60, 90, 16, W, 6, DIM)
                + circle(72, 18, 9, W, 5)
                + circle(72, 56, 11, W, 4, DARK) + p("M66 56 L78 56", W, 4)
                + circle(72, 92, 11, W, 4, DARK)
                + p("M66 96 L78 96 L78 90 L66 90 Z M68 90 L68 86 Q72 82 76 86 L76 90", AMBER, 3))
G["Car_Lift"] = (car_side(dy=-26, s=0.8)
                 + p("M26 76 L118 76", W, 7)
                 + p("M42 82 L102 112 M102 82 L42 112", W, 6)
                 + p("M30 118 L114 118", W, 7)
                 + arrow(124, 70, 124, 30, AMBER, 5, 9))
G["Car_Lift_Post"] = (p("M24 20 L24 120 M120 20 L120 120 M24 20 L120 20", W, 7)
                      + p("M14 120 L34 120 M110 120 L130 120", W, 7)
                      + car_side(dy=-10, s=0.72)
                      + p("M24 86 L50 86 M94 86 L120 86", AMBER, 6)
                      + arrow(72, 120, 72, 98, AMBER, 5, 8))
G["Scissor_Jack"] = (p("M28 118 L116 118", W, 8) + p("M50 40 L94 40", W, 8)
                     + p("M72 44 L40 78 L72 112 L104 78 Z", W, 6, DIM)
                     + p("M24 78 L120 78", AMBER, 5) + dot(40, 78, 5) + dot(104, 78, 5))
G["Fog_Lights"] = (headlamp(GREEN)
                   + p("M84 44 L116 52 M84 62 L116 70 M84 80 L116 88 M84 98 L116 106", W, 5)
                   + p("M100 36 Q92 52 100 70 Q108 88 100 112", W, 4))
G["High_Beam"] = headlamp(BLUE) + p("M84 44 L118 44 M84 62 L118 62 M84 80 L118 80 M84 98 L118 98", W, 6)
G["Low_Beam"] = headlamp(GREEN) + p("M84 44 L116 56 M84 62 L116 74 M84 80 L116 92 M84 98 L116 110", W, 6)
G["Light_Bulb"] = (bulb(72, 66, W, AMBER)
                   + p("M72 16 L72 24 M30 32 L36 38 M114 32 L108 38 M18 66 L28 66 M116 66 L126 66", AMBER, 5))
G["Map"] = map_icon()
G["Oil_Pressure"] = (p("M28 70 L86 70 L120 52 L122 58 L92 94 L28 94 Z", W, 6, DIM)
                     + p("M48 70 L48 58 L64 58 L64 70 M40 58 L72 58", W, 6)
                     + p("M18 64 L28 76", W, 6)
                     + p("M118 74 Q110 86 110 92 A8 8 0 0 0 126 92 Q126 86 118 74 Z", AMBER, 3, AMBER))
G["Hood_Open"] = car_side(dy=8) + p("M96 66 L122 34", AMBER, 7)
G["Trunk_Open"] = car_side(dy=8) + p("M44 66 L20 40", AMBER, 7)
G["Spray_Gun"] = (rect(52, 16, 26, 24, 5, W, 5, RED)
                  + p("M60 40 L60 48 M70 40 L70 48", W, 5)
                  + rect(36, 48, 66, 18, 6, W, 6, DIM)
                  + p("M102 52 L116 57 L102 62", W, 5)
                  + p("M50 66 L44 112 L60 112 L66 66", W, 6, DIM)
                  + dot(124, 46, 4, AMBER) + dot(130, 58, 4, AMBER) + dot(124, 70, 4, AMBER))
G["Pedals"] = "".join(
    p(f"M{x+12} 22 L{x+12} 62", W, 6) + rect(x, 62, 24, 48, 6, W, 6, DIM)
    + p(f"M{x+6} 76 L{x+18} 76 M{x+6} 88 L{x+18} 88", W, 3)
    for x in (24, 60, 96))
G["Piston"] = (rect(40, 22, 64, 46, 8, W, 6, DIM)
               + p("M40 34 L104 34 M40 44 L104 44", W, 4)
               + p("M72 68 L72 104", W, 10) + circle(72, 110, 12, W, 6, DARK))
G["Radio"] = (rect(18, 44, 108, 58, 10, W, 6, DIM)
              + rect(46, 58, 64, 20, 3, CYAN, 4, DARK)
              + p("M54 72 L54 66 M62 72 L62 62 M70 72 L70 68 M78 72 L78 60 M86 72 L86 66 M94 72 L94 64 M102 72 L102 68", CYAN, 3)
              + circle(32, 70, 7, W, 4, DARK) + p("M50 90 L106 90", W, 4))
G["Mirror_Rearview"] = p("M72 24 L72 44", W, 7) + rect(20, 44, 104, 42, 18, W, 6, DIM) + p("M36 58 Q44 52 54 52", W, 3)
G["Mirror_Left"] = (p("M42 42 L96 42 Q110 42 108 58 L104 92 Q102 102 92 102 L38 102 Q24 102 26 86 L30 58 Q32 42 42 42 Z",
                      W, 6, DIM)
                    + p("M108 68 L122 68 L122 100", W, 7))
G["Mirror_Right"] = g(G["Mirror_Left"], "translate(144 0) scale(-1 1)")
G["Repair"] = car_side(dy=18) + p("M48 50 L92 18", AMBER, 9) + circle(96, 16, 9, AMBER, 6) + circle(46, 52, 9, AMBER, 6)
G["Service"] = car_side(dy=18) + cog(72, 30, 18)
G["Road"] = (p("M58 20 L86 20 L122 124 L22 124 Z", DIM, 4, DIM)
             + p("M58 20 L22 124 M86 20 L122 124", W, 6)
             + p("M72 26 L72 36 M72 50 L72 66 M72 82 L72 104", W, 6))
G["Racing_Seat"] = (p("M40 30 Q40 16 54 16 L90 16 Q104 16 104 30 L106 88 Q106 118 72 120 Q38 118 38 88 Z",
                      W, 6, DIM)
                    + rect(60, 26, 24, 12, 4, DARK, 0, DARK, solid=True)
                    + p("M56 44 L64 108 M88 44 L80 108", RED, 7)
                    + p("M50 92 L94 92", RED, 7) + dot(72, 92, 7, W))
G["Seat"] = seat_side()
G["Seatbelt"] = (dot(72, 30, 13)
                 + p("M40 112 L40 74 Q40 54 60 54 L84 54 Q104 54 104 74 L104 112", W, 7, DIM)
                 + p("M54 56 L98 102", RED, 8) + rect(88, 92, 18, 14, 3, W, 4, W))
G["Ice_Warning"] = "".join(
    g(p("M72 22 L72 122 M60 32 L72 44 L84 32 M60 112 L72 100 L84 112", CYAN, 6), f"rotate({a} 72 72)")
    for a in (0, 60, 120))
G["Lug_Wrench"] = (p("M72 24 L72 120 M24 72 L120 72", W, 10)
                   + circle(72, 24, 8, W, 5, DARK) + circle(24, 72, 8, W, 5, DARK)
                   + circle(120, 72, 8, W, 5, DARK) + circle(72, 120, 8, W, 5, DARK))
G["Lug_Wrench_2"] = g(G["Lug_Wrench"], "rotate(45 72 72) translate(72 72) scale(0.92) translate(-72 -72)")
G["Spark_Plug"] = spark_plug()
G["Speedometer"] = speedo()
G["Checkered_Flag"] = (p("M36 18 L36 124", W, 7)
                       + rect(40, 24, 80, 50, 0, W, 4, W)
                       + "".join(rect(40 + 16 * i, 24 + 12.5 * j, 16, 12.5, 0, DARK, 0, DARK, solid=True)
                                 for i in range(5) for j in range(4) if (i + j) % 2))
G["Steering_Wheel_1"] = steering_ring() + p("M28 72 L59 72 M85 72 L116 72 M72 85 L72 116", W, 10)
G["Steering_Wheel_2"] = (steering_ring() + p("M28 76 L60 76 M84 76 L116 76", W, 12)
                         + rect(54, 64, 36, 26, 8, W, 5, DIM))
G["Steering_Wheel_3"] = (p("M36 104 A44 44 0 1 1 108 104 Z", W, 10)
                         + p("M72 28 L72 38", AMBER, 10)
                         + p("M30 74 L50 74 M94 74 L114 74", W, 10)
                         + rect(48, 54, 48, 38, 9, W, 5, DIM)
                         + rect(57, 60, 30, 11, 2, CYAN, 3, DARK)
                         + circle(58, 82, 4, W, 3) + circle(72, 82, 4, AMBER, 3) + circle(86, 82, 4, W, 3))
G["Suspension"] = (rect(24, 40, 30, 72, 10, W, 6, DIM)
                   + p("M54 76 L84 76", W, 6)
                   + p("M96 20 L96 32 M96 92 L96 120 M84 120 L108 120", W, 6)
                   + p("M84 32 L108 40 L84 48 L108 56 L84 64 L108 72 L84 80 L108 88", AMBER, 5)
                   + rect(86, 30, 20, 6, 2, W, 4, W))
G["Shock_Absorber"] = g(
    circle(72, 18, 9, W, 5, DARK) + circle(72, 126, 9, W, 5, DARK)
    + rect(62, 76, 20, 40, 4, W, 5, DIM) + p("M72 27 L72 76", W, 5)
    + p("M58 36 L86 42 L58 48 L86 54 L58 60 L86 66 L58 72", AMBER, 5),
    "rotate(35 72 72)")
G["Coolant_Temperature"] = (p("M72 20 L72 76", W, 9) + circle(72, 84, 11, RED, 6, RED)
                            + p("M80 30 L94 30 M80 44 L94 44 M80 58 L94 58", W, 5)
                            + p("M24 106 Q36 98 48 106 Q60 114 72 106 Q84 98 96 106 Q108 114 120 106", CYAN, 5)
                            + p("M24 122 Q36 114 48 122 Q60 130 72 122 Q84 114 96 122 Q108 130 120 122", CYAN, 5))
G["Tire_Pressure"] = (p("M42 32 L34 46 Q22 72 34 98 L40 112 L104 112 L110 98 Q122 72 110 46 L102 32", AMBER, 7)
                      + p("M40 112 L46 122 M60 112 L60 122 M84 112 L84 122 M104 112 L98 122", AMBER, 6)
                      + text(72, 76, "!", 40, AMBER))
G["Hazard"] = (p("M72 22 L124 114 L20 114 Z", RED, 9)
               + p("M72 50 L102 102 L42 102 Z", W, 6))
G["Car_Wash"] = (car_side(dy=20)
                 + p("M24 18 L120 18", W, 6)
                 + "".join(p(f"M{x} 30 Q{x-6} 40 {x} 44 Q{x+6} 40 {x} 30 Z", CYAN, 3, CYAN)
                           for x in (40, 72, 104)))
G["Wheel"] = (circle(72, 72, 44, W, 6, "#222c36") + circle(72, 72, 30, W, 6, DIM)
              + "".join(g(p("M72 60 L72 44", W, 7), f"rotate({a} 72 72)") for a in (0, 72, 144, 216, 288))
              + circle(72, 72, 10, W, 5, DARK))
G["Windscreen_Wiper"] = wiper_screen()
G["Defrost_Front"] = windscreen() + "".join(
    p(f"M{x} 92 Q{x-6} 80 {x} 68 Q{x+6} 58 {x} 48", AMBER, 5) + p(f"M{x-7} 55 L{x} 46 L{x+7} 55", AMBER, 5)
    for x in (52, 72, 92))
G["Washer_Fluid"] = (windscreen()
                     + p("M60 100 L72 86 L84 100", W, 6)
                     + p("M72 86 Q50 60 40 64", CYAN, 4, extra='stroke-dasharray="2 8"')
                     + p("M72 86 Q94 60 104 64", CYAN, 4, extra='stroke-dasharray="2 8"'))
G["Wiper_Blade"] = (p("M30 116 L104 26", W, 6) + p("M44 118 L118 30", W, 9)
                    + p("M22 112 L36 122", W, 8) + dot(30, 116, 8))


# ---------------------------------------------------------------- sim racing extras
def tire_compound(c, letter):
    return (circle(72, 72, 48, W, 6, "#161c23") + circle(72, 72, 34, c, 9)
            + text(72, 72, letter, 34, c))


def flag(fill, edge=W):
    return (p("M34 18 L34 124", W, 7)
            + p("M38 26 Q60 16 80 26 Q100 36 120 26 L120 76 Q100 86 80 76 Q60 66 38 76 Z", edge, 3, fill, solid=True))


YELLOW = "#f2c94c"
G["Pit_Limiter"] = circle(72, 72, 46, RED, 12, "#f4f6f8") + text(72, 72, "PIT", 30, DARK, "700")
G["Pit_Board_Box"] = (p("M72 92 L72 124", W, 7) + rect(22, 28, 100, 64, 8, W, 6, DIM)
                      + text(72, 60, "BOX", 34, AMBER))
G["DRS"] = rect(16, 44, 112, 56, 12, GREEN, 6, GREEN) + text(72, 72, "DRS", 32, GREEN)
G["Engine_Start_Stop"] = (circle(72, 72, 48, W, 6, DIM)
                          + p("M56 46 A30 30 0 1 0 88 46", RED, 8) + p("M72 32 L72 66", RED, 8))
G["Tire_Soft"] = tire_compound(RED, "S")
G["Tire_Medium"] = tire_compound(YELLOW, "M")
G["Tire_Hard"] = tire_compound(W, "H")
G["Tire_Intermediate"] = tire_compound(GREEN, "I")
G["Tire_Wet"] = tire_compound(BLUE, "W")
G["Flag_Green"] = flag(GREEN)
G["Flag_Yellow"] = flag(YELLOW)
G["Flag_Blue"] = flag(BLUE)
G["Flag_Red"] = flag(RED)
G["Flag_White"] = flag(W)
G["Flag_Black"] = flag("#05080b", "#9aa6b2")
G["Stopwatch"] = (circle(72, 80, 40, W, 6, DIM) + rect(64, 20, 16, 12, 3, W, 5, DIM)
                  + p("M72 32 L72 40 M104 48 L112 40", W, 6)
                  + p("M72 50 L72 56 M102 80 L96 80 M72 110 L72 104 M42 80 L48 80", W, 4)
                  + p("M72 80 L72 58", AMBER, 6) + dot(72, 80, 6, AMBER))
G["Leaderboard"] = (rect(54, 46, 36, 74, 4, W, 6, DIM) + text(72, 70, "1", 26, AMBER)
                    + rect(18, 70, 36, 50, 4, W, 6, DIM) + text(36, 90, "2", 22)
                    + rect(90, 84, 36, 36, 4, W, 6, DIM) + text(108, 101, "3", 22))
G["Microphone"] = (rect(54, 18, 36, 60, 18, W, 6, DIM)
                   + p("M64 38 L80 38 M64 50 L80 50", W, 3)
                   + p("M40 62 Q40 96 72 96 Q104 96 104 62", W, 6)
                   + p("M72 96 L72 116 M52 118 L92 118", W, 6))
G["Rear_Fog_Light"] = g(headlamp(AMBER)
                        + p("M84 44 L118 44 M84 62 L118 62 M84 80 L118 80 M84 98 L118 98", W, 5)
                        + p("M101 34 Q93 52 101 70 Q109 88 101 108", W, 4),
                        "translate(144 0) scale(-1 1)")
G["Rear_Defrost"] = rect(20, 34, 104, 74, 10, W, 6, DIM) + "".join(
    p(f"M{x} 96 Q{x-6} 84 {x} 72 Q{x+6} 62 {x} 52", AMBER, 5) + p(f"M{x-7} 59 L{x} 50 L{x+7} 59", AMBER, 5)
    for x in (50, 72, 94))
G["Cruise_Control"] = (p("M36 100 A44 44 0 1 1 108 100", W, 7)
                       + p("M72 78 L94 52", AMBER, 7) + dot(72, 78, 8, AMBER)
                       + p("M52 112 Q72 124 92 112", GREEN, 6) + p("M84 104 L93 112 L83 120", GREEN, 6))
G["Hybrid_ERS"] = (rect(20, 40, 96, 64, 9, W, 6, DIM) + rect(116, 58, 10, 28, 3, W, 4, W)
                   + p("M76 46 L52 76 L70 76 L62 98 L90 64 L72 64 Z", GREEN, 4, GREEN))
G["Replay"] = (p("M104 56 A36 36 0 1 0 106 88", W, 8)
               + p("M92 38 L106 58 L84 62 Z", W, 4, W)
               + p("M62 54 L90 72 L62 90 Z", AMBER, 4, AMBER))
G["Telemetry"] = (p("M24 24 L24 118 L122 118", W, 6)
                  + p("M34 98 L54 66 L72 82 L94 40 L116 58", CYAN, 6)
                  + p("M34 108 L58 96 L80 102 L116 84", AMBER, 4))
G["Weather_Rain"] = (p("M40 76 Q22 76 22 60 Q22 44 40 44 Q46 24 70 26 Q92 26 98 44 "
                       "Q122 44 122 62 Q122 76 104 76 Z", W, 6, DIM)
                     + p("M44 90 L36 108 M72 90 L64 108 M100 90 L92 108 M58 112 L54 122 M86 112 L82 122", CYAN, 6))
G["Helmet"] = (p("M28 90 Q24 44 66 30 Q106 22 118 62 L120 90 Q120 102 108 102 L40 102 Q28 102 28 90 Z", W, 6, DIM)
               + p("M70 54 Q94 48 118 58 L120 76 L74 76 Q64 76 70 54 Z", W, 4, CYAN)
               + p("M36 88 L104 88", AMBER, 6))

G["Side_Lights"] = g("".join(g(
    p("M52 50 L52 94 Q72 94 72 72 Q72 50 52 50 Z", W, 6, GREEN)
    + p("M40 56 L22 49 M40 72 L18 72 M40 88 L22 95", W, 5), t)
    for t in ("translate(-4 0)", "translate(148 0) scale(-1 1)")),
    "translate(72 72) scale(1.35) translate(-72 -72)")


# ---------------------------------------------------------------- race set
def key_frame(inner):
    """Rounded key outline used by the MFD navigation icons."""
    return rect(26, 26, 92, 92, 18, W, 6, DIM) + inner


def screen(label, extra=""):
    return (rect(16, 30, 112, 76, 10, W, 6, DIM) + p("M56 118 L88 118 M72 106 L72 118", W, 6)
            + extra + text(72, 68, label, 22, AMBER))


def car_top(tires=(), dmg=False):
    """Top view outline; tires = subset of FL, FR, RL, RR to highlight."""
    out = (rect(50, 20, 44, 104, 18, W, 6, DIM)
           + p("M56 46 Q72 40 88 46 L85 58 L59 58 Z", W, 4)
           + p("M59 96 L85 96 L88 106 Q72 110 56 106 Z", W, 4))
    pos = {"FL": (34, 30), "FR": (96, 30), "RL": (34, 88), "RR": (96, 88)}
    for k, (x, y) in pos.items():
        hot = k in tires
        out += rect(x, y, 14, 26, 5, AMBER if hot else W, 6 if hot else 5, AMBER if hot else DIM)
    if dmg:
        out += p("M60 22 L66 32 L62 38 L70 46", AMBER, 5) + p("M86 24 L80 32 L84 38", AMBER, 5)
    return out


def eye(dx=0, dy=0):
    return g(p("M24 72 Q72 28 120 72 Q72 116 24 72 Z", W, 6, DIM)
             + circle(72, 72, 15, W, 6) + dot(72, 72, 6), f"translate({dx} {dy})")


def bubble(label, size=20):
    return (p("M28 28 L116 28 Q128 28 128 40 L128 86 Q128 98 116 98 L64 98 L42 118 L46 98 "
              "L28 98 Q16 98 16 86 L16 40 Q16 28 28 28 Z", W, 6, DIM)
            + text(72, 63, label, size, W))


def cam_small(x, y, s=0.5, c=W):
    return g(camera(), f"translate({x} {y}) scale({s})")


G["MFD_Up"] = key_frame(p("M50 82 L72 58 L94 82", W, 8))
G["MFD_Down"] = key_frame(p("M50 62 L72 86 L94 62", W, 8))
G["MFD_Left"] = key_frame(p("M82 50 L58 72 L82 94", W, 8))
G["MFD_Right"] = key_frame(p("M62 50 L86 72 L62 94", W, 8))
G["MFD_Enter"] = key_frame(text(72, 72, "OK", 30, AMBER))
G["MFD_Back"] = key_frame(p("M92 90 L92 72 Q92 60 80 60 L52 60", W, 7) + p("M64 48 L52 60 L64 72", W, 7))
G["MFD_Pit"] = screen("PIT")
G["MFD_Strategy"] = screen("STRAT")
G["MFD_Electronics"] = screen("ELEC")
G["Tires_Change_All"] = car_top(("FL", "FR", "RL", "RR"))
G["Tires_Change_Front"] = car_top(("FL", "FR"))
G["Tires_Change_Rear"] = car_top(("RL", "RR"))
G["Tires_Change_Left"] = car_top(("FL", "RL"))
G["Tires_Change_Right"] = car_top(("FR", "RR"))
G["Repair_Bodywork"] = car_top(dmg=True)
G["Repair_Suspension"] = (g(G["Shock_Absorber"], "translate(-14 0)")
                          + p("M92 104 L116 80", AMBER, 8) + circle(118, 76, 8, AMBER, 6))
G["Driver_Swap"] = (g(G["Helmet"], "translate(72 66) scale(0.62) translate(-72 -72)")
                    + p("M30 104 A48 48 0 0 0 112 104", AMBER, 6) + p("M102 96 L112 105 L100 112", AMBER, 6)
                    + p("M112 36 A48 48 0 0 0 30 36", AMBER, 6) + p("M40 44 L30 35 L42 28", AMBER, 6))
G["Camera_Cockpit"] = (p("M18 40 Q72 26 126 40 L118 92 L26 92 Z", W, 5, DIM)
                       + p("M34 120 A40 40 0 0 1 110 120", W, 8)
                       + p("M54 112 L90 112", W, 6))
G["Camera_Bonnet"] = car_side(dy=18) + cam_small(78, 10, 0.4, W) + p("M98 40 L106 52", AMBER, 4)
G["Camera_Chase"] = (car_side(dx=12, dy=20, s=0.8) + cam_small(4, 18, 0.42)
                     + p("M50 42 L70 62", AMBER, 4, extra='stroke-dasharray="3 6"'))
G["Camera_TV"] = (g(camera(), "translate(14 -6) scale(0.8)")
                  + p("M60 80 L40 124 M60 80 L60 124 M60 80 L80 124", W, 5))
G["Camera_Next"] = (g(camera(), "translate(10 4) scale(0.72)")
                    + p("M84 112 A26 26 0 1 0 120 88", AMBER, 6) + p("M110 82 L121 89 L126 77", AMBER, 6))
G["Look_Left"] = eye(dy=-12) + arrow(104, 112, 40, 112, AMBER, 7, 14)
G["Look_Right"] = eye(dy=-12) + arrow(40, 112, 104, 112, AMBER, 7, 14)
G["Look_Back"] = (eye(dy=-14) + p("M48 104 Q48 122 72 122 Q96 122 96 104", AMBER, 7)
                  + p("M86 112 L96 102 L106 112", AMBER, 7))
G["HUD_Toggle"] = (p("M20 44 L20 28 L36 28 M108 28 L124 28 L124 44 M124 100 L124 116 L108 116 M36 116 L20 116 L20 100", W, 6)
                   + text(72, 72, "HUD", 30, CYAN))
G["FFB"] = (g(G["Steering_Wheel_1"], "translate(72 72) scale(0.7) translate(-72 -72)")
            + p("M14 52 Q6 72 14 92 M26 58 Q20 72 26 86", AMBER, 5)
            + p("M130 52 Q138 72 130 92 M118 58 Q124 72 118 86", AMBER, 5))
G["Engine_Map"] = (rect(22, 34, 100, 76, 10, W, 6, DIM)
                   + p("M38 34 L38 24 M60 34 L60 24 M84 34 L84 24 M106 34 L106 24 "
                       "M38 110 L38 120 M60 110 L60 120 M84 110 L84 120 M106 110 L106 120", W, 5)
                   + text(72, 72, "MAP", 28, AMBER))
G["Chat_Thanks"] = bubble("THANKS", 19)
G["Chat_Sorry"] = bubble("SORRY", 21)
G["Chat_Go_Ahead"] = bubble("GO", 30)
G["Chat_Pass_Left"] = bubble("") + arrow(100, 63, 42, 63, AMBER, 8, 16)
G["Chat_Pass_Right"] = bubble("") + arrow(44, 63, 102, 63, AMBER, 8, 16)
G["Push_To_Pass"] = (circle(72, 72, 46, AMBER, 6, AMBER) + text(72, 66, "P2P", 28, AMBER)
                     + p("M56 96 L72 86 L88 96", AMBER, 5))
G["Headlight_Flash"] = (headlamp(BLUE) + p("M84 52 L104 52 M84 72 L114 72 M84 92 L104 92", W, 6)
                        + p("M114 38 L122 30 M118 52 L128 50 M114 106 L122 114 M118 92 L128 94", AMBER, 4))
G["Pause"] = circle(72, 72, 46, W, 6, DIM) + p("M60 52 L60 92 M84 52 L84 92", W, 10)
G["Escape"] = (rect(22, 32, 100, 80, 14, W, 6, DIM) + rect(22, 32, 100, 70, 14, W, 0, DIM)
               + text(72, 68, "ESC", 30))

# ---------------------------------------------------------------- blanks & switches
G["Blank_Frame"] = rect(10, 10, 124, 124, 18, W, 3, DIM)
G["Blank_Header"] = (rect(10, 10, 124, 124, 18, W, 3, DIM)
                     + p("M10 46 L134 46", W, 3) + rect(10, 10, 124, 36, 18, W, 0, DIM))
G["Blank_Button"] = circle(72, 72, 50, W, 4, "#11171e") + circle(72, 72, 40, W, 3, DIM)
G["Blank_Button_Red"] = circle(72, 72, 50, W, 4, "#11171e") + circle(72, 72, 40, RED, 4, RED)
G["Blank_Button_Green"] = circle(72, 72, 50, W, 4, "#11171e") + circle(72, 72, 40, GREEN, 4, GREEN)


def toggle(on):
    lever = "M72 76 L72 30" if on else "M72 76 L72 118"
    tip = (72, 28) if on else (72, 120)
    return (rect(40, 50, 64, 52, 10, W, 5, DIM) + circle(72, 76, 14, W, 5, "#11171e")
            + p(lever, W, 9) + circle(tip[0], tip[1], 9, AMBER if on else W, 5, AMBER if on else DIM)
            + (text(122, 36, "ON", 13, AMBER, "700", "end") if on
               else text(122, 112, "OFF", 13, OFF_LINE_EARLY, "700", "end")))


OFF_LINE_EARLY = "#56606b"
G["Toggle_Switch_On"] = toggle(True)
G["Toggle_Switch_Off"] = toggle(False)

RACE_META = {
    "MFD_Up": ("MFD Up", ["mfd", "menu", "up", "navigation"]),
    "MFD_Down": ("MFD Down", ["mfd", "menu", "down", "navigation"]),
    "MFD_Left": ("MFD Left", ["mfd", "menu", "left", "navigation"]),
    "MFD_Right": ("MFD Right", ["mfd", "menu", "right", "navigation"]),
    "MFD_Enter": ("MFD Enter / OK", ["mfd", "menu", "enter", "ok", "confirm"]),
    "MFD_Back": ("MFD Back", ["mfd", "menu", "back", "return"]),
    "MFD_Pit": ("MFD Pit Page", ["mfd", "pit", "page"]),
    "MFD_Strategy": ("MFD Strategy Page", ["mfd", "strategy", "page"]),
    "MFD_Electronics": ("MFD Electronics Page", ["mfd", "electronics", "page"]),
    "Tires_Change_All": ("Change All Tires", ["pit", "tires", "change", "all"]),
    "Tires_Change_Front": ("Change Front Tires", ["pit", "tires", "front"]),
    "Tires_Change_Rear": ("Change Rear Tires", ["pit", "tires", "rear"]),
    "Tires_Change_Left": ("Change Left Tires", ["pit", "tires", "left"]),
    "Tires_Change_Right": ("Change Right Tires", ["pit", "tires", "right"]),
    "Repair_Bodywork": ("Repair Bodywork", ["pit", "repair", "bodywork", "damage"]),
    "Repair_Suspension": ("Repair Suspension", ["pit", "repair", "suspension"]),
    "Driver_Swap": ("Driver Swap", ["pit", "driver", "swap", "endurance"]),
    "Camera_Cockpit": ("Cockpit Camera", ["camera", "view", "cockpit"]),
    "Camera_Bonnet": ("Bonnet Camera", ["camera", "view", "bonnet", "hood"]),
    "Camera_Chase": ("Chase Camera", ["camera", "view", "chase"]),
    "Camera_TV": ("TV Camera", ["camera", "view", "tv", "replay"]),
    "Camera_Next": ("Next Camera", ["camera", "view", "cycle"]),
    "Look_Left": ("Look Left", ["look", "view", "left"]),
    "Look_Right": ("Look Right", ["look", "view", "right"]),
    "Look_Back": ("Look Back", ["look", "view", "back", "rear"]),
    "HUD_Toggle": ("HUD Toggle", ["hud", "overlay", "display"]),
    "FFB": ("Force Feedback", ["ffb", "force feedback", "wheel"]),
    "Engine_Map": ("Engine Map", ["engine map", "map", "mode", "ecu"]),
    "Chat_Thanks": ("Chat: Thanks", ["chat", "message", "thanks"]),
    "Chat_Sorry": ("Chat: Sorry", ["chat", "message", "sorry"]),
    "Chat_Go_Ahead": ("Chat: Go Ahead", ["chat", "message", "go ahead"]),
    "Chat_Pass_Left": ("Chat: Pass Left", ["chat", "message", "pass", "left"]),
    "Chat_Pass_Right": ("Chat: Pass Right", ["chat", "message", "pass", "right"]),
    "Push_To_Pass": ("Push to Pass", ["p2p", "push to pass", "overtake", "boost"]),
    "Headlight_Flash": ("Headlight Flash", ["lights", "flash", "pass"]),
    "Pause": ("Pause", ["pause", "menu"]),
    "Escape": ("Escape / Menu", ["escape", "esc", "menu"]),
    "Blank_Frame": ("Blank Frame", ["blank", "frame", "label"]),
    "Blank_Header": ("Blank With Header", ["blank", "header", "label"]),
    "Blank_Button": ("Blank Button", ["blank", "button", "button box"]),
    "Blank_Button_Red": ("Blank Button Red", ["blank", "button", "red", "button box"]),
    "Blank_Button_Green": ("Blank Button Green", ["blank", "button", "green", "button box"]),
    "Toggle_Switch_On": ("Toggle Switch On", ["toggle", "switch", "on", "button box"]),
    "Toggle_Switch_Off": ("Toggle Switch Off", ["toggle", "switch", "off", "button box"]),
}

# ------------------------------------------- variants with a +/- badge
VARIANT_BASES = ["ABS", "ESP", "Brake", "Camera", "Engine", "Map", "Spark_Plug",
                 "Speedometer", "Traction_Control", "Windscreen_Wiper",
                 "Fuel_Pump", "Radio", "Cruise_Control", "Hybrid_ERS", "FFB", "Engine_Map"]


def badge(sign):
    col = GREEN if sign == "+" else RED
    bar = "M112 120 L126 120" + (" M119 113 L119 127" if sign == "+" else "")
    return (f'<circle cx="119" cy="120" r="14" fill="{DARK}" stroke="{col}" stroke-width="2.6"/>'
            + f'<path d="{bar}" stroke="{col}" stroke-width="3.2" stroke-linecap="round"/>')


# ---------------------------------------------------------------- metadata
META = {
    "ABS": ("ABS", ["abs", "brake", "warning", "dashboard"]),
    "ESP": ("ESP / Stability Control", ["esp", "stability", "dashboard"]),
    "Brake_Warning": ("Brake Warning", ["brake", "warning", "dashboard"]),
    "Parking_Brake": ("Parking Brake", ["handbrake", "parking", "brake", "dashboard"]),
    "Bulb_Failure": ("Bulb Failure", ["light", "bulb", "warning", "dashboard"]),
    "Traction_Control": ("Traction Control", ["tc", "traction", "dashboard"]),
    "Battery": ("Battery", ["battery", "electric"]),
    "Jumper_Cables": ("Jumper Cables", ["battery", "cable", "jump"]),
    "Airflow_Face_Feet": ("Airflow Face & Feet", ["climate", "airflow", "hvac"]),
    "Airflow_Feet": ("Airflow Feet", ["climate", "airflow", "hvac"]),
    "Airflow_Face": ("Airflow Face", ["climate", "airflow", "hvac"]),
    "Air_Recirculation": ("Air Recirculation", ["climate", "air", "recirculation"]),
    "Fresh_Air": ("Fresh Air", ["climate", "air", "outside"]),
    "Airbag": ("Airbag", ["safety", "airbag"]),
    "Antenna": ("Antenna", ["antenna", "signal", "radio"]),
    "Turn_Signal_Left": ("Turn Signal Left", ["indicator", "blinker", "left", "arrow"]),
    "Turn_Signal_Right": ("Turn Signal Right", ["indicator", "blinker", "right", "arrow"]),
    "Child_Seat": ("Child Seat", ["safety", "child", "seat"]),
    "Background": ("Background (blank)", ["background", "blank"]),
    "Brake": ("Brake", ["brake", "disc", "bias"]),
    "Camera": ("Camera", ["camera", "replay", "view"]),
    "Car": ("Car (top view)", ["car", "vehicle"]),
    "Chassis": ("Chassis", ["chassis", "frame"]),
    "Seat_Heating": ("Seat Heating", ["seat", "heating", "climate"]),
    "Convertible": ("Convertible", ["car", "convertible", "roof"]),
    "Door_Front": ("Front Door", ["door", "front"]),
    "Door_Rear": ("Rear Door", ["door", "rear"]),
    "Engine": ("Engine", ["engine", "motor", "check engine"]),
    "Exhaust": ("Exhaust", ["exhaust", "muffler"]),
    "Fan_1": ("Fan 1", ["fan", "climate", "cooling"]),
    "Fan_2": ("Fan 2", ["fan", "climate", "cooling"]),
    "Jerrycan": ("Jerrycan", ["fuel", "gasoline", "jerrycan"]),
    "Fuel_Canister": ("Fuel Canister", ["fuel", "gasoline", "canister"]),
    "Fuel_Nozzle": ("Fuel Nozzle", ["fuel", "refuel", "pit"]),
    "Fuel_Pump": ("Fuel Pump", ["fuel", "station", "refuel"]),
    "Gearbox_Automatic": ("Automatic Gearbox", ["gearbox", "automatic", "prnd"]),
    "Gearbox_Manual": ("Manual Gearbox", ["gearbox", "manual", "h-pattern"]),
    "Gear_Shift_Indicator": ("Gear Shift Indicator", ["gearbox", "shift"]),
    "Gear_Lever": ("Gear Lever", ["gearbox", "shifter", "lever"]),
    "Gear_Lever_Sequential": ("Sequential Shifter", ["gearbox", "sequential", "shifter"]),
    "Timing_Belt": ("Timing Belt", ["belt", "pulley", "engine"]),
    "Tools": ("Tools", ["tools", "wrench", "screwdriver", "setup"]),
    "Horn": ("Horn", ["horn", "klaxon"]),
    "Horn_2": ("Horn 2", ["horn", "klaxon"]),
    "Key": ("Key", ["key", "ignition"]),
    "Key_Fob": ("Key Fob", ["key", "remote", "lock"]),
    "Car_Lift": ("Car Lift", ["lift", "garage", "jack"]),
    "Car_Lift_Post": ("Post Lift", ["lift", "garage"]),
    "Scissor_Jack": ("Scissor Jack", ["jack", "lift", "pit"]),
    "Fog_Lights": ("Fog Lights", ["lights", "fog"]),
    "High_Beam": ("High Beam", ["lights", "high beam", "headlight"]),
    "Low_Beam": ("Low Beam", ["lights", "low beam", "headlight"]),
    "Light_Bulb": ("Light Bulb", ["light", "bulb"]),
    "Map": ("Map", ["map", "navigation"]),
    "Oil_Pressure": ("Oil", ["oil", "pressure", "engine"]),
    "Hood_Open": ("Hood Open", ["hood", "bonnet", "open"]),
    "Trunk_Open": ("Trunk Open", ["trunk", "boot", "open"]),
    "Spray_Gun": ("Spray Gun", ["paint", "livery", "spray"]),
    "Pedals": ("Pedals", ["pedals", "throttle", "brake", "clutch"]),
    "Piston": ("Piston", ["piston", "engine"]),
    "Radio": ("Radio", ["radio", "audio", "team radio"]),
    "Mirror_Rearview": ("Rearview Mirror", ["mirror", "rearview"]),
    "Mirror_Left": ("Left Mirror", ["mirror", "left"]),
    "Mirror_Right": ("Right Mirror", ["mirror", "right"]),
    "Repair": ("Repair", ["repair", "wrench", "damage"]),
    "Service": ("Service", ["service", "maintenance", "pit"]),
    "Road": ("Road", ["road", "track"]),
    "Racing_Seat": ("Racing Seat", ["seat", "harness", "racing"]),
    "Seat": ("Seat", ["seat"]),
    "Seatbelt": ("Seatbelt", ["safety", "seatbelt"]),
    "Ice_Warning": ("Ice Warning", ["ice", "snow", "cold", "weather"]),
    "Lug_Wrench": ("Lug Wrench", ["wrench", "wheel", "tire"]),
    "Lug_Wrench_2": ("Lug Wrench 2", ["wrench", "wheel", "tire"]),
    "Spark_Plug": ("Spark Plug", ["spark plug", "ignition", "engine"]),
    "Speedometer": ("Speedometer", ["speed", "gauge", "pit limiter"]),
    "Checkered_Flag": ("Checkered Flag", ["flag", "race", "start", "finish"]),
    "Steering_Wheel_1": ("Steering Wheel 1", ["steering", "wheel"]),
    "Steering_Wheel_2": ("Steering Wheel 2", ["steering", "wheel"]),
    "Steering_Wheel_3": ("Racing Wheel", ["steering", "wheel", "racing"]),
    "Suspension": ("Suspension", ["suspension", "spring"]),
    "Shock_Absorber": ("Shock Absorber", ["suspension", "damper", "coilover"]),
    "Coolant_Temperature": ("Coolant Temperature", ["temperature", "coolant", "dashboard"]),
    "Tire_Pressure": ("Tire Pressure", ["tire", "pressure", "tpms"]),
    "Hazard": ("Hazard Warning", ["hazard", "warning", "triangle"]),
    "Car_Wash": ("Car Wash", ["wash", "clean"]),
    "Wheel": ("Wheel", ["wheel", "tire", "rim"]),
    "Windscreen_Wiper": ("Windscreen Wiper", ["wiper", "windscreen", "rain"]),
    "Defrost_Front": ("Front Defrost", ["defrost", "windscreen", "climate"]),
    "Washer_Fluid": ("Washer Fluid", ["washer", "windscreen"]),
    "Wiper_Blade": ("Wiper Blade", ["wiper", "blade"]),
    "Pit_Limiter": ("Pit Limiter", ["pit", "limiter", "speed", "sim racing"]),
    "Pit_Board_Box": ("Pit Board BOX", ["pit", "box", "pit stop", "sim racing"]),
    "DRS": ("DRS", ["drs", "wing", "overtake", "sim racing"]),
    "Engine_Start_Stop": ("Engine Start / Stop", ["ignition", "start", "engine", "power"]),
    "Tire_Soft": ("Tire Soft", ["tire", "compound", "soft", "pit"]),
    "Tire_Medium": ("Tire Medium", ["tire", "compound", "medium", "pit"]),
    "Tire_Hard": ("Tire Hard", ["tire", "compound", "hard", "pit"]),
    "Tire_Intermediate": ("Tire Intermediate", ["tire", "compound", "intermediate", "rain"]),
    "Tire_Wet": ("Tire Wet", ["tire", "compound", "wet", "rain"]),
    "Flag_Green": ("Green Flag", ["flag", "green", "race"]),
    "Flag_Yellow": ("Yellow Flag", ["flag", "yellow", "caution"]),
    "Flag_Blue": ("Blue Flag", ["flag", "blue", "lapped"]),
    "Flag_Red": ("Red Flag", ["flag", "red", "stop"]),
    "Flag_White": ("White Flag", ["flag", "white", "last lap"]),
    "Flag_Black": ("Black Flag", ["flag", "black", "penalty"]),
    "Stopwatch": ("Stopwatch / Lap Timer", ["timer", "lap", "stopwatch"]),
    "Leaderboard": ("Leaderboard", ["position", "standings", "podium"]),
    "Microphone": ("Microphone / Push to Talk", ["mic", "voice", "push to talk", "chat"]),
    "Side_Lights": ("Side / Position Lights", ["lights", "position", "parking lights", "side lights"]),
    "Rear_Fog_Light": ("Rear Fog / Rain Light", ["lights", "fog", "rain light", "rear"]),
    "Rear_Defrost": ("Rear Defrost", ["defrost", "rear window", "climate"]),
    "Cruise_Control": ("Cruise Control", ["cruise", "speed", "regulator"]),
    "Hybrid_ERS": ("Hybrid / ERS", ["ers", "hybrid", "battery", "deploy"]),
    "Replay": ("Replay", ["replay", "rewind", "instant replay"]),
    "Telemetry": ("Telemetry", ["telemetry", "data", "graph"]),
    "Weather_Rain": ("Rain", ["weather", "rain"]),
    "Helmet": ("Helmet", ["helmet", "driver", "driver swap"]),
}

META.update(RACE_META)

BG = ('<defs><radialGradient id="bg" cx="0.5" cy="0.2" r="0.95">'
      '<stop offset="0" stop-color="#1b232c"/><stop offset="1" stop-color="#07090c"/>'
      '</radialGradient><filter id="glow" x="-50%" y="-50%" width="200%" height="200%">'
      '<feGaussianBlur stdDeviation="5"/></filter></defs><rect width="144" height="144" fill="url(#bg)"/>'
      '<rect x="0.75" y="0.75" width="142.5" height="142.5" fill="none" '
      'stroke="#ffffff" stroke-opacity="0.06" stroke-width="1.5"/>')


# ------------------------------------------- colour themes
# A theme recolours the main line work; semantic accents (amber warnings,
# green / blue lights, red danger) stay the same in every theme.
THEMES = {
    "graphite": W,
    "blue": "#62adff",
    "green": "#52d68f",
    "red": "#ff6b61",
    "yellow": "#ffd34d",
    "pink": "#ff7ab8",
}
LINE = W  # set by main() for the active theme


def svg(body):
    if LINE != W:
        body = body.replace(W, LINE)
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 144 144" '
            f'width="144" height="144">{BG}{body}</svg>')


# ---------------------------------------------------------------- auto-fit
# Every glyph is measured once rendered, then centred on the key and scaled
# into a consistent size range, so no icon sits off-centre or touches the edge.
FIT_MIN, FIT_MAX = 74, 92   # allowed glyph extent, in the 144-unit viewBox
NO_FIT = {"Background", "Blank_Frame", "Blank_Header", "Blank_Button",
          "Blank_Button_Red", "Blank_Button_Green"}


def measure(body):
    """Bounding box (x0, y0, x1, y1) of a glyph, in viewBox units."""
    import io
    from PIL import Image
    raw = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 144 144" '
           f'width="576" height="576">{body}</svg>')
    png = subprocess.run(["rsvg-convert", "-w", "576", "-h", "576"],
                         input=raw.encode(), capture_output=True, check=True).stdout
    alpha = Image.open(io.BytesIO(png)).getchannel("A").point(lambda a: 255 if a > 60 else 0)
    x0, y0, x1, y1 = alpha.getbbox()
    return x0 / 4, y0 / 4, x1 / 4, y1 / 4


def fit(body):
    x0, y0, x1, y1 = measure(body)
    extent = max(x1 - x0, y1 - y0)
    k = 1.0
    if extent > FIT_MAX:
        k = FIT_MAX / extent
    elif extent < FIT_MIN:
        k = min(FIT_MIN / extent, 1.25)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    if k == 1.0 and abs(cx - 72) < 1.5 and abs(cy - 72) < 1.5:
        return body
    return g(body, f"translate(72 72) scale({k:.3f}) translate({-cx:.2f} {-cy:.2f})")


# ------------------------------------------- on / off states for lights
# Each lighting telltale is generated twice: lit (vivid colour + glow) and
# off (matte grey), to use as the two states of a Stream Deck toggle key.
STATEFUL = ["High_Beam", "Low_Beam", "Fog_Lights", "Rear_Fog_Light", "Side_Lights",
            "Light_Bulb", "Turn_Signal_Left", "Turn_Signal_Right", "Hazard"]
OFF_LINE, OFF_ACCENT = "#56606b", "#48525c"
# Driving aids keep their base icon (and +/- variants) and also get _On / _Off.
AID_STATES = ["ABS", "ESP", "Traction_Control", "Pit_Limiter", "DRS", "Engine_Start_Stop",
              "Cruise_Control", "Windscreen_Wiper"]


def lit(body):
    bright = body.replace('fill-opacity="0.16"', 'fill-opacity="0.55"')
    return f'<g filter="url(#glow)" opacity="0.75">{bright}</g>{bright}'


def unlit(body):
    out = body.replace(W, OFF_LINE)
    for c in ACCENTS:
        out = out.replace(c, OFF_ACCENT)
    out = out.replace("#f4f6f8", "#2b323a")  # sign-style white discs go dark too
    return out.replace('fill-opacity="0.16"', 'fill-opacity="0.06"')


def build_all():
    items = []
    for key in META:
        body = G[key] if key in NO_FIT else fit(G[key])
        G[key] = body
        if key in STATEFUL:
            name, tags = META[key]
            items.append((key + "_On", lit(body), name + " (on)", tags + ["on", "lit"]))
            items.append((key + "_Off", unlit(body), name + " (off)", tags + ["off"]))
            continue
        items.append((key, body, META[key][0], META[key][1]))
        if key in AID_STATES:
            name, tags = META[key]
            items.append((key + "_On", lit(body), name + " (on)", tags + ["on", "active"]))
            items.append((key + "_Off", unlit(body), name + " (off)", tags + ["off", "disabled"]))
        if key in VARIANT_BASES:
            small = g(body, "translate(4 2) scale(0.8)")  # leaves the bottom-right corner for the badge
            name, tags = META[key]
            items.append((key + "_Plus", small + badge("+"), name + " +", tags + ["plus", "increase"]))
            items.append((key + "_Minus", small + badge("-"), name + " −", tags + ["minus", "decrease"]))
    return items


# ------------------------------------------- blinking (animated GIF) icons
# Elgato: animated icons are GIF/WEBP at 144x144, with a PNG preview of the
# same name next to them (the PNG is not listed in icons.json).
BLINK = {
    # key: colour the white lines take when the telltale lights up (None = keep)
    "Turn_Signal_Left": None, "Turn_Signal_Right": None, "Hazard": None,
    "Brake_Warning": RED, "Battery": RED, "Oil_Pressure": RED, "Coolant_Temperature": RED,
    "ABS": AMBER, "ESP": AMBER, "Engine": AMBER, "Tire_Pressure": AMBER,
    "Bulb_Failure": AMBER, "Ice_Warning": CYAN,
}
GIF_SIZE = 144
# ~1.25 Hz like a real indicator, with a short incandescent-style fade
TIMELINE = [("on", 320), ("mid", 80), ("off", 320), ("mid", 80)]


def render(body, size):
    import io
    from PIL import Image
    png = subprocess.run(["rsvg-convert", "-w", str(size), "-h", str(size)],
                         input=svg(body).encode(), capture_output=True, check=True).stdout
    return Image.open(io.BytesIO(png)).convert("RGB")


def save_png(im, path):
    """256-colour palette PNG: visually identical here, about a third lighter."""
    from PIL import Image
    im.quantize(colors=256, method=Image.Quantize.MEDIANCUT,
                dither=Image.Dither.FLOYDSTEINBERG).save(path, optimize=True)


def make_blink(key):
    from PIL import Image
    col = BLINK[key]
    lit_body = lit(G[key].replace(W, col) if col else G[key])
    on = render(lit_body, GIF_SIZE)
    off = render(unlit(G[key]), GIF_SIZE)
    mid = Image.blend(on, off, 0.5)
    # one shared palette for every frame, so the background never flickers
    mosaic = Image.new("RGB", (GIF_SIZE * 3, GIF_SIZE))
    for i, im in enumerate((on, mid, off)):
        mosaic.paste(im, (i * GIF_SIZE, 0))
    pal = mosaic.quantize(colors=255, method=Image.Quantize.MEDIANCUT)
    frames = {n: im.quantize(palette=pal, dither=Image.Dither.FLOYDSTEINBERG)
              for n, im in (("on", on), ("mid", mid), ("off", off))}
    seq = [frames[n] for n, _ in TIMELINE]
    name = key + "_Blink"
    seq[0].save(os.path.join(PNG_DIR, name + ".gif"), save_all=True, append_images=seq[1:],
                duration=[d for _, d in TIMELINE], loop=0, optimize=True, disposal=1)
    save_png(render(lit_body, SIZE), os.path.join(PNG_DIR, name + ".png"))  # preview
    label, tags = META[key]
    return {"path": name + ".gif", "name": label + " (blinking)",
            "tags": ["car"] + [t for t in tags if t != "car"] + ["blinking", "animated"]}


def main():
    import argparse
    global ROOT, SVG_DIR, PNG_DIR, LINE
    ap = argparse.ArgumentParser()
    ap.add_argument("--theme", default="graphite", choices=sorted(THEMES))
    ap.add_argument("--out", default=ROOT, help="pack folder to write into")
    args = ap.parse_args()
    LINE = THEMES[args.theme]
    out = os.path.abspath(args.out)
    write_svg = out == ROOT and args.theme == "graphite"
    PNG_DIR = os.path.join(out, "icons")
    if write_svg:
        shutil.rmtree(SVG_DIR, ignore_errors=True)
        os.makedirs(SVG_DIR)
    shutil.rmtree(PNG_DIR, ignore_errors=True)
    os.makedirs(PNG_DIR)
    manifest = []
    for key, body, name, tags in build_all():
        doc = svg(body)
        if write_svg:
            with open(os.path.join(SVG_DIR, key + ".svg"), "w") as f:
                f.write(doc)
        save_png(render(body, SIZE), os.path.join(PNG_DIR, key + ".png"))
        manifest.append({"path": key + ".png", "name": name,
                         "tags": ["car"] + [t for t in tags if t != "car"]})
    manifest += [make_blink(k) for k in BLINK]
    with open(os.path.join(out, "icons.json"), "w") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)
        f.write("\n")
    # Pack icon shown in the Stream Deck library
    subprocess.run(["rsvg-convert", "-w", str(SIZE), "-h", str(SIZE),
                    "-o", os.path.join(out, "icon.png")],
                   input=svg(G["Repair"]).encode(), check=True)
    print(f"{len(manifest)} icons generated ({args.theme})")


if __name__ == "__main__":
    main()
