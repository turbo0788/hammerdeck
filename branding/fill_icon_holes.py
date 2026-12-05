#!/usr/bin/env python3
"""Makes the HammerDeck icon tiles solid inside their metal frame.

The tiles (build_files/icons/*.png) were cut out of their background, and that
also took out parts of the dark panel inside the frame: 5-30% of it was see-through.
On a dark taskbar that doesn't show, but on anything light the icons look grey and
washed out. This puts a dark panel colour (taken from each tile's own solid dark
pixels) behind the see-through parts, inside the frame only; the outside of the
tile and its soft outer edge stay as they are. Running it again changes nothing.

Run from the repo root (needs Pillow and numpy), then branding/make_steam_art.py
so the Steam tile icons pick up the change:
    python3 branding/fill_icon_holes.py
"""
import glob
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
ICONS = os.path.join(ROOT, "build_files", "icons")


def fill(path):
    im = Image.open(path).convert("RGBA")
    a = np.array(im).astype(np.float32)
    rgb, alpha = a[..., :3], a[..., 3] / 255

    # inside of the tile: everything the outside can't reach without crossing the frame
    solid = Image.fromarray(((alpha > 0.5) * 255).astype(np.uint8))
    ImageDraw.floodfill(solid, (0, 0), 128)
    inside = np.array(solid) != 128
    # stay 1 px clear of the outer edge, and soften the boundary a little
    ins = Image.fromarray((inside * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(3))
    ins = np.array(ins.filter(ImageFilter.GaussianBlur(0.8))).astype(np.float32) / 255

    # panel colour: median of the tile's solid, dark, inside pixels
    lum = rgb @ np.array([0.299, 0.587, 0.114], np.float32)
    pick = inside & (alpha > 0.99) & (lum < 45)
    panel = np.median(rgb[pick], axis=0) if pick.sum() > 50 else np.array([20, 16, 18], np.float32)

    add = (1 - alpha) * ins                                  # how much panel goes behind
    new_a = alpha + add
    out = (rgb * alpha[..., None] + panel * add[..., None]) / np.maximum(new_a, 1e-6)[..., None]
    res = np.dstack([out, new_a * 255]).round().clip(0, 255).astype(np.uint8)
    changed = int((np.abs(res.astype(int) - np.array(im).astype(int)).max(axis=2) > 1).sum())
    if changed:
        Image.fromarray(res, "RGBA").save(path, optimize=True)
    return changed, panel


if __name__ == "__main__":
    for p in sorted(glob.glob(os.path.join(ICONS, "*.png"))):
        n, panel = fill(p)
        print(f"{os.path.basename(p):16s} {n:6d} px filled, panel {tuple(int(c) for c in panel)}")
