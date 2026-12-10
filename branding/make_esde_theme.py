#!/usr/bin/env python3
"""
Artwork and sounds for the HammerDeck ES-DE theme (Retro Mode's game menu), made from
the boot screen's own layers (build_files/branding/plymouth/*.png) so the menu looks
like the boot screen: dark stone, red neon, the anvil and the HAMMERDECK title.

Writes into system_files/usr/share/hammerdeck/es-de/hammerdeck-es-de/:
  images/background.png        true black (OLED: those pixels stay off)
  images/overlay-system.png    neon band behind the system carousel
  images/overlay-list.png      neon panels for the list layout
  images/overlay-grid.png      neon panels for the cover grid layout
  images/grid-selector.png     neon frame around the picked cover
  images/header.png            anvil + HAMMERDECK (top left, and HammerDeck's own logo)
  images/anvil.png             the neon anvil on its own (HammerDeck's system picture)
  images/logo-*.png            neon lettering for the Steam and PC Games systems
  sounds/*.wav                 short neon clicks and buzzes for moving around
and system_files/usr/share/hammerdeck/es-de/splash.svg, ES-DE's start-up screen.

The theme's XML files are written by hand and live next to the images.
Needs numpy, Pillow and opencv-python, and the Exo 2 font the theme uses (it comes
with ES-DE's Slate theme, or from Google Fonts). Run from anywhere:
    HD_EXO2=/path/Exo2-BoldCondensed.otf python3 branding/make_esde_theme.py
"""
import base64
import io
import math
import os
import re
import wave

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LAYERS = os.path.join(ROOT, "build_files", "branding", "plymouth")
SCRIPT = os.path.join(ROOT, "build_files", "plymouth", "hammerdeck.script")
THEME = os.path.join(ROOT, "system_files", "usr", "share", "hammerdeck", "es-de", "hammerdeck-es-de")

W, H = 2560, 1440                 # overlays: sharp on 1080p and 1440p, fine on 4K
RED = np.array([255, 38, 38], np.float32) / 255
CORE = np.array([255, 214, 210], np.float32) / 255
FILL = np.array([0, 0, 0], np.float32)   # panel fills: true black (OLED)
SR = 44100


# ---------------------------------------------------------------- compositing
def load(name):
    return np.asarray(Image.open(os.path.join(LAYERS, name)).convert("RGBA"), np.float32) / 255


def over(dst, src, x=0, y=0, op=1.0):
    """Straight-alpha "over" of src onto dst (both float RGBA), src's corner at x, y."""
    h, w = src.shape[:2]
    x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, dst.shape[1]), min(y + h, dst.shape[0])
    if x0 >= x1 or y0 >= y1:
        return
    s = src[y0 - y:y1 - y, x0 - x:x1 - x]
    d = dst[y0:y1, x0:x1]
    sa = s[..., 3:4] * op
    da = d[..., 3:4]
    oa = sa + da * (1 - sa)
    oc = (s[..., :3] * sa + d[..., :3] * da * (1 - sa)) / np.maximum(oa, 1e-6)
    d[..., :3] = oc
    d[..., 3:4] = oa


def paint(dst, alpha, color):
    """Lay a flat colour over dst with the given 0..1 alpha mask."""
    src = np.dstack([np.ones(alpha.shape + (3,), np.float32) * color, np.clip(alpha, 0, 1)])
    over(dst, src)


def trim(rgba, pad=0):
    ys, xs = np.nonzero(rgba[..., 3] > 0.01)
    y0, y1 = max(ys.min() - pad, 0), min(ys.max() + 1 + pad, rgba.shape[0])
    x0, x1 = max(xs.min() - pad, 0), min(xs.max() + 1 + pad, rgba.shape[1])
    return rgba[y0:y1, x0:x1]


def resize(rgba, h):
    w = round(rgba.shape[1] * h / rgba.shape[0])
    # premultiply so edges don't pick up dark fringes
    pm = rgba.copy()
    pm[..., :3] *= pm[..., 3:4]
    pm = cv2.resize(pm, (w, h), interpolation=cv2.INTER_AREA)
    pm[..., :3] /= np.maximum(pm[..., 3:4], 1e-6)
    return np.clip(pm, 0, 1)


def save(rgba, rel):
    path = os.path.join(THEME, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    Image.fromarray((np.clip(rgba, 0, 1) * 255 + 0.5).astype(np.uint8)).save(path, optimize=True)
    print(f"{rel}: {rgba.shape[1]}x{rgba.shape[0]}, {os.path.getsize(path) / 1e3:.0f} kB")


def blank(w=W, h=H):
    return np.zeros((h, w, 4), np.float32)


# ---------------------------------------------------------------- neon
def tubes_to_neon(dst, tubes, glow=1.0):
    """Turn a 0..1 tube mask into lit neon (red halo, pale core) on dst."""
    s = W / 2560
    halo = cv2.GaussianBlur(tubes, (0, 0), 7 * s) * 1.5 * glow
    wide = cv2.GaussianBlur(tubes, (0, 0), 26 * s) * 0.9 * glow
    core = cv2.GaussianBlur(tubes, (0, 0), 0.8 * s)
    paint(dst, np.clip(wide, 0, 0.45), RED)
    paint(dst, np.clip(halo, 0, 1), RED)
    paint(dst, np.clip(core, 0, 1), CORE)


def chamfer_poly(x0, y0, x1, y1, c):
    return np.int32([(x0 + c, y0), (x1, y0), (x1, y1 - c), (x1 - c, y1), (x0, y1), (x0, y0 + c)])


def panel(dst, box, c=28, fill=0.74, nodes=True):
    """A dark see-through panel with cut corners and a neon edge; box is in 0..1 units."""
    x0, y0, x1, y1 = box[0] * W, box[1] * H, box[2] * W, box[3] * H
    poly = chamfer_poly(x0, y0, x1, y1, c * W / 2560)
    m = np.zeros((H, W), np.float32)
    cv2.fillPoly(m, [poly], 1.0, cv2.LINE_AA)
    paint(dst, m * fill, FILL)
    t = np.zeros((H, W), np.float32)
    cv2.polylines(t, [poly], True, 1.0, max(2, round(3 * W / 2560)), cv2.LINE_AA)
    if nodes:  # little circuit pads on the cut corners, like the anvil's traces
        r = round(7 * W / 2560)
        for px, py in ((x0 + c * W / 2560, y0), (x1 - c * W / 2560, y1)):
            cv2.circle(t, (int(px), int(py)), r, 1.0, max(2, round(3 * W / 2560)), cv2.LINE_AA)
    tubes_to_neon(dst, t, 0.8)


def hline(dst, y, x0, x1, fade=0.18):
    """A horizontal neon tube that fades out towards both ends."""
    t = np.zeros((H, W), np.float32)
    cv2.line(t, (int(x0 * W), int(y * H)), (int(x1 * W), int(y * H)), 1.0, max(2, round(3 * W / 2560)), cv2.LINE_AA)
    xs = np.linspace(0, 1, W)
    span = np.clip((xs - x0) / (x1 - x0), 0, 1)
    edge = np.clip(np.minimum(span, 1 - span) / fade, 0, 1)
    tubes_to_neon(dst, t * edge[None, :], 0.9)


# ---------------------------------------------------------------- pictures
def layout():
    s = open(SCRIPT).read()
    return {k: int(v) for k, v in re.findall(r"L_(\w+?) = (-?\d+);", s)}


def anvil_group(L):
    """Glow, gunmetal anvil and neon traces, as on the boot screen, trimmed."""
    glow, anvil, neon = load("glow.png"), load("anvil.png"), load("neon.png")
    gx, gy = L["glow_x"], L["glow_y"]
    c = blank(glow.shape[1], glow.shape[0])
    over(c, glow, 0, 0, 0.8)
    over(c, anvil, L["anvil_x"] - gx, L["anvil_y"] - gy)
    over(c, neon, L["neon_x"] - gx, L["neon_y"] - gy)
    return trim(c)


def header(L):
    """Anvil and the HAMMERDECK title side by side, for the top-left corner."""
    a = resize(anvil_group(L), 300)
    t = resize(trim(load("title.png")), 112)
    gap = -20                                  # the anvil's glow can tuck under the title
    w = a.shape[1] + gap + t.shape[1]
    c = blank(w, a.shape[0])
    over(c, a, 0, 0)
    over(c, t, a.shape[1] + gap, (a.shape[0] - t.shape[0]) // 2 + 6)
    return trim(c)


def grid_selector():
    """Neon frame for the picked cover: 2:3, like Steam's and most box art."""
    w, h = 400, 600
    pad = 40
    c = blank(w + 2 * pad, h + 2 * pad)
    t = np.zeros(c.shape[:2], np.float32)
    poly = chamfer_poly(pad, pad, pad + w, pad + h, 22)
    cv2.polylines(t, [poly], True, 1.0, 5, cv2.LINE_AA)
    halo = cv2.GaussianBlur(t, (0, 0), 9) * 1.6
    core = cv2.GaussianBlur(t, (0, 0), 0.9)
    paint(c, np.clip(halo, 0, 1), RED)
    paint(c, np.clip(core, 0, 1), CORE)
    return c


def neon_text(text, size=220, track=18):
    """Neon sign lettering in the title's style: red-filled letters with a pale tube
    along their edges and a red halo. Exo 2 Bold Condensed (set HD_EXO2)."""
    path = os.environ.get("HD_EXO2", "")
    if not os.path.exists(path):
        raise SystemExit("Set HD_EXO2 to Exo2-BoldCondensed.otf (see the docstring).")
    f = ImageFont.truetype(path, size)
    d = ImageDraw.Draw(Image.new("L", (1, 1)))
    w = int(sum(d.textlength(ch, font=f) for ch in text) + track * (len(text) - 1)) + 200
    h = size + 200
    img = Image.new("L", (w, h))
    d = ImageDraw.Draw(img)
    x = 100
    for ch in text:
        d.text((x, 100 + size * 0.85), ch, font=f, fill=255, anchor="ls")
        x += d.textlength(ch, font=f) + track
    m = np.asarray(img, np.float32) / 255
    edge = np.clip(m - cv2.erode(m, np.ones((9, 9), np.uint8)), 0, 1)
    c = blank(w, h)
    halo = cv2.GaussianBlur(m, (0, 0), 14) * 0.9
    paint(c, np.clip(halo, 0, 0.7), RED)
    paint(c, m * 0.78, RED * 0.85)
    paint(c, cv2.GaussianBlur(edge, (0, 0), 1.2) * 0.9, CORE * 0.95 + RED * 0.05)
    return trim(c)


def splash(L):
    """ES-DE's start-up screen: the boot screen's glowing anvil and HAMMERDECK OS on a
    see-through background (ES-DE draws it on black, with its progress bar below), as
    an SVG with the picture inside: ES-DE only reads resources/graphics/splash.svg."""
    c = blank(3840, 2160)
    for name in ("glow", "anvil", "neon", "title"):
        over(c, load(name + ".png"), L[name + "_x"], L[name + "_y"])
    c = resize(trim(c, 40), 640)
    h, w = c.shape[:2]
    buf = io.BytesIO()
    Image.fromarray((np.clip(c, 0, 1) * 255 + 0.5).astype(np.uint8)).save(buf, "PNG", optimize=True)
    b64 = base64.b64encode(buf.getvalue()).decode()
    svg = ('<?xml version="1.0" encoding="UTF-8"?>\n'
           f'<svg version="1.1" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
           'xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink">\n'
           '<!-- HammerDeck start-up screen for ES-DE (branding/make_esde_theme.py) -->\n'
           f'<image width="{w}" height="{h}" xlink:href="data:image/png;base64,{b64}"/>\n'
           '</svg>\n')
    path = os.path.join(os.path.dirname(THEME), "splash.svg")
    with open(path, "w") as f:
        f.write(svg)
    print(f"../splash.svg: {w}x{h}, {os.path.getsize(path) / 1e3:.0f} kB")


def background():
    # true black, so an OLED screen switches those pixels off (it used to be the dark
    # stone from make_bootscreen.background); ES-DE stretches it to the screen
    path = os.path.join(THEME, "images", "background.png")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    Image.new("RGB", (16, 9), (0, 0, 0)).save(path, optimize=True)
    old = os.path.join(THEME, "images", "background.jpg")
    if os.path.exists(old):
        os.remove(old)
    print("images/background.png: black")


# ---------------------------------------------------------------- sounds
def tt(d):
    return np.arange(int(d * SR)) / SR


def env(t, a, d):
    return np.minimum(t / a, 1) * np.exp(-t / d)


def buzz(d, f=120):
    t = tt(d)
    x = sum(np.sin(2 * math.pi * f * k * t + k) / k for k in range(1, 8))
    return x * 0.3


def tone(d, f0, f1=None, decay=0.05):
    t = tt(d)
    f = f0 if f1 is None else f0 + (f1 - f0) * t / d
    return np.sin(2 * math.pi * np.cumsum(np.ones_like(t) * f) / SR) * env(t, 0.002, decay)


def write_wav(name, x, level=0.5):
    x = x / max(1e-6, np.abs(x).max()) * level
    path = os.path.join(THEME, "sounds", name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())


def sounds():
    rng = np.random.default_rng(5)
    t = tt(0.045)
    tick = rng.normal(0, 1, len(t)) * env(t, 0.0005, 0.006) * 0.5 + tone(0.045, 2400, decay=0.01)
    write_wav("scroll.wav", tick, 0.28)
    b = buzz(0.16) * env(tt(0.16), 0.004, 0.06)
    write_wav("systembrowse.wav", b + tone(0.16, 420, 560, 0.06) * 0.6, 0.42)
    write_wav("quicksysselect.wav", np.concatenate([tick, np.zeros(1500), tick]), 0.3)
    write_wav("select.wav", tone(0.12, 880, decay=0.05) + 0.5 * tone(0.12, 1320, decay=0.03), 0.45)
    write_wav("back.wav", tone(0.12, 660, 440, 0.05), 0.42)
    write_wav("favorite.wav", np.concatenate([tone(0.09, 990, decay=0.04), tone(0.2, 1480, decay=0.08)]), 0.4)
    d = 0.7
    t = tt(d)
    fl = np.zeros_like(t)
    for k, v in enumerate([0, 0.8, 0, 1, 0.3, 1, 1, 1, 1, 1, 1, 1, 1, 1]):  # neon flickering on
        fl[int(k * 0.05 * SR):int((k + 1) * 0.05 * SR)] = v
    launch = buzz(d) * fl * np.clip((d - t) / 0.25, 0, 1) + tone(d, 300, 900, 0.35) * 0.8
    write_wav("launch.wav", launch, 0.5)
    print("sounds/*.wav")


def main():
    L = layout()
    background()
    splash(L)

    o = blank()
    m = np.zeros((H, W), np.float32)                # dark band behind the carousel
    y0, y1 = int(0.37 * H), int(0.63 * H)
    xs = np.linspace(0, 1, W)
    m[y0:y1] = np.clip(np.minimum(xs, 1 - xs) / 0.2, 0, 1)[None, :]
    paint(o, m * 0.62, FILL)
    hline(o, 0.37, 0.0, 1.0)
    hline(o, 0.63, 0.0, 1.0)
    save(o, "images/overlay-system.png")

    o = blank()
    panel(o, (0.025, 0.135, 0.43, 0.915))
    panel(o, (0.45, 0.135, 0.975, 0.915))
    hline(o, 0.64, 0.47, 0.955, 0.12)
    save(o, "images/overlay-list.png")

    o = blank()
    panel(o, (0.025, 0.135, 0.975, 0.775))
    panel(o, (0.025, 0.795, 0.975, 0.915), c=20)
    save(o, "images/overlay-grid.png")

    save(grid_selector(), "images/grid-selector.png")
    save(header(L), "images/header.png")
    save(resize(anvil_group(L), 520), "images/anvil.png")
    save(resize(neon_text("STEAM"), 220), "images/logo-steam.png")
    save(resize(neon_text("PC GAMES"), 220), "images/logo-pcgames.png")
    sounds()


if __name__ == "__main__":
    main()
