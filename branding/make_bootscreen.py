#!/usr/bin/env python3
"""HammerDeck boot / shutdown screen, drawn at 4K (3840x2160) as separate layers.

Instead of a video's worth of full-screen frames (which made the boot image huge and
slow to load), the boot screen is a handful of pictures that hammerdeck.script moves
and fades itself: a stone background, the emblem, its neon lines, their glow, the
title, the subtitles, a progress bar and an ember. The emblem is a hammer striking
the anvil, with sparks and pixels flying off the blow and circuit traces in the metal;
its layers keep the anvil's file names (anvil, neon, glow), which the script uses. All of them together are a few MB,
so they all fit in the boot image and are sharp on a 4K screen. Smaller screens get
them scaled down.

    HD_ORBITRON=/path/Orbitron[wght].ttf HD_ROBOTO=/path/Roboto[wdth,wght].ttf \\
        python3 branding/make_bootscreen.py

Fonts are from github.com/google/fonts (ofl/orbitron, ofl/roboto). Needs numpy,
opencv-python-headless and pillow. Writes build_files/branding/plymouth/ and the
positions block in build_files/plymouth/hammerdeck.script. Running it again gives the
same files (fixed random seed).
"""
import os
import re
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "build_files", "branding", "plymouth")
SCRIPT = os.path.join(ROOT, "build_files", "plymouth", "hammerdeck.script")
W, H = 3840, 2160
SS = 2                      # supersampling for the anvil's edges
RED = np.array([255, 38, 38], np.float32)
CORE = np.array([255, 214, 210], np.float32)
rng = np.random.default_rng(7)


def font(env, size, weight):
    path = os.environ.get(env)
    if not path or not os.path.exists(path):
        sys.exit(f"Set {env} to the font file (see the docstring).")
    f = ImageFont.truetype(path, size)
    try:
        axes = f.get_variation_axes()
        f.set_variation_by_axes([weight if a.get("name", b"") in (b"Weight", "Weight") else
                                 a["default"] for a in axes])
    except OSError:
        pass
    return f


def bez(p0, c, p1, n=24):
    t = np.linspace(0, 1, n)[:, None]
    return ((1 - t) ** 2 * np.array(p0) + 2 * (1 - t) * t * np.array(c) + t ** 2 * np.array(p1)).tolist()


def save(img, name):
    path = os.path.join(OUT, name)
    img.save(path, optimize=True)
    return path


def crop(rgba):
    """Trim an RGBA array to its visible part; returns (image, x, y)."""
    a = rgba[..., 3]
    ys, xs = np.nonzero(a > 1)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    return Image.fromarray(rgba[y0:y1, x0:x1]), int(x0), int(y0)


def light(intensity, color):
    """Additive light (0..1 intensity) -> premultiplied-looking RGBA."""
    i = np.clip(intensity, 0, 1)
    rgb = color[None, None, :] * np.ones_like(i)[..., None]
    return np.dstack([rgb, i * 255]).astype(np.uint8)


# ---------------------------------------------------------------- background
def background():
    """Dark cracked stone with a faint red glow behind the anvil. Drawn at 1920x1080:
    it has no sharp detail, so the script scales it up (keeps the boot image small)."""
    w, h = 1920, 1080
    stone = np.zeros((h, w), np.float32)
    for s, amp in ((6, 0.5), (24, 0.3), (96, 0.15), (384, 0.08)):
        n = rng.random((h * s // w + 2, s + 2)).astype(np.float32)
        stone += amp * cv2.resize(n, (w, h), interpolation=cv2.INTER_CUBIC)
    stone = (stone - stone.min()) / (stone.max() - stone.min())
    base = 11 + 14 * stone
    cracks = np.zeros((h, w), np.float32)
    for _ in range(150):
        x, y = rng.random() * w, rng.random() * h
        ang = rng.random() * 2 * np.pi
        pts = []
        for _ in range(int(8 + rng.random() * 22)):
            pts.append((x, y))
            ang += rng.normal(0, 0.5)
            x += np.cos(ang) * 7
            y += np.sin(ang) * 7
        cv2.polylines(cracks, [np.int32(pts)], False, 1.0, 1, cv2.LINE_AA)
    lit = np.roll(cracks, (1, 1), (0, 1))
    base = base - 9 * cracks + 7 * np.clip(lit - cracks, 0, 1)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    glow = np.exp(-(((xx - w / 2) / (w * 0.30)) ** 2 + ((yy - h * 0.40) / (h * 0.36)) ** 2))
    vign = 1 - 0.55 * np.clip(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2, 0, 1.6) / 1.6
    rgb = np.dstack([base, base * 0.96, base * 1.04]) * vign[..., None]
    rgb += glow[..., None] * np.array([46, 4, 6], np.float32)
    for _ in range(70):                     # still embers on the stone
        x, y, r = rng.random() * w, rng.random() * h, 0.6 + rng.random() * 1.2
        b = rng.random() * 0.8 + 0.2
        cv2.circle(rgb, (int(x), int(y)), int(np.ceil(r)), (200 * b, 50 * b, 20 * b), -1, cv2.LINE_AA)
    rgb = cv2.GaussianBlur(rgb, (0, 0), 0.6)
    return Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8))


# ---------------------------------------------------------------- emblem
# The HammerDeck emblem: a hammer striking an anvil, sparks flying from the blow, and
# neon circuit traces running through the metal (a chip on the anvil's waist, a data
# line down the handle, pixel sparks). Drawn in its own design units (the anvil's face
# is y=600, its feet y=1372); place() scales and centres it on the 4K screen.
S_EMB = 0.80                # design units -> screen pixels
BOTTOM = 1262               # the emblem's feet on the 4K screen (the title is below)
STRIKE = (1790, 600)        # where the hammer meets the anvil's face
ANG = np.radians(24)        # the handle rises up-left at this angle
U = np.array([-np.cos(ANG), -np.sin(ANG)])     # along the handle, away from the head
V = np.array([-U[1], U[0]]) * -1               # along the head, towards its striking face
if V[1] < 0:
    V = -V


def place(pts):
    p = np.asarray(pts, np.float32)
    return np.stack([W / 2 + (p[:, 0] - 1930) * S_EMB, BOTTOM + (p[:, 1] - 1372) * S_EMB], 1)


def anvil_outline():
    p = [(1330, 600), (2330, 600)]
    p += bez((2330, 600), (2560, 598), (2770, 650))[1:]          # horn, top edge
    p += bez((2770, 650), (2230, 760), (2100, 1040), 40)[1:]     # horn underside, sweeping into the waist
    p += [(2100, 1140)]
    p += bez((2100, 1140), (2130, 1272), (2340, 1300))[1:]       # right foot
    p += [(2340, 1372), (2015, 1372), (1985, 1305), (1855, 1305), (1825, 1372), (1500, 1372), (1500, 1300)]
    p += bez((1500, 1300), (1710, 1272), (1740, 1140))[1:]       # left foot
    p += [(1740, 1040)]
    p += bez((1740, 1040), (1720, 860), (1480, 840))[1:]         # under the face, left
    p += [(1330, 840)]
    return p


HEAD_L, HEAD_T = 520, 290   # hammer head: length (along V) and thickness (along U)
HANDLE = 860                # handle length from the head's middle


def _head_shape():
    t, k = HEAD_T / 2, 34   # k: chamfer
    f = t + 26               # the face end flares a little
    return [(0, -t + k), (k, -t), (HEAD_L - 120, -t), (HEAD_L - 70, -f), (HEAD_L - k, -f),
            (HEAD_L, -f + k), (HEAD_L, f - k), (HEAD_L - k, f), (HEAD_L - 70, f), (HEAD_L - 120, t),
            (k, t), (0, t - k)]


def _head_origin():
    """Where the head's top end sits, so that the head's lowest corner just touches the
    anvil's face at STRIKE (the head is tilted, so its face meets the anvil on one
    corner; placing the face's middle there made that corner sink into the anvil)."""
    c = np.array(STRIKE, np.float32) - V * HEAD_L
    low = max((c + V * a + U * b for a, b in _head_shape()), key=lambda q: q[1])
    return c + (np.array(STRIKE, np.float32) - low)


HEAD_O = _head_origin()


def head_point(a, b):
    """a: 0 = top end .. HEAD_L = striking face; b: across the head, + towards the handle."""
    return tuple(HEAD_O + V * a + U * b)


def head_outline():
    return [head_point(a, b) for a, b in _head_shape()]


def handle_outline():
    mid = HEAD_L / 2
    c = np.array(head_point(mid, 0))
    n = V                                       # across the handle
    w0, w1 = 40, 34
    end = c + U * HANDLE
    p = [c + U * (HEAD_T / 2 - 10) + n * w0]
    p += [end + n * w1 - U * 30]
    p += [end + n * w1 * np.cos(a) + U * w1 * np.sin(a) - U * 30 for a in np.linspace(0, np.pi, 12)[1:-1]]
    p += [end - n * w1 - U * 30, c + U * (HEAD_T / 2 - 10) - n * w0]
    return [tuple(q) for q in p]


def fill(pts, ss=SS):
    m = np.zeros((H * ss, W * ss), np.uint8)
    cv2.fillPoly(m, [np.int32(place(pts) * ss)], 255, cv2.LINE_AA)
    return cv2.resize(m, (W, H), interpolation=cv2.INTER_AREA).astype(np.float32) / 255


def metal(mask, top, bot, lit_top=True, base=70, drop=46):
    yy = np.mgrid[0:H, 0:W][0].astype(np.float32)
    t = np.clip((yy - top) / max(bot - top, 1), 0, 1)
    shade = base - drop * t
    streak = cv2.resize(rng.random((H, 40)).astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR)
    shade += 7 * (streak - 0.5)
    if lit_top:
        shade[(yy >= top) & (yy < top + 34 * S_EMB)] += 34       # lit top face
    hi = np.clip(mask - np.roll(mask, (8, 8), (0, 1)), 0, 1)       # light from top-left
    lo = np.clip(mask - np.roll(mask, (-8, -8), (0, 1)), 0, 1)
    return shade + 60 * cv2.GaussianBlur(hi, (0, 0), 2) - 25 * cv2.GaussianBlur(lo, (0, 0), 2)


def sparks():
    """Streaks and square 'pixel' sparks bursting from the blow, both ways along the face."""
    r = np.random.default_rng(11)
    lines = np.zeros((H, W), np.float32)
    px = np.zeros((H, W), np.float32)
    sx, sy = place([STRIKE])[0]
    for side, n in ((1, 15), (-1, 11)):
        for _ in range(n):
            a = np.radians(r.uniform(8, 62))
            d = np.array([np.cos(a) * side, -np.sin(a)])
            r0 = r.uniform(40, 120)
            ln = r.uniform(140, 520) * (0.6 if side < 0 else 1.0)
            pts = []
            for s in np.linspace(0, 1, 16):                         # arcs dropping a little
                q = np.array([sx, sy]) + d * (r0 + ln * s)
                q[1] += 120 * (s * ln / 520) ** 2
                pts.append(q)
            th = int(r.choice([4, 5, 6]))
            cv2.polylines(lines, [np.int32(pts[: r.integers(6, 16)])], False, 1.0, th, cv2.LINE_AA)
            end = pts[-1] + d * r.uniform(30, 140)
            sz = int(r.uniform(9, 22))
            x, y = int(end[0]), int(end[1])
            cv2.rectangle(px, (x - sz // 2, y - sz // 2), (x + sz // 2, y + sz // 2), 1.0, -1)
    for _ in range(26):                                             # loose pixels further out
        side = 1 if r.random() < 0.6 else -1
        a = np.radians(r.uniform(5, 70))
        dist = r.uniform(200, 820) * (0.7 if side < 0 else 1.0)
        x = int(sx + np.cos(a) * side * dist)
        y = int(sy - np.sin(a) * dist + 140 * (dist / 820) ** 2)
        sz = int(r.uniform(5, 15))
        cv2.rectangle(px, (x - sz // 2, y - sz // 2), (x + sz // 2, y + sz // 2), r.uniform(0.5, 1.0), -1)
    # the flash where the blow lands
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    flash = np.exp(-(((xx - sx) / 95) ** 2 + ((yy - sy) / 34) ** 2))
    return lines, px, flash


def anvil_layers():
    """The emblem's gunmetal body, its neon (traces and sparks) and the wide glow.
    (Named after the anvil for the layers' file names, which the boot script uses.)"""
    a_mask = fill(anvil_outline())
    h_mask = fill(head_outline())
    g_mask = fill(handle_outline())
    pa = place(anvil_outline())
    body_a = metal(a_mask, pa[:, 1].min(), pa[:, 1].max())
    ph = place(head_outline())
    body_h = metal(h_mask, ph[:, 1].min(), ph[:, 1].max(), lit_top=False, base=78, drop=40)
    pg = place(handle_outline())
    body_g = metal(g_mask, pg[:, 1].min(), pg[:, 1].max(), lit_top=False, base=44, drop=20)
    hm = np.clip(h_mask + g_mask, 0, 1)
    shade = body_a * (1 - hm) + (body_h * h_mask + body_g * g_mask * (1 - h_mask))
    mask = np.clip(a_mask + hm, 0, 1)
    body = np.dstack([shade * 1.0, shade * 1.02, shade * 1.1, mask * 255])

    # neon tubes, kept off the metal's edges
    tubes = np.zeros((H, W), np.float32)

    def inset(m, px):
        e = cv2.erode((m > 0.5).astype(np.uint8), np.ones((px, px), np.uint8))
        cs, _ = cv2.findContours(e, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        cv2.polylines(tubes, cs, True, 1.0, 8, cv2.LINE_AA)

    def trace(pts, nodes=True, th=7):
        q = np.int32(place(pts))
        cv2.polylines(tubes, [q], False, 1.0, th, cv2.LINE_AA)
        if nodes:
            for e in (q[0], q[-1]):
                cv2.circle(tubes, tuple(int(v) for v in e), 12, 1.0, 6, cv2.LINE_AA)

    inset(a_mask, 39)
    inset(h_mask, 37)
    # anvil: traces across the face and horn, into a chip on the waist, out to the feet
    trace([(1420, 715), (1700, 715), (1750, 770), (2180, 770)])
    trace([(1600, 662), (2150, 662), (2195, 712), (2430, 712)])
    cx, cy, cs_ = 1920, 1080, 62
    cv2.rectangle(tubes, tuple(np.int32(place([(cx - cs_, cy - cs_)])[0])),
                  tuple(np.int32(place([(cx + cs_, cy + cs_)])[0])), 1.0, 7, cv2.LINE_AA)
    cv2.rectangle(tubes, tuple(np.int32(place([(cx - 22, cy - 22)])[0])),
                  tuple(np.int32(place([(cx + 22, cy + 22)])[0])), 1.0, -1, cv2.LINE_AA)
    for o in (-34, 0, 34):                                          # the chip's pins
        trace([(cx + o, cy - cs_), (cx + o, cy - cs_ - 26)], nodes=False, th=6)
        trace([(cx - cs_, cy + o), (cx - cs_ - 26, cy + o)], nodes=False, th=6)
        trace([(cx + cs_, cy + o), (cx + cs_ + 26, cy + o)], nodes=False, th=6)
    trace([(cx - 30, cy + cs_), (cx - 30, 1240), (1850, 1282)])
    trace([(cx + 30, cy + cs_), (cx + 30, 1240), (1990, 1282)])
    trace([(1560, 1335), (1780, 1335)], nodes=False)
    trace([(2060, 1335), (2280, 1335)], nodes=False)
    # hammer head: a trace along it and a node row by the face
    trace([head_point(80, -55), head_point(250, -55), head_point(300, -10), head_point(400, -10)])
    trace([head_point(80, 50), head_point(210, 50), head_point(250, 90)])
    for b in (-70, 0, 70):                                          # a row of pads by the face
        q = np.int32(place([head_point(HEAD_L - 75, b)])[0])
        cv2.circle(tubes, tuple(int(v) for v in q), 10, 1.0, -1, cv2.LINE_AA)
    # handle: a data line down its middle with nodes, and grip rings near the end
    mid = np.array(head_point(HEAD_L / 2, 0))
    a0, a1 = mid + U * (HEAD_T / 2 + 40), mid + U * (HANDLE - 300)
    trace([tuple(a0), tuple(a1)], nodes=False, th=6)
    for s in np.linspace(0, 1, 4):
        q = np.int32(place([tuple(a0 + (a1 - a0) * s)])[0])
        cv2.circle(tubes, tuple(int(v) for v in q), 9, 1.0, -1, cv2.LINE_AA)
    for k in range(5):
        c = mid + U * (HANDLE - 250 + k * 46)
        trace([tuple(c + V * 30), tuple(c - V * 30)], nodes=False, th=8)
    tubes *= (mask > 0.5)

    streaks, px, flash = sparks()
    spark = np.clip(streaks + px, 0, 1) * (1 - mask)              # the sparks fly behind the metal
    core = cv2.GaussianBlur(tubes, (0, 0), 1.2)
    halo = cv2.GaussianBlur(tubes, (0, 0), 9) * 1.6
    s_core = cv2.GaussianBlur(spark, (0, 0), 1.0)
    s_halo = cv2.GaussianBlur(spark, (0, 0), 7) * 1.5
    SPARK = np.array([255, 92, 40], np.float32)
    HOT = np.array([255, 236, 200], np.float32)
    num = (core[..., None] * CORE + halo[..., None] * RED + s_core[..., None] * HOT
           + s_halo[..., None] * SPARK + flash[..., None] * HOT)
    den = core + halo + s_core + s_halo + flash
    neon = np.zeros((H, W, 4), np.float32)
    neon[..., :3] = num / np.maximum(den, 1e-4)[..., None]
    neon[..., 3] = np.clip(den, 0, 1) * 255
    wide = (cv2.GaussianBlur(tubes, (0, 0), 70) * 9 + cv2.GaussianBlur(mask, (0, 0), 120) * 0.25
            + cv2.GaussianBlur(spark, (0, 0), 50) * 5 + cv2.GaussianBlur(flash, (0, 0), 60) * 2.5)
    glow = light(np.clip(wide * 0.8, 0, 0.6), RED)
    return (np.clip(body, 0, 255).astype(np.uint8), neon.astype(np.uint8), glow)


# ---------------------------------------------------------------- text
def spaced(draw, xy, text, f, track, **kw):
    x, y = xy
    for ch in text:
        draw.text((x, y), ch, font=f, **kw)
        x += draw.textlength(ch, font=f) + track
    return x


def text_width(text, f, track):
    d = ImageDraw.Draw(Image.new("L", (1, 1)))
    return sum(d.textlength(ch, font=f) for ch in text) + track * (len(text) - 1)


def neon_title(text, cy):
    f = font("HD_ORBITRON", 200, 800)
    track = 14
    m = Image.new("L", (W, H))
    x0 = (W - text_width(text, f, track)) / 2
    spaced(ImageDraw.Draw(m), (x0, cy), text, f, track, fill=255, anchor="lm")
    fill = np.asarray(m, np.float32) / 255
    tube = np.clip(fill - cv2.erode(fill, np.ones((11, 11), np.uint8)), 0, 1)
    core = cv2.GaussianBlur(tube, (0, 0), 1.0)
    halo = cv2.GaussianBlur(tube, (0, 0), 10) * 1.7 + cv2.GaussianBlur(tube, (0, 0), 40) * 1.2
    a = np.clip(core + halo + fill * 0.22, 0, 1)
    col = (core[..., None] * CORE + (halo + fill * 0.22)[..., None] * RED * 0.8) \
        / np.maximum(core + halo + fill * 0.22, 1e-4)[..., None]
    return crop(np.dstack([col, a * 255]).astype(np.uint8))


def subtitle(text, cy):
    f = font("HD_ROBOTO", 74, 500)
    track = 9
    img = Image.new("RGBA", (W, H))
    x0 = (W - text_width(text, f, track)) / 2
    spaced(ImageDraw.Draw(img), (x0, cy), text, f, track, fill=(214, 214, 220, 255), anchor="lm")
    return crop(np.asarray(img))


def dot():
    f = font("HD_ROBOTO", 74, 500)
    img = Image.new("RGBA", (40, 120))
    ImageDraw.Draw(img).text((20, 60), ".", font=f, fill=(214, 214, 220, 255), anchor="mm")
    return crop(np.asarray(img))[0]


# ---------------------------------------------------------------- small sprites
def blob(size, sigma, color, k=1.0):
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32) - (size - 1) / 2
    i = np.exp(-(xx ** 2 + yy ** 2) / (2 * sigma ** 2)) * k
    core = np.exp(-(xx ** 2 + yy ** 2) / (2 * (sigma / 3) ** 2))
    col = (core[..., None] * np.array([255, 230, 180]) + i[..., None] * color) / np.maximum(core + i, 1e-4)[..., None]
    return Image.fromarray(np.dstack([col, np.clip(i + core, 0, 1) * 255]).astype(np.uint8))


def bar(width):
    img = Image.new("RGBA", (width + 40, 40))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((20, 17, width + 20, 23), 3, fill=(120, 16, 20, 255))
    return img


# ---------------------------------------------------------------- compact layout
# The boot screen is compact: a small emblem and lettering in the middle of a black
# screen (no stone, no embers), lit by a streak of light and a flash where the
# hammer strikes. Everything is drawn full size above and shrunk here, so lines and
# glows keep their look.
K_EMB = 0.40                # emblem size on the boot screen, from its full size
EMB_C = (1920, 709)         # the emblem's middle at full size (4K design pixels)
EMB_AT = (1920, 930)        # ...and where it goes on the boot screen


def shrink(rgba, k):
    h, w = rgba.shape[:2]
    return cv2.resize(rgba, (max(1, round(w * k)), max(1, round(h * k))), interpolation=cv2.INTER_AREA)


def compact(rgba):
    """Crop a full-screen emblem layer and shrink it into the compact layout."""
    img, x, y = crop(rgba)
    small = shrink(np.asarray(img), K_EMB)
    nx = EMB_AT[0] + (x - EMB_C[0]) * K_EMB
    ny = EMB_AT[1] + (y - EMB_C[1]) * K_EMB
    return Image.fromarray(small), int(round(nx)), int(round(ny))


def centred(img, k, cy):
    """Shrink a picture by k and centre it on the screen at height cy."""
    small = Image.fromarray(shrink(np.asarray(img), k))
    return small, (W - small.width) // 2, int(cy - small.height / 2)


def strike_point():
    x, y = place([STRIKE])[0]
    return EMB_AT[0] + (x - EMB_C[0]) * K_EMB, EMB_AT[1] + (y - EMB_C[1]) * K_EMB


def streak(width=2400, height=160):
    """A horizontal streak of light: white-hot core, red halo, fading to both ends."""
    yy, xx = np.mgrid[0:height, 0:width].astype(np.float32)
    u = (xx - width / 2) / (width / 2)
    v = yy - height / 2
    along = np.exp(-(u / 0.45) ** 2)
    core = np.exp(-(v / 2.2) ** 2) * along
    halo = np.exp(-(v / 18) ** 2) * along * 0.9 + np.exp(-(v / 55) ** 2) * np.exp(-(u / 0.25) ** 2) * 0.5
    a = np.clip(core + halo, 0, 1)
    col = (core[..., None] * np.array([255, 246, 236]) + halo[..., None] * RED) / np.maximum(core + halo, 1e-4)[..., None]
    return Image.fromarray(np.dstack([col, a * 255]).astype(np.uint8))


def black():
    return Image.new("RGB", (64, 36), (0, 0, 0))


def main():
    os.makedirs(OUT, exist_ok=True)
    for f in os.listdir(OUT):
        if f.startswith("frame-") or f in ("bg.png", "anvil.png", "neon.png", "glow.png", "ember.png"):
            os.remove(os.path.join(OUT, f))
    pos = {}

    save(black(), "bg.png")
    body, neon, glow = anvil_layers()
    for name, arr in (("anvil", body), ("neon", neon), ("glow", glow)):
        img, x, y = compact(arr)
        save(img, f"{name}.png")
        pos[name] = (x, y)
    bottom = EMB_AT[1] + (BOTTOM - EMB_C[1]) * K_EMB
    title, _, _ = neon_title("HAMMERDECK OS", 1410)
    for name, (img, x, y) in (("title", centred(title, 0.42, bottom + 95)),
                              ("sub-boot", centred(subtitle("SYSTEM INITIALIZING", 1590)[0], 0.55, bottom + 240)),
                              ("sub-off", centred(subtitle("SHUTTING DOWN", 1590)[0], 0.55, bottom + 240))):
        save(img, f"{name}.png")
        pos[name] = (x, y)
    d = dot()
    save(Image.fromarray(shrink(np.asarray(d), 0.55)), "dot.png")
    bw = 560
    save(bar(bw), "bar.png")
    pos["bar"] = ((W - bw) // 2 - 20, int(bottom + 320))
    sx, sy = strike_point()
    st = streak()
    save(st, "streak.png")
    pos["streak"] = (int(sx - st.width / 2), int(sy - st.height / 2))
    fl = blob(420, 60, np.array([255, 70, 40]), 1.0)
    save(fl, "flash.png")
    pos["flash"] = (int(sx - fl.width / 2), int(sy - fl.height / 2))
    save(blob(40, 6, np.array([255, 60, 40]), 1.0), "spark.png")

    # write the positions into the script (between the LAYOUT markers)
    lines = ["# BEGIN LAYOUT (written by branding/make_bootscreen.py; 3840x2160 design pixels)"]
    for k, (x, y) in pos.items():
        lines.append(f'L_{k.replace("-", "_")}_x = {x}; L_{k.replace("-", "_")}_y = {y};')
    lines.append(f"L_bar_w = {bw};")
    lines.append("# END LAYOUT")
    s = open(SCRIPT).read()
    s = re.sub(r"# BEGIN LAYOUT.*?# END LAYOUT", "\n".join(lines), s, flags=re.S)
    open(SCRIPT, "w").write(s)

    total = sum(os.path.getsize(os.path.join(OUT, f)) for f in os.listdir(OUT))
    print("\n".join(lines))
    print(f"boot screen pictures: {total / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
