"""Full-screen motion-graphic cutaways ("inserts") that show a fact visually.

Each insert draws a complete 1080x1920 RGBA frame. Content stays inside the
Reels safe zone (x 60..900, y 250..1420) so Instagram's UI never covers it.
"""
import math
import random

import numpy as np
from PIL import Image, ImageDraw

W, H = 1080, 1920
CYAN = (54, 226, 217)
PINK = (255, 79, 163)
YELLOW = (255, 212, 71)
WHITE = (245, 246, 255)
RED = (255, 72, 88)
GREEN = (72, 230, 140)
INK = (14, 10, 26)


def _bg(top, bot):
    y = np.linspace(0, 1, H)[:, None]
    g = (np.array(top) * (1 - y) + np.array(bot) * y)[:, None, :].repeat(W, axis=1)
    img = Image.fromarray(g.astype(np.uint8)).convert("RGBA")
    d = ImageDraw.Draw(img)
    for x in range(0, W, 60):
        d.line([(x, 0), (x, H)], fill=(255, 255, 255, 10))
    for y in range(0, H, 60):
        d.line([(0, y), (W, y)], fill=(255, 255, 255, 10))
    return img


def _ease(x):
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3


def _label(d, text, y, F, col=WHITE, size=46):
    d.text((W / 2, y), text, font=F("Inter-Bold.otf", size), fill=col, anchor="mm", stroke_width=5, stroke_fill=INK)


def counter(ins, t, lt, F):
    img = _bg((40, 4, 14), (10, 2, 8))
    d = ImageDraw.Draw(img)
    r = random.Random(1)
    # coins pouring out
    for i in range(40):
        st = r.uniform(0, 1.2)
        p = ((lt + 0.6 - st) / 1.4) % 1
        x0 = 540 + r.uniform(-60, 60)
        x = x0 + r.uniform(-520, 520) * p
        y = 1150 - 700 * p + 1100 * p * p
        s = r.uniform(22, 40)
        sq = abs(math.cos(t * 9 + i))
        d.ellipse([x - s * sq, y - s, x + s * sq, y + s], fill=YELLOW, outline=(190, 140, 20), width=4)
    v = ins["value"] * _ease((lt + 0.6) / 1.6)
    txt = f"${v:.1f}B"
    d.text((W / 2, 720), txt, font=F("InterDisplay-Black.otf", 250), fill=YELLOW, anchor="mm", stroke_width=14, stroke_fill=INK)
    _label(d, ins.get("label", ""), 900, F)
    if int(t * 4) % 2 == 0:
        d.rectangle([0, 0, W, H], fill=(255, 0, 40, 25))
    return img


def timer(ins, t, lt, F):
    img = _bg((12, 10, 30), (40, 10, 30))
    d = ImageDraw.Draw(img)
    cx, cy, R = 540, 760, 300
    d.ellipse([cx - R, cy - R, cx + R, cy + R], fill=(24, 20, 44), outline=WHITE, width=14)
    p = _ease(lt / 1.6)
    d.pieslice([cx - R + 24, cy - R + 24, cx + R - 24, cy + R - 24], -90, -90 + 360 * p * (ins["minutes"] / 60), fill=RED)
    a = math.radians(-90 + 360 * (lt * 2 % 1))
    d.line([(cx, cy), (cx + (R - 50) * math.cos(a), cy + (R - 50) * math.sin(a))], fill=WHITE, width=12)
    d.ellipse([cx - 20, cy - 20, cx + 20, cy + 20], fill=WHITE)
    m = int(ins["minutes"] * p)
    d.text((W / 2, 1160), f"~{m} MIN", font=F("InterDisplay-Black.otf", 150), fill=YELLOW, anchor="mm", stroke_width=10, stroke_fill=INK)
    _label(d, ins.get("label", ""), 1290, F)
    return img


def laptop(ins, t, lt, F):
    img = _bg((6, 16, 12), (2, 6, 4))
    d = ImageDraw.Draw(img)
    x, y = 540, 800
    d.polygon([(x - 380, y + 260), (x + 380, y + 260), (x + 320, y - 260), (x - 320, y - 260)], fill=(30, 30, 44), outline=(160, 160, 190), width=6)
    d.polygon([(x - 290, y - 225), (x + 290, y - 225), (x + 345, y + 225), (x - 345, y + 225)], fill=(4, 10, 6))
    d.rectangle([x - 460, y + 260, x + 460, y + 300], fill=(60, 60, 80))
    f = F("Inter-Bold.otf", 46)
    lines = ["> login: admin", "> approve_withdrawal()", "> checks: BYPASSED", "> sending $$$$$$$$"]
    n = int(lt * 5) + 1
    for i, ln in enumerate(lines[:min(len(lines), n)]):
        d.text((x - 270, y - 180 + i * 80), ln, font=f, fill=GREEN if i < 3 else YELLOW)
    if int(t * 3) % 2 == 0:
        d.rounded_rectangle([x - 260, y - 390, x + 260, y - 300], radius=22, fill=RED)
        d.text((x, y - 345), "COMPROMISED", font=F("InterDisplay-Black.otf", 56), fill=WHITE, anchor="mm")
    _label(d, "IT STARTED WITH ONE LAPTOP", 1220, F)
    return img


def phone(ins, t, lt, F):
    img = _bg((20, 14, 40), (8, 6, 20))
    d = ImageDraw.Draw(img)
    x, y = 540, 800
    d.rounded_rectangle([x - 260, y - 500, x + 260, y + 500], radius=60, fill=(20, 20, 30), outline=(120, 120, 150), width=8)
    d.rounded_rectangle([x - 230, y - 460, x + 230, y + 460], radius=40, fill=(245, 246, 252))
    d.text((x, y - 380), "MY WALLET", font=F("Inter-Bold.otf", 36), fill=(90, 90, 120), anchor="mm")
    d.text((x, y - 300), "GLITCH", font=F("InterDisplay-Black.otf", 54), fill=INK, anchor="mm")
    s = 1 + 0.08 * math.sin(t * 8)
    w, h = 360 * s, 130 * s
    d.rounded_rectangle([x - w / 2, y - 60 - h / 2, x + w / 2, y - 60 + h / 2], radius=26, fill=RED)
    d.text((x, y - 60), "PAUSED", font=F("InterDisplay-Black.otf", int(64 * s)), fill=WHITE, anchor="mm")
    d.text((x, y + 80), ins.get("title", ""), font=F("Inter-Bold.otf", 34), fill=INK, anchor="mm")
    d.text((x, y + 140), ins.get("sub", ""), font=F("Inter-SemiBold.otf", 32), fill=(110, 110, 140), anchor="mm")
    d.rounded_rectangle([x - 180, y + 260, x + 180, y + 350], radius=45, fill=(200, 200, 215))
    d.text((x, y + 305), "WITHDRAW", font=F("Inter-Bold.otf", 36), fill=(150, 150, 170), anchor="mm")
    return img


def thermo(ins, t, lt, F):
    img = _bg((60, 10, 10), (20, 4, 4))
    d = ImageDraw.Draw(img)
    for i in range(10):
        x0 = 80 + i * 100
        pts = [(x0 + 22 * math.sin(k * 0.8 + t * 5 + i), 1400 - k * 90 - (t * 160 % 90)) for k in range(14)]
        d.line(pts, fill=(255, 120, 60, 90), width=8, joint="curve")
    tx, top, bot = 540, 360, 1180
    d.rounded_rectangle([tx - 60, top, tx + 60, bot], radius=60, fill=WHITE, outline=INK, width=8)
    lvl = _ease(lt / 1.2)
    d.rounded_rectangle([tx - 30, bot - 20 - (bot - top - 60) * lvl, tx + 30, bot], radius=30, fill=RED)
    d.ellipse([tx - 110, bot - 40, tx + 110, bot + 180], fill=RED, outline=INK, width=8)
    v = int(-18 + (ins["value"] + 18) * lvl)
    d.text((tx + 330, 640), f"{v}°C", font=F("InterDisplay-Black.otf", 170), fill=YELLOW if v > 20 else CYAN, anchor="mm", stroke_width=10, stroke_fill=INK)
    d.text((tx + 330, 790), "FREEZER", font=F("Inter-Bold.otf", 48), fill=WHITE, anchor="mm")
    return img


# rough, stylised positions (not a geographic map)
PIN_POS = {"FRANCE": (360, 980), "BELGIUM": (470, 820), "LUXEMBOURG": (520, 900), "SWEDEN": (620, 470), "ESTONIA": (760, 660)}


def map_pins(ins, t, lt, F):
    img = _bg((8, 16, 36), (4, 8, 20))
    d = ImageDraw.Draw(img)
    # radar sweep
    cx, cy = 540, 760
    for r in range(120, 760, 120):
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(40, 80, 120), width=2)
    a = t * 1.6
    d.pieslice([cx - 700, cy - 700, cx + 700, cy + 700], math.degrees(a) - 25, math.degrees(a), fill=(54, 226, 217, 30))
    for i, name in enumerate(ins["pins"]):
        p = _ease((lt - 0.25 * i) / 0.35)
        if p <= 0:
            continue
        x, y = PIN_POS.get(name, (540, 760))
        r = 26 * p
        pulse = 40 + 30 * ((t * 1.5 + i * 0.3) % 1)
        d.ellipse([x - pulse, y - pulse, x + pulse, y + pulse], outline=RED, width=4)
        d.ellipse([x - r, y - r, x + r, y + r], fill=RED, outline=WHITE, width=5)
        tw = d.textlength(name, font=F("Inter-Bold.otf", 40))
        d.rounded_rectangle([x - tw / 2 - 18, y - 92, x + tw / 2 + 18, y - 40], radius=14, fill=INK)
        d.text((x, y - 66), name, font=F("Inter-Bold.otf", 40), fill=WHITE, anchor="mm")
    if ins.get("label"):
        _label(d, ins["label"], 1240, F, YELLOW, 50)
    return img


def satellite(ins, t, lt, F, beam=None):
    img = _bg((2, 2, 12), (6, 6, 28))
    d = ImageDraw.Draw(img)
    r = random.Random(9)
    for _ in range(200):
        x, y = r.uniform(0, W), r.uniform(0, H)
        s = r.choice([1, 2, 2, 3])
        d.ellipse([x, y, x + s, y + s], fill=(220, 220, 255))
    d.ellipse([-900, 1180, W + 900, 1180 + 2200], fill=(30, 90, 180))
    d.ellipse([-400, 1240, 520, 1500], fill=(60, 150, 90))
    sx = 540 + 60 * math.sin(t * 0.5)
    sy = 640 + 20 * math.sin(t * 0.8)
    for side in (-1, 1):
        x0, x1 = sorted((sx + side * 120, sx + side * 420))
        d.rectangle([x0, sy - 60, x1, sy + 60], fill=(40, 80, 170), outline=(150, 190, 255), width=5)
        for j in range(1, 5):
            xx = x0 + j * 60
            d.line([(xx, sy - 60), (xx, sy + 60)], fill=(150, 190, 255), width=3)
    d.rounded_rectangle([sx - 120, sy - 100, sx + 120, sy + 100], radius=18, fill=(200, 200, 215), outline=(120, 120, 140), width=5)
    d.text((sx, sy), "TPU", font=F("InterDisplay-Black.otf", 64), fill=INK, anchor="mm")
    if beam == "up":
        for k in range(6):
            p = ((t * 1.2 + k / 6) % 1)
            yy = 1300 - (1300 - sy - 110) * p
            d.ellipse([sx - 14 + (1 - p) * -160, yy - 14, sx + 14 + (1 - p) * -160, yy + 14], fill=CYAN)
        _label(d, "FIRST ANSWER FROM ORBIT", 1040, F, CYAN, 50)
    elif beam == "down":
        tx, ty = 330, 1300
        if int(t * 4) % 2 == 0 or lt > 0.6:
            d.line([(sx, sy + 100), (tx, ty)], fill=YELLOW, width=10)
        d.ellipse([tx - 22, ty - 22, tx + 22, ty + 22], fill=RED, outline=WHITE, width=5)
        tw = d.textlength(ins.get("label", ""), font=F("Inter-Bold.otf", 40))
        d.rounded_rectangle([tx - 30, ty - 100, tx + tw + 10, ty - 44], radius=14, fill=INK)
        d.text((tx - 10, ty - 72), ins.get("label", ""), font=F("Inter-Bold.otf", 40), fill=WHITE, anchor="lm")
    else:
        _label(d, ins.get("label", ""), 1000, F, WHITE, 42)
    return img


def haiku(ins, t, lt, F):
    img = _bg((10, 8, 34), (40, 14, 60))
    d = ImageDraw.Draw(img)
    r = random.Random(3)
    for _ in range(120):
        x, y = r.uniform(0, W), r.uniform(0, H)
        d.ellipse([x, y, x + 2, y + 2], fill=(230, 230, 255))
    d.rounded_rectangle([90, 420, 990, 1240], radius=40, fill=(255, 248, 228), outline=YELLOW, width=8)
    d.text((W / 2, 510), "A HAIKU BY GLITCH", font=F("Inter-Bold.otf", 36), fill=(150, 110, 40), anchor="mm")
    lines = ins["lines"]
    # reveal lines across the insert (approx thirds of line duration)
    dur = ins.get("_dur", 6.0)
    for i, ln in enumerate(lines):
        p = _ease((lt - i * dur / 3 + 0.2) / 0.4)
        if p <= 0:
            continue
        size = 60
        while d.textlength(ln, font=F("InterDisplay-Black.otf", size)) > 820:
            size -= 4
        col = (40, 28, 60, int(255 * p))
        d.text((W / 2, 680 + i * 150 + (1 - p) * 20), ln, font=F("InterDisplay-Black.otf", size), fill=col, anchor="mm")
    d.text((W / 2, 1150), ins.get("by", ""), font=F("Inter-SemiBold.otf", 40), fill=(150, 110, 40), anchor="mm")
    return img


def draw(ins, t, lt, F):
    kind = ins.get("type")
    if kind == "counter":
        return counter(ins, t, lt, F)
    if kind == "timer":
        return timer(ins, t, lt, F)
    if kind == "laptop":
        return laptop(ins, t, lt, F)
    if kind == "phone":
        return phone(ins, t, lt, F)
    if kind == "thermo":
        return thermo(ins, t, lt, F)
    if kind == "map":
        return map_pins(ins, t, lt, F)
    if kind == "satellite":
        return satellite(ins, t, lt, F)
    if kind == "uplink":
        return satellite(ins, t, lt, F, beam="up")
    if kind == "downlink":
        return satellite(ins, t, lt, F, beam="down")
    if kind == "haiku":
        return haiku(ins, t, lt, F)
    return None
