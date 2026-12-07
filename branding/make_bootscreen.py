#!/usr/bin/env python3
"""HammerDeck boot / shutdown screen, drawn at 4K (3840x2160) as separate layers.

Instead of a video's worth of full-screen frames (which made the boot image huge and
slow to load), the boot screen is a handful of pictures that hammerdeck.script moves
and fades itself: a stone background, the anvil, its neon lines, their glow, the
title, the subtitles, a progress bar and an ember. All of them together are a few MB,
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


# ---------------------------------------------------------------- anvil
DX, DY = -125, -120         # the outline below is drawn off-centre; this centres it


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
    return [(x + DX, y + DY) for x, y in p]


def anvil_layers():
    m = np.zeros((H * SS, W * SS), np.uint8)
    cv2.fillPoly(m, [np.int32(np.array(anvil_outline()) * SS)], 255, cv2.LINE_AA)
    mask = cv2.resize(m, (W, H), interpolation=cv2.INTER_AREA).astype(np.float32) / 255

    # gunmetal body: vertical gradient, brushed streaks, bevelled edges
    yy = np.mgrid[0:H, 0:W][0].astype(np.float32)
    top, bot = 600 + DY, 1372 + DY
    t = np.clip((yy - top) / (bot - top), 0, 1)
    shade = 70 - 46 * t
    streak = cv2.resize(rng.random((H, 40)).astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR)
    shade += 7 * (streak - 0.5)
    shade[(yy >= top) & (yy < top + 34)] += 34                     # lit top face
    hi = np.clip(mask - np.roll(mask, (10, 10), (0, 1)), 0, 1)     # light from top-left
    lo = np.clip(mask - np.roll(mask, (-10, -10), (0, 1)), 0, 1)
    shade += 60 * cv2.GaussianBlur(hi, (0, 0), 2) - 25 * cv2.GaussianBlur(lo, (0, 0), 2)
    body = np.dstack([shade * 1.0, shade * 1.02, shade * 1.1, mask * 255])

    # neon tubes: an inset outline and circuit traces, kept off the body's edges
    inset = cv2.erode((mask > 0.5).astype(np.uint8), np.ones((47, 47), np.uint8))
    tubes = np.zeros((H, W), np.float32)
    cs, _ = cv2.findContours(inset, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    cv2.polylines(tubes, cs, True, 1.0, 9, cv2.LINE_AA)

    def trace(pts, nodes=True):
        q = np.int32([(x + DX, y + DY) for x, y in pts])
        cv2.polylines(tubes, [q], False, 1.0, 8, cv2.LINE_AA)
        if nodes:
            for e in (q[0], q[-1]):
                cv2.circle(tubes, tuple(int(v) for v in e), 15, 1.0, 7, cv2.LINE_AA)

    trace([(1420, 715), (1700, 715), (1750, 770), (2180, 770)])
    trace([(1600, 662), (2150, 662), (2195, 712), (2430, 712)])
    trace([(1880, 905), (1880, 1240), (1840, 1280)])
    trace([(1960, 905), (1960, 1240), (2000, 1280)])
    trace([(1560, 1335), (1780, 1335)], nodes=False)
    trace([(2060, 1335), (2280, 1335)], nodes=False)
    tubes *= (mask > 0.5)

    core = cv2.GaussianBlur(tubes, (0, 0), 1.2)
    halo = cv2.GaussianBlur(tubes, (0, 0), 9) * 1.6
    neon = np.zeros((H, W, 4), np.float32)
    a = np.clip(core + halo, 0, 1)
    col = (core[..., None] * CORE + halo[..., None] * RED) / np.maximum(core + halo, 1e-4)[..., None]
    neon[..., :3] = col
    neon[..., 3] = a * 255
    wide = cv2.GaussianBlur(tubes, (0, 0), 70) * 9 + cv2.GaussianBlur(mask, (0, 0), 120) * 0.25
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


def main():
    os.makedirs(OUT, exist_ok=True)
    for f in os.listdir(OUT):
        if f.startswith("frame-") or f in ("bg.png", "anvil.png", "neon.png", "glow.png"):
            os.remove(os.path.join(OUT, f))
    pos = {}

    save(background(), "bg.png")
    body, neon, glow = anvil_layers()
    for name, arr in (("anvil", body), ("neon", neon), ("glow", glow)):
        img, x, y = crop(arr)
        save(img, f"{name}.png")
        pos[name] = (x, y)
    for name, img_xy in (("title", neon_title("HAMMERDECK OS", 1410)),
                         ("sub-boot", subtitle("SYSTEM INITIALIZING", 1590)),
                         ("sub-off", subtitle("SHUTTING DOWN", 1590))):
        img, x, y = img_xy
        save(img, f"{name}.png")
        pos[name] = (x, y)
    d = dot()
    save(d, "dot.png")
    bw = 1000
    save(bar(bw), "bar.png")
    pos["bar"] = ((W - bw) // 2 - 20, 1700)
    save(blob(64, 9, np.array([255, 60, 40]), 1.0), "spark.png")
    save(blob(28, 4, np.array([255, 90, 30]), 1.0), "ember.png")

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
