"""Byte & Glitch story renderer v2: sets, emotions, stickers, source cards, camera.

World layer (set + props + characters) gets camera moves; UI layer (stickers,
source card, captions, header) stays fixed on top.
"""
import math
import os
import random
from functools import lru_cache

from PIL import Image, ImageDraw, ImageFont

from . import chars, inserts, world

W, H = 1080, 1920
HERE = os.path.dirname(os.path.abspath(__file__))
FONT_DIR = os.path.join(HERE, "..", "assets", "fonts")

CYAN, PINK, YELLOW, WHITE = chars.CYAN, chars.PINK, chars.YELLOW, chars.WHITE
MUTED = (170, 176, 210)
RED = (255, 72, 88)
GREEN = (72, 230, 140)
SPEAKER_COLOR = {"byte": CYAN, "glitch": PINK}


@lru_cache(maxsize=128)
def font(name, size):
    for p in (os.path.join(FONT_DIR, name), os.path.join("/usr/share/fonts/opentype/inter", name)):
        if os.path.exists(p):
            return ImageFont.truetype(p, int(size))
    return ImageFont.load_default(int(size))


BLACK = lambda s: font("InterDisplay-Black.otf", s)
BOLD = lambda s: font("Inter-Bold.otf", s)
SEMI = lambda s: font("Inter-SemiBold.otf", s)


def clamp01(x):
    return max(0.0, min(1.0, x))


def ease_out(x):
    return 1 - (1 - clamp01(x)) ** 3


def ease_back(x):
    x = clamp01(x)
    c1, c3 = 1.9, 2.9
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2


# ------------------------------------------------------------------ UI pieces
def sticker(canvas, text, accent, p, y=430, rot=-3, size=118):
    if not text or p <= 0:
        return
    tmp = ImageDraw.Draw(canvas)
    f = BLACK(size)
    b = tmp.multiline_textbbox((0, 0), text, font=f, spacing=0, align="center")
    tw, th = int(b[2] - b[0]), int(b[3] - b[1])
    while tw > W - 170 and size > 60:
        size -= 6
        f = BLACK(size)
        b = tmp.multiline_textbbox((0, 0), text, font=f, spacing=0, align="center")
        tw, th = int(b[2] - b[0]), int(b[3] - b[1])
    pad_x, pad_y = 44, 30
    im = Image.new("RGBA", (tw + pad_x * 2 + 30, th + pad_y * 2 + 30), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # shadow block + main block
    d.rounded_rectangle([18, 18, im.width - 1, im.height - 1], radius=28, fill=(0, 0, 0, 160))
    d.rounded_rectangle([0, 0, im.width - 18, im.height - 18], radius=28, fill=accent + (255,))
    d.multiline_text((pad_x - b[0], pad_y - b[1]), text, font=f, fill=(14, 10, 26), align="center", spacing=0)
    s = ease_back(p)
    im = im.rotate(rot + (1 - clamp01(p)) * 12, expand=True, resample=Image.BICUBIC)
    if s != 1:
        im = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.BICUBIC)
    canvas.alpha_composite(im, (int(W / 2 - im.width / 2), int(y - im.height / 2)))


def checkmark(d, x, y, s, col):
    d.line([(x - s, y), (x - s * 0.3, y + s * 0.7), (x + s, y - s * 0.7)], fill=col, width=int(s * 0.45), joint="curve")


def source_card(canvas, src, p, y=640):
    if not src or p <= 0:
        return
    cw, ch = 940, 280
    im = Image.new("RGBA", (cw + 20, ch + 20), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([12, 14, cw + 12, ch + 14], radius=30, fill=(0, 0, 0, 150))
    d.rounded_rectangle([0, 0, cw, ch], radius=30, fill=(250, 250, 255, 255))
    # fake browser dots + url bar
    for i, c in enumerate(((255, 95, 87), (254, 188, 46), (40, 200, 64))):
        d.ellipse([28 + i * 30, 26, 46 + i * 30, 44], fill=c)
    d.rounded_rectangle([130, 18, cw - 28, 54], radius=18, fill=(232, 233, 242))
    d.text((150, 36), src["url"], font=SEMI(24), fill=(90, 92, 120), anchor="lm")
    # outlet + date
    initial = src["outlet"][0]
    d.ellipse([28, 78, 84, 134], fill=(28, 24, 44))
    d.text((56, 106), initial, font=BLACK(32), fill=WHITE, anchor="mm")
    d.text((100, 92), src["outlet"], font=BOLD(30), fill=(28, 24, 44), anchor="lm")
    d.text((100, 124), src["date"], font=SEMI(24), fill=(110, 112, 140), anchor="lm")
    # headline (wrap to 2 lines)
    words = src["headline"].split()
    f = BOLD(40)
    lines, cur = [], ""
    for w in words:
        test = (cur + " " + w).strip()
        if d.textlength(test, font=f) > cw - 70:
            lines.append(cur)
            cur = w
        else:
            cur = test
    lines.append(cur)
    for i, ln in enumerate(lines[:2]):
        d.text((32, 178 + i * 48), ln, font=f, fill=(20, 18, 34), anchor="lm")
    # badge
    if src.get("rumor"):
        badge = Image.new("RGBA", (230, 74), (0, 0, 0, 0))
        bd = ImageDraw.Draw(badge)
        bd.rounded_rectangle([0, 0, 229, 73], radius=14, outline=RED, width=6)
        bd.text((115, 37), "RUMOR", font=BLACK(40), fill=RED, anchor="mm")
        badge = badge.rotate(-8, expand=True, resample=Image.BICUBIC)
        im.alpha_composite(badge, (cw - badge.width - 20, 70))
    else:
        d.rounded_rectangle([cw - 230, 78, cw - 26, 130], radius=26, fill=(220, 248, 232))
        checkmark(d, cw - 196, 104, 14, (20, 150, 80))
        d.text((cw - 170, 104), "SOURCE", font=BLACK(28), fill=(20, 150, 80), anchor="lm")
    x = int(W / 2 - cw / 2 - (1 - ease_out(p)) * 1100)
    canvas.alpha_composite(im, (x, int(y - ch / 2)))


def stat_badge(canvas, stat, label, p, y=930):
    if not stat or p <= 0:
        return
    s = ease_back(p)
    tmp = ImageDraw.Draw(canvas)
    f = BLACK(150 if len(stat) <= 4 else 108)
    b = tmp.textbbox((0, 0), stat, font=f)
    tw, th = int(b[2] - b[0]), int(b[3] - b[1])
    im = Image.new("RGBA", (tw + 120, th + 120), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.text((60 - b[0], 50 - b[1]), stat, font=f, fill=YELLOW, stroke_width=10, stroke_fill=(14, 10, 26))
    lf = BOLD(38)
    lw = d.textlength(label, font=lf)
    if s != 1:
        im = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.BICUBIC)
    canvas.alpha_composite(im, (int(W / 2 - im.width / 2), int(y - im.height / 2)))
    d2 = ImageDraw.Draw(canvas)
    a = int(255 * ease_out((p - 0.3) / 0.5))
    d2.text((W / 2, y + th / 2 + 40), label, font=lf, fill=WHITE + (a,), anchor="mm", stroke_width=4, stroke_fill=(14, 10, 26))


def caption(canvas, chunk, t, accent, y=1665):
    d = ImageDraw.Draw(canvas)
    f = BLACK(72)
    words = [w["word"].upper() for w in chunk]
    space = 22
    widths = [d.textlength(w, font=f) for w in words]
    total = sum(widths) + space * (len(words) - 1)
    if total > W - 120:
        f = BLACK(int(72 * (W - 120) / total))
        widths = [d.textlength(w, font=f) for w in words]
        total = sum(widths) + space * (len(words) - 1)
    x = W / 2 - total / 2
    for w, wd, info in zip(words, widths, chunk):
        on = info["start"] <= t < info["end"] + 0.04
        d.text((x, y - (6 if on else 0)), w, font=f, fill=accent if on else WHITE, anchor="lm",
               stroke_width=9, stroke_fill=(10, 6, 20))
        x += wd + space


def caption_chunks(words, max_words=3):
    chunks, cur = [], []
    for w in words:
        cur.append(w)
        if len(cur) >= max_words or w["word"][-1] in ".!?,":
            chunks.append(cur)
            cur = []
    if cur:
        chunks.append(cur)
    return chunks


def follow_button(canvas, t, p):
    if p <= 0:
        return
    d = ImageDraw.Draw(canvas)
    s = 1 + 0.06 * math.sin(t * 6)
    w, h = 460 * s, 110 * s
    y = 560
    a = int(255 * ease_out(p))
    d.rounded_rectangle([W / 2 - w / 2, y - h / 2, W / 2 + w / 2, y + h / 2], radius=int(h / 2), fill=PINK + (a,))
    d.text((W / 2, y), "+ FOLLOW", font=BLACK(int(56 * s)), fill=(14, 10, 26, a), anchor="mm")


# ------------------------------------------------------------------ renderer
SAFE_CAPTION_Y = 1370      # above Instagram's bottom UI (~400px)


def source_chip(canvas, src, p):
    if not src or p <= 0:
        return
    d = ImageDraw.Draw(canvas)
    txt = f"{src['outlet']} · {src['date'].rsplit(',', 1)[0]}"
    f = BOLD(30)
    tw = d.textlength(txt, font=f)
    x0 = 60 - (1 - ease_out(p)) * 300
    y0 = 262
    d.rounded_rectangle([x0, y0, x0 + tw + 90, y0 + 54], radius=27, fill=(250, 250, 255, 235))
    if src.get("rumor"):
        d.ellipse([x0 + 14, y0 + 13, x0 + 42, y0 + 41], fill=RED)
    else:
        checkmark(d, x0 + 30, y0 + 27, 10, (20, 150, 80))
    d.text((x0 + 56, y0 + 27), txt, font=f, fill=(24, 20, 40), anchor="lm")


def part_badge(canvas, t, p, text):
    if p <= 0:
        return
    d = ImageDraw.Draw(canvas)
    s = 1 + 0.05 * math.sin(t * 6)
    f = BLACK(int(60 * s))
    tw = d.textlength(text, font=f)
    w, h = tw + 90, 120 * s
    y = 560
    a = int(255 * ease_out(p))
    d.rounded_rectangle([W / 2 - w / 2, y - h / 2, W / 2 + w / 2, y + h / 2], radius=int(h / 2), fill=PINK + (a,))
    d.text((W / 2, y), text, font=f, fill=(14, 10, 26, a), anchor="mm")


def plan_beats(words, start, end, min_len=1.3):
    """Split a line into beats at punctuation, merging short ones."""
    if not words:
        return [start]
    cuts = [start]
    for w in words[:-1]:
        if w["word"][-1] in ".!?,;:" or w["word"].endswith("..."):
            if w["end"] - cuts[-1] >= min_len and end - w["end"] >= min_len * 0.8:
                cuts.append(w["end"])
    return cuts


class Renderer:
    GLITCH_X, BYTE_X, FEET_Y = 300, 790, 1300
    CLOSE_ZOOM = 1.75

    def __init__(self, story, timing, env_b, env_g, fps, total):
        self.story = story
        self.scenes = story["scenes"]
        self.timing = timing
        self.env = {"byte": env_b, "glitch": env_g}
        self.fps = fps
        self.total = total
        self.sources = {s["id"]: s for s in story.get("sources", [])}
        self.chunks = [caption_chunks(seg["words"]) for seg in timing]
        self.rng = random.Random(0)
        self.shots = [self._plan(i) for i in range(len(self.scenes))]
        seen = set()
        self.receipt = []
        for sc in self.scenes:
            sid = sc.get("source")
            self.receipt.append(bool(sid) and sid not in seen)
            if sid:
                seen.add(sid)

    # ---------- timing
    def scene_window(self, i):
        start = self.timing[i].get("scene_start", self.timing[i]["start"]) - (0.08 if i else 10)
        end = (self.timing[i + 1].get("scene_start", self.timing[i + 1]["start"]) - 0.08) if i + 1 < len(self.timing) else self.total + 1
        return max(0.0, start), end

    def scene_at(self, t):
        for i in range(len(self.timing)):
            if t < self.scene_window(i)[1]:
                return i
        return len(self.timing) - 1

    def _plan(self, i):
        sc, seg = self.scenes[i], self.timing[i]
        s0, s1 = self.scene_window(i)
        cuts = plan_beats(seg["words"], seg["start"], seg["end"])
        cuts[0] = s0
        spk = seg["speaker"]
        other = "byte" if spk == "glitch" else "glitch"
        other_visible = sc.get("mood", {}).get(other) != "hidden"
        ins_at = sc.get("insert_at", None) if sc.get("insert") else None
        shots = []
        for k, c in enumerate(cuts):
            if ins_at == "all" or ins_at == k or (isinstance(ins_at, int) and ins_at >= len(cuts) and k == len(cuts) - 1):
                shot = "insert"
            elif k == 0:
                shot = sc.get("shot") or ("two" if sc.get("enter") or not other_visible else "close_" + spk)
            else:
                prev = shots[-1][1]
                cycle = ["close_" + spk, "two", ("close_" + other) if other_visible else "two"]
                shot = next(x for x in cycle if x != prev) if prev in cycle else cycle[0]
            shots.append((c, shot))
        if ins_at == "all":
            shots = [(s0, "insert")]
        return shots

    def shot_at(self, si, t):
        cur = self.shots[si][0]
        for st in self.shots[si]:
            if t >= st[0]:
                cur = st
        return cur

    # ---------- world
    def char_img(self, name, t, fi, si, active, talking):
        sc = self.scenes[si]
        m = sc.get("mood", {}).get(name, "neutral")
        env = self.env[name]
        mo = float(env[fi]) if fi < len(env) else 0.0
        dim = 1.0 if active else 0.8
        if name == "byte":
            return chars.draw_byte(t, mo, m, talking and mo > 0.02, dim)
        return chars.draw_glitch(t, mo, m, talking and mo > 0.02, dim, self.rng)

    def draw_world(self, t, si, local_t, fi):
        sc = self.scenes[si]
        seg = self.timing[si]
        set_name = sc.get("set", "default")
        base = world.base_set(set_name).convert("RGBA").copy()
        world.animate_set(base, set_name, t)
        world.draw_prop(base, sc.get("prop", ""), t, local_t, font)
        speaking = seg["start"] <= t <= seg["end"] and not seg.get("silent")
        d = ImageDraw.Draw(base)
        self.char_boxes = {}
        for name, x in (("glitch", self.GLITCH_X), ("byte", self.BYTE_X)):
            if sc.get("mood", {}).get(name) == "hidden":
                continue
            active = seg["speaker"] == name
            img = self.char_img(name, t, fi, si, active, active and speaking)
            k = 1.16 if active else 1.0
            img = img.resize((int(img.width * k), int(img.height * k)), Image.LANCZOS)
            dx = (1 - ease_out(local_t / 0.55)) * 700 if sc.get("enter") == name else 0
            yy = self.FEET_Y - img.height + (18 if not active else 0)
            if set_name == "space":
                yy += 30 * math.sin(t * 1.4 + (0 if name == "byte" else 2))
            else:
                d.ellipse([x + dx - 140 * k, self.FEET_Y - 16, x + dx + 140 * k, self.FEET_Y + 16], fill=(0, 0, 0, 110))
            base.alpha_composite(img, (int(x + dx - img.width / 2), int(yy)))
            self.char_boxes[name] = (x + dx, yy + img.height * 0.42)
        return base

    def camera(self, img, shot, t, shot_t, si):
        z, cx, cy = 1.0, W / 2, H / 2
        if shot.startswith("close_"):
            name = shot[6:]
            if name in self.char_boxes:
                cx, cy = self.char_boxes[name]
                z = self.CLOSE_ZOOM
        z *= 1.0 + 0.04 * ease_out(shot_t / 3.0)          # slow push
        z *= 1.0 + 0.07 * (1 - ease_out(shot_t / 0.18))   # punch on cut
        moods = self.scenes[si].get("mood", {}).values()
        sx = sy = 0
        if any(m in ("panic", "shocked") for m in moods):
            sx, sy = math.sin(t * 47) * 6, math.cos(t * 39) * 5
        cw, ch = W / z, H / z
        x0 = min(max(cx - cw / 2, 0), W - cw) + sx
        y0 = min(max(cy - ch * 0.48, 0), H - ch) + sy
        return img.crop((int(x0), int(y0), int(x0 + cw), int(y0 + ch))).resize((W, H), Image.BILINEAR)

    def avatar(self, canvas, name, t, fi, si):
        """Speaker bubble during inserts so viewers keep track of who's talking."""
        seg = self.timing[si]
        img = self.char_img(name, t, fi, si, True, seg["start"] <= t <= seg["end"])
        img = img.resize((190, 190), Image.LANCZOS)
        r = 100
        cx, cy = 940, 420
        ring = Image.new("RGBA", (2 * r, 2 * r), (0, 0, 0, 0))
        rd = ImageDraw.Draw(ring)
        rd.ellipse([0, 0, 2 * r - 1, 2 * r - 1], fill=(14, 10, 26, 230), outline=SPEAKER_COLOR[name] + (255,), width=8)
        mask = Image.new("L", (2 * r, 2 * r), 0)
        ImageDraw.Draw(mask).ellipse([8, 8, 2 * r - 9, 2 * r - 9], fill=255)
        face = Image.new("RGBA", (2 * r, 2 * r), (0, 0, 0, 0))
        face.alpha_composite(img, (r - 95, r - 80))
        ring.paste(face, (0, 0), Image.composite(face, Image.new("RGBA", face.size), mask).split()[3])
        canvas.alpha_composite(ring, (cx - r, cy - r))

    # ---------- frame
    def frame(self, fi):
        t = fi / self.fps
        si = self.scene_at(t)
        s0, s1 = self.scene_window(si)
        local_t = t - s0
        if si == 0:
            local_t += 0.8   # first frame is fully composed: hook visible at 0.0s
        sc = self.scenes[si]
        seg = self.timing[si]
        accent = SPEAKER_COLOR.get(seg["speaker"], YELLOW)
        shot_start, shot = self.shot_at(si, t)
        shot_t = t - shot_start + (0.8 if si == 0 and shot_start <= 0.01 else 0)

        if shot == "insert":
            ins = dict(sc["insert"])
            ins["_dur"] = seg["end"] - seg["start"]
            canvas = inserts.draw(ins, t, shot_t, font)
            canvas = self.camera(canvas, "two", t, shot_t, si).convert("RGBA")
            self.avatar(canvas, seg["speaker"], t, fi, si)
        else:
            canvas = self.camera(self.draw_world(t, si, local_t, fi), shot, t, shot_t, si).convert("RGBA")

        # set-change wipe
        if si > 0 and self.scenes[si - 1].get("set") != sc.get("set") and local_t < 0.2:
            d = ImageDraw.Draw(canvas)
            off = (local_t / 0.2 * 2.4 - 1.2) * W
            d.polygon([(off, 0), (off + 500, 0), (off + 200, H), (off - 300, H)], fill=accent)

        # header pill
        d = ImageDraw.Draw(canvas)
        hdr = f"{self.story.get('episode', '')} · {self.story.get('series', '')}".strip(" ·")
        hw = d.textlength(hdr, font=BOLD(30))
        d.rounded_rectangle([W / 2 - hw / 2 - 24, 180, W / 2 + hw / 2 + 24, 228], radius=24, fill=(10, 8, 22, 200))
        d.text((W / 2, 204), hdr, font=BOLD(30), fill=WHITE, anchor="mm")
        d.rounded_rectangle([200, 240, W - 200, 246], radius=3, fill=(255, 255, 255, 70))
        d.rounded_rectangle([200, 240, 200 + (W - 400) * clamp01(t / self.total), 246], radius=3, fill=accent)

        src = self.sources.get(sc.get("source"))
        receipt_on = self.receipt[si]
        rec_end = 2.0 if receipt_on else 0.0
        if src:
            if receipt_on and local_t < rec_end:
                source_card(canvas, src, (local_t - 0.05) / 0.3, y=640)
            else:
                source_chip(canvas, src, (local_t - rec_end) / 0.3 if receipt_on else 1.0)

        if shot != "insert":
            if sc.get("stat"):
                stat_badge(canvas, sc["stat"], sc.get("stat_label", ""), (local_t - max(rec_end, 0.2)) / 0.35, y=500)
            elif sc.get("sticker") and not sc.get("outro") and not (receipt_on and local_t < rec_end):
                sticker(canvas, sc["sticker"], accent, (local_t - 0.02) / 0.35, y=470)
        if sc.get("outro") == "follow":
            follow_button(canvas, t, (local_t - 0.3) / 0.4)
        elif sc.get("outro") in ("part2", "part3"):
            part_badge(canvas, t, (local_t - 0.3) / 0.4, {"part2": "PART 2 →", "part3": "PART 3 →"}[sc["outro"]])

        if self.chunks[si] and seg["start"] - 0.05 <= t <= seg["end"] + 0.3:
            cur = self.chunks[si][0]
            for ch in self.chunks[si]:
                if t >= ch[0]["start"] - 0.02:
                    cur = ch
            caption(canvas, cur, t, accent, y=SAFE_CAPTION_Y)

        if t > self.total - 0.4 and not self.story.get("loop"):
            canvas.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, int(255 * clamp01((t - (self.total - 0.4)) / 0.4)))))
        return canvas.convert("RGB")

    def sfx_events(self):
        ev = []
        for i, sc in enumerate(self.scenes):
            s0, _ = self.scene_window(i)
            for name in sc.get("sfx", []):
                at = s0 + (0.3 if name == "ding" else 0.0)
                ev.append((name, max(0.0, at)))
            for st, shot in self.shots[i][1:]:
                ev.append(("tick", st))
        return ev


# ------------------------------------------------------------------ cover
def render_cover(story, path):
    cv = story.get("cover", {})
    set_name = cv.get("set", "bedroom_night")
    img = world.base_set(set_name).convert("RGBA").copy()
    # red alarm wash
    wash = Image.new("RGBA", (W, H), (255, 40, 70, 0))
    wd = ImageDraw.Draw(wash)
    for i in range(30):
        wd.ellipse([W / 2 - 900 + i * 20, 1250 - 700 + i * 14, W / 2 + 900 - i * 20, 1250 + 700 - i * 14], fill=(255, 40, 70, 4))
    img.alpha_composite(wash)
    # bill flying, big
    if cv.get("prop"):
        world.draw_prop(img, cv["prop"], 0.6, 2.0, font)
    g = chars.draw_glitch(0.35, 0.9, cv.get("glitch", "panic"), True)
    g = g.resize((int(g.width * 1.7), int(g.height * 1.7)), Image.LANCZOS)
    b = chars.draw_byte(0.2, 0.0, cv.get("byte", "smirk"), False)
    img.alpha_composite(b, (W - b.width + 150, 1180))
    img.alpha_composite(g, (-90, 880))
    shade = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shade)
    for i in range(48):
        sd.rectangle([0, i * 18, W, i * 18 + 18], fill=(6, 4, 16, int(235 * (1 - i / 48))))
    img.alpha_composite(shade)
    d = ImageDraw.Draw(img)
    badge = f"{story.get('episode', 'EP.1')} · {story.get('series', '')}"
    bw = d.textlength(badge, font=BLACK(34)) + 60
    d.rounded_rectangle([W / 2 - bw / 2, 290, W / 2 + bw / 2, 360], radius=35, fill=PINK)
    d.text((W / 2, 325), badge, font=BLACK(34), fill=(14, 10, 26), anchor="mm")
    head = cv.get("headline", story.get("title", "")).upper()
    lines = head.split("\n")
    size = 170
    while max(d.textlength(l, font=BLACK(size)) for l in lines) > W - 80:
        size -= 6
    f = BLACK(size)
    y = 400
    for i, ln in enumerate(lines):
        col = YELLOW if i == len(lines) - 1 else WHITE
        d.text((W / 2, y), ln, font=f, fill=col, anchor="mt", stroke_width=16, stroke_fill=(10, 6, 20))
        y += size * 1.02
    sub = cv.get("sub", "")
    if sub:
        sf = BLACK(52)
        tw = d.textlength(sub, font=sf)
        pill = Image.new("RGBA", (int(tw + 90), 110), (0, 0, 0, 0))
        pd = ImageDraw.Draw(pill)
        pd.rounded_rectangle([0, 0, pill.width - 1, 109], radius=55, fill=CYAN)
        pd.text((pill.width / 2, 55), sub, font=sf, fill=(14, 10, 26), anchor="mm")
        pill = pill.rotate(-3, expand=True, resample=Image.BICUBIC)
        img.alpha_composite(pill, (int(W / 2 - pill.width / 2), int(y + 20)))
    img.convert("RGB").save(path, quality=95)
    return path
