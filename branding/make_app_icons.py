#!/usr/bin/env python3
"""HammerDeck tiles for apps that aren't in the original icon set, drawn from tiles
that are (build_files/icons/), so they match:

  claude.png         Claude desktop app: the monitor tile's gear with its dial
                     cleared and Claude's mark (branding/source/claude-mark.png,
                     taken from the app's own icon) in neon red, "Claude" plate
  claude-ubuntu.png  the same with an "Ubuntu" plate, for the claude-ubuntu
                     distrobox launcher
  godmode.png        Godmode (game trainers): the controller tile with a neon
                     halo over it, "Godmode" plate

Needs Pillow, numpy and OpenCV. Run from the repo root:
    python3 branding/make_app_icons.py
Which app uses which tile is set in build_files/icons/map.txt.
"""
import os
import sys

import cv2
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tiles import ICONS, relabel  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
MARK = os.path.join(HERE, "source", "claude-mark.png")

FACE = (128, 123)      # centre of the monitor tile's gear dial
FACE_R = 40            # dial radius
RED = np.array([226, 32, 42], np.float32)


def neon(tile, mask, glow_px=6, glow_k=0.85):
    """Draws a red neon emblem (white = emblem in `mask`, tile-sized L image)
    the way the set's emblems look: soft red glow, bright core, dark red edge."""
    glow = mask.filter(ImageFilter.GaussianBlur(glow_px))
    tile.alpha_composite(Image.merge("RGBA", (*(Image.new("L", tile.size, int(c)) for c in RED),
                                              glow.point(lambda v: int(v * glow_k)))))
    edge = ImageChops.subtract(mask.filter(ImageFilter.MaxFilter(3)), mask)
    tile.alpha_composite(Image.merge("RGBA", (Image.new("L", tile.size, 90), Image.new("L", tile.size, 8),
                                              Image.new("L", tile.size, 12), edge)))
    # body: light red at the top to deeper red at the bottom
    ys, _ = np.nonzero(np.array(mask) > 128)
    top, bot = ys.min(), ys.max()
    grad = np.zeros((tile.height, tile.width, 3), np.float32)
    for y in range(tile.height):
        k = min(max((y - top) / max(bot - top, 1), 0), 1)
        grad[y] = np.array([255, 110, 110]) * (1 - k) + np.array([205, 22, 32]) * k
    body = Image.fromarray(grad.astype(np.uint8)).convert("RGBA")
    body.putalpha(mask)
    tile.alpha_composite(body)
    return tile


def claude_tile():
    base = cv2.imread(os.path.join(ICONS, "monitor.png"), cv2.IMREAD_UNCHANGED)
    cx, cy = FACE
    yy, xx = np.mgrid[:256, :256]
    rr = np.hypot(xx - cx, yy - cy)
    # paint out the red heartbeat line where it crosses the bezel
    b, g, r = (base[..., i].astype(int) for i in range(3))
    red = ((r - np.maximum(g, b) > 50) & (rr <= 56)).astype(np.uint8) * 255
    red = cv2.dilate(red, np.ones((3, 3), np.uint8))
    bgr = cv2.inpaint(np.ascontiguousarray(base[..., :3]), red, 4, cv2.INPAINT_TELEA)
    im = np.dstack([bgr[..., ::-1], base[..., 3]]).astype(np.float32)
    # a clean dark dial
    k = np.clip(rr / FACE_R, 0, 1)[..., None]
    dial = np.array([54, 46, 50], np.float32) * (1 - k) + np.array([22, 18, 21], np.float32) * k
    a = np.clip(FACE_R + 0.5 - rr, 0, 1)[..., None]
    im[..., :3] = im[..., :3] * (1 - a) + dial * a
    tile = Image.fromarray(im.round().clip(0, 255).astype(np.uint8), "RGBA")
    # Claude's mark, filling most of the dial
    mark = Image.open(MARK).getchannel("A")
    s = 74 / max(mark.size)
    mark = mark.resize((round(mark.width * s), round(mark.height * s)), Image.LANCZOS)
    mask = Image.new("L", tile.size, 0)
    mask.paste(mark, (cx - mark.width // 2, cy - mark.height // 2))
    return neon(tile, mask, glow_px=2.5, glow_k=0.6)


def godmode_tile():
    tile = Image.open(os.path.join(ICONS, "input.png")).convert("RGBA")
    S = 4                                   # draw large, then shrink, for smooth edges
    big = Image.new("L", (256 * S, 256 * S), 0)
    cx, cy, rx, ry, w = 128, 60, 40, 11, 6.5
    ImageDraw.Draw(big).ellipse(((cx - rx) * S, (cy - ry) * S, (cx + rx) * S, (cy + ry) * S),
                                outline=255, width=round(w * S))
    return neon(tile, big.resize((256, 256), Image.LANCZOS))


if __name__ == "__main__":
    c = claude_tile()
    relabel(c, "Claude", os.path.join(ICONS, "claude.png"))
    relabel(c, "Ubuntu", os.path.join(ICONS, "claude-ubuntu.png"))
    relabel(godmode_tile(), "Godmode", os.path.join(ICONS, "godmode.png"))
    print("wrote claude.png, claude-ubuntu.png, godmode.png in", os.path.normpath(ICONS))
