#!/usr/bin/env python3
"""Draws the HammerDeck desktop-theme preview shown in KDE's Global Theme picker
(build_files/theme/preview.png and fullscreenpreview.jpg). It's a mockup of the
desktop in the theme's colours, not a real screenshot.
Run from the repo root after prepare_assets.py:  python3 branding/make_theme_preview.py"""
import os
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
B = os.path.join(ROOT, "build_files", "branding")
OUT = os.path.join(ROOT, "build_files", "theme")
RED = (230, 30, 40)
FONT = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"


def f(path, size):
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.load_default()


def draw(W=1920, H=1080):
    img = Image.open(os.path.join(B, "wallpaper.png")).convert("RGBA").resize((W, H), Image.LANCZOS)
    s = W / 1920
    # window with red glow
    wx, wy, ww, wh = int(250 * s), int(150 * s), int(900 * s), int(560 * s)
    glow = Image.new("RGBA", (W, H))
    ImageDraw.Draw(glow).rounded_rectangle((wx - 8 * s, wy - 8 * s, wx + ww + 8 * s, wy + wh + 8 * s), 14 * s, fill=(170, 14, 22, 190))
    img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(26 * s)))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((wx, wy, wx + ww, wy + wh), 8 * s, fill=(12, 12, 14, 255), outline=(44, 44, 50, 255))
    d.rounded_rectangle((wx, wy, wx + ww, wy + 38 * s), 8 * s, fill=(22, 22, 26, 255))
    d.rectangle((wx, wy + 30 * s, wx + ww, wy + 38 * s), fill=(22, 22, 26, 255))
    d.text((wx + ww / 2, wy + 19 * s), "Konsole", fill=(252, 252, 252), font=f(FONT, int(16 * s)), anchor="mm")
    for i, c in enumerate([(160, 160, 168), (160, 160, 168), RED]):          # title bar buttons
        cx = wx + ww - (80 - i * 28) * s
        d.ellipse((cx - 8 * s, wy + 11 * s, cx + 8 * s, wy + 27 * s), fill=c)
    # terminal content: shield logo + info
    mono = f(MONO, int(17 * s))
    y = wy + 70 * s
    logo = Image.open(os.path.join(B, "hammerdeck-logo-512.png")).convert("RGBA").resize((int(220 * s), int(220 * s)), Image.LANCZOS)
    img.alpha_composite(logo, (int(wx + 40 * s), int(y)))
    info = [("user", "playforge@hammerdeck"), ("", "--------------------"), ("OS", "HammerDeck"),
            ("Image", "ghcr.io/turbo0788/hammerdeck"), ("Kernel", "Linux 6.x"), ("CPU", "AMD Ryzen 5"),
            ("GPU", "AMD Radeon Graphics"), ("Memory", "32 GiB")]
    for i, (k, v) in enumerate(info):
        tx, ty = wx + 300 * s, y + i * 28 * s
        if k == "user":
            d.text((tx, ty), v, fill=RED, font=mono)
        else:
            d.text((tx, ty), (k + ":").ljust(8) if k else "", fill=RED, font=mono)
            d.text((tx + 100 * s, ty), v, fill=(230, 230, 234), font=mono)
    d.text((wx + 40 * s, wy + wh - 50 * s), "playforge@hammerdeck:~$ ", fill=RED, font=mono)
    # taskbar
    th = int(56 * s)
    bar = Image.new("RGBA", (W, th), (17, 17, 20, 235))
    img.alpha_composite(bar, (0, H - th))
    d = ImageDraw.Draw(img)
    d.line((0, H - th, W, H - th), fill=(60, 14, 18), width=max(1, int(2 * s)))
    start = Image.open(os.path.join(B, "hammerdeck-logo.png")).convert("RGBA").resize((int(42 * s), int(42 * s)), Image.LANCZOS)
    img.alpha_composite(start, (int(14 * s), H - th + int(7 * s)))
    for i in range(5):                                                       # task buttons
        x = int((90 + i * 64) * s)
        d.rounded_rectangle((x, H - th + 10 * s, x + 46 * s, H - 10 * s), 6 * s,
                            fill=(40, 40, 46) if i == 1 else (28, 28, 32))
        if i == 1:
            d.rectangle((x + 6 * s, H - 6 * s, x + 40 * s, H - 3 * s), fill=RED)
    d.text((W - 30 * s, H - th / 2), "12:00", fill=(230, 230, 234), font=f(FONT, int(18 * s)), anchor="rm")
    return img.convert("RGB")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    full = draw()
    full.save(os.path.join(OUT, "fullscreenpreview.jpg"), quality=88)
    full.resize((600, 338), Image.LANCZOS).save(os.path.join(OUT, "preview.png"))
