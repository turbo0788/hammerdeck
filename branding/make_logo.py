#!/usr/bin/env python3
"""HammerDeck logo files, from the boot screen's emblem (a hammer striking the anvil,
sparks flying, circuit traces in the metal; drawn in make_bootscreen.py).

Writes build_files/branding/:
  hammerdeck-logo-512.png, hammerdeck-logo.png (256) ... the emblem, transparent
      (start-menu button, About this System, notifications, Portal)
  hammerdeck-logo.svg ......... the same, wrapped as SVG (square)
  hammerdeck-logo-white.svg ... plain white silhouette (monochrome / symbolic spots)
  watermark.png ............... emblem + HAMMERDECK OS, for the fallback boot screen
and system_files/usr/share/hammerdeck/logo.txt, the terminal banner's text emblem.

    HD_ORBITRON=/path/Orbitron[wght].ttf HD_ROBOTO=/path/Roboto[wdth,wght].ttf \\
        python3 branding/make_logo.py
"""
import base64
import io
import os
import sys

import cv2
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_bootscreen as bs  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "build_files", "branding")


def svg_wrap(img):
    buf = io.BytesIO()
    img.save(buf, "PNG", optimize=True)
    b64 = base64.b64encode(buf.getvalue()).decode()
    w, h = img.size
    return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
            f'viewBox="0 0 {w} {h}" width="{w}" height="{h}">'
            f'<image width="{w}" height="{h}" xlink:href="data:image/png;base64,{b64}"/></svg>')


def over(dst, src):
    a = src[..., 3:4].astype(np.float32) / 255
    da = dst[..., 3:4]
    out_a = a + da * (1 - a)
    rgb = (src[..., :3] * a + dst[..., :3] * da * (1 - a)) / np.maximum(out_a, 1e-4)
    return np.concatenate([rgb, out_a], -1)


def emblem():
    """The emblem's metal, neon and a tight glow on transparent, trimmed (float RGBA 0..1 alpha)."""
    body, neon, glow = bs.anvil_layers()
    g = glow.astype(np.float32)
    g[..., 3] *= 0.55                     # less haze: it has to read small too
    c = np.zeros((bs.H, bs.W, 4), np.float32)
    for layer in (g, body.astype(np.float32), neon.astype(np.float32)):
        c = over(c, layer)
    a = c[..., 3]
    ys, xs = np.nonzero(a > 0.02)
    return c[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def to_img(c):
    return Image.fromarray(np.dstack([np.clip(c[..., :3], 0, 255), c[..., 3] * 255]).astype(np.uint8))


def square(img, size, pad=0.03):
    side = max(img.size)
    k = size * (1 - 2 * pad) / side
    im = img.resize((round(img.width * k), round(img.height * k)), Image.LANCZOS)
    out = Image.new("RGBA", (size, size))
    out.alpha_composite(im, ((size - im.width) // 2, (size - im.height) // 2))
    return out


def silhouette():
    """White filled emblem: anvil, hammer and a few sparks."""
    m = np.zeros((bs.H, bs.W), np.uint8)
    cv2.fillPoly(m, [np.int32(bs.place(bs.anvil_outline()))], 255, cv2.LINE_AA)
    ham = np.zeros_like(m)
    for f in (bs.head_outline, bs.handle_outline):
        cv2.fillPoly(ham, [np.int32(bs.place(f()))], 255, cv2.LINE_AA)
    m[cv2.dilate(ham, np.ones((19, 19), np.uint8)) > 0] = 0      # a gap so the hammer stands out
    m = np.maximum(m, ham)
    sx, sy = bs.place([bs.STRIKE])[0]
    for ang, r0, r1 in ((12, 90, 330), (34, 90, 300), (58, 110, 250)):
        a = np.radians(ang)
        d = np.array([np.cos(a), -np.sin(a)])
        p0, p1 = np.array([sx, sy]) + d * r0, np.array([sx, sy]) + d * r1
        cv2.line(m, tuple(np.int32(p0)), tuple(np.int32(p1)), 255, 22, cv2.LINE_AA)
    ys, xs = np.nonzero(m)
    m = m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    img = np.zeros(m.shape + (4,), np.uint8)
    img[..., :3] = 255
    img[..., 3] = m
    return Image.fromarray(img)


def text_logo():
    """Terminal banner (fastfetch): the emblem in block characters. $1 red, $2 white, $3 grey."""
    return "\n".join([
        "$2 ▄▄▖                         ",
        "$2  ▝▀█▄▄    $3▗▄▄▄▄▖            ",
        "$2      ▀▀▀▀$3▐█$1▪$3██▌ $1·  ▪       ",
        "$1   ▪   ·  $3▐█$1▪$3██▌$1▪   ·  ▪   ",
        "$1  ·   ▪    $3▀▀▀▀$1 ·  ▪  ·      ",
        "$3 ▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▖  ",
        "$3 ██$1═══╦════════$3██████████▀▀▘  ",
        "$3  ▀▀▀███$1 ╚═[▣]═$3███▀▀▀        ",
        "$3       ████$1║$3████            ",
        "$3     ▄█████$1╩$3█████▄          ",
        "$3    ▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀         ",
    ]) + "\n"


def main():
    e = to_img(emblem())
    big = square(e, 512)
    big.save(os.path.join(OUT, "hammerdeck-logo-512.png"), optimize=True)
    big.resize((256, 256), Image.LANCZOS).save(os.path.join(OUT, "hammerdeck-logo.png"), optimize=True)
    open(os.path.join(OUT, "hammerdeck-logo.svg"), "w").write(svg_wrap(big))
    white = square(silhouette(), 512)
    open(os.path.join(OUT, "hammerdeck-logo-white.svg"), "w").write(svg_wrap(white))
    # fallback boot screen: emblem + lettering side by side, 116 px tall
    title, _, _ = bs.neon_title("HAMMERDECK OS", 1410)
    em = e.resize((round(e.width * 116 / e.height), 116), Image.LANCZOS)
    tt = title.resize((round(title.width * 70 / title.height), 70), Image.LANCZOS)
    wm = Image.new("RGBA", (em.width + 16 + tt.width, 116))
    wm.alpha_composite(em, (0, 0))
    wm.alpha_composite(tt, (em.width + 16, (116 - tt.height) // 2))
    wm.save(os.path.join(OUT, "watermark.png"), optimize=True)
    open(os.path.join(ROOT, "system_files", "usr", "share", "hammerdeck", "logo.txt"), "w").write(text_logo())
    print("logos written")


if __name__ == "__main__":
    main()
