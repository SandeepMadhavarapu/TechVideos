"""Scene environments ("sets") and animated props, drawn procedurally.

Static parts of each set are drawn once and cached; animate_* adds motion.
"""
import math
import random
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H = 1080, 1920
CYAN = (54, 226, 217)
PINK = (255, 79, 163)
YELLOW = (255, 212, 71)
WHITE = (245, 246, 255)
RED = (255, 72, 88)
GREEN = (72, 230, 140)


def _grad(top, bot, h=H):
    y = np.linspace(0, 1, h)[:, None]
    g = (np.array(top) * (1 - y) + np.array(bot) * y)[:, None, :].repeat(W, axis=1)
    return Image.fromarray(g.astype(np.uint8))


def _glow(img, boxes):
    glow = Image.new("RGB", (W, H), (0, 0, 0))
    g = ImageDraw.Draw(glow)
    for box, col in boxes:
        g.ellipse(box, fill=col)
    glow = glow.filter(ImageFilter.GaussianBlur(140))
    a = np.asarray(img, np.int16) + np.asarray(glow, np.int16) // 2
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def _skyline(d, base_y, seed, col, lit, max_h=520, win_col=YELLOW):
    r = random.Random(seed)
    x = -20
    while x < W + 20:
        bw = r.randint(70, 160)
        bh = r.randint(160, max_h)
        d.rectangle([x, base_y - bh, x + bw, base_y + 600], fill=col)
        if r.random() < 0.3:
            d.rectangle([x + bw * 0.4, base_y - bh - 50, x + bw * 0.45, base_y - bh], fill=col)
        for wy in range(int(base_y - bh + 20), int(base_y), 34):
            for wx in range(int(x + 12), int(x + bw - 16), 26):
                if r.random() < lit:
                    d.rectangle([wx, wy, wx + 12, wy + 16], fill=win_col)
        x += bw + r.randint(4, 18)


def _floor(d, horizon, col):
    for i in range(-14, 15):
        d.line([(W / 2 + i * 40, horizon), (W / 2 + i * 260, H)], fill=col, width=2)
    for j in range(12):
        yy = horizon + (H - horizon) * (j / 12) ** 1.8
        d.line([(0, yy), (W, yy)], fill=col, width=2)


@lru_cache(maxsize=16)
def base_set(name):
    if name == "bedroom_night":
        img = _grad((8, 10, 26), (26, 14, 46))
        d = ImageDraw.Draw(img)
        # window
        wx0, wy0, wx1, wy1 = 120, 560, 960, 1150
        d.rounded_rectangle([wx0 - 16, wy0 - 16, wx1 + 16, wy1 + 16], radius=20, fill=(40, 30, 70))
        win = _grad((14, 20, 60), (60, 30, 90), wy1 - wy0)
        win = win.crop((0, 0, wx1 - wx0, wy1 - wy0))
        wd = ImageDraw.Draw(win)
        wd.ellipse([620, 60, 740, 180], fill=(250, 240, 210))
        wd.ellipse([600, 50, 710, 160], fill=(30, 26, 72))
        _skyline(wd, wy1 - wy0 + 40, 7, (18, 16, 44), 0.25)
        img.paste(win, (wx0, wy0))
        d.line([((wx0 + wx1) / 2, wy0), ((wx0 + wx1) / 2, wy1)], fill=(40, 30, 70), width=14)
        d.line([(wx0, (wy0 + wy1) / 2), (wx1, (wy0 + wy1) / 2)], fill=(40, 30, 70), width=14)
        # floor + desk
        d.rectangle([0, 1420, W, H], fill=(22, 14, 36))
        d.rectangle([0, 1410, W, 1426], fill=(46, 30, 70))
        img = _glow(img, [((300, 1100, 900, 1600), (40, 60, 120))])
        return img
    if name == "server_room":
        img = _grad((6, 14, 22), (10, 30, 40))
        d = ImageDraw.Draw(img)
        for i, x in enumerate(range(-40, W + 40, 190)):
            d.rectangle([x, 520, x + 150, 1420], fill=(16, 28, 40), outline=(30, 60, 70), width=3)
            for y in range(560, 1400, 40):
                d.rectangle([x + 14, y, x + 136, y + 26], fill=(10, 20, 30))
        _floor(d, 1420, (20, 70, 80))
        img = _glow(img, [((-200, 600, 700, 1500), (0, 80, 80)), ((500, 400, 1300, 1300), (0, 60, 90))])
        return img
    if name == "city_night":
        img = _grad((10, 8, 30), (50, 16, 70))
        d = ImageDraw.Draw(img)
        _skyline(d, 1180, 3, (30, 20, 60), 0.18, 640, PINK)
        _skyline(d, 1300, 11, (18, 12, 40), 0.22, 520)
        d.rectangle([0, 1300, W, H], fill=(16, 10, 34))
        _floor(d, 1300, (70, 36, 120))
        img = _glow(img, [((-200, 300, 600, 1100), (90, 20, 90)), ((500, 700, 1300, 1500), (20, 60, 110))])
        return img
    if name == "sunrise":
        img = _grad((40, 20, 80), (255, 140, 90))
        d = ImageDraw.Draw(img)
        d.ellipse([340, 820, 740, 1220], fill=(255, 210, 120))
        _skyline(d, 1260, 5, (60, 26, 70), 0.0, 560)
        d.rectangle([0, 1260, W, H], fill=(46, 20, 56))
        _floor(d, 1260, (110, 50, 100))
        img = _glow(img, [((200, 700, 900, 1400), (120, 70, 20))])
        return img
    if name == "wall_street":
        img = _grad((6, 18, 14), (14, 40, 30))
        d = ImageDraw.Draw(img)
        # columns
        d.polygon([(120, 560), (540, 400), (960, 560)], fill=(24, 50, 40))
        d.rectangle([120, 560, 960, 600], fill=(30, 60, 48))
        for x in range(160, 960, 120):
            d.rectangle([x, 600, x + 50, 1300], fill=(26, 54, 44))
        d.rectangle([100, 1300, 980, 1340], fill=(30, 60, 48))
        _floor(d, 1340, (30, 90, 60))
        img = _glow(img, [((100, 500, 1000, 1300), (10, 70, 40))])
        return img
    if name == "stakeout":
        img = _grad((4, 4, 16), (20, 10, 40))
        d = ImageDraw.Draw(img)
        r = random.Random(4)
        for _ in range(160):
            x, y = r.uniform(0, W), r.uniform(0, 1100)
            s = r.choice([1, 2, 2, 3])
            d.ellipse([x, y, x + s, y + s], fill=(200, 200, 240))
        _skyline(d, 1320, 21, (12, 10, 30), 0.08, 700)
        d.rectangle([0, 1320, W, H], fill=(14, 10, 28))
        d.rectangle([0, 1320, W, 1340], fill=(40, 30, 70))
        return img
    if name == "vault":
        img = _grad((24, 4, 10), (50, 10, 24))
        d = ImageDraw.Draw(img)
        # vault door
        cx, cy, R = 540, 900, 380
        d.ellipse([cx - R - 30, cy - R - 30, cx + R + 30, cy + R + 30], fill=(40, 30, 40))
        d.ellipse([cx - R, cy - R, cx + R, cy + R], fill=(70, 60, 72), outline=(120, 110, 125), width=10)
        d.ellipse([cx - R + 60, cy - R + 60, cx + R - 60, cy + R - 60], outline=(95, 85, 100), width=8)
        for k in range(12):
            a = k * math.pi / 6
            d.ellipse([cx + (R - 30) * math.cos(a) - 14, cy + (R - 30) * math.sin(a) - 14,
                       cx + (R - 30) * math.cos(a) + 14, cy + (R - 30) * math.sin(a) + 14], fill=(140, 130, 145))
        d.rectangle([0, 1420, W, H], fill=(28, 8, 16))
        _floor(d, 1420, (90, 20, 40))
        img = _glow(img, [((-100, 500, 1200, 1400), (110, 0, 20))])
        return img
    if name == "supermarket":
        img = _grad((236, 238, 246), (200, 206, 222))
        d = ImageDraw.Draw(img)
        d.rectangle([0, 0, W, 460], fill=(214, 218, 232))
        for x in range(60, W, 240):
            d.rectangle([x, 120, x + 160, 140], fill=(255, 255, 250))
        # fridge row with glass doors
        d.rectangle([0, 560, W, 1330], fill=(70, 80, 100))
        for i, x in enumerate(range(20, W, 175)):
            d.rectangle([x, 590, x + 160, 1300], fill=(120, 170, 210), outline=(200, 210, 225), width=8)
            for y in range(640, 1280, 110):
                d.rectangle([x + 10, y + 70, x + 150, y + 78], fill=(220, 225, 235))
                r = random.Random(i * 31 + y)
                for k in range(4):
                    bx = x + 16 + k * 34
                    col = r.choice([(255, 120, 120), (255, 210, 90), (120, 200, 255), (140, 230, 160), (250, 250, 250)])
                    d.rounded_rectangle([bx, y + 22, bx + 26, y + 70], radius=6, fill=col)
            d.rectangle([x + 140, 900, x + 148, 1000], fill=(230, 235, 245))
        d.rectangle([0, 520, W, 560], fill=(40, 120, 200))
        d.text((W / 2, 540), "FROZEN", fill=(255, 255, 255), anchor="mm")
        d.rectangle([0, 1330, W, H], fill=(186, 190, 204))
        for j in range(8):
            yy = 1330 + (H - 1330) * (j / 8) ** 1.6
            d.line([(0, yy), (W, yy)], fill=(170, 174, 190), width=3)
        return img
    if name == "space":
        img = _grad((2, 2, 10), (8, 6, 30))
        d = ImageDraw.Draw(img)
        r = random.Random(9)
        for _ in range(260):
            x, y = r.uniform(0, W), r.uniform(0, H)
            s = r.choice([1, 1, 2, 2, 3])
            d.ellipse([x, y, x + s, y + s], fill=(220, 220, 255))
        # earth curve
        d.ellipse([-900, 1450, W + 900, 1450 + 2200], fill=(30, 90, 180))
        d.ellipse([-500, 1520, 500, 1800], fill=(60, 150, 90))
        d.ellipse([500, 1600, 1500, 1900], fill=(60, 150, 90))
        img = _glow(img, [((-300, 1250, W + 300, 1700), (40, 110, 200))])
        return img
    # default
    img = _grad((10, 12, 28), (34, 14, 58))
    _floor(ImageDraw.Draw(img), 1180, (60, 40, 110))
    return img


def animate_set(canvas, name, t):
    """Add moving bits on top of the cached base. canvas is RGBA."""
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    if name == "bedroom_night":
        # desk + laptop glow pulse
        d.rectangle([560, 1300, 1080, 1330], fill=(70, 44, 90, 255))
        d.rectangle([600, 1330, 620, 1440], fill=(60, 40, 80, 255))
        d.rectangle([1020, 1330, 1040, 1440], fill=(60, 40, 80, 255))
        a = int(140 + 60 * math.sin(t * 5))
        d.polygon([(700, 1300), (980, 1300), (960, 1140), (720, 1140)], fill=(30, 30, 50, 255), outline=(120, 120, 160, 255))
        d.polygon([(725, 1150), (955, 1150), (965, 1290), (715, 1290)], fill=(255, 60, 80, a))
        # clock 3:00
        d.ellipse([170, 300, 330, 460], fill=(30, 22, 56, 255), outline=(120, 100, 180, 255), width=6)
        d.line([(250, 380), (250, 320)], fill=WHITE + (255,), width=8)
        d.line([(250, 380), (300, 380)], fill=WHITE + (255,), width=8)
        if int(t * 2) % 2 == 0:
            d.ellipse([240, 370, 260, 390], fill=RED + (255,))
    elif name == "server_room":
        r = random.Random(int(t * 8))
        for x in range(-40, W + 40, 190):
            for y in range(560, 1400, 40):
                for k in range(3):
                    if r.random() < 0.55:
                        c = r.choice([CYAN, GREEN, YELLOW])
                        d.ellipse([x + 100 + k * 10, y + 9, x + 107 + k * 10, y + 16], fill=c + (255,))
    elif name == "city_night":
        for i in range(6):
            yy = 300 + i * 70
            xx = (t * (200 + i * 60) + i * 400) % (W + 600) - 300
            d.line([(xx, yy), (xx + 160, yy)], fill=(CYAN if i % 2 else PINK) + (90,), width=4)
    elif name == "sunrise":
        for i in range(10):
            a = i * math.pi / 10 + t * 0.15
            d.line([(540, 1020), (540 + 1400 * math.cos(a + math.pi), 1020 + 1400 * math.sin(a + math.pi))],
                   fill=(255, 220, 140, 26), width=40)
    elif name == "wall_street":
        # rising chart line
        pts = []
        for i in range(30):
            x = 60 + i * 33
            y = 1100 - i * 14 - 40 * math.sin(i * 0.9 + t * 2) - (i / 30) * 120 * min(1, t / 3)
            pts.append((x, y))
        d.line(pts, fill=GREEN + (230,), width=10, joint="curve")
        d.polygon([pts[-1], (pts[-1][0] - 30, pts[-1][1] + 10), (pts[-1][0] - 10, pts[-1][1] + 30)], fill=GREEN + (230,))
    elif name == "vault":
        for bx in (110, 970):
            a = t * 5 + (0 if bx < 500 else 1.5)
            d.ellipse([bx - 50, 300, bx + 50, 400], fill=(255, 40, 60, 255))
            L = 900
            d.polygon([(bx, 350), (bx + L * math.cos(a - 0.2), 350 + L * math.sin(a - 0.2)),
                       (bx + L * math.cos(a + 0.2), 350 + L * math.sin(a + 0.2))], fill=(255, 40, 60, 40))
        if int(t * 2) % 2 == 0:
            d.rectangle([0, 0, W, H], fill=(255, 0, 30, 22))
    elif name == "space":
        for i in range(3):
            yy = (t * 40 + i * 600) % (H + 200) - 100
            d.line([(W - 200 - i * 300, yy), (W - 120 - i * 300, yy + 40)], fill=(255, 255, 255, 80), width=3)
    elif name == "stakeout":
        a = math.sin(t * 0.8) * 0.5 - math.pi / 2
        sx, sy = 540, 1330
        L = 1600
        d.polygon([(sx, sy), (sx + L * math.cos(a - 0.12), sy + L * math.sin(a - 0.12)),
                   (sx + L * math.cos(a + 0.12), sy + L * math.sin(a + 0.12))], fill=(255, 240, 180, 34))
    canvas.alpha_composite(lay)


# ------------------------------------------------------------------ props
def draw_prop(canvas, name, t, local_t, font_fn):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    if name in ("bill", "bill_cover"):
        k = min(1, local_t / 0.5)
        x, y = 680, 1010 - 30 * math.sin(t * 2.5)
        if name == "bill_cover":
            x, y = 640, 1130
        ang = math.sin(t * 2) * 6
        card = Image.new("RGBA", (300, 380), (0, 0, 0, 0))
        cd = ImageDraw.Draw(card)
        cd.rounded_rectangle([0, 0, 299, 379], radius=18, fill=(250, 248, 240, 255))
        cd.text((150, 54), "AI BILL", font=font_fn("InterDisplay-Black.otf", 54), fill=(30, 20, 40), anchor="mm")
        for i in range(5):
            cd.rectangle([30, 110 + i * 34, 30 + (180 + (i * 37) % 60), 124 + i * 34], fill=(200, 196, 210))
        cd.text((150, 300), "OVERDUE", font=font_fn("InterDisplay-Black.otf", 52), fill=RED, anchor="mm")
        cd.rectangle([20, 262, 279, 338], outline=RED, width=6)
        card = card.rotate(ang, expand=True, resample=Image.BICUBIC)
        if k < 1:
            card = card.resize((max(1, int(card.width * k)), max(1, int(card.height * k))))
        lay.alpha_composite(card, (int(x - card.width / 2 + 120), int(y - card.height / 2)))
    elif name == "coins":
        r = random.Random(3)
        for i in range(18):
            st = r.uniform(0, 0.8)
            p = (local_t - st) / 1.2
            if p <= 0:
                continue
            p = p % 1
            x0, y0 = r.uniform(-100, 300), r.uniform(300, 900)
            x = x0 + (900 - x0) * p
            y = y0 + (1150 - y0) * p - 400 * math.sin(p * math.pi)
            s = 26 + r.uniform(0, 14)
            squash = abs(math.cos(t * 8 + i))
            d.ellipse([x - s * squash, y - s, x + s * squash, y + s], fill=YELLOW + (255,), outline=(200, 150, 30, 255), width=4)
    elif name == "price_drop":
        # falling price bars
        for i in range(5):
            h = [380, 320, 250, 200, 160][i] * min(1, local_t / 0.6 + i * 0.05)
            x = 640 + i * 70
            d.rounded_rectangle([x, 1400 - h, x + 50, 1400], radius=10, fill=(CYAN if i == 4 else (60, 90, 110)) + (255,))
        d.line([(650, 1000), (960, 1230)], fill=RED + (255,), width=10)
        d.polygon([(960, 1230), (920, 1225), (950, 1195)], fill=RED + (255,))
    elif name == "speed":
        r = random.Random(7)
        for i in range(26):
            y = r.uniform(380, 1500)
            ln = r.uniform(120, 360)
            x = (r.uniform(0, W) - t * r.uniform(1400, 2400)) % (W + ln) - ln
            d.line([(x, y), (x + ln, y)], fill=(255, 255, 255, 70), width=r.choice([3, 4, 6]))
    elif name == "swarm":
        r = random.Random(11)
        for i in range(34):
            ph = r.uniform(0, 6.28)
            rad = r.uniform(140, 470)
            sp = r.uniform(0.6, 1.6) * (1 if i % 2 else -1)
            cx = 540 + rad * math.cos(ph + t * sp)
            cy = 1100 + rad * 0.45 * math.sin(ph + t * sp) - 220
            s = r.uniform(16, 26)
            d.rounded_rectangle([cx - s, cy - s * 0.8, cx + s, cy + s * 0.8], radius=8, fill=YELLOW + (255,))
            d.rectangle([cx - s * 0.5, cy - s * 0.25, cx - s * 0.2, cy + s * 0.15], fill=(30, 20, 40, 255))
            d.rectangle([cx + s * 0.2, cy - s * 0.25, cx + s * 0.5, cy + s * 0.15], fill=(30, 20, 40, 255))
            d.line([(cx, cy - s * 0.8), (cx, cy - s * 1.3)], fill=YELLOW + (255,), width=3)
    elif name == "ticker":
        y = 1560
        d.rectangle([0, y - 34, W, y + 34], fill=(6, 14, 10, 235))
        txt = "  ▲ S-1 FILED  •  PROPOSED IPO  •  OCT 26, 2026  •  SEC  •  ANTHROPIC  "
        f = font_fn("Inter-Bold.otf", 40)
        tw = d.textlength(txt, font=f)
        off = -(t * 220) % tw
        for k in range(-1, 3):
            d.text((off + k * tw - tw, y), txt, font=f, fill=GREEN + (255,), anchor="lm")
    elif name == "searchlight":
        pass
    elif name == "alarm":
        pass
    elif name == "laptop":
        x, y = 540, 960 + 10 * math.sin(t * 2)
        d.polygon([(x - 170, y + 110), (x + 170, y + 110), (x + 140, y - 110), (x - 140, y - 110)], fill=(30, 30, 44, 255), outline=(160, 160, 190, 255))
        d.polygon([(x - 125, y - 95), (x + 125, y - 95), (x + 150, y + 95), (x - 150, y + 95)], fill=(10, 14, 12, 255))
        f = font_fn("Inter-Bold.otf", 26)
        lines = ["> approve_withdrawal", "> bypass ok", "> sending...", "> $$$$$$$$$$$$"]
        n = int(local_t * 6)
        for i, ln in enumerate(lines[: min(len(lines), n)]):
            d.text((x - 120, y - 70 + i * 40), ln, font=f, fill=(80, 255, 140, 255))
        # skull-free warning badge
        d.rounded_rectangle([x - 120, y - 170, x + 120, y - 120], radius=14, fill=RED + (255,))
        d.text((x, y - 145), "COMPROMISED", font=font_fn("Inter-Bold.otf", 30), fill=WHITE + (255,), anchor="mm")
    elif name == "heat":
        # wavy heat lines rising from freezers + red tint + thermometer
        for i in range(9):
            x0 = 60 + i * 120
            pts = []
            for k in range(12):
                yy = 1280 - k * 60 - (t * 140 % 60)
                pts.append((x0 + 18 * math.sin(k * 0.9 + t * 4 + i), yy))
            d.line(pts, fill=(255, 120, 60, 120), width=6, joint="curve")
        d.rectangle([0, 560, W, 1330], fill=(255, 80, 40, 60))
        tx, ty = 960, 700
        lvl = min(1, local_t / 1.2)
        d.rounded_rectangle([tx - 26, ty, tx + 26, ty + 420], radius=26, fill=(250, 250, 250, 255), outline=(60, 60, 80, 255), width=5)
        d.rounded_rectangle([tx - 12, ty + 400 - 380 * lvl, tx + 12, ty + 400], radius=12, fill=RED + (255,))
        d.ellipse([tx - 46, ty + 380, tx + 46, ty + 472], fill=RED + (255,), outline=(60, 60, 80, 255), width=5)
    elif name in ("satellite", "haiku"):
        if name == "satellite":
            k = 0.62
            sx = 540 + 160 * math.sin(t * 0.4)
            sy = 930 + 25 * math.sin(t * 0.7)
            P = lambda dx, dy: (sx + dx * k, sy + dy * k)
            for side in (-1, 1):
                x0, x1 = sorted((side * 90, side * 330))
                d.rectangle([*P(x0, -40), *P(x1, 40)], fill=(40, 80, 170, 255), outline=(150, 190, 255, 255), width=3)
                for j in range(1, 4):
                    xx = x0 + j * 60
                    d.line([P(xx, -40), P(xx, 40)], fill=(150, 190, 255, 255), width=2)
            d.rounded_rectangle([*P(-90, -70), *P(90, 70)], radius=12, fill=(200, 200, 215, 255), outline=(120, 120, 140, 255), width=3)
            d.text((sx, sy), "TPU", font=font_fn("InterDisplay-Black.otf", 30), fill=(30, 30, 50, 255), anchor="mm")
            if int(t * 3) % 2 == 0:
                d.line([P(0, 70), (sx - 60, 1700)], fill=(255, 220, 120, 120), width=5)
        else:
            p = min(1, local_t / 0.6)
            cx, cy = 540, 945
            w, h = 600 * p, 230 * p
            if p > 0.05:
                d.rounded_rectangle([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2], radius=24, fill=(255, 248, 225, 245), outline=YELLOW + (255,), width=5)
                if p > 0.9:
                    d.text((cx, cy - 72), "FIRST AI ANSWER FROM ORBIT", font=font_fn("Inter-Bold.otf", 28), fill=(120, 90, 30, 255), anchor="mm")
                    for i, ww in enumerate((300, 400, 300)):
                        d.rounded_rectangle([cx - ww / 2, cy - 30 + i * 44, cx + ww / 2, cy - 12 + i * 44], radius=9, fill=(205, 185, 145, 255))
    canvas.alpha_composite(lay)
