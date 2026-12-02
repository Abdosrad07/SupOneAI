# -*- coding: utf-8 -*-
"""Moteur de rendu du motion design « fonctionnement du chatbot » (Pillow, sans numpy).

Palette reprise de frontend/app/src/components/designTokens.js (thème sombre)
et du logo officiel (frontend/app/public/logo.svg).
"""
import math
import os
import random
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps

W, H = 1920, 1080
FPS = 30
M = 130  # marge de composition

# ── Palette (designTokens.js, thème sombre) ──────────────────────────────────
BG0 = (13, 18, 29)
BG1 = (18, 24, 38)
SURFACE = (26, 34, 51)   # --bg-secondary
SURFACE_2 = (35, 45, 66)  # --bg-tertiary
LINE = (51, 61, 82)       # --border
INK = (238, 241, 247)     # --text-primary
INK2 = (167, 179, 201)    # --text-secondary
INK3 = (114, 128, 156)    # --text-tertiary
ACCENT = (86, 128, 208)   # --accent
ACCENT_DEEP = (26, 58, 132)   # --accent-strong
ACCENT_LIGHT = (107, 147, 220)  # --accent-hover
ACCENT_PALE = (155, 183, 236)
SUCCESS = (88, 166, 131)
WARN = (217, 165, 88)
ERROR = (224, 127, 124)
WHITE = (255, 255, 255)

FONT_DIR = os.environ.get(
    "MOTION_FONT_DIR",
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts"),
)
_FONTS = {}
_WEIGHTS = {
    "regular": "Inter-Regular.ttf",
    "medium": "Inter-Medium.ttf",
    "semibold": "Inter-SemiBold.ttf",
    "bold": "Inter-Bold.ttf",
    "black": "Inter-Black.ttf",
}


def font(weight="regular", size=32):
    key = (weight, size)
    if key not in _FONTS:
        _FONTS[key] = ImageFont.truetype(f"{FONT_DIR}/{_WEIGHTS[weight]}", size)
    return _FONTS[key]


# ── Easings ─────────────────────────────────────────────────────────────────
def clamp(v, lo=0.0, hi=1.0):
    return lo if v < lo else hi if v > hi else v


def lerp(a, b, f):
    return a + (b - a) * f


def mix(c0, c1, f):
    f = clamp(f)
    return tuple(int(round(lerp(c0[i], c1[i], f))) for i in range(3))


def smooth(f):
    f = clamp(f)
    return f * f * (3 - 2 * f)


def ease_out(f):
    f = clamp(f)
    return 1 - (1 - f) ** 3


def ease_in(f):
    f = clamp(f)
    return f ** 3


def ease_io(f):
    f = clamp(f)
    return 4 * f ** 3 if f < 0.5 else 1 - (-2 * f + 2) ** 3 / 2


def expo_out(f):
    f = clamp(f)
    return 1.0 if f >= 1 else 1 - 2 ** (-10 * f)


def back_out(f, s=1.7):
    f = clamp(f) - 1
    return 1 + (s + 1) * f ** 3 + s * f ** 2


def out_in(f, hold=0.45):
    """Fondu d'entrée sur `hold`, puis sortie."""
    f = clamp(f)
    return min(1.0, f / hold)


# ── Images utilitaires ──────────────────────────────────────────────────────
def new_layer():
    return Image.new("RGBA", (W, H), (0, 0, 0, 0))


def vgrad(w, h, top, bottom, alpha=255):
    base = Image.new("RGBA", (1, h))
    px = base.load()
    for y in range(h):
        f = y / max(1, h - 1)
        c = mix(top, bottom, f)
        px[0, y] = (c[0], c[1], c[2], alpha)
    return base.resize((w, h), Image.BILINEAR)


_MASK_CACHE = {}


def _radial_mask(size, power=1.7):
    """Masque circulaire strict : nul hors du disque inscrit, donc aucun bord carré."""
    key = (size, power)
    if key not in _MASK_CACHE:
        small = Image.new("L", (256, 256), 0)
        px = small.load()
        for y in range(256):
            dy = (y + 0.5 - 128) / 128
            for x in range(256):
                dx = (x + 0.5 - 128) / 128
                d = (dx * dx + dy * dy) ** 0.5
                f = 1.0 - d
                px[x, y] = 0 if f <= 0 else int(255 * (f ** power))
        _MASK_CACHE[key] = small.resize((size, size), Image.BICUBIC)
    return _MASK_CACHE[key]


def radial_glow(size, color, alpha=200):
    layer = Image.new("RGBA", (size, size), color + (0,))
    mask = _radial_mask(size)
    layer.putalpha(mask.point(lambda v: int(v * alpha / 255)))
    return layer


def blur_layer(img, radius):
    return img.filter(ImageFilter.GaussianBlur(radius))


# ── Fond animé ──────────────────────────────────────────────────────────────
_GRID = None


def grid_layer():
    global _GRID
    if _GRID is None:
        g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(g)
        for x in range(0, W + 1, 96):
            d.line([(x, 0), (x, H)], fill=INK + (9,), width=1)
        for y in range(0, H + 1, 96):
            d.line([(0, y), (W, y)], fill=INK + (9,), width=1)
        _GRID = g
    return _GRID


_random = random.Random(20261202)
_PARTICLES = [(_random.random(), _random.random(), _random.uniform(0.4, 1.6),
               _random.uniform(1.0, 2.6), _random.uniform(0, 6.283)) for _ in range(46)]


def background(t, glow=(0.5, 0.4), glow_alpha=150):
    img = vgrad(W, H, BG1, BG0)
    img = Image.alpha_composite(img, grid_layer())
    # halo principal
    size = 1500
    halo = radial_glow(size, ACCENT, glow_alpha)
    img.alpha_composite(halo, (int(glow[0] * W - size / 2), int(glow[1] * H - size / 2)))
    # halo secondaire froid
    size2 = 900
    halo2 = radial_glow(size2, ACCENT_PALE, int(glow_alpha * 0.35))
    img.alpha_composite(halo2, (int(W - size2 / 2 - 340), int(H - size2 / 2 - 220)))
    # particules lentes
    p = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(p)
    for px, py, sp, r, ph in _PARTICLES:
        x = int((px * W + math.sin(t * sp * 0.35 + ph) * 26) % W)
        y = int((py * H - (t * 9 * sp) % H) % H)
        a = int(26 + 26 * (0.5 + 0.5 * math.sin(t * sp + ph)))
        d.ellipse([x - r, y - r, x + r, y + r], fill=ACCENT_PALE + (a,))
    img = Image.alpha_composite(img, p)
    return img


# ── Typographie ────────────────────────────────────────────────────────────
def text(d, xy, s, f, fill, anchor="la"):
    d.text(xy, s, font=f, fill=fill, anchor=anchor)


def tracked_width(s, f, tracking):
    return sum(f.getlength(ch) for ch in s) + tracking * 0.35 * max(0, len(s) - 1)


def tracked(d, xy, s, f, fill, tracking=0.14, anchor="la"):
    total = tracked_width(s, f, tracking)
    x, y = xy
    if anchor[0] == "m":
        x -= total / 2
    elif anchor[0] == "r":
        x -= total
    vert = anchor[1] if len(anchor) > 1 else "a"
    for ch in s:
        d.text((x, y), ch, font=f, fill=fill, anchor="l" + vert)
        x += f.getlength(ch) + tracking * 0.35


def paragraph(d, xy, lines, f, fill, leading=1.5, anchor="la"):
    x, y = xy
    step = int(f.size * leading)
    for i, line in enumerate(lines):
        d.text((x, y + i * step), line, font=f, fill=fill, anchor=anchor)


# ── Composants ────────────────────────────────────────────────────────────
def card(img, box, radius=26, fill=SURFACE, border=LINE, shadow=44, lift=14,
         top_light=True, border_alpha=255):
    x0, y0, x1, y1 = box
    if shadow:
        pad = shadow * 2
        sh = Image.new("RGBA", (int(x1 - x0) + pad * 2, int(y1 - y0) + pad * 2), (0, 0, 0, 0))
        sd = ImageDraw.Draw(sh)
        sd.rounded_rectangle([pad, pad, x1 - x0 + pad, y1 - y0 + pad + lift],
                             radius, fill=(4, 7, 14, 140))
        sh = sh.filter(ImageFilter.GaussianBlur(shadow * 0.55))
        img.alpha_composite(sh, (int(x0 - pad), int(y0 - pad)))

    w = int(x1 - x0)
    h = int(y1 - y0)
    box_img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    bd = ImageDraw.Draw(box_img)
    bd.rounded_rectangle([0, 0, w - 1, h - 1], radius, fill=fill)
    if top_light:
        sheen = vgrad(w, h, mix(fill, WHITE, 0.045), fill, alpha=255)
        mask = Image.new("L", (w, h), 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, w - 1, h - 1], radius, fill=255)
        box_img.paste(sheen, (0, 0), mask)
    img.alpha_composite(box_img, (int(x0), int(y0)))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([x0, y0, x1, y1], radius, outline=border + (border_alpha,), width=2)
    return img


def progress_line(d, x0, y, x1, f, color=ACCENT, track=LINE):
    d.rounded_rectangle([x0, y - 2, x1, y + 2], 2, fill=track + (150,))
    xe = lerp(x0, x1, clamp(f))
    if xe > x0 + 1:
        d.rounded_rectangle([x0, y - 2, xe, y + 2], 2, fill=color + (255,))


def chip(d, xy, s, f, fg=INK2, bg=SURFACE, border=LINE, padx=20, pady=12, anchor="l"):
    tw = tracked_width(s, f, 0.1)
    w = tw + padx * 2
    h = f.size + pady * 2
    x, y = xy
    if anchor == "m":
        x -= w / 2
    elif anchor == "r":
        x -= w
    d.rounded_rectangle([x, y, x + w, y + h], h / 2, fill=bg + (255,), outline=border + (255,), width=2)
    tracked(d, (x + padx, y + h / 2), s, f, fg, 0.1, anchor="lm")
    return w


def arrow(img, p0, p1, color=ACCENT, width=3, curve=0.0, head=17, alpha=255, progress=1.0):
    x0, y0 = p0
    x1, y1 = p1
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    dx, dy = x1 - x0, y1 - y0
    length = math.hypot(dx, dy) or 1
    cx, cy = mx - dy / length * curve, my + dx / length * curve
    pts = []
    steps = 40
    for i in range(steps + 1):
        f = i / steps
        pt = (1 - f) ** 3 * x0 + 3 * (1 - f) ** 2 * f * cx + 3 * (1 - f) * f ** 2 * cx + f ** 3 * x1, \
             (1 - f) ** 3 * y0 + 3 * (1 - f) ** 2 * f * cy + 3 * (1 - f) * f ** 2 * cy + f ** 3 * y1
        pts.append(pt)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    end = max(2, int(steps * clamp(progress)))
    d.line(pts[:end], fill=color + (alpha,), width=width, joint="curve")
    if progress > 0.98:
        tip = pts[-1]
        prev = pts[-6] if end >= 6 else pts[0]
        ang = math.atan2(tip[1] - prev[1], tip[0] - prev[0])
        a1 = (tip[0] - head * math.cos(ang - 0.45), tip[1] - head * math.sin(ang - 0.45))
        a2 = (tip[0] - head * math.cos(ang + 0.45), tip[1] - head * math.sin(ang + 0.45))
        d.polygon([tip, a1, a2], fill=color + (alpha,))
    img.alpha_composite(layer)


def logo(img, cx, cy, size=120):
    """Pastille carrée dégradée + bulle de dialogue + 3 points (logo officiel, simplifié)."""
    r = int(size * 0.28)
    grad = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grad)
    gd.rounded_rectangle([0, 0, size - 1, size - 1], r, fill=ACCENT + (255,))
    sheen = vgrad(size, size, mix(ACCENT, WHITE, 0.18), ACCENT_DEEP)
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, size - 1, size - 1], r, fill=255)
    grad.paste(sheen, (0, 0), mask)

    halo = radial_glow(int(size * 2.2), ACCENT, 120)
    img.alpha_composite(halo, (int(cx - size * 1.1), int(cy - size * 1.1)))

    g = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    g.alpha_composite(grad)
    bd = ImageDraw.Draw(g)
    # bulle
    bx0, by0, bx1, by1 = size * 0.28, size * 0.25, size * 0.73, size * 0.61
    bd.rounded_rectangle([bx0, by0, bx1, by1], int(size * 0.09), fill=(255, 255, 255, 245))
    bd.polygon([(size * 0.4, by1 - 1), (size * 0.36, by1 + size * 0.1),
                (size * 0.47, by1 - 1)], fill=(255, 255, 255, 245))
    for i, c in enumerate([ACCENT_DEEP, ACCENT, ACCENT_PALE]):
        d = bx0 + size * 0.06 + i * size * 0.075
        bd.ellipse([d, size * 0.385, d + size * 0.04, size * 0.425], fill=c)
    # étoile
    sx, sy, sr = size * 0.73, size * 0.26, size * 0.075
    bd.polygon([(sx, sy - sr), (sx + sr * 0.28, sy - sr * 0.28), (sx + sr, sy),
                (sx + sr * 0.28, sy + sr * 0.28), (sx, sy + sr),
                (sx - sr * 0.28, sy + sr * 0.28), (sx - sr, sy),
                (sx - sr * 0.28, sy - sr * 0.28)], fill=ACCENT_PALE + (255,))
    img.alpha_composite(g, (int(cx - size / 2), int(cy - size / 2)))


def step_tracker(d, active, labels, t):
    """Barre de progression des 6 étapes, en bas de l'écran."""
    y = H - 74
    n = len(labels)
    f = font("semibold", 20)
    x0, x1 = M, W - M
    seg = (x1 - x0) / n
    for i, lab in enumerate(labels):
        cx = x0 + seg * (i + 0.5)
        done = i < active
        cur = i == active
        col = ACCENT if cur else (mix(INK3, INK2, 0.5) if done else INK3)
        a = 255 if cur else 150 if done else 90
        d.ellipse([cx - 4, y - 4, cx + 4, y + 4], fill=col + (a,))
        tracked(d, (cx, y - 30), f"{i + 1} · {lab}", font("medium", 17),
                col + (a,), 0.06, anchor="m")
    d.line([(x0, y), (x1, y)], fill=LINE + (110,), width=2)
    p = (active + 0.5) / n
    d.line([(x0, y), (x0 + (x1 - x0) * p, y)], fill=ACCENT + (210,), width=2)
