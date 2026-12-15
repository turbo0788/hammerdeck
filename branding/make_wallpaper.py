#!/usr/bin/env python3
"""HammerDeck 4K wallpaper (3840x2160), in the same style as the boot screen: the neon
anvil and HAMMERDECK on dark stone, with faint circuit traces running out from the
anvil and embers drifting up. Drawn at full size, nothing is scaled up.

Writes build_files/branding/wallpaper-neon.png ("HammerDeck Neon" in the wallpaper
picker; it was the default before the forge artwork, see make_forge_wallpaper.py):
the OLED version, pure black (0,0,0) everywhere except the emblem, its glow, thin
circuit lines and embers, so most pixels of an OLED screen stay switched off. Also
writes wallpaper-stone.png, the same art on dark stone ("HammerDeck Stone" in the
wallpaper picker). The first artwork is kept as wallpaper-classic.png.

    HD_ORBITRON=/path/Orbitron[wght].ttf HD_ROBOTO=/path/Roboto[wdth,wght].ttf \\
        python3 branding/make_wallpaper.py

Uses the anvil and title code from make_bootscreen.py (same fonts, same libraries).
Fixed random seed, so running it again gives the same picture.
"""
import math
import os
import sys

import cv2
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_bootscreen as bs  # noqa: E402

W, H = bs.W, bs.H
OUT = os.path.join(bs.ROOT, "build_files", "branding", "wallpaper-neon.png")
OUT_STONE = os.path.join(bs.ROOT, "build_files", "branding", "wallpaper-stone.png")
rng = np.random.default_rng(21)
CX, CY = W / 2, 860          # middle of the anvil


def stone():
    """Dark cracked stone at full 4K, a faint red glow behind the anvil, vignette."""
    st = np.zeros((H, W), np.float32)
    for s, amp in ((8, 0.45), (32, 0.28), (128, 0.16), (512, 0.08), (1600, 0.05)):
        n = rng.random((H * s // W + 2, s + 2)).astype(np.float32)
        st += amp * cv2.resize(n, (W, H), interpolation=cv2.INTER_CUBIC)
    st = (st - st.min()) / (st.max() - st.min())
    base = 9 + 15 * st
    cracks = np.zeros((H, W), np.float32)
    for _ in range(420):
        x, y = rng.random() * W, rng.random() * H
        ang = rng.random() * 2 * math.pi
        pts = []
        for _ in range(int(10 + rng.random() * 30)):
            pts.append((x, y))
            ang += rng.normal(0, 0.45)
            x += math.cos(ang) * 12
            y += math.sin(ang) * 12
        cv2.polylines(cracks, [np.int32(pts)], False, 1.0, 2, cv2.LINE_AA)
    lit = np.roll(cracks, (2, 2), (0, 1))
    base = base - 8 * cracks + 6 * np.clip(lit - cracks, 0, 1)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    glow = np.exp(-(((xx - CX) / (W * 0.33)) ** 2 + ((yy - CY) / (H * 0.42)) ** 2))
    vign = 1 - 0.6 * np.clip(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2, 0, 1.6) / 1.6
    rgb = np.dstack([base, base * 0.96, base * 1.05]) * vign[..., None]
    rgb += glow[..., None] * np.array([52, 5, 7], np.float32)
    return rgb


def circuits():
    """Faint circuit traces running out from around the anvil to the edges:
    straight runs with 45-degree turns, a pad at the inner end. Returns 0..1 light."""
    m = np.zeros((H, W), np.float32)
    bright = np.zeros((H, W), np.float32)
    n = 70
    for i in range(n):
        a = (i + rng.random() * 0.6) / n * 2 * math.pi
        r0 = 820 + rng.random() * 420
        x, y = CX + math.cos(a) * r0 * 1.25, CY + math.sin(a) * r0 * 0.75
        # head mostly straight out, snapped to 45 degrees
        d = round(math.atan2(math.sin(a), math.cos(a)) / (math.pi / 4)) * (math.pi / 4)
        pts = [(x, y)]
        while 0 < x < W and 0 < y < H and len(pts) < 12:
            step = 120 + rng.random() * 380
            x += math.cos(d) * step
            y += math.sin(d) * step
            pts.append((x, y))
            d += rng.choice([-1, 0, 0, 1]) * math.pi / 4
        t = 4 if rng.random() < 0.8 else 6
        cv2.polylines(m, [np.int32(pts)], False, 1.0, t, cv2.LINE_AA)
        cv2.circle(m, (int(pts[0][0]), int(pts[0][1])), 13, 1.0, 4, cv2.LINE_AA)
        if rng.random() < 0.25:           # a few lit segments
            k = rng.integers(0, len(pts) - 1)
            cv2.line(bright, tuple(int(v) for v in pts[k]), tuple(int(v) for v in pts[k + 1]), 1.0, t, cv2.LINE_AA)
    # keep the middle (anvil and title) clear, fade towards the edges
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    rr = np.sqrt(((xx - CX) / 1250) ** 2 + ((yy - CY - 150) / 820) ** 2)
    keep = np.clip((rr - 0.85) / 0.4, 0, 1) * np.clip(1.9 - rr * 0.55, 0.35, 1)
    return m * keep, bright * keep


def embers():
    """Soft out-of-focus embers (more near the bottom) and a few sharp sparks."""
    soft = np.zeros((H, W), np.float32)
    for _ in range(90):
        y = H * (1 - rng.random() ** 1.8)
        x = rng.random() * W
        r = 6 + rng.random() * 30
        cv2.circle(soft, (int(x), int(y)), int(r), 0.25 + rng.random() * 0.5, -1, cv2.LINE_AA)
    soft = cv2.GaussianBlur(soft, (0, 0), 10)
    sharp = np.zeros((H, W), np.float32)
    for _ in range(260):
        y = H * (1 - rng.random() ** 1.5)
        x = rng.random() * W
        cv2.circle(sharp, (int(x), int(y)), int(1 + rng.random() * 3), 0.6 + rng.random() * 0.4, -1, cv2.LINE_AA)
    sharp = cv2.GaussianBlur(sharp, (0, 0), 1.0)
    return soft, sharp


def over(rgb, rgba):
    a = rgba[..., 3:4].astype(np.float32) / 255
    return rgb * (1 - a) + rgba[..., :3].astype(np.float32) * a


def add(rgb, intensity, color, k=1.0):
    return rgb + intensity[..., None] * np.array(color, np.float32) * k


def black():
    """OLED background: true black, with only a tight red glow behind the anvil that
    fades out completely (no vignette, no haze over the rest of the screen)."""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    glow = np.exp(-(((xx - CX) / (W * 0.16)) ** 2 + ((yy - CY) / (H * 0.24)) ** 2))
    glow = np.clip(glow - 0.04, 0, None) / 0.96          # reaches exactly 0
    return glow[..., None] * np.array([40, 3, 5], np.float32)


def render(oled):
    global rng
    rng = np.random.default_rng(21)
    rgb = black() if oled else stone()
    if oled:
        stone()                       # same random sequence, so the same circuits and embers
    lines, lit = circuits()
    rgb = add(rgb, cv2.GaussianBlur(lines, (0, 0), 1.0), (90, 14, 16), 0.5)
    rgb = add(rgb, cv2.GaussianBlur(lit, (0, 0), 6), (255, 40, 30), 0.25)
    rgb = add(rgb, cv2.GaussianBlur(lit, (0, 0), 1.0), (255, 120, 100), 0.42)

    body, neon, glow = bs.anvil_layers()
    rgb = add(rgb, glow[..., 3].astype(np.float32) / 255, (255, 38, 38), 0.9)
    rgb = over(rgb, body)
    rgb = over(rgb, neon)
    # the HAMMERDECK lettering from the default wallpaper (forge.py), where the neon
    # title used to be and about as wide
    import forge
    old, ox, oy = bs.neon_title("HAMMERDECK", 1410)
    title = Image.fromarray(forge.forge_title("HAMMERDECK", 150))
    title = title.resize((round(old.width * 1.02), round(title.height * old.width * 1.02 / title.width)),
                         Image.LANCZOS)
    tw, th = title.size
    tx, ty = round(ox + old.width / 2 - tw / 2), round(oy + old.height / 2 - th / 2)
    t = np.zeros((H, W, 4), np.uint8)
    t[ty:ty + th, tx:tx + tw] = np.asarray(title)
    rgb = over(rgb, t)

    soft, sharp = embers()
    # on black, the soft out-of-focus embers would light up big round patches: dimmer
    rgb = add(rgb, soft, (255, 90, 30), 0.3 if oled else 0.55)
    rgb = add(rgb, sharp, (255, 170, 90), 1.0)

    rgb = np.clip(rgb, 0, 255)
    if oled:
        rgb[rgb.max(axis=2) < 3] = 0  # near-black left by blurs: switched off too
    return Image.fromarray(rgb.astype(np.uint8))


# OLED screens: the wallpaper slowly drifts so the emblem doesn't sit on the same
# pixels for hours (burn-in). These are the OLED wallpaper moved a few pixels each
# way; Plasma's slideshow cross-fades between them every 30 minutes (oled-care).
DRIFT_DIR = os.path.join(bs.ROOT, "build_files", "branding", "drift")
DRIFT = ((0, 0), (14, 0), (14, 14), (0, 14), (-14, 14), (-14, 0))


def shifted(img, dx, dy):
    out = Image.new("RGB", img.size, (0, 0, 0))
    out.paste(img, (dx, dy))
    return out


def main():
    for oled, out in ((True, OUT), (False, OUT_STONE)):
        img = render(oled)
        img.save(out, optimize=True)
        print("wrote", os.path.normpath(out), f"{os.path.getsize(out) / 1e6:.1f} MB")
        if oled and os.environ.get("HD_NEON_DRIFT"):    # the default is the forge art now
            os.makedirs(DRIFT_DIR, exist_ok=True)
            for i, (dx, dy) in enumerate(DRIFT, 1):
                p = os.path.join(DRIFT_DIR, f"hammerdeck-{i}.png")
                shifted(img, dx, dy).save(p, optimize=True)
            print("wrote", len(DRIFT), "drift copies in", os.path.normpath(DRIFT_DIR))


if __name__ == "__main__":
    main()
