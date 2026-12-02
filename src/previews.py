#!/usr/bin/env python3
"""Regenerate previews/all_icons.png and previews/stream_deck.png.

Usage:  python3 src/previews.py [PACK_DIR]   (after src/generate.py)
"""
import json
import os

from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DECK = ["Checkered_Flag", "Fuel_Nozzle", "ABS_Plus", "Traction_Control_Plus", "High_Beam_On",
        "Radio", "Brake_Plus", "ABS_Minus", "Traction_Control_Minus", "Windscreen_Wiper",
        "Camera", "Brake_Minus", "Hazard_On", "Tire_Pressure", "Light_Bulb_On"]


def key(name, size, radius):
    im = Image.open(os.path.join(ROOT, "icons", name)).convert("RGBA")
    im = im.resize((size, size), Image.LANCZOS)
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, size - 1, size - 1), radius, fill=255)
    return im, mask


def main(root=ROOT):
    global ROOT
    ROOT = root
    icons = [e["path"] for e in json.load(open(os.path.join(ROOT, "icons.json")))]
    static = [n for n in icons if n.endswith(".png")]
    os.makedirs(os.path.join(ROOT, "previews"), exist_ok=True)

    cols, s, gap = 12, 96, 8
    rows = (len(static) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * (s + gap) + gap, rows * (s + gap) + gap), (24, 26, 30))
    for i, name in enumerate(static):
        im, mask = key(name, s, 14)
        sheet.paste(im, (gap + (i % cols) * (s + gap), gap + (i // cols) * (s + gap)), mask)
    sheet.save(os.path.join(ROOT, "previews", "all_icons.png"), optimize=True)

    s, gap = 144, 24
    deck = Image.new("RGB", (5 * (s + gap) + gap + 40, 3 * (s + gap) + gap + 40), (18, 18, 20))
    ImageDraw.Draw(deck).rounded_rectangle((8, 8, deck.width - 9, deck.height - 9), 40, fill=(34, 36, 40))
    for i, name in enumerate(DECK):
        im, mask = key(name + ".png", s, 22)
        deck.paste(im, (20 + gap + (i % 5) * (s + gap), 20 + gap + (i // 5) * (s + gap)), mask)
    deck.save(os.path.join(ROOT, "previews", "stream_deck.png"), optimize=True)

    # animated preview of every blinking icon
    gifs = [n for n in icons if n.endswith(".gif")]
    s, gap, cols = 96, 10, 7
    rows = (len(gifs) + cols - 1) // cols
    opened = [Image.open(os.path.join(ROOT, "icons", n)) for n in gifs]
    frames, durations = [], []
    for fi in range(opened[0].n_frames):
        sheet = Image.new("RGB", (cols * (s + gap) + gap, rows * (s + gap) + gap), (24, 26, 30))
        for i, g in enumerate(opened):
            g.seek(fi)
            im, mask = g.convert("RGBA").resize((s, s), Image.LANCZOS), Image.new("L", (s, s), 0)
            ImageDraw.Draw(mask).rounded_rectangle((0, 0, s - 1, s - 1), 14, fill=255)
            sheet.paste(im, (gap + (i % cols) * (s + gap), gap + (i // cols) * (s + gap)), mask)
        frames.append(sheet.quantize(colors=255, dither=Image.Dither.FLOYDSTEINBERG))
        durations.append(opened[0].info["duration"])
    frames[0].save(os.path.join(ROOT, "previews", "blinking.gif"), save_all=True,
                   append_images=frames[1:], duration=durations, loop=0, optimize=True)
    print("previews updated")


if __name__ == "__main__":
    import sys
    main(os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else ROOT)
