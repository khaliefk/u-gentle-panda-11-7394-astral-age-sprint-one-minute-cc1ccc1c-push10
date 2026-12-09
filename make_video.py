#!/usr/bin/env python3
"""Astral Age Sprint: one minute of star magic.

Builds video.mp4 (60 s, 720x1280, H.264 + AAC), then takes keyframes.jpg
from it with the competition kit's exact stills commands.

Every visual is drawn here with Pillow and numpy: nebula fields, planets,
sigil rings, chrome pyramids, crystals and the Star Cartographer. The
soundtrack is synthesised with the standard library. Nothing is sampled,
traced or borrowed.

Run:  python3 make_video.py            (full build)
      python3 make_video.py --stills   (only the 8 hero stills, for review)
"""
import math
import os
import random
import struct
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 720, 1280
OW, OH = 800, 1422          # oversize canvas, frames crop-zoom inside it
FPS = 15
SHOT_S = 7.5
N_SHOTS = 8
FONT_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_S = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"


def font(path, size):
    return ImageFont.truetype(path, size)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


# ---------------------------------------------------------------- backgrounds
def nebula(palette, seed, bright=1.0):
    """Airbrush nebula: blurred noise clouds colourised over a deep gradient."""
    rng = np.random.default_rng(seed)
    small = rng.random((36, 64)).astype(np.float32)
    small = (small + np.roll(small, 3, 0) + np.roll(small, 5, 1)) / 3.0
    cloud = np.array(Image.fromarray((small * 255).astype(np.uint8))
                     .resize((OW, OH), Image.BICUBIC)
                     .filter(ImageFilter.GaussianBlur(38)), dtype=np.float32) / 255.0
    cloud = np.clip((cloud - 0.28) * 1.9, 0, 1) ** 1.4
    top, mid, glow = palette
    yy = np.linspace(0, 1, OH)[:, None]
    base = np.zeros((OH, OW, 3), np.float32)
    for c in range(3):
        base[:, :, c] = top[c] * (1 - yy) + mid[c] * yy
    cx, cy = OW * (0.3 + 0.4 * rng.random()), OH * (0.25 + 0.3 * rng.random())
    dist = np.sqrt((np.arange(OW)[None, :] - cx) ** 2 + (np.arange(OH)[:, None] - cy) ** 2)
    halo = np.exp(-dist / (OW * 0.55))
    for c in range(3):
        base[:, :, c] += (glow[c] - base[:, :, c]) * np.clip(cloud * 0.85 + halo * 0.35, 0, 1) * bright
    img = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(img, "RGBA")
    r = random.Random(seed)
    for _ in range(420):
        x, y = r.uniform(0, OW), r.uniform(0, OH * 0.92)
        s = r.choice([1, 1, 1, 2, 2, 3])
        a = r.randint(90, 255)
        col = r.choice([(255, 255, 255), (200, 225, 255), (255, 240, 200)])
        d.ellipse([x - s, y - s, x + s, y + s], fill=col + (a,))
    for _ in range(26):  # 4-point sparkle stars
        x, y = r.uniform(20, OW - 20), r.uniform(20, OH * 0.8)
        s = r.uniform(7, 16)
        sparkle(d, x, y, s, (255, 255, 255, 200))
    return img


def sparkle(d, x, y, s, col):
    d.polygon([(x, y - s), (x + s * 0.18, y - s * 0.18), (x + s, y),
               (x + s * 0.18, y + s * 0.18), (x, y + s),
               (x - s * 0.18, y + s * 0.18), (x - s, y),
               (x - s * 0.18, y - s * 0.18)], fill=col)


def glow_dot(base, x, y, r, col, alpha=160):
    lay = Image.new("RGBA", base.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.ellipse([x - r, y - r, x + r, y + r], fill=col + (alpha,))
    base.alpha_composite(lay.filter(ImageFilter.GaussianBlur(r * 0.55)))


# ------------------------------------------------------------------- planets
def planet(base, cx, cy, r, bands, ring_col=None, ring_tilt=0.32, shadow=0.35):
    lay = Image.new("RGBA", base.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    if ring_col:
        rw, rh = r * 1.85, r * 1.85 * ring_tilt
        for k in range(3):
            d.ellipse([cx - rw + k * 5, cy - rh + k * 2, cx + rw - k * 5, cy + rh - k * 2],
                      outline=ring_col + (200 - k * 45,), width=5)
    mask = Image.new("L", base.size, 0)
    ImageDraw.Draw(mask).ellipse([cx - r, cy - r, cx + r, cy + r], fill=255)
    body = Image.new("RGBA", base.size, (0, 0, 0, 0))
    bd = ImageDraw.Draw(body)
    n = len(bands)
    for i, col in enumerate(bands):
        y0 = cy - r + 2 * r * i / n
        bd.rectangle([cx - r, y0, cx + r, y0 + 2 * r / n + 1], fill=col + (255,))
    shade = Image.new("RGBA", base.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(shade)
    sd.ellipse([cx - r * (1 - shadow * 2), cy - r, cx + r * 1.6, cy + r], fill=(0, 0, 10, 130))
    shade = shade.filter(ImageFilter.GaussianBlur(r * 0.22))
    body.alpha_composite(shade)
    lay.paste(body, (0, 0), mask)
    d = ImageDraw.Draw(lay)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(255, 255, 255, 90), width=2)
    if ring_col:  # front half of the ring over the body
        rw, rh = r * 1.85, r * 1.85 * ring_tilt
        d.arc([cx - rw, cy - rh, cx + rw, cy + rh], 8, 172, fill=ring_col + (230,), width=6)
    base.alpha_composite(lay)


def crescent(base, cx, cy, r, col=(255, 244, 200)):
    glow_dot(base, cx, cy, r * 1.5, col, 90)
    lay = Image.new("RGBA", base.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=col + (255,))
    d.ellipse([cx - r * 0.35, cy - r * 1.05, cx + r * 1.25, cy + r * 0.95], fill=(0, 0, 0, 0))
    # cut with destination-out via mask
    mask = Image.new("L", base.size, 0)
    md = ImageDraw.Draw(mask)
    md.ellipse([cx - r, cy - r, cx + r, cy + r], fill=255)
    md.ellipse([cx - r * 0.30, cy - r * 1.02, cx + r * 1.28, cy + r * 0.98], fill=0)
    base.paste(Image.new("RGBA", base.size, col + (255,)), (0, 0), mask)


# --------------------------------------------------------------------- sigil
def sigil_layer(r, col, col2, seed=1):
    """Transparent square with a rotating-ready sigil ring."""
    s = int(r * 2 + 40)
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    c = s / 2
    for rr, wdt, cc in [(r, 6, col), (r * 0.86, 3, col2), (r * 0.60, 4, col), (r * 0.34, 3, col2)]:
        d.ellipse([c - rr, c - rr, c + rr, c + rr], outline=cc + (255,), width=wdt)
    rnd = random.Random(seed)
    for i in range(36):  # glyph ticks: triangles, crosses, dots
        a = 2 * math.pi * i / 36
        rr = r * 0.73
        x, y = c + rr * math.cos(a), c + rr * math.sin(a)
        kind = i % 3
        if kind == 0:
            d.polygon([(x, y - 9), (x - 8, y + 7), (x + 8, y + 7)], outline=col2 + (255,), width=3)
        elif kind == 1:
            d.line([x - 7, y, x + 7, y], fill=col + (255,), width=3)
            d.line([x, y - 7, x, y + 7], fill=col + (255,), width=3)
        else:
            d.ellipse([x - 4, y - 4, x + 4, y + 4], fill=col2 + (255,))
    pts = []
    for i in range(7):  # heptagram
        a = -math.pi / 2 + 2 * math.pi * (i * 3 % 7) / 7
        pts.append((c + r * 0.60 * math.cos(a), c + r * 0.60 * math.sin(a)))
    d.line(pts + [pts[0]], fill=col2 + (150,), width=3)
    for i in range(12):
        a = 2 * math.pi * i / 12
        x0, y0 = c + r * 0.86 * math.cos(a), c + r * 0.86 * math.sin(a)
        x1, y1 = c + r * math.cos(a), c + r * math.sin(a)
        d.line([x0, y0, x1, y1], fill=col + (255,), width=4)
    glow = img.filter(ImageFilter.GaussianBlur(6))
    out = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    out.alpha_composite(glow)
    out.alpha_composite(img)
    return out


# ----------------------------------------------------------------- character
def cartographer(base, cx, base_y, h, face="shadow", staff=True, arm_up=False,
                 back=False, robe=(96, 52, 168), trim=(255, 205, 92)):
    """The Star Cartographer: pointed hood, gold-trimmed robe, crescent staff."""
    u = h / 100.0
    lay = Image.new("RGBA", base.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    head_y = base_y - h * 0.82
    hw = 17 * u            # hood half width
    # robe: flowing trapezoid, wavy hem, side shading, fold lines
    hem = [(cx + fx * 24 * u, base_y - (2.2 * u if k % 2 else 0))
           for k, fx in enumerate([-1.0, -0.6, -0.2, 0.2, 0.6, 1.0])]
    robe_pts = [(cx - 13 * u, head_y + 14 * u), (cx + 13 * u, head_y + 14 * u)] + hem[::-1]
    d.polygon(robe_pts, fill=robe + (255,))
    d.polygon([(cx - 13 * u, head_y + 14 * u), (cx - 4 * u, head_y + 16 * u),
               (cx - 8 * u, base_y - 2 * u), (cx - 24 * u, base_y)],
              fill=lerp(robe, (0, 0, 0), 0.30) + (255,))
    d.polygon([(cx + 13 * u, head_y + 14 * u), (cx + 5 * u, head_y + 16 * u),
               (cx + 9 * u, base_y - 2 * u), (cx + 24 * u, base_y)],
              fill=lerp(robe, (255, 255, 255), 0.14) + (255,))
    for i, fx in enumerate([-0.55, -0.25, 0.0, 0.28, 0.58]):
        x0 = cx + fx * 13 * u
        x1 = cx + fx * 23 * u
        shade = lerp(robe, (255, 255, 255), 0.20) if i % 2 else lerp(robe, (0, 0, 0), 0.26)
        d.line([x0, head_y + 16 * u, x1, base_y - 3 * u], fill=shade + (255,), width=max(2, int(1.6 * u)))
    # gold centre trim in two runs, round star badge between them, then belt
    sy = head_y + 27 * u
    d.line([cx, head_y + 15 * u, cx, sy - 5.4 * u], fill=trim + (255,), width=max(2, int(1.2 * u)))
    d.line([cx, sy + 5.4 * u, cx, head_y + 34 * u], fill=trim + (255,), width=max(2, int(1.2 * u)))
    d.line([cx, head_y + 48 * u, cx, base_y - 4 * u], fill=trim + (255,), width=max(2, int(1.2 * u)))
    d.ellipse([cx - 5 * u, sy - 5 * u, cx + 5 * u, sy + 5 * u],
              fill=lerp(robe, (0, 0, 0), 0.35) + (255,), outline=trim + (255,), width=max(2, int(u)))
    sparkle(d, cx, sy, 3.4 * u, trim + (255,))
    # diagonal sash with an offset round buckle (reads as cloth, not a cross)
    by = head_y + 40 * u
    d.polygon([(cx - 16 * u, by - 5 * u), (cx + 16 * u, by + 3 * u),
               (cx + 16 * u, by + 7 * u), (cx - 16 * u, by - 1 * u)],
              fill=lerp(robe, (0, 0, 0), 0.38) + (255,))
    d.line([cx - 16 * u, by - 5 * u, cx + 16 * u, by + 3 * u], fill=trim + (255,),
           width=max(2, int(1.1 * u)))
    bx, byy = cx + 7 * u, by + 1.4 * u
    d.ellipse([bx - 2.4 * u, byy - 2.4 * u, bx + 2.4 * u, byy + 2.4 * u],
              fill=trim + (255,), outline=(120, 80, 20, 255), width=max(1, int(0.6 * u)))
    # sleeves
    if arm_up:
        d.polygon([(cx - 12 * u, head_y + 19 * u), (cx - 30 * u, head_y - 2 * u),
                   (cx - 24 * u, head_y - 8 * u), (cx - 7 * u, head_y + 13 * u)],
                  fill=lerp(robe, (255, 255, 255), 0.10) + (255,))
        d.line([cx - 27 * u, head_y - 5 * u, cx - 9 * u, head_y + 15 * u],
               fill=trim + (255,), width=max(2, int(u)))
        sparkle(d, cx - 28 * u, head_y - 7 * u, 5.5 * u, (255, 225, 160, 255))
    else:
        d.polygon([(cx - 13 * u, head_y + 17 * u), (cx - 20 * u, head_y + 40 * u),
                   (cx - 13 * u, head_y + 42 * u), (cx - 9 * u, head_y + 20 * u)],
                  fill=lerp(robe, (0, 0, 0), 0.15) + (255,))
    d.polygon([(cx + 13 * u, head_y + 17 * u), (cx + 20 * u, head_y + 40 * u),
               (cx + 13 * u, head_y + 42 * u), (cx + 9 * u, head_y + 20 * u)],
              fill=lerp(robe, (255, 255, 255), 0.08) + (255,))
    # hood (down behind the shoulders when the face is revealed)
    if face == "revealed":
        d.polygon([(cx - 15 * u, head_y + 10 * u), (cx + 15 * u, head_y + 10 * u),
                   (cx + 17 * u, head_y + 22 * u), (cx - 17 * u, head_y + 22 * u)],
                  fill=lerp(robe, (0, 0, 0), 0.28) + (255,))
        d.line([cx - 15 * u, head_y + 10 * u, cx + 15 * u, head_y + 10 * u],
               fill=trim + (255,), width=max(2, int(u)))
    else:
        hood = [(cx, head_y - 15 * u), (cx + hw, head_y + 12 * u),
                (cx + hw * 0.72, head_y + 19 * u), (cx - hw * 0.72, head_y + 19 * u),
                (cx - hw, head_y + 12 * u)]
        d.polygon(hood, fill=lerp(robe, (0, 0, 0), 0.28) + (255,))
        d.line([cx, head_y - 15 * u, cx - hw, head_y + 12 * u], fill=(140, 230, 255, 255), width=max(2, int(u)))
        d.line([cx, head_y - 15 * u, cx + hw, head_y + 12 * u], fill=(255, 110, 190, 255), width=max(2, int(u)))
    if back:
        d.polygon([(cx, head_y - 11 * u), (cx + hw * 0.55, head_y + 10 * u),
                   (cx - hw * 0.55, head_y + 10 * u)], fill=lerp(robe, (0, 0, 0), 0.12) + (255,))
        sparkle(d, cx, head_y + 2 * u, 3.4 * u, trim + (255,))
    elif face == "shadow":
        d.ellipse([cx - 9.5 * u, head_y - 8 * u, cx + 9.5 * u, head_y + 13 * u], fill=(8, 4, 18, 255))
        for ex in (-3.6, 3.6):
            d.ellipse([cx + ex * u - 2.4 * u, head_y + 0.8 * u,
                       cx + ex * u + 2.4 * u, head_y + 3.6 * u], fill=(255, 190, 70, 255))
            d.ellipse([cx + ex * u - 0.9 * u, head_y + 1.4 * u,
                       cx + ex * u + 0.9 * u, head_y + 3.0 * u], fill=(255, 240, 200, 255))
        sparkle(d, cx, head_y - 3.6 * u, 2.2 * u, (255, 205, 92, 255))
    else:  # revealed face: silver hair mass behind a larger warm face, amber eyes
        d.rounded_rectangle([cx - 13 * u, head_y - 13 * u, cx + 13 * u, head_y + 24 * u],
                            radius=int(6 * u), fill=(205, 216, 238, 255))
        d.ellipse([cx - 10 * u, head_y - 11 * u, cx + 10 * u, head_y + 14.5 * u],
                  fill=(242, 200, 162, 255))
        d.pieslice([cx - 10.4 * u, head_y - 12.6 * u, cx + 10.4 * u, head_y + 2.5 * u], 180, 360,
                   fill=(222, 230, 246, 255))
        for sgn in (-1, 1):  # hair falls over the shoulders
            d.polygon([(cx + sgn * 9.5 * u, head_y - 6 * u), (cx + sgn * 13 * u, head_y - 2 * u),
                       (cx + sgn * 12.4 * u, head_y + 24 * u), (cx + sgn * 9.2 * u, head_y + 22 * u)],
                      fill=(214, 224, 242, 255))
            d.line([cx + sgn * 11.2 * u, head_y - 3 * u, cx + sgn * 11 * u, head_y + 21 * u],
                   fill=(158, 172, 200, 255), width=max(1, int(0.8 * u)))
        d.arc([cx - 10.6 * u, head_y - 13.6 * u, cx + 10.6 * u, head_y + 1.8 * u], 185, 355,
              fill=trim + (255,), width=max(2, int(1.5 * u)))
        sparkle(d, cx, head_y - 10.4 * u, 2.8 * u, (120, 220, 255, 255))
        for ex in (-3.8, 3.8):
            d.ellipse([cx + ex * u - 2.2 * u, head_y + 0.2 * u,
                       cx + ex * u + 2.2 * u, head_y + 3.0 * u], fill=(255, 255, 255, 255))
            d.ellipse([cx + ex * u - 1.3 * u, head_y + 0.6 * u,
                       cx + ex * u + 1.3 * u, head_y + 2.7 * u], fill=(196, 116, 28, 255))
            d.ellipse([cx + ex * u - 0.5 * u, head_y + 1.1 * u,
                       cx + ex * u + 0.5 * u, head_y + 2.1 * u], fill=(40, 20, 10, 255))
            d.arc([cx + ex * u - 2.8 * u, head_y - 2.6 * u, cx + ex * u + 2.8 * u, head_y + 0.2 * u],
                  185, 340, fill=(96, 64, 42, 255), width=max(1, int(0.8 * u)))
        d.line([cx + 0.5 * u, head_y + 3.2 * u, cx - 0.6 * u, head_y + 6.2 * u],
               fill=(204, 142, 108, 255), width=max(1, int(0.7 * u)))
        d.arc([cx - 3.2 * u, head_y + 6.0 * u, cx + 3.2 * u, head_y + 10.4 * u], 20, 160,
              fill=(176, 84, 84, 255), width=max(1, int(0.9 * u)))
        for sgn in (-1, 1):  # cheek warmth
            d.ellipse([cx + sgn * 6.4 * u - 1.8 * u, head_y + 4.6 * u,
                       cx + sgn * 6.4 * u + 1.8 * u, head_y + 6.8 * u], fill=(238, 160, 130, 120))
    base.alpha_composite(lay)
    if staff:
        sx = cx + 21 * u
        top = head_y - 12 * u
        sd = ImageDraw.Draw(base, "RGBA")
        sd.line([sx, top + 10 * u, sx, base_y - 2 * u], fill=(190, 150, 70, 255),
                width=max(2, int(1.1 * u)))
        glow_dot(base, sx, top + 4 * u, 9 * u, (120, 220, 255), 150)
        sd = ImageDraw.Draw(base, "RGBA")
        sd.arc([sx - 6 * u, top - 3 * u, sx + 6 * u, top + 11 * u], 110, 430,
               fill=trim + (255,), width=max(2, int(1.6 * u)))
        sd.polygon([(sx, top - 1 * u), (sx + 3 * u, top + 4 * u), (sx, top + 9 * u),
                    (sx - 3 * u, top + 4 * u)], fill=(140, 230, 255, 255))


def crystal(base, x, y, s, col):
    d = ImageDraw.Draw(base, "RGBA")
    d.polygon([(x, y - s), (x + s * 0.42, y), (x, y + s), (x - s * 0.42, y)], fill=col + (235,))
    d.polygon([(x, y - s), (x + s * 0.42, y), (x, y + s)], fill=lerp(col, (255, 255, 255), 0.35) + (235,))
    glow_dot(base, x, y, s * 0.9, col, 70)


def ground(base, y, col=(10, 6, 26)):
    d = ImageDraw.Draw(base, "RGBA")
    d.rectangle([0, y, OW, OH], fill=col + (255,))
    d.line([0, y, OW, y], fill=(255, 205, 92, 200), width=3)


def chrome_text(base, text, cx, y, size, tracking=6):
    """80s chrome gradient lettering with a dark outline."""
    f = font(FONT_B, size)
    tw = sum(f.getlength(ch) + tracking for ch in text) - tracking
    if tw > 660:  # shrink to fit the frame
        size = int(size * 660 / tw)
        f = font(FONT_B, size)
        tw = sum(f.getlength(ch) + tracking for ch in text) - tracking
    mask = Image.new("L", base.size, 0)
    md = ImageDraw.Draw(mask)
    x = cx - tw / 2
    for ch in text:
        md.text((x, y), ch, font=f, fill=255)
        x += f.getlength(ch) + tracking
    grad = np.zeros((OH, OW, 3), np.uint8)
    stops = [(0.0, (255, 255, 255)), (0.32, (170, 225, 255)), (0.5, (40, 90, 170)),
             (0.62, (255, 210, 120)), (1.0, (255, 150, 60))]
    for row in range(OH):
        t = (row - y) / max(size, 1)
        t = min(max(t, 0.0), 1.0)
        for i in range(len(stops) - 1):
            if stops[i][0] <= t <= stops[i + 1][0]:
                tt = (t - stops[i][0]) / (stops[i + 1][0] - stops[i][0])
                grad[row, :, :] = lerp(stops[i][1], stops[i + 1][1], tt)
                break
    shadow = Image.new("RGBA", base.size, (0, 0, 0, 0))
    shadow.paste(Image.new("RGBA", base.size, (5, 0, 20, 255)), (5, 6), mask)
    base.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(3)))
    base.paste(Image.fromarray(grad).convert("RGBA"), (0, 0), mask)


# --------------------------------------------------------------------- scenes
CAPTIONS = ["THE CARTOGRAPHER", "THE STAR MAP", "FIRST SPELL", "CHROME TEMPLE",
            "ASTRAL SEA", "THE GLYPH GATE", "ASCENSION", "THE REVEAL"]


def scene(i):
    """Returns (base image, sigil layer or None, sigil centre, sparkle seed)."""
    if i == 0:  # opening: giant close-up, halo sigil, title
        img = nebula(((8, 4, 34), (38, 10, 74), (120, 60, 200)), 11)
        img = img.convert("RGBA")
        planet(img, 660, 250, 84, [(90, 60, 190), (150, 110, 230), (70, 130, 220), (200, 170, 255)],
               ring_col=(255, 205, 92))
        sig = sigil_layer(300, (255, 205, 92), (110, 225, 255), 3)
        cartographer(img, OW // 2, OH - 190, 980)
        chrome_text(img, "ASTRAL AGE", OW // 2, 58, 118)
        d = ImageDraw.Draw(img, "RGBA")
        d.text((OW // 2, 196), "ONE MINUTE OF STAR MAGIC", font=font(FONT_B, 34),
               fill=(255, 225, 160, 255), anchor="mm", stroke_width=3, stroke_fill=(10, 4, 30, 255))
        return img, sig, (OW // 2, 465), 101
    if i == 1:  # star map valley: chrome pyramid, neon grid, back view
        img = nebula(((20, 6, 44), (96, 26, 96), (230, 110, 160)), 22).convert("RGBA")
        d = ImageDraw.Draw(img, "RGBA")
        horizon = 980
        # chrome pyramid with sunset bands
        px, py, pw = OW // 2, horizon, 470
        glow_dot(img, px, py - 300, 210, (255, 170, 110), 130)  # sunset disc glow
        d.ellipse([px - 150, py - 450, px + 150, py - 150], fill=(255, 190, 110, 255))
        for k in range(5):  # 80s sun stripes, each clipped to its chord of the disc
            sy = py - 300 + k * 34
            dy = (sy + 6) - (py - 300)
            half = math.sqrt(max(0.0, 150 ** 2 - dy ** 2))
            d.rectangle([px - half, sy, px + half, sy + 9 + k * 3], fill=(96, 26, 96, 255))
        d.polygon([(px, py - 460), (px - pw / 2, py), (px, py)], fill=(210, 225, 245, 255))
        d.polygon([(px, py - 460), (px + pw / 2, py), (px, py)], fill=(120, 140, 190, 255))
        d.polygon([(px - 42, py), (px + 42, py), (px, py - 120)], fill=(255, 205, 92, 255))
        glow_dot(img, px, py - 60, 60, (255, 210, 110), 140)
        # constellation map overhead
        pts = [(90, 300), (220, 210), (360, 280), (500, 170), (640, 260), (720, 160)]
        d.line(pts, fill=(140, 230, 255, 220), width=3)
        for x, y in pts:
            sparkle(d, x, y, 14, (255, 255, 255, 255))
        ground(img, horizon, (12, 4, 30))
        d = ImageDraw.Draw(img, "RGBA")
        for k in range(9):  # neon grid floor
            y = horizon + 14 + k * k * 4.4
            d.line([0, y, OW, y], fill=(255, 110, 190, 160), width=2)
        for k in range(-8, 9):
            d.line([OW // 2 + k * 26, horizon + 8, OW // 2 + k * 130, OH], fill=(140, 230, 255, 120), width=2)
        d.polygon([(OW // 2 - 60, OH), (OW // 2 + 60, OH), (OW // 2 + 16, horizon), (OW // 2 - 16, horizon)],
                  fill=(255, 205, 92, 90))
        cartographer(img, OW // 2, horizon + 250, 330, back=True)
        crystal(img, 110, horizon - 40, 90, (140, 230, 255))
        crystal(img, 690, horizon - 60, 110, (255, 140, 210))
        return img, None, None, 202
    if i == 2:  # first spell: twin sigils ignite
        img = nebula(((6, 14, 40), (16, 50, 96), (40, 170, 200)), 33).convert("RGBA")
        planet(img, 120, 210, 60, [(60, 160, 200), (120, 210, 230), (40, 110, 170)])
        sig = sigil_layer(270, (110, 225, 255), (255, 205, 92), 5)
        cartographer(img, OW // 2, OH - 240, 860, arm_up=True)
        d = ImageDraw.Draw(img, "RGBA")
        for k in range(46):  # spiral motes around the raised hand
            a = k * 0.55
            rr = 26 + k * 4.6
            x = 168 + rr * math.cos(a)
            y = 425 + rr * math.sin(a) * 0.82
            s = 4 + 6 * (k % 3)
            sparkle(d, x, y, s, (255, 225, 160, 240) if k % 2 else (140, 230, 255, 240))
        glow_dot(img, 168, 425, 100, (255, 210, 110), 170)
        ground(img, OH - 240, (8, 10, 34))
        return img, sig, (OW // 2, 520), 303
    if i == 3:  # chrome temple interior
        img = nebula(((10, 8, 30), (30, 22, 66), (90, 80, 160)), 44).convert("RGBA")
        d = ImageDraw.Draw(img, "RGBA")
        for x in (60, 150, 650, 740):  # chrome columns
            d.rectangle([x - 26, 120, x + 26, 1180], fill=(150, 165, 195, 255))
            d.rectangle([x - 26, 120, x - 6, 1180], fill=(225, 235, 250, 255))
            d.rectangle([x + 8, 120, x + 26, 1180], fill=(90, 105, 140, 255))
            d.rectangle([x - 38, 96, x + 38, 140], fill=(255, 205, 92, 255))
            d.rectangle([x - 38, 1150, x + 38, 1194], fill=(255, 205, 92, 255))
        d.ellipse([OW // 2 - 215, 120, OW // 2 + 215, 550], outline=(255, 205, 92, 255), width=10)
        d.ellipse([OW // 2 - 195, 140, OW // 2 + 195, 530], fill=(24, 16, 66, 255))
        planet(img, OW // 2, 335, 150, [(90, 70, 200), (60, 140, 220), (170, 140, 240), (50, 90, 180)],
               ring_col=(255, 205, 92))
        cartographer(img, OW // 2, OH - 220, 780)
        crystal(img, 215, 640, 64, (140, 230, 255))
        crystal(img, 590, 560, 52, (255, 140, 210))
        crystal(img, 250, 900, 44, (255, 205, 92))
        ground(img, OH - 220, (16, 12, 40))
        return img, None, None, 404
    if i == 4:  # astral sea
        img = nebula(((4, 16, 44), (10, 60, 90), (30, 160, 170)), 55).convert("RGBA")
        crescent(img, 170, 270, 105)
        planet(img, 620, 300, 95, [(70, 180, 200), (140, 220, 220), (50, 120, 180), (200, 240, 230)],
               ring_col=(255, 225, 160))
        sea_y = 820
        d = ImageDraw.Draw(img, "RGBA")
        d.rectangle([0, sea_y, OW, OH], fill=(6, 26, 56, 255))
        r = random.Random(7)
        for _ in range(240):  # moonlight glitter on water
            x = r.uniform(0, OW)
            y = sea_y + (r.random() ** 1.6) * (OH - sea_y)
            ln = 8 + 40 * (y - sea_y) / (OH - sea_y)
            col = r.choice([(255, 244, 200), (140, 230, 255), (255, 205, 92)])
            d.line([x - ln / 2, y, x + ln / 2, y], fill=col + (r.randint(90, 220),), width=3)
        d.polygon([(OW // 2 - 90, OH), (OW // 2 + 90, OH), (OW // 2 + 40, sea_y), (OW // 2 - 40, sea_y)],
                  fill=(170, 185, 215, 255))
        d.polygon([(OW // 2 - 90, OH), (OW // 2, OH), (OW // 2, sea_y), (OW // 2 - 40, sea_y)],
                  fill=(225, 235, 250, 255))
        cartographer(img, OW // 2, sea_y + 330, 620)
        return img, None, None, 505
    if i == 5:  # glyph gate: giant portal ring
        img = nebula(((8, 20, 26), (14, 60, 54), (50, 190, 140)), 66).convert("RGBA")
        sig = sigil_layer(320, (255, 205, 92), (120, 255, 190), 9)
        d = ImageDraw.Draw(img, "RGBA")
        pts = [(80, 180), (230, 110), (390, 170), (550, 100), (700, 170)]
        d.line(pts, fill=(200, 255, 230, 220), width=3)
        for x, y in pts:
            sparkle(d, x, y, 13, (255, 255, 255, 255))
        glow_dot(img, OW // 2, 560, 240, (120, 255, 190), 80)
        cartographer(img, OW // 2, OH - 210, 470)
        ground(img, OH - 210, (6, 22, 20))
        crystal(img, 105, OH - 300, 70, (120, 255, 190))
        crystal(img, 695, OH - 330, 84, (255, 205, 92))
        return img, sig, (OW // 2, 560), 606
    if i == 6:  # ascension: levitation, rays, orbiting sigils
        img = nebula(((26, 10, 44), (80, 34, 80), (255, 170, 80)), 77).convert("RGBA")
        d = ImageDraw.Draw(img, "RGBA")
        cx, cy = OW // 2, 640
        for k in range(12):  # gold rays
            a = 2 * math.pi * k / 12 + 0.2
            d.line([cx + 120 * math.cos(a), cy + 120 * math.sin(a),
                    cx + 560 * math.cos(a), cy + 560 * math.sin(a)],
                   fill=(255, 205, 92, 110), width=10)
        glow_dot(img, cx, cy, 300, (255, 190, 90), 120)
        small1 = sigil_layer(84, (110, 225, 255), (255, 205, 92), 13)
        small2 = sigil_layer(64, (255, 205, 92), (255, 140, 210), 17)
        img.alpha_composite(small1, (70, 330))
        img.alpha_composite(small2, (OW - 240, 900))
        img.alpha_composite(small2, (90, 980))
        d = ImageDraw.Draw(img, "RGBA")
        d.ellipse([cx - 190, 1130, cx + 190, 1210], outline=(255, 205, 92, 255), width=5)
        d.ellipse([cx - 130, 1145, cx + 130, 1195], outline=(140, 230, 255, 220), width=3)
        glow_dot(img, cx, 1040, 150, (255, 210, 110), 150)
        cartographer(img, cx, 1010, 800)
        return img, sigil_layer(300, (255, 205, 92), (255, 170, 120), 21), (cx, 600), 707
    # 7: the reveal
    img = nebula(((10, 6, 38), (44, 16, 84), (170, 110, 230)), 88).convert("RGBA")
    sig = sigil_layer(310, (255, 205, 92), (180, 160, 255), 23)
    planet(img, OW // 2, 405, 235, [(110, 80, 210), (170, 140, 245), (80, 120, 220), (210, 190, 255)],
           ring_col=(255, 225, 160), shadow=0.18)
    cartographer(img, OW // 2, OH - 190, 1020, face="revealed")
    chrome_text(img, "ASTRAL AGE", OW // 2, 52, 96)
    d = ImageDraw.Draw(img, "RGBA")
    d.text((OW // 2, 176), "THE PILOT BEGINS", font=font(FONT_B, 36),
           fill=(255, 225, 160, 255), anchor="mm", stroke_width=3, stroke_fill=(10, 4, 30, 255))
    return img, sig, (OW // 2, 425), 808


def caption_layer(i, alpha=255):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    band = 168
    grad = np.zeros((band, W, 4), np.uint8)
    for row in range(band):
        grad[row, :, 3] = int(235 * (row / band) ** 1.3)
    lay.paste(Image.fromarray(grad), (0, H - band))
    text = CAPTIONS[i]
    f = font(FONT_B, 56 if len(text) <= 14 else 47)
    ccx = 298  # caption centre, shifted left so the shot chip never touches it
    d.text((ccx, H - 108), text, font=f, fill=(255, 255, 255, alpha), anchor="mm",
           stroke_width=4, stroke_fill=(8, 2, 24, alpha))
    d.line([ccx - 150, H - 66, ccx + 150, H - 66], fill=(255, 205, 92, alpha), width=4)
    # shot chip inside the caption band, right side, clear of title and caption
    d.rounded_rectangle([W - 116, H - 134, W - 18, H - 82], radius=12,
                        fill=(8, 2, 24, int(alpha * 0.85)),
                        outline=(255, 205, 92, alpha), width=3)
    d.text((W - 67, H - 108), f"{i + 1:02d}/08", font=font(FONT_B, 30),
           fill=(255, 225, 160, alpha), anchor="mm")
    for k in range(N_SHOTS):  # progress dots: the 60-second arc at a glance
        x = W // 2 + (k - 3.5) * 34
        y = H - 34
        if k <= i:
            d.ellipse([x - 8, y - 8, x + 8, y + 8], fill=(255, 205, 92, alpha))
        else:
            d.ellipse([x - 6, y - 6, x + 6, y + 6], outline=(200, 200, 220, alpha), width=2)
    return lay


_SIGIL_CACHE = {}
_CAPTION_CACHE = {}


def render_frame(i, t):
    """t: seconds into the shot."""
    base, sig, centre, seed = SCENES[i]
    img = base.copy()
    if sig is not None:
        key = (i, round(t * FPS))
        rot = _SIGIL_CACHE.get(key)
        if rot is None:
            rot = sig.rotate(-t * 14, resample=Image.BICUBIC)
            _SIGIL_CACHE[key] = rot
        img.alpha_composite(rot, (int(centre[0] - rot.width / 2), int(centre[1] - rot.height / 2)))
    # twinkling sparkles
    d = ImageDraw.Draw(img, "RGBA")
    r = random.Random(seed)
    for _ in range(26):
        x, y = r.uniform(30, OW - 30), r.uniform(30, OH * 0.85)
        ph = r.uniform(0, 6.28)
        s = (6 + 9 * r.random()) * (0.55 + 0.45 * math.sin(t * 2.4 + ph))
        if s > 2:
            sparkle(d, x, y, s, (255, 255, 255, 210))
    # slow zoom crop
    zoom = 1.0 + 0.055 * (t / SHOT_S) * (1 if i % 2 == 0 else -0.6)
    cw, ch = int(W / zoom * (OW / W)), int(H / zoom * (OH / H))
    cw, ch = min(cw, OW), min(ch, OH)
    x0 = (OW - cw) // 2
    y0 = int((OH - ch) * (0.42 + 0.1 * (t / SHOT_S)))
    frame = img.crop((x0, y0, x0 + cw, y0 + ch)).resize((W, H), Image.LANCZOS)
    fade = min(1.0, t / 0.6)
    alpha = int(255 * fade)
    ckey = (i, alpha // 32)
    cap = _CAPTION_CACHE.get(ckey)
    if cap is None:
        cap = caption_layer(i, alpha)
        _CAPTION_CACHE[ckey] = cap
    frame.alpha_composite(cap)
    return frame.convert("RGB")


SCENES = []


# ---------------------------------------------------------------------- audio
def make_audio(path, seconds=60.0):
    sr = 44100
    n = int(sr * seconds)
    out = np.zeros(n, np.float32)
    chords = [(110.0, 164.81, 261.63, 329.63, 493.88),      # Am9
              (87.31, 174.61, 261.63, 349.23, 440.0),        # Fmaj9
              (130.81, 196.0, 329.63, 493.88, 587.33),       # Cmaj9
              (98.0, 196.0, 293.66, 392.0, 493.88)]          # G6
    t = np.arange(n) / sr
    for ci, chord in enumerate(chords):
        start = int(ci * 15 * sr)
        seg = np.zeros(int(15 * sr), np.float32)
        tt = np.arange(len(seg)) / sr
        env = np.minimum(tt / 2.5, 1) * np.minimum((15 - tt) / 2.5, 1)
        for f in chord:
            seg += 0.05 * np.sin(2 * np.pi * f * tt) * (1 + 0.3 * np.sin(2 * np.pi * 0.13 * tt))
            seg += 0.015 * np.sin(2 * np.pi * f * 2.003 * tt)
        out[start:start + len(seg)] += seg * env
    penta = [440.0, 523.25, 587.33, 659.25, 783.99, 880.0]
    r = random.Random(42)
    tt_all = t
    for k in range(26):
        f = r.choice(penta)
        start = int(r.uniform(1.5, 57) * sr)
        ln = int(2.2 * sr)
        tt = np.arange(ln) / sr
        bell = 0.10 * np.sin(2 * np.pi * f * tt) * np.exp(-tt * 2.2)
        bell += 0.04 * np.sin(2 * np.pi * f * 2.76 * tt) * np.exp(-tt * 3.5)
        end = min(n, start + ln)
        out[start:end] += bell[:end - start]
    out *= np.minimum(tt_all / 1.5, 1) * np.minimum((seconds - tt_all) / 2.0, 1)
    out = np.clip(out / max(1e-6, np.abs(out).max()) * 0.85, -1, 1)
    pcm = (out * 32767).astype(np.int16)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


# ----------------------------------------------------------------------- main
def kit_sheet(video, out_jpg):
    dur = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", video], text=True).strip()
    d = float(dur)
    for i in range(8):
        ts = (i + 0.5) * d / 8
        subprocess.check_call(
            ["ffmpeg", "-v", "error", "-y", "-ss", f"{ts:.3f}", "-i", video,
             "-frames:v", "1", "-vf",
             "scale=248:441:force_original_aspect_ratio=decrease,"
             "pad=248:441:(ow-iw)/2:(oh-ih)/2:black",
             os.path.join(HERE, f"still-{i}.png")])
    subprocess.check_call(
        ["ffmpeg", "-v", "error", "-y", "-i", os.path.join(HERE, "still-%d.png"),
         "-vf", "tile=4x2:padding=4:color=black", "-frames:v", "1", "-q:v", "3", out_jpg])
    for i in range(8):
        os.remove(os.path.join(HERE, f"still-{i}.png"))


def main():
    global SCENES
    SCENES = [scene(i) for i in range(N_SHOTS)]
    os.makedirs(os.path.join(HERE, "scenes"), exist_ok=True)
    for i in range(N_SHOTS):
        render_frame(i, SHOT_S / 2).save(os.path.join(HERE, "scenes", f"scene-{i}.png"))
    print("hero stills written")
    if "--stills" in sys.argv:
        return
    audio = os.path.join(HERE, "audio.wav")
    make_audio(audio)
    video = os.path.join(HERE, "video.mp4")
    proc = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", audio,
         "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "19", "-preset", "medium",
         "-c:a", "aac", "-b:a", "128k", "-shortest", video],
        stdin=subprocess.PIPE)
    frames = int(SHOT_S * FPS)
    for i in range(N_SHOTS):
        for f in range(frames):
            proc.stdin.write(render_frame(i, f / FPS).tobytes())
        print(f"shot {i + 1}/8 done")
    proc.stdin.close()
    proc.wait()
    if proc.returncode != 0:
        raise SystemExit("ffmpeg failed")
    sheet = os.path.join(HERE, "keyframes.jpg")
    kit_sheet(video, sheet)
    print("video.mp4 and keyframes.jpg written")


if __name__ == "__main__":
    main()
