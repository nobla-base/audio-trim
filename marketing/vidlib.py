"""
Audelle promo video renderer — 1920x1080, 30 fps, ~95s.

Composes every frame in PIL (motion graphics + real product screenshots),
pipes raw RGB frames to ffmpeg. Voice-over, captions and timings are driven
by vo/vo_meta.json (word-level offsets from edge-tts).

Usage:
    python build_video.py --timeline        # write timeline.json only
    python build_video.py --preview         # render QA stills into preview/
    python build_video.py --frame 6 7.5     # one full-res frame -> preview/frame.png
    python build_video.py --render          # render video_silent.mp4
"""
from __future__ import annotations

import json
import math
import os
import random
import re
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent
SHOTS = ROOT / "shots"
FONTS = ROOT / "fonts"
OUT = ROOT / "preview"
OUT.mkdir(exist_ok=True)

W, H, FPS = 1920, 1080, 30
LEAD = 0.65
OVERLAP = 0.5
TAILS = [0.95, 0.95, 1.05, 0.95, 1.0, 0.95, 0.95, 0.85, 0.95, 0.85, 2.6]

# ---------------------------------------------------------------- palette ----
INK = (10, 10, 12)
INK2 = (17, 17, 21)
INK3 = (24, 24, 29)
CREAM = (247, 243, 236)
PAPER = (252, 249, 244)
MAROON = (140, 29, 64)
MAROON_L = (214, 74, 112)
GOLD = (228, 184, 116)
WHITE = (250, 248, 244)
MUTED_D = (160, 156, 150)
MUTED_L = (104, 97, 91)
LINE_D = (46, 46, 53)
LINE_L = (220, 212, 199)
INK_SOFT = (58, 53, 49)

FONT_FILES = {
    "play": "PlayfairDisplay.ttf",
    "play_i": "PlayfairDisplay-Italic.ttf",
    "geist": "Geist.ttf",
    "mono": "GeistMono.ttf",
}

# --------------------------------------------------------------- timelines ---
META = json.loads((ROOT / "vo" / "vo_meta.json").read_text(encoding="utf-8"))
SCENES = []
_cursor = 0.0
for _i, _s in enumerate(META["scenes"]):
    _d = LEAD + _s["duration"] + TAILS[_i]
    SCENES.append({**_s, "S": _cursor, "D": _d, "idx": _i})
    _cursor += _d - OVERLAP
TOTAL = SCENES[-1]["S"] + SCENES[-1]["D"]
DARK = [True, True, False, True, True, True, False, True, False, True, True]


def save_timeline():
    data = {
        "total": TOTAL,
        "lead": LEAD,
        "overlap": OVERLAP,
        "scenes": [{"id": s["id"], "S": round(s["S"], 3), "D": round(s["D"], 3),
                    "vo": round(s["S"] + LEAD, 3), "dur": s["duration"]} for s in SCENES],
    }
    (ROOT / "timeline.json").write_text(json.dumps(data, indent=2), encoding="utf-8")
    print(f"total {TOTAL:.2f}s  ({int(TOTAL // 60)}:{TOTAL % 60:05.2f})")
    for s in SCENES:
        print(f"  {s['id']:14s} S={s['S']:6.2f}  D={s['D']:5.2f}  vo@{s['S'] + LEAD:6.2f}")


# -------------------------------------------------------------------- math ---
def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def ease_out(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3


def ease_in_out(x):
    x = clamp(x)
    return 3 * x * x - 2 * x * x * x


def ease_back(x, s=1.70158):
    x = clamp(x)
    c3 = s + 1
    return 1 + c3 * (x - 1) ** 3 + s * (x - 1) ** 2


def a01(t, start, dur):
    return clamp((t - start) / dur) if dur > 0 else (1.0 if t >= start else 0.0)


def fin(t, start, dur=0.45):
    return ease_out(a01(t, start, dur))


def pop(t, start, dur=0.5):
    """Scale + alpha for an element popping in."""
    k = a01(t, start, dur)
    return 0.86 + 0.14 * ease_back(k), clamp(k * 3.2)


def sin_bob(t, amp=6.0, speed=0.9, phase=0.0):
    return amp * math.sin(t * speed + phase)


# ------------------------------------------------------------------- fonts ---
@lru_cache(maxsize=None)
def font(kind, size, weight=400, italic=False):
    if kind == "play" and italic:
        path = FONT_FILES["play_i"]
    elif kind == "play":
        path = FONT_FILES["play"]
    else:
        path = FONT_FILES[kind]
    ft = ImageFont.truetype(str(FONTS / path), int(size))
    try:
        ft.set_variation_by_axes([weight])
    except Exception:
        pass
    return ft


@lru_cache(maxsize=8192)
def _text_sprite(text, kind, size, weight, color, italic, tracking):
    ft = font(kind, size, weight, italic)
    asc, desc = ft.getmetrics()
    h = asc + desc + 12
    if tracking:
        widths = [ft.getlength(ch) for ch in text]
        w = int(math.ceil(sum(widths) + tracking * max(0, len(text) - 1))) + 12
        img = Image.new("RGBA", (max(w, 4), h), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        x = 6.0
        for ch, cw in zip(text, widths):
            d.text((x, 6), ch, font=ft, fill=(*color, 255))
            x += cw + tracking
        return img, 6.0, 6.0
    w = int(math.ceil(ft.getlength(text))) + 12
    img = Image.new("RGBA", (max(w, 4), h), (0, 0, 0, 0))
    ImageDraw.Draw(img).text((6, 6), text, font=ft, fill=(*color, 255))
    return img, 6.0, 6.0


@lru_cache(maxsize=8192)
def text_sprite(text, kind="geist", size=32, weight=500, color=WHITE, italic=False, tracking=0.0):
    return _text_sprite(text, kind, int(size), int(weight), tuple(color), bool(italic), float(tracking))


def text_width(text, kind="geist", size=32, weight=500, italic=False, tracking=0.0):
    ft = font(kind, size, weight, italic)
    if tracking:
        return sum(ft.getlength(c) for c in text) + tracking * max(0, len(text) - 1)
    return ft.getlength(text)


def comp(base, sp, x, y, alpha=1.0):
    """alpha-composite RGBA sprite onto RGBA base with clipping + optional alpha."""
    if alpha <= 0.004:
        return
    x, y = int(round(x)), int(round(y))
    if alpha < 0.996:
        sp = sp.copy()
        sp.putalpha(sp.getchannel("A").point(lambda v: int(v * alpha)))
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(base.width, x + sp.width), min(base.height, y + sp.height)
    if x1 <= x0 or y1 <= y0:
        return
    if (x0, y0, x1, y1) != (x, y, x + sp.width, y + sp.height):
        sp = sp.crop((x0 - x, y0 - y, x1 - x, y1 - y))
    base.alpha_composite(sp, (x0, y0))


def put_text(base, x, y, text, kind="geist", size=32, weight=500, color=WHITE, alpha=1.0,
             italic=False, tracking=0.0, align="left"):
    """Draw text with (x, y) = visual top-left (or top-center / top-right)."""
    if alpha <= 0.004 or not text:
        return 0.0
    sp, ox, oy = text_sprite(text, kind, size, weight, tuple(color), italic, tracking)
    w = sp.width - 2 * ox
    if align == "center":
        x -= w / 2
    elif align == "right":
        x -= w
    comp(base, sp, x - ox, y - oy, alpha)
    return w


def rich_line(base, x, y, parts, alpha=1.0, align="left"):
    """parts: list of dicts(text, kind, size, weight, color, italic, tracking). Returns width."""
    if alpha <= 0.004:
        return 0.0
    widths, sprites = [], []
    for p in parts:
        sp, ox, oy = text_sprite(p["text"], p.get("kind", "geist"), p.get("size", 32),
                                 p.get("weight", 500), tuple(p.get("color", WHITE)),
                                 p.get("italic", False), p.get("tracking", 0.0))
        widths.append(sp.width - 2 * ox)
        sprites.append((sp, ox, oy, p))
    total = sum(widths)
    if align == "center":
        x -= total / 2
    elif align == "right":
        x -= total
    cx = x
    for w_, (sp, ox, oy, p) in zip(widths, sprites):
        comp(base, sp, cx - ox, y - oy, alpha * p.get("alpha", 1.0))
        cx += w_
    return total


def wrap_text(text, fnt, maxw):
    words, lines, cur = text.split(), [], ""
    for w_ in words:
        trial = (cur + " " + w_).strip()
        if fnt.getlength(trial) <= maxw or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w_
    if cur:
        lines.append(cur)
    return lines


def wrap_lines(words_txt, kind, size, weight, maxw, italic=False):
    """Like wrap_text but returns lists of (word, width) per line (for typing/carets)."""
    f = font(kind, size, weight, italic)
    space = f.getlength(" ")
    lines, cur, curw = [], [], 0.0
    for w_ in words_txt.split():
        ww = f.getlength(w_)
        add = ww if not cur else ww + space
        if cur and curw + add > maxw:
            lines.append((cur, curw))
            cur, curw = [(w_, ww)], ww
        else:
            cur.append((w_, ww))
            curw += add
    if cur:
        lines.append((cur, curw))
    return lines, space


# ---------------------------------------------------------- raster helpers ---
@lru_cache(maxsize=512)
def rrect_sprite(w, h, radius, fill, outline=None, bw=2):
    """fill/outline are RGBA/RGB tuples or None."""
    img = Image.new("RGBA", (int(w), int(h)), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, w - 1, h - 1), radius=radius, fill=fill, outline=outline, width=bw if outline else 0)
    return img


@lru_cache(maxsize=256)
def shadow_sprite(w, h, radius, blur, alpha=150):
    pad = int(blur * 2.6) + 8
    img = Image.new("RGBA", (int(w + 2 * pad), int(h + 2 * pad)), (0, 0, 0, 0))
    ImageDraw.Draw(img).rounded_rectangle((pad, pad, pad + w, pad + h), radius=radius, fill=(0, 0, 0, alpha))
    img = img.filter(ImageFilter.GaussianBlur(blur))
    return img, pad


def draw_shadow(base, x, y, w, h, radius=20, blur=30, alpha=150, ox=0, oy=22):
    sp, pad = shadow_sprite(int(w), int(h), int(radius), int(blur), int(alpha))
    comp(base, sp, x + ox - pad, y + oy - pad)


def zoom_comp(base, sp, cx, cy, scale=1.0, alpha=1.0):
    if alpha <= 0.004:
        return
    if abs(scale - 1.0) < 0.0005:
        comp(base, sp, cx - sp.width / 2, cy - sp.height / 2, alpha)
        return
    w_, h_ = max(1, int(round(sp.width * scale))), max(1, int(round(sp.height * scale)))
    out = sp.resize((w_, h_), Image.LANCZOS)
    comp(base, out, cx - w_ / 2, cy - h_ / 2, alpha)


def glow_backdrop(w, h, color, alpha=110, blur=80):
    pad = blur * 2
    img = Image.new("RGBA", (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
    ImageDraw.Draw(img).ellipse((pad, pad, pad + w, pad + h), fill=(*color, alpha))
    return img.filter(ImageFilter.GaussianBlur(blur)), pad


def rot_sprite(sp, angle):
    return sp.rotate(angle, resample=Image.BICUBIC, expand=True)


# ------------------------------------------------------------- backgrounds ---
@lru_cache(maxsize=None)
def dark_bg(kind="base"):
    rng = random.Random(7)
    arr = [[[0.0, 0.0, 0.0] for _ in range(W // 4 + 1)] for _ in range(H // 4 + 1)]
    # low-res gradient, upscaled smoothly (fast + clean)
    gw, gh = W // 4, H // 4
    small = Image.new("RGB", (gw + 1, gh + 1))
    px = small.load()
    glows = {
        "base": [(1500, 120, 900, (64, 14, 30)), (260, 940, 760, (18, 22, 30))],
        "hook": [(1140, 180, 780, (52, 22, 44)), (420, 980, 760, (12, 26, 34)), (1760, 860, 520, (44, 16, 26))],
        "problem": [(1560, 380, 820, (52, 14, 26)), (240, 900, 700, (14, 18, 26))],
        "demo": [(1620, 160, 900, (46, 14, 28)), (260, 980, 760, (14, 18, 26))],
        "who": [(960, 1060, 900, (44, 14, 28)), (1700, 100, 600, (18, 20, 30))],
        "speed": [(960, 540, 900, (46, 14, 28)), (160, 1000, 600, (12, 20, 30))],
        "cta": [(960, 600, 1080, (86, 20, 42)), (300, 120, 700, (22, 18, 30)), (1700, 920, 700, (50, 22, 30))],
    }[kind]
    for gy in range(gh + 1):
        for gx in range(gw + 1):
            x, y = gx * 4, gy * 4
            r, g, b = 9.0, 9.0, 11.0
            for cx, cy, rad, (cr, cg, cb) in glows:
                d2 = ((x - cx) ** 2 + (y - cy) ** 2) / (rad * rad)
                f = math.exp(-d2 * 1.9)
                r += cr * f
                g += cg * f
                b += cb * f
            # vignette
            vx, vy = (x - W / 2) / (W / 2), (y - H / 2) / (H / 2)
            v = 1.0 - 0.34 * clamp((vx * vx + vy * vy) * 0.55)
            px[gx, gy] = (int(clamp(r * v, 0, 255)), int(clamp(g * v, 0, 255)), int(clamp(b * v, 0, 255)))
    base = small.resize((W, H), Image.BICUBIC).convert("RGBA")
    # subtle film grain
    grain = Image.effect_noise((W // 2, H // 2), 14).resize((W, H), Image.BILINEAR)
    grain = grain.point(lambda v: int((v - 128) * 0.55 + 128))
    base = Image.blend(base, Image.merge("RGBA", (grain, grain, grain, Image.new("L", (W, H), 255))), 0.035)
    return base


@lru_cache(maxsize=None)
def light_bg(kind="base"):
    gw, gh = W // 4, H // 4
    small = Image.new("RGB", (gw + 1, gh + 1))
    px = small.load()
    params = {
        "base": [(300, 100, 1000, (8, 6, 2)), (1700, 980, 900, (-10, -12, -14))],
        "warm": [(1500, 200, 1000, (6, 2, -4)), (200, 1000, 900, (-10, -12, -14))],
        "manual": [(200, 150, 1000, (7, 4, -1)), (1760, 980, 900, (-10, -12, -14))],
        "clean": [(1300, 0, 1100, (8, 5, 1)), (300, 1080, 900, (-11, -13, -15))],
    }[kind]
    for gy in range(gh + 1):
        for gx in range(gw + 1):
            x, y = gx * 4, gy * 4
            r, g, b = 243.0, 237.0, 227.0
            for cx, cy, rad, (dr, dg, db) in params:
                d2 = ((x - cx) ** 2 + (y - cy) ** 2) / (rad * rad)
                f = math.exp(-d2 * 1.7)
                r += dr * f
                g += dg * f
                b += db * f
            px[gx, gy] = (int(clamp(r, 0, 255)), int(clamp(g, 0, 255)), int(clamp(b, 0, 255)))
    base = small.resize((W, H), Image.BICUBIC).convert("RGBA")
    grain = Image.effect_noise((W // 2, H // 2), 10).resize((W, H), Image.BILINEAR)
    grain = grain.point(lambda v: int((v - 128) * 0.45 + 128))
    base = Image.blend(base, Image.merge("RGBA", (grain, grain, grain, Image.new("L", (W, H), 255))), 0.03)
    return base


@lru_cache(maxsize=None)
def dot_grid(color=(20, 18, 16), alpha=16, step=44):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for y in range(60, H - 40, step):
        for x in range(60, W - 40, step):
            d.ellipse((x, y, x + 2, y + 2), fill=(*color, alpha))
    return img


# ------------------------------------------------------------------- icons ---
@lru_cache(maxsize=128)
def icon_sprite(name, size=64, color=WHITE, width=3):
    S = 2
    n = size * S
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    c = (*color, 255)
    lw = max(2, int(width * S * size / 64))
    def L(pts):
        d.line([(p[0] * n, p[1] * n) for p in pts], fill=c, width=lw, joint="curve")
    if name == "mic":
        d.rounded_rectangle((0.38 * n, 0.10 * n, 0.62 * n, 0.56 * n), radius=0.12 * n, outline=c, width=lw)
        d.arc((0.24 * n, 0.26 * n, 0.76 * n, 0.72 * n), 0, 180, fill=c, width=lw)
        L([(0.5, 0.72), (0.5, 0.86)])
        L([(0.32, 0.88), (0.68, 0.88)])
    elif name == "video":
        d.rounded_rectangle((0.10 * n, 0.24 * n, 0.90 * n, 0.76 * n), radius=0.09 * n, outline=c, width=lw)
        d.polygon([(0.42 * n, 0.38 * n), (0.64 * n, 0.5 * n), (0.42 * n, 0.62 * n)], outline=c, width=lw)
    elif name == "note":
        d.ellipse((0.16 * n, 0.64 * n, 0.38 * n, 0.82 * n), outline=c, width=lw)
        d.ellipse((0.58 * n, 0.54 * n, 0.80 * n, 0.72 * n), outline=c, width=lw)
        L([(0.37, 0.72), (0.37, 0.22), (0.79, 0.14), (0.79, 0.62)])
        L([(0.37, 0.34), (0.79, 0.26)])
    elif name == "film":
        d.rounded_rectangle((0.10 * n, 0.20 * n, 0.90 * n, 0.80 * n), radius=0.07 * n, outline=c, width=lw)
        for yy in (0.28, 0.66):
            for xx in (0.16, 0.78):
                d.rounded_rectangle((xx * n, yy * n, (xx + 0.06) * n, (yy + 0.06) * n), radius=0.015 * n, fill=c)
        d.polygon([(0.42 * n, 0.36 * n), (0.64 * n, 0.5 * n), (0.42 * n, 0.64 * n)], outline=c, width=lw)
    elif name == "browser":
        d.rounded_rectangle((0.08 * n, 0.18 * n, 0.92 * n, 0.82 * n), radius=0.10 * n, outline=c, width=lw)
        L([(0.10, 0.36), (0.90, 0.36)])
        for xx in (0.18, 0.27, 0.36):
            d.ellipse((xx * n, 0.24 * n, (xx + 0.055) * n, (0.295) * n), fill=c)
    elif name == "user_off":
        d.ellipse((0.34 * n, 0.14 * n, 0.66 * n, 0.46 * n), outline=c, width=lw)
        d.arc((0.16 * n, 0.54 * n, 0.84 * n, 1.12 * n), 180, 360, fill=c, width=lw)
        L([(0.14, 0.16), (0.86, 0.86)])
    elif name == "arrow_ur":
        L([(0.26, 0.74), (0.74, 0.26)])
        L([(0.36, 0.26), (0.74, 0.26), (0.74, 0.64)])
    elif name == "arrow_r":
        L([(0.14, 0.5), (0.86, 0.5)])
        L([(0.58, 0.22), (0.86, 0.5), (0.58, 0.78)])
    elif name == "check":
        L([(0.20, 0.52), (0.42, 0.74), (0.82, 0.28)])
    elif name == "spark":
        pts = [(0.5, 0.04), (0.58, 0.40), (0.96, 0.5), (0.58, 0.60), (0.5, 0.96),
               (0.42, 0.60), (0.04, 0.5), (0.42, 0.40)]
        d.polygon([(p[0] * n, p[1] * n) for p in pts], fill=c)
    elif name == "wave":
        for i, hh in enumerate([0.28, 0.52, 0.86, 0.64, 0.34]):
            x = (0.2 + i * 0.15) * n
            d.rounded_rectangle((x - lw, 0.5 * n - hh * 0.5 * n, x + lw, 0.5 * n + hh * 0.5 * n), radius=lw, fill=c)
    img = img.resize((size, size), Image.LANCZOS)
    return img


# ------------------------------------------------------------------ header ---
def logo_mark_sprite(size=48, dark=True, alpha=1.0):
    return _logo_mark(int(size), bool(dark))


@lru_cache(maxsize=64)
def _logo_mark(size, dark):
    S = 3
    n = size * S
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    fg = INK if dark else WHITE
    d.rounded_rectangle((0, 0, n - 1, n - 1), radius=int(n * 0.24), fill=(*fg, 255))
    bars = [0.30, 0.56, 0.42, 0.72, 0.38]
    bw = n * 0.07
    gap = n * 0.045
    total = 5 * bw + 4 * gap
    x = (n - total) / 2
    for hgt in bars:
        bh = n * 0.52 * hgt + n * 0.08
        d.rounded_rectangle((x, (n - bh) / 2, x + bw, (n + bh) / 2), radius=bw / 2, fill=(*(WHITE if dark else INK), 255))
        x += bw + gap
    return img.resize((size, size), Image.LANCZOS)


def draw_header(base, dark_bg_flag, show_url=True, alpha=1.0):
    mark = logo_mark_sprite(46, dark=not dark_bg_flag)
    comp(base, mark, 72, 44, alpha)
    col = MUTED_L if not dark_bg_flag else (214, 208, 200)
    put_text(base, 132, 54, "Audelle", "geist", 29, 620, INK if not dark_bg_flag else WHITE, alpha=alpha)
    if show_url:
        put_text(base, W - 76, 57, "audelle.vercel.app", "mono", 20, 500,
                 (98, 92, 86) if not dark_bg_flag else (206, 199, 190), alpha=0.85 * alpha, align="right")


# ---------------------------------------------------------------- captions ---
@lru_cache(maxsize=32)
def caption_layout(idx):
    scene = META["scenes"][idx]
    f = font("geist", 33, 560)
    space = f.getlength(" ")
    words = scene["text"].split()
    lines, cur, curw = [], [], 0.0
    for wd in words:
        ww = f.getlength(wd)
        add = ww if not cur else ww + space
        if cur and curw + add > 1520:
            lines.append((cur, curw))
            cur, curw = [(wd, ww)], ww
        else:
            cur.append((wd, ww))
            curw += add
    if cur:
        lines.append((cur, curw))
    line_h = 48
    pad_x, pad_y = 34, 17
    block_w = max(lw for _, lw in lines)
    pill_w = block_w + 2 * pad_x + 10
    pill_h = line_h * len(lines) + 2 * pad_y - 8
    pill_x = (W - pill_w) / 2
    pill_bottom = H - 46
    pill_y = pill_bottom - pill_h
    placed = []
    wi = 0
    for li, (ln, lw) in enumerate(lines):
        x = pill_x + (pill_w - lw) / 2
        y = pill_y + pad_y + li * line_h
        for wd, ww in ln:
            placed.append((wi, wd, x, y, ww))
            x += ww + space
            wi += 1
    return {"pill": (pill_x, pill_y, pill_w, pill_h), "words": placed, "font": f}


_CAPTIONS_ON = True


def set_captions(flag: bool):
    global _CAPTIONS_ON
    _CAPTIONS_ON = flag


def draw_captions(base, idx, t):
    if not _CAPTIONS_ON:
        return
    scene = META["scenes"][idx]
    vt = t - LEAD
    if vt < -0.02:
        return
    lay = caption_layout(idx)
    px, py, pw, ph = lay["pill"]
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.rounded_rectangle((px, py, px + pw, py + ph), radius=24, fill=(8, 8, 10, 198), outline=(255, 255, 255, 26), width=2)
    f = lay["font"]
    words = scene["words"]
    for wi, wd, x, y, _ in lay["words"]:
        if wi >= len(words):
            break
        w = words[wi]
        start, end = w["offset"], w["offset"] + w["duration"]
        if vt < start - 0.02:
            fill = (244, 240, 234, 104)
        elif vt <= end + 0.10:
            fill = (255, 208, 132, 255)
        else:
            fill = (250, 247, 242, 242)
        d.text((x, y), wd, font=f, fill=fill)
    base.alpha_composite(layer)


# ------------------------------------------------------------ browser frame --
SHOT_PATHS = {
    "home": ROOT / "01_home.png",
    "editing_typed": SHOTS / "editing_typed.png",
    "manual": SHOTS / "manual_loaded.png",
    "clean_before": SHOTS / "clean_loaded.png",
    "clean_after": SHOTS / "clean_repaired.png",
    "studio": SHOTS / "studio_2tracks.png",
    "separation": SHOTS / "separation_loaded.png",
}


@lru_cache(maxsize=32)
def browser_frame(key, url, w=1120, radius=20, border=(255, 255, 255, 42)):
    shot = Image.open(SHOT_PATHS[key]).convert("RGB")
    if key == "clean_before":
        # hide the research-track section that sits below the fold on the live page
        bg = shot.getpixel((8, 1000))
        ImageDraw.Draw(shot).rectangle((0, 956, 1920, 1080), fill=bg)
    s = w / 1920.0
    sh = int(round(shot.height * s))
    shot = shot.resize((w, sh), Image.LANCZOS)
    ch = max(26, int(round(58 * s)))
    total_h = ch + sh
    img = Image.new("RGBA", (w, total_h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, w, ch), fill=(24, 24, 28, 255))
    dr = max(4, int(round(8 * s)))
    for dx, col in [(74, (196, 80, 84)), (102, (214, 168, 90)), (130, (104, 160, 118))]:
        cy = ch / 2
        r = max(4, int(round(8 * s)))
        d.ellipse((dx * s - r, cy - r, dx * s + r, cy + r), fill=(*col, 255))
    pill_w = int(w * 0.42)
    pill_h = max(16, int(ch * 0.56))
    px0, py0 = (w - pill_w) // 2, (ch - pill_h) // 2
    d.rounded_rectangle((px0, py0, px0 + pill_w, py0 + pill_h), radius=pill_h // 2, fill=(44, 44, 50, 255))
    uf = font("geist", max(11, int(round(21 * s))), 460)
    d.text((w // 2, ch / 2), url, font=uf, fill=(206, 202, 196, 255), anchor="mm")
    img.paste(shot, (0, ch))
    d = ImageDraw.Draw(img)
    d.line((0, ch, w, ch), fill=(255, 255, 255, 24), width=1)
    mask = Image.new("L", (w, total_h), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, w - 1, total_h - 1), radius=radius, fill=255)
    img.putalpha(mask)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, w - 1, total_h - 1), radius=radius, outline=border, width=2)
    return img


# ----------------------------------------------------------- chaos panels ----
PANEL_TITLES = {
    "timeline": "EDIT TIMELINE", "eq": "PARAMETRIC EQ", "comp": "COMPRESSOR",
    "menu": "PLUGIN MANAGER", "router": "ROUTING MATRIX", "dialog": "SYSTEM",
}


@lru_cache(maxsize=64)
def panel_sprite(kind, w, h):
    rng = random.Random(hash(kind) + w * 3 + h)
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    bg, line = (17, 18, 23, 242), (76, 80, 92, 255)
    txt, dim = (176, 178, 184, 255), (104, 108, 118, 255)
    d.rounded_rectangle((0, 0, w - 1, h - 1), radius=12, fill=bg, outline=line, width=2)
    bar_h = 32
    d.rounded_rectangle((2, 2, w - 3, bar_h), radius=10, fill=(27, 28, 34, 255))
    d.rectangle((2, bar_h - 8, w - 3, bar_h), fill=(27, 28, 34, 255))
    for i, col in enumerate([(196, 80, 84), (214, 168, 90), (104, 160, 118)]):
        d.ellipse((12 + i * 15, 11, 22 + i * 15, 21), fill=(*col, 235))
    d.text((w - 12, bar_h // 2), PANEL_TITLES[kind], font=font("mono", 14, 500), fill=dim, anchor="rm")
    top = bar_h + 12
    if kind == "timeline":
        tracks = 5
        ruler_h = 18
        for i in range(10):
            x = 70 + i * (w - 84) / 10
            d.line((x, top, x, top + ruler_h), fill=(96, 100, 112, 255), width=1)
        lane_h = (h - top - ruler_h - 8) / tracks
        for t in range(tracks):
            y0 = top + ruler_h + t * lane_h
            d.rounded_rectangle((8, y0 + 2, 62, y0 + lane_h - 3), radius=5, fill=(26, 27, 33, 255), outline=(60, 63, 74, 255))
            d.text((35, y0 + lane_h / 2), f"TRK {t + 1}", font=font("mono", 10, 500), fill=dim, anchor="mm")
            x = 70
            for _ in range(rng.randint(2, 4)):
                cw = rng.randint(50, 130)
                if x + cw > w - 8:
                    break
                col = (rng.choice([(62, 74, 86), (92, 58, 70), (74, 64, 52)]))
                d.rounded_rectangle((x, y0 + 5, min(x + cw, w - 8), y0 + lane_h - 6), radius=5, fill=(*col, 235))
                for b in range(int(cw / 6) - 1):
                    bh = rng.uniform(0.15, 0.8) * (lane_h - 22)
                    bx = x + 6 + b * 6
                    if bx < min(x + cw, w - 10):
                        cy = y0 + lane_h / 2
                        d.line((bx, cy - bh / 2, bx, cy + bh / 2), fill=(176, 182, 192, 180), width=2)
                x += cw + rng.randint(4, 18)
        phx = w * 0.62
        d.line((phx, top, phx, h - 8), fill=(214, 74, 112, 255), width=2)
    elif kind == "eq":
        d.text((16, top), "FREQ  20 Hz — 20 kHz", font=font("mono", 11, 500), fill=dim)
        gx0, gy0, gx1, gy1 = 18, top + 22, w - 18, h - 40
        for i in range(1, 6):
            xx = gx0 + (gx1 - gx0) * i / 6
            d.line((xx, gy0, xx, gy1), fill=(48, 50, 60, 255), width=1)
        for i in range(1, 4):
            yy = gy0 + (gy1 - gy0) * i / 4
            d.line((gx0, yy, gx1, yy), fill=(48, 50, 60, 255), width=1)
        d.line((gx0, (gy0 + gy1) / 2, gx1, (gy0 + gy1) / 2), fill=(74, 78, 90, 255), width=1)
        pts = []
        p1, p2 = rng.uniform(0.2, 0.4), rng.uniform(0.55, 0.8)
        for i in range(60):
            u = i / 59
            y = 0.5 + 0.28 * math.exp(-((u - p1) ** 2) / 0.012) - 0.22 * math.exp(-((u - p2) ** 2) / 0.014) + 0.05 * math.sin(u * 7)
            pts.append((gx0 + u * (gx1 - gx0), gy0 + clamp(y, 0.05, 0.95) * (gy1 - gy0)))
        d.line(pts, fill=(244, 238, 228, 255), width=3, joint="curve")
        for u in (p1, p2):
            cxp = gx0 + u * (gx1 - gx0)
            d.ellipse((cxp - 5, (gy0 + gy1) / 2 - 5, cxp + 5, (gy0 + gy1) / 2 + 5), fill=(228, 184, 116, 255))
    elif kind == "comp":
        n = 3
        for i in range(n):
            cx = w * (i + 0.5) / n
            cy = top + (h - top) * 0.36
            r = min(w / n * 0.3, 26)
            d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(92, 96, 108, 255), width=3)
            ang = rng.uniform(0.6, 2.6)
            d.line((cx, cy, cx + math.cos(ang) * (r - 5), cy + math.sin(ang) * (r - 5)), fill=(228, 184, 116, 255), width=3)
            d.text((cx, cy + r + 14), ["RATIO", "ATTACK", "MAKEUP"][i], font=font("mono", 10, 500), fill=dim, anchor="mm")
        for i in range(2):
            mx = w * (0.3 + 0.4 * i)
            y0, y1 = top + (h - top) * 0.62, h - 18
            d.rounded_rectangle((mx - 7, y0, mx + 7, y1), radius=5, outline=(76, 80, 92, 255), width=2)
            fh = (y1 - y0) * rng.uniform(0.4, 0.85)
            d.rounded_rectangle((mx - 4, y1 - fh, mx + 4, y1 - 3), radius=3, fill=(214, 74, 112, 255))
    elif kind == "menu":
        items = ["New project", "Import media", "Plugins", "Routing", "Render", "Export", "Preferences"]
        row_h = (h - top - 6) / len(items)
        sel = rng.randint(1, 4)
        for i, it in enumerate(items):
            y0 = top + i * row_h
            if i == sel:
                d.rounded_rectangle((10, y0 + 2, w - 10, y0 + row_h - 2), radius=7, fill=(96, 24, 48, 240))
            d.rectangle((20, y0 + row_h / 2 - 5, 30, y0 + row_h / 2 + 5), outline=dim, width=1)
            d.text((40, y0 + row_h / 2), it, font=font("geist", max(12, int(row_h * 0.46)), 500), fill=txt if i != sel else (250, 244, 236, 255), anchor="lm")
            if i == 2:
                d.text((w - 20, y0 + row_h / 2), "›", font=font("geist", 20, 500), fill=dim, anchor="rm")
    elif kind == "router":
        n = 6
        cs = min((w - 40) / n, (h - top - 22) / n)
        x0 = (w - cs * n) / 2
        y0 = top + 6
        for r in range(n):
            for c in range(n):
                col = None
                v = rng.random()
                if v > 0.78:
                    col = (140, 29, 64, 240)
                elif v > 0.6:
                    col = (92, 76, 46, 235)
                d.rounded_rectangle((x0 + c * cs + 2, y0 + r * cs + 2, x0 + (c + 1) * cs - 2, y0 + (r + 1) * cs - 2),
                                    radius=4, fill=col if col else (30, 31, 38, 255), outline=(58, 61, 72, 255), width=1)
    else:  # dialog
        d.text((18, top + 2), "Unable to locate plugin path.", font=font("geist", max(13, int(h * 0.075)), 500), fill=txt)
        d.text((18, top + 34), "Missing files: 3   ·   Rescan required", font=font("mono", 12, 500), fill=dim)
        by = h - 52
        bw = w - 36
        d.rounded_rectangle((18, by, 18 + bw, by + 10), radius=5, fill=(40, 42, 50, 255))
        d.rounded_rectangle((18, by, 18 + bw * 0.64, by + 10), radius=5, fill=(214, 74, 112, 255))
        for i, lbl in enumerate(["Cancel", "Rescan"]):
            bx0 = w - 20 - (2 - i) * 96
            d.rounded_rectangle((bx0, h - 34, bx0 + 86, h - 10), radius=6, outline=(96, 100, 112, 255), width=2,
                                fill=(60, 24, 40, 255) if i == 1 else None)
            d.text((bx0 + 43, h - 22), lbl, font=font("geist", 12, 500), fill=txt, anchor="mm")
    return img


@lru_cache(maxsize=8)
def chaos_canvas():
    base = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    panels = [
        (-80, 40, 520, 310, 6, "timeline"), (430, -50, 360, 260, -5, "eq"),
        (1340, 20, 430, 300, 4, "menu"), (1620, 320, 420, 320, -7, "comp"),
        (40, 680, 430, 290, -4, "router"), (600, 770, 560, 300, 3, "timeline"),
        (1380, 690, 430, 290, 6, "dialog"), (1010, 250, 330, 260, -9, "comp"),
        (-130, 380, 360, 290, -8, "menu"), (790, 560, 300, 250, 10, "eq"),
        (1760, 40, 300, 270, -5, "router"), (500, 400, 320, 240, 7, "dialog"),
        (1080, 800, 300, 250, -5, "menu"), (250, 240, 300, 250, 9, "router"),
    ]
    for x, y, w_, h_, ang, kind in panels:
        sp = rot_sprite(panel_sprite(kind, w_, h_), ang)
        comp(base, sp, x, y, 0.92)
    return base


def chaos_panel(kind, w_, h_, angle=0.0):
    return rot_sprite(panel_sprite(kind, w_, h_), angle)


# ----------------------------------------------------------- shared widgets --
@lru_cache(maxsize=128)
def chip_sprite(text, fg, bg, outline, size=28, weight=560, padx=26, pady=13, check=False,
                check_bg=MAROON, icon=None):
    f = font("geist", size, weight)
    tw = int(math.ceil(f.getlength(text)))
    chk_w = 0
    if check:
        chk_w = int(size * 0.95) + 10
    if icon:
        chk_w = int(size * 0.9) + 10
    w_ = tw + 2 * padx + chk_w
    h_ = size + 2 * pady + 6
    img = Image.new("RGBA", (w_, h_), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, w_ - 1, h_ - 1), radius=h_ // 2, fill=bg, outline=outline, width=2 if outline else 0)
    x = padx
    cy = h_ / 2
    if check:
        r = size * 0.46
        d.ellipse((x, cy - r, x + 2 * r, cy + r), fill=(*check_bg, 255))
        comp(img, _scaled_icon("check", int(size * 0.62), CREAM), x + r - size * 0.31, cy - size * 0.31, 1.0)
        x += chk_w
    elif icon:
        ic = _scaled_icon(icon, int(size * 0.86), fg)
        comp(img, ic, x, cy - size * 0.43, 1.0)
        x += chk_w
    d = ImageDraw.Draw(img)
    d.text((x, cy), text, font=f, fill=(*fg, 255), anchor="lm")
    return img


@lru_cache(maxsize=128)
def _scaled_icon(name, size, color):
    return icon_sprite(name, size, tuple(color), 3)


def draw_cursor(base, x, y, alpha=1.0, scale=1.0):
    comp(base, _cursor_sprite(int(34 * scale)), x, y, alpha)


@lru_cache(maxsize=16)
def _cursor_sprite(size=34):
    S = 3
    n = size * S
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    pts = [(0.08, 0.06), (0.08, 0.80), (0.28, 0.62), (0.42, 0.94), (0.56, 0.88), (0.42, 0.56), (0.68, 0.54)]
    p = [(px * n, py * n) for px, py in pts]
    d.polygon(p, fill=(252, 250, 246, 255), outline=(10, 10, 12, 255), width=3 * S)
    return img.resize((size, size), Image.LANCZOS)


def ripple(base, cx, cy, prog, r0=10, r1=46, color=GOLD, width=4):
    if prog <= 0 or prog >= 1:
        return
    r = r0 + (r1 - r0) * ease_out(prog)
    a = int(230 * (1 - prog))
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(layer).ellipse((cx - r, cy - r, cx + r, cy + r), outline=(*color, a), width=width)
    layer = layer.crop((max(0, int(cx - r - 8)), max(0, int(cy - r - 8)), min(W, int(cx + r + 8)), min(H, int(cy + r + 8))))
    base.alpha_composite(layer, (max(0, int(cx - r - 8)), max(0, int(cy - r - 8))))


# ================================================================ SCENES =====
from scenes_a import scene_01, scene_02, scene_03, scene_04  # noqa: E402
from scenes_b import scene_05, scene_06, scene_07, scene_08  # noqa: E402
from scenes_c import scene_09, scene_10, scene_11  # noqa: E402

SCENE_FUNCS = [scene_01, scene_02, scene_03, scene_04, scene_05, scene_06,
               scene_07, scene_08, scene_09, scene_10, scene_11]


def active_scenes(t):
    out = []
    for s in SCENES:
        if s["S"] - 1e-6 <= t < s["S"] + s["D"] - 1e-6:
            out.append((s, t - s["S"]))
    return out


def render_scene(s, t):
    idx = s["idx"]
    frame = SCENE_FUNCS[idx](t, s)
    return frame


def render_frame(t):
    active = active_scenes(t)
    if not active:
        active = [(SCENES[-1], SCENES[-1]["D"] - 0.01)]
    if len(active) == 1:
        set_captions(True)
        frame = render_scene(*active[0])
    else:
        set_captions(False)
        (s1, l1), (s2, l2) = active[0], active[1]
        a = render_scene(s1, l1)
        b = render_scene(s2, l2)
        u = ease_in_out(clamp(l2 / OVERLAP))
        frame = Image.blend(a, b, u)
        set_captions(True)
    # global progress bar
    layer = Image.new("RGBA", (W, 6), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    ld.rectangle((0, 0, W, 6), fill=(255, 255, 255, 22))
    ld.rectangle((0, 0, int(W * clamp(t / TOTAL)), 6), fill=(*MAROON, 255))
    frame.alpha_composite(layer, (0, H - 6))
    return frame.convert("RGB")


# ----------------------------------------------------------------- preview ---
def preview():
    from PIL import Image as I
    picks = []
    for s in SCENES:
        for frac in (0.22, 0.55, 0.86):
            picks.append((s["idx"], frac, s))
    thumbs = []
    for idx, frac, s in picks:
        t = s["S"] + s["D"] * frac
        img = render_frame(t)
        img.save(OUT / f"s{idx + 1:02d}_{int(frac * 100):02d}.png")
        thumbs.append((idx, frac, img.resize((480, 270), I.LANCZOS)))
    cols = 4
    rows = (len(thumbs) + cols - 1) // cols
    sheet = I.new("RGB", (cols * 480, rows * 270), (30, 30, 30))
    for i, (_, _, th) in enumerate(thumbs):
        sheet.paste(th, ((i % cols) * 480, (i // cols) * 270))
    sheet.save(OUT / "contact.png")
    print("preview done ->", OUT)


def frame_at(scene_idx, local_t):
    s = [x for x in SCENES if x["idx"] == scene_idx - 1][0]
    img = render_frame(s["S"] + local_t)
    img.save(OUT / f"frame_s{scene_idx:02d}.png")
    print("saved", OUT / f"frame_s{scene_idx:02d}.png")


def render_video():
    import time
    import imageio_ffmpeg
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    out_path = ROOT / "video_silent.mp4"
    n_frames = int(round(TOTAL * FPS))
    cmd = [ffmpeg, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-an",
           "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
           "-movflags", "+faststart", str(out_path)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    t0 = time.time()
    for i in range(n_frames):
        t = i / FPS
        fr = render_frame(t)
        proc.stdin.write(fr.tobytes())
        if i % 90 == 0:
            el = time.time() - t0
            print(f"  frame {i:4d}/{n_frames}  t={t:6.2f}s  elapsed={el:5.0f}s  eta={el / (i + 1) * (n_frames - i - 1):4.0f}s", flush=True)
    proc.stdin.close()
    proc.wait()
    print("video written:", out_path, f"{out_path.stat().st_size / 1e6:.1f} MB in {time.time() - t0:.0f}s")


if __name__ == "__main__":
    args = sys.argv[1:]
    save_timeline()
    if "--preview" in args:
        preview()
    elif "--frame" in args:
        i = args.index("--frame")
        frame_at(int(args[i + 1]), float(args[i + 2]))
    elif "--render" in args:
        render_video()
