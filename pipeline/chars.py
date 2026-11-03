"""Byte & Glitch, drawn procedurally with expressions.

Each draw_* returns an RGBA image (CHAR_SIZE square) of the character.
mood strings:
  Glitch: neutral, panic, sad, suspicious, listening, shocked, shocked_happy,
          scheming, hyped, whisper, determined
  Byte:   neutral, calm, smirk, proud, happy, serious
"""
import math
import random

import numpy as np
from PIL import Image, ImageDraw

CYAN = (54, 226, 217)
PINK = (255, 79, 163)
YELLOW = (255, 212, 71)
WHITE = (245, 246, 255)
INK = (14, 10, 26)

SS = 2
CHAR_SIZE = 520


def _dim(c, k):
    return tuple(int(v * k) for v in c)


# ------------------------------------------------------------------ BYTE
def draw_byte(t, mouth, mood="neutral", talking=False, dim=1.0):
    S = CHAR_SIZE * SS
    u = SS * CHAR_SIZE / 420
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cx = S // 2
    bob = math.sin(t * 2.6) * 6 * u
    if mood == "happy":
        bob = -abs(math.sin(t * 7)) * 14 * u
    col = _dim(CYAN, dim)
    top = 40 * u

    # antenna
    ay = top + 30 * u + bob
    lean = math.sin(t * 3.1) * 10 * u
    d.line([(cx, ay + 45 * u), (cx + lean, ay)], fill=col, width=int(6 * u))
    r = (11 + 4 * (0.5 + 0.5 * math.sin(t * 6))) * u
    acol = YELLOW if mood != "serious" else (255, 90, 90)
    d.ellipse([cx + lean - r, ay - r, cx + lean + r, ay + r], fill=_dim(acol, dim))

    # head
    hx0, hy0, hx1, hy1 = cx - 150 * u, top + 75 * u + bob, cx + 150 * u, top + 305 * u + bob
    d.rounded_rectangle([hx0, hy0, hx1, hy1], radius=int(50 * u), fill=_dim((30, 42, 74), dim), outline=col, width=int(8 * u))
    sx0, sy0, sx1, sy1 = hx0 + 30 * u, hy0 + 30 * u, hx1 - 30 * u, hy1 - 30 * u
    d.rounded_rectangle([sx0, sy0, sx1, sy1], radius=int(30 * u), fill=(6, 12, 24))
    # screen scanline glint
    gx = sx0 + ((t * 120 * u) % (sx1 - sx0 + 200 * u)) - 100 * u
    d.line([(gx, sy0 + 6 * u), (gx - 40 * u, sy1 - 6 * u)], fill=(20, 40, 56), width=int(14 * u))

    blink = ((t + 0.7) % 3.9) < 0.12
    ey = sy0 + 64 * u
    look = math.sin(t * 0.8) * 8 * u
    for side in (-1, 1):
        ex = cx + side * 56 * u + look
        if blink:
            d.rounded_rectangle([ex - 22 * u, ey - 4 * u, ex + 22 * u, ey + 4 * u], radius=int(4 * u), fill=col)
        elif mood in ("calm", "happy", "proud"):
            # happy arcs ^ ^
            d.arc([ex - 26 * u, ey - 20 * u, ex + 26 * u, ey + 30 * u], 200, 340, fill=col, width=int(10 * u))
        elif mood == "serious":
            d.rounded_rectangle([ex - 24 * u, ey - 6 * u, ex + 24 * u, ey + 16 * u], radius=int(6 * u), fill=col)
            d.line([(ex - 22 * u, ey - 22 * u - side * 3 * u), (ex + 22 * u, ey - 22 * u + side * 3 * u)], fill=col, width=int(7 * u))
        elif mood == "smirk":
            h = 40 * u if side < 0 else 22 * u
            d.rounded_rectangle([ex - 20 * u, ey - h / 2 + (8 * u if side > 0 else 0), ex + 20 * u, ey + h / 2], radius=int(10 * u), fill=col)
        else:
            d.rounded_rectangle([ex - 20 * u, ey - 22 * u, ex + 20 * u, ey + 22 * u], radius=int(10 * u), fill=col)

    # mouth
    my = sy1 - 40 * u
    if talking:
        mh = (6 + 30 * mouth) * u
        mw = (64 - 16 * mouth) * u
        d.rounded_rectangle([cx - mw / 2, my - mh / 2, cx + mw / 2, my + mh / 2], radius=int(min(mh, mw) / 2), fill=col)
    elif mood in ("smirk",):
        d.arc([cx - 40 * u, my - 30 * u, cx + 30 * u, my + 10 * u], 20, 140, fill=col, width=int(8 * u))
    elif mood in ("calm", "happy", "proud"):
        d.arc([cx - 36 * u, my - 34 * u, cx + 36 * u, my + 12 * u], 20, 160, fill=col, width=int(8 * u))
    else:
        d.rounded_rectangle([cx - 30 * u, my - 4 * u, cx + 30 * u, my + 4 * u], radius=int(4 * u), fill=col)

    # body + arms
    by = hy1 + 10 * u
    d.rounded_rectangle([cx - 95 * u, by, cx + 95 * u, by + 70 * u], radius=int(22 * u), fill=_dim((30, 42, 74), dim), outline=col, width=int(6 * u))
    d.ellipse([cx - 12 * u, by + 22 * u, cx + 12 * u, by + 46 * u], fill=_dim(YELLOW, dim))
    if mood == "proud" or (talking and mouth > 0.3):
        wave = math.sin(t * 7) * 20 * u
        d.line([(cx + 95 * u, by + 25 * u), (cx + 170 * u, by - 40 * u + wave)], fill=col, width=int(11 * u))
        d.ellipse([cx + 155 * u, by - 58 * u + wave, cx + 187 * u, by - 26 * u + wave], fill=col)
    else:
        d.line([(cx + 95 * u, by + 25 * u), (cx + 160 * u, by + 50 * u)], fill=col, width=int(11 * u))
    if mood == "happy":
        d.line([(cx - 95 * u, by + 25 * u), (cx - 170 * u, by - 50 * u)], fill=col, width=int(11 * u))
    else:
        d.line([(cx - 95 * u, by + 25 * u), (cx - 160 * u, by + 50 * u)], fill=col, width=int(11 * u))
    # wheels
    d.ellipse([cx - 70 * u, by + 66 * u, cx - 30 * u, by + 106 * u], fill=_dim((24, 30, 56), dim), outline=col, width=int(5 * u))
    d.ellipse([cx + 30 * u, by + 66 * u, cx + 70 * u, by + 106 * u], fill=_dim((24, 30, 56), dim), outline=col, width=int(5 * u))
    return im.resize((CHAR_SIZE, CHAR_SIZE), Image.LANCZOS)


# ------------------------------------------------------------------ GLITCH
def draw_glitch(t, mouth, mood="neutral", talking=False, dim=1.0, rng=random):
    S = CHAR_SIZE * SS
    u = SS * CHAR_SIZE / 420
    cx, cy = S // 2, S // 2 + 6 * u
    float_y = math.sin(t * 2.4 + 1) * 10 * u
    if mood == "hyped":
        float_y = -abs(math.sin(t * 8)) * 30 * u
    shake = 0
    if mood in ("panic", "shocked"):
        shake = math.sin(t * 60) * 6 * u
    rot = math.sin(t * 1.3) * 0.10 + (0.05 * math.sin(t * 25) if talking and mouth > 0.3 else 0)
    if mood == "sad":
        rot = -0.18
    R = 150 * u
    col = _dim(PINK, dim)

    def hexagon(ox=0.0, oy=0.0, rr=R):
        return [(cx + ox + shake + rr * math.cos(rot + k * math.pi / 3 + math.pi / 6),
                 cy + oy + float_y + rr * math.sin(rot + k * math.pi / 3 + math.pi / 6)) for k in range(6)]

    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    jitter = ((6 + 10 * mouth) if talking else 3) * u
    if mood in ("panic", "hyped", "shocked", "shocked_happy"):
        jitter += 6 * u
    for off, c in (((-jitter, 0), (0, 255, 255, 120)), ((jitter, 0), (255, 0, 120, 120))):
        lay = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        ImageDraw.Draw(lay).polygon(hexagon(*off), outline=c, width=int(8 * u))
        im = Image.alpha_composite(im, lay)
    d = ImageDraw.Draw(im)
    d.polygon(hexagon(), fill=_dim((52, 18, 58), dim), outline=col, width=int(8 * u))

    ex, ey = cx + shake, cy + float_y - 34 * u
    er = 56 * u
    if mood in ("shocked", "shocked_happy"):
        er = 72 * u
    blink = ((t + 1.3) % 4.1) < 0.12 and mood not in ("shocked", "shocked_happy", "panic")
    px = math.sin(t * 1.7) * 14 * u
    py = math.cos(t * 1.1) * 8 * u
    if mood == "panic":
        px, py = math.sin(t * 40) * 10 * u, 0
    pr = 24 * u if mood not in ("shocked", "panic") else 14 * u

    if blink:
        d.line([(ex - er, ey), (ex + er, ey)], fill=col, width=int(8 * u))
    elif mood in ("hyped", "shocked_happy") and int(t * 4) % 2 == 0 and mood == "hyped":
        # star eye
        pts = []
        for k in range(10):
            rr = er * (1 if k % 2 == 0 else 0.45)
            a = -math.pi / 2 + k * math.pi / 5 + t * 2
            pts.append((ex + rr * math.cos(a), ey + rr * math.sin(a)))
        d.polygon(pts, fill=YELLOW)
    elif mood in ("hyped",):
        d.arc([ex - er, ey - er * 0.6, ex + er, ey + er * 1.2], 200, 340, fill=WHITE, width=int(14 * u))
    else:
        d.ellipse([ex - er, ey - er, ex + er, ey + er], fill=WHITE)
        d.ellipse([ex - pr + px, ey - pr + py, ex + pr + px, ey + pr + py], fill=INK)
        d.ellipse([ex - pr * 0.3 + px + pr * 0.4, ey - pr * 0.6 + py, ex + pr * 0.15 + px + pr * 0.4, ey - pr * 0.15 + py], fill=WHITE)
        # lids
        if mood in ("suspicious", "scheming", "whisper"):
            d.chord([ex - er - 4 * u, ey - er - 4 * u, ex + er + 4 * u, ey + er + 4 * u], 180, 360, fill=_dim((52, 18, 58), dim))
            d.line([(ex - er, ey), (ex + er, ey + (6 * u if mood == "scheming" else 0))], fill=col, width=int(8 * u))
        elif mood == "sad":
            d.chord([ex - er - 4 * u, ey - er - 4 * u, ex + er + 4 * u, ey + er + 4 * u], 200, 340, fill=_dim((52, 18, 58), dim))
            # tear
            ty = ey + er + ((t * 140 * u) % (90 * u))
            d.ellipse([ex + er * 0.5 - 8 * u, ty - 10 * u, ex + er * 0.5 + 8 * u, ty + 12 * u], fill=(120, 200, 255))
        elif mood == "determined":
            d.polygon([(ex - er - 6 * u, ey - er - 10 * u), (ex + er + 6 * u, ey - er + 30 * u), (ex + er + 6 * u, ey - er - 10 * u)], fill=_dim((52, 18, 58), dim))
            d.line([(ex - er, ey - er - 6 * u), (ex + er, ey - er + 30 * u)], fill=col, width=int(9 * u))

    # mouth
    my = cy + float_y + 64 * u
    if talking:
        if mood in ("shocked", "shocked_happy", "panic"):
            mh = (16 + 40 * mouth) * u
            d.ellipse([ex - 28 * u, my - mh / 2, ex + 28 * u, my + mh / 2], fill=INK, outline=col, width=int(6 * u))
        elif mood == "whisper":
            d.ellipse([ex - 10 * u, my - (5 + 10 * mouth) * u, ex + 10 * u, my + (5 + 10 * mouth) * u], fill=INK, outline=col, width=int(5 * u))
        else:
            amp = (4 + 24 * mouth) * u
            pts = [(ex - 60 * u + i * 20 * u, my + (amp if i % 2 else -amp)) for i in range(7)]
            d.line(pts, fill=col, width=int(7 * u), joint="curve")
    elif mood in ("hyped", "shocked_happy", "happy"):
        d.chord([ex - 50 * u, my - 34 * u, ex + 50 * u, my + 34 * u], 0, 180, fill=INK, outline=col, width=int(6 * u))
    elif mood == "scheming":
        d.arc([ex - 50 * u, my - 40 * u, ex + 40 * u, my + 10 * u], 20, 150, fill=col, width=int(7 * u))
    elif mood in ("sad",):
        d.arc([ex - 40 * u, my - 4 * u, ex + 40 * u, my + 40 * u], 200, 340, fill=col, width=int(7 * u))
    elif mood == "shocked":
        d.ellipse([ex - 18 * u, my - 22 * u, ex + 18 * u, my + 22 * u], fill=INK, outline=col, width=int(6 * u))
    else:
        amp = 5 * u
        pts = [(ex - 50 * u + i * 20 * u, my + (amp if i % 2 else -amp)) for i in range(6)]
        d.line(pts, fill=col, width=int(6 * u))

    # sweat drops (panic)
    if mood == "panic":
        for k, (sx, sy) in enumerate(((-R * 0.9, -R * 0.6), (R * 0.95, -R * 0.4))):
            yy = sy + ((t * 160 * u + k * 50 * u) % (60 * u))
            d.polygon([(cx + sx, cy + yy - 18 * u), (cx + sx - 10 * u, cy + yy + 6 * u), (cx + sx + 10 * u, cy + yy + 6 * u)], fill=(120, 200, 255))
            d.ellipse([cx + sx - 10 * u, cy + yy - 4 * u, cx + sx + 10 * u, cy + yy + 16 * u], fill=(120, 200, 255))
    # sparkles (hyped)
    if mood in ("hyped", "shocked_happy"):
        for k in range(5):
            a = t * 2 + k * 1.256
            rr = R * 1.25
            sx, sy = cx + rr * math.cos(a), cy + float_y + rr * math.sin(a)
            s = (10 + 6 * math.sin(t * 9 + k)) * u
            d.polygon([(sx, sy - s), (sx + s * 0.3, sy - s * 0.3), (sx + s, sy), (sx + s * 0.3, sy + s * 0.3),
                       (sx, sy + s), (sx - s * 0.3, sy + s * 0.3), (sx - s, sy), (sx - s * 0.3, sy - s * 0.3)], fill=YELLOW)
    # question marks (suspicious)
    if mood == "suspicious":
        from PIL import ImageFont  # noqa
    out = im.resize((CHAR_SIZE, CHAR_SIZE), Image.LANCZOS)
    if talking and mood in ("panic", "hyped", "shocked") and (int(t * 30) % 7 == 0):
        arr = np.array(out)
        y0 = rng.randint(120, 380)
        arr[y0:y0 + 16] = np.roll(arr[y0:y0 + 16], rng.choice([-22, 22]), axis=1)
        out = Image.fromarray(arr)
    return out
