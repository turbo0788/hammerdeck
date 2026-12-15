#!/usr/bin/env python3
"""The default HammerDeck wallpaper ("HammerDeck"): the forge artwork, the hammer
striking the HAMMERDECK anvil (branding/source/wallpaper-forge.jpg, 2576x1449,
with the brand logos that were on the hammer head painted out).

Writes build_files/branding/wallpaper.png (3840x2160: desktop, lock screen, login
screen, installer and the background of HammerDeck's Steam artwork) and the OLED
drift copies in build_files/branding/drift/ (the same picture moved a few pixels
each way; oled-care cross-fades between them so nothing sits on the same pixels
for hours). The earlier drawn wallpaper is "HammerDeck Neon" (make_wallpaper.py).

    python3 branding/make_forge_wallpaper.py        (needs Pillow)
"""
import os
from PIL import Image, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "branding", "source", "wallpaper-forge.jpg")
B = os.path.join(ROOT, "build_files", "branding")
W, H = 3840, 2160
DRIFT = ((0, 0), (14, 0), (14, 14), (0, 14), (-14, 14), (-14, 0))   # as make_wallpaper.py
M = 28   # extra pixels each side for the drift copies (>= 14 both ways), so no black edges


def scaled(w, h):
    img = Image.open(SRC).convert("RGB").resize((w, h), Image.LANCZOS)
    return img.filter(ImageFilter.UnsharpMask(radius=2, percent=40, threshold=2))


def main():
    out = os.path.join(B, "wallpaper.png")
    scaled(W, H).save(out, optimize=True)
    print("wrote", os.path.relpath(out, ROOT), f"{os.path.getsize(out) / 1e6:.1f} MB")
    big = scaled(W + 2 * M, round((W + 2 * M) * H / W))
    oy = (big.height - H) // 2
    d = os.path.join(B, "drift")
    os.makedirs(d, exist_ok=True)
    for f in os.listdir(d):                   # older copies (the Neon art was PNG)
        os.remove(os.path.join(d, f))
    for i, (dx, dy) in enumerate(DRIFT, 1):
        big.crop((M - dx, oy - dy, M - dx + W, oy - dy + H)).save(
            os.path.join(B, "drift", f"hammerdeck-{i}.jpg"), quality=93, optimize=True)
    print("wrote", len(DRIFT), "drift copies")


if __name__ == "__main__":
    main()
