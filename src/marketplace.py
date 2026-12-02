#!/usr/bin/env python3
"""Generate the Elgato Marketplace media (1920 x 960 PNG, non-transparent).

Usage:  python3 src/marketplace.py   (after src/generate.py)
Writes: marketplace/thumbnail.png and marketplace/gallery-1.png … gallery-3.png

Every icon shown is part of the Graphite pack (the one submitted).
"""
import json
import os

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "marketplace")
W, H = 1920, 960
FONT_DIR = "/usr/share/fonts/opentype/inter"
BG_TOP, BG_BOTTOM = (22, 28, 36), (6, 8, 11)
TEXT, MUTED, AMBER = (236, 240, 244), (150, 160, 172), (245, 165, 36)


def font(weight, size):
    return ImageFont.truetype(os.path.join(FONT_DIR, f"Inter-{weight}.otf"), size)


def canvas():
    im = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(im)
    for y in range(H):
        t = y / (H - 1)
        d.line((0, y, W, y), fill=tuple(int(a + (b - a) * t) for a, b in zip(BG_TOP, BG_BOTTOM)))
    # soft amber glow, top right
    glow = Image.new("L", (W, H), 0)
    ImageDraw.Draw(glow).ellipse((1150, -420, 2350, 520), fill=60)
    glow = glow.filter(ImageFilter.GaussianBlur(160))
    im.paste(Image.new("RGB", (W, H), AMBER), (0, 0), glow)
    return im


def key(name, size, radius=None):
    im = Image.open(os.path.join(ROOT, "icons", name + ".png")).convert("RGBA")
    im = im.resize((size, size), Image.LANCZOS)
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, size - 1, size - 1), radius or size // 6, fill=255)
    return im, mask


def paste_key(base, name, x, y, size):
    im, mask = key(name, size)
    shadow = Image.new("L", (size + 40, size + 40), 0)
    ImageDraw.Draw(shadow).rounded_rectangle((20, 26, size + 20, size + 26), size // 6, fill=140)
    shadow = shadow.filter(ImageFilter.GaussianBlur(12))
    base.paste((0, 0, 0), (x - 20, y - 20), shadow)
    base.paste(im, (x, y), mask)


def title(d, x, y, big, small=None, size=72):
    d.text((x, y), big, font=font("Bold", size), fill=TEXT)
    if small:
        d.text((x, y + size + 18), small, font=font("Medium", 32), fill=MUTED)


def pill(d, x, y, label):
    f = font("SemiBold", 26)
    w = d.textlength(label, font=f)
    d.rounded_rectangle((x, y, x + w + 44, y + 52), 26, outline=(70, 82, 96), width=2, fill=(18, 23, 30))
    d.text((x + 22, y + 11), label, font=f, fill=TEXT)
    return x + w + 44 + 14


def device(base, names, x, y, cols, size, gap):
    rows = (len(names) + cols - 1) // cols
    w = cols * size + (cols - 1) * gap + 2 * 46
    h = rows * size + (rows - 1) * gap + 2 * 46
    d = ImageDraw.Draw(base)
    d.rounded_rectangle((x + 6, y + 14, x + w + 6, y + h + 14), 52, fill=(2, 3, 4))
    d.rounded_rectangle((x, y, x + w, y + h), 52, fill=(30, 33, 38), outline=(52, 57, 64), width=3)
    for i, n in enumerate(names):
        paste_key(base, n, x + 46 + (i % cols) * (size + gap), y + 46 + (i // cols) * (size + gap), size)


def grid(base, names, x, y, cols, size, gap):
    for i, n in enumerate(names):
        paste_key(base, n, x + (i % cols) * (size + gap), y + (i // cols) * (size + gap), size)


def thumbnail():
    im = canvas()
    d = ImageDraw.Draw(im)
    d.text((110, 250), "CAR & MECHANIC", font=font("SemiBold", 34), fill=AMBER)
    d.text((104, 300), "Sim Racing", font=font("Bold", 112), fill=TEXT)
    d.text((104, 420), "Icons", font=font("Bold", 112), fill=TEXT)
    d.text((110, 570), "231 icons for your Stream Deck button box", font=font("Medium", 34), fill=MUTED)
    x = pill(d, 110, 650, "On / Off states")
    x = pill(d, x, 650, "Blinking warnings")
    pill(d, x, 650, "+ / − controls")
    device(im, ["Checkered_Flag", "Pit_Limiter_On", "ABS_Plus", "Traction_Control_Plus", "High_Beam_On",
                "MFD_Pit", "Brake_Plus", "ABS_Minus", "Traction_Control_Minus", "Windscreen_Wiper_On",
                "Camera_Cockpit", "Brake_Minus", "Hazard_On", "Tires_Change_All", "DRS_On"],
           1010, 200, 5, 140, 26)
    return im


def gallery_race():
    im = canvas()
    d = ImageDraw.Draw(im)
    title(d, 110, 90, "Everything a button box needs",
          "MFD, pit stop, cameras, race controls and quick chat")
    names = ["MFD_Up", "MFD_Down", "MFD_Left", "MFD_Right", "MFD_Enter", "MFD_Back", "MFD_Pit", "MFD_Strategy",
             "MFD_Electronics", "Pit_Board_Box", "Tires_Change_All", "Tires_Change_Front", "Tires_Change_Rear",
             "Tire_Soft", "Tire_Medium", "Tire_Hard", "Tire_Wet", "Fuel_Pump_Plus", "Repair_Bodywork",
             "Driver_Swap", "Camera_Cockpit", "Camera_Chase", "Camera_TV", "Look_Left", "Look_Right",
             "Look_Back", "HUD_Toggle", "Push_To_Pass", "Engine_Start_Stop", "Headlight_Flash",
             "Chat_Thanks", "Chat_Sorry", "Chat_Go_Ahead", "Flag_Yellow", "Flag_Blue", "Leaderboard"]
    grid(im, names, 110, 300, 12, 120, 22)
    return im


def gallery_states():
    im = canvas()
    d = ImageDraw.Draw(im)
    title(d, 110, 90, "On / Off states & blinking warnings",
          "Two-state keys for every light and driving aid, 13 animated GIFs")
    pairs = ["High_Beam", "Low_Beam", "Fog_Lights", "Rear_Fog_Light", "Side_Lights", "Turn_Signal_Left",
             "Hazard", "ABS", "Traction_Control", "Pit_Limiter", "DRS", "Cruise_Control"]
    size, gap = 120, 22
    for i, n in enumerate(pairs):
        x = 200 + i * (size + gap)
        paste_key(im, n + "_On", x, 290, size)
        paste_key(im, n + "_Off", x, 290 + size + gap, size)
    d.text((110, 334), "ON", font=font("SemiBold", 28), fill=AMBER)
    d.text((110, 476), "OFF", font=font("SemiBold", 28), fill=MUTED)
    d.text((200, 618), "Blinking (animated)", font=font("SemiBold", 28), fill=TEXT)
    blinks = ["Brake_Warning_Blink", "ABS_Blink", "Engine_Blink", "Battery_Blink", "Oil_Pressure_Blink",
              "Coolant_Temperature_Blink", "Tire_Pressure_Blink", "Turn_Signal_Right_Blink", "Hazard_Blink"]
    grid(im, blinks, 200, 672, 9, 120, 22)
    return im


def gallery_aids():
    im = canvas()
    d = ImageDraw.Draw(im)
    title(d, 110, 90, "Adjust on the fly",
          "+ / − for ABS, TC, brake, engine map, FFB, fuel, ERS… plus dashboard and garage icons")
    names = ["ABS_Plus", "ABS_Minus", "Traction_Control_Plus", "Traction_Control_Minus", "Brake_Plus",
             "Brake_Minus", "Engine_Map_Plus", "Engine_Map_Minus", "FFB_Plus", "FFB_Minus", "Hybrid_ERS_Plus",
             "Hybrid_ERS_Minus", "Steering_Wheel_3", "Gearbox_Manual", "Gear_Lever_Sequential", "Pedals",
             "Speedometer", "Stopwatch", "Telemetry", "Coolant_Temperature", "Oil_Pressure", "Battery",
             "Tire_Pressure", "Seatbelt", "Blank_Frame", "Blank_Header", "Blank_Button", "Blank_Button_Red",
             "Blank_Button_Green", "Toggle_Switch_On", "Toggle_Switch_Off", "Weather_Rain", "Flag_Green",
             "Flag_Red", "Flag_Black", "Checkered_Flag"]
    grid(im, names, 110, 300, 12, 120, 22)
    return im


def main():
    os.makedirs(OUT, exist_ok=True)
    have = {e["path"].rsplit(".", 1)[0] for e in json.load(open(os.path.join(ROOT, "icons.json")))}
    for name, fn in (("thumbnail", thumbnail), ("gallery-1", gallery_race),
                     ("gallery-2", gallery_states), ("gallery-3", gallery_aids)):
        im = fn()
        assert im.size == (W, H)
        im.save(os.path.join(OUT, name + ".png"), optimize=True)
    print(f"marketplace media written to {OUT} ({len(have)} icons available)")


if __name__ == "__main__":
    main()
