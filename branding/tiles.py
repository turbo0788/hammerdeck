"""Helpers for the HammerDeck icon tiles (build_files/icons/*.png, 256x256):
the metal frame with a gear and emblem in the middle and a nameplate at the bottom."""
import os
import sys

from PIL import Image, ImageDraw

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "system_files", "usr", "lib", "hammerdeck"))
import hdart  # noqa: E402

ICONS = os.path.join(ROOT, "build_files", "icons")


def relabel(src, text, dst):
    """Copies a HammerDeck icon tile with a new word on its nameplate."""
    im = Image.open(src).convert("RGBA") if isinstance(src, str) else src.copy()
    px = im.load()
    x0, x1, y0, y1 = 80, 176, 219, 244
    for y in range(y0, y1):  # repaint the plate, blending its left and right edge colours
        a, b = px[x0 - 2, y], px[x1 + 2, y]
        for x in range(x0, x1):
            k = (x - x0) / (x1 - x0)
            px[x, y] = tuple(round(a[i] + (b[i] - a[i]) * k) for i in range(4))
    f = hdart.font(19)
    l, t, r, b = f.getbbox(text)
    tx, ty = 128 - (r - l) // 2 - l, 231 - (b - t) // 2 - t
    shade = Image.new("L", im.size, 0)
    ImageDraw.Draw(shade).text((tx + 1, ty + 1), text, font=f, fill=200)
    im.paste((10, 10, 12, 255), (0, 0), shade)
    mask = Image.new("L", im.size, 0)
    ImageDraw.Draw(mask).text((tx, ty), text, font=f, fill=255)
    grad = Image.new("RGBA", im.size)
    gd = ImageDraw.Draw(grad)
    for y in range(im.height):  # chrome-ish: light top, darker bottom
        k = min(max((y - ty - t) / 16, 0), 1)
        v = round(235 - 85 * k)
        gd.line([(0, y), (im.width, y)], fill=(v, v, v + 4, 255))
    im.paste(grad, (0, 0), mask)
    im.save(dst)
