#!/usr/bin/env python3
"""
HammerDeck branding: turns the Gemini artwork in branding/source/ into the
files the image build uses (build_files/branding/).

Sources (branding/source/):
  asset-sheet.jpg ... Gemini "Branding & OS utility assets" sheet. The HD shield
                      and the HAMMERDECK OS lettering are cut out of its center.
  emblem-sheet.png .. Adobe Firefly asset sheet with the hammer + handheld emblem.
  emblem.png ........ that emblem cut out (transparent), with the hammer handle
                      re-angled so its two halves line up. Made once from the sheet;
                      the wallpaper is built around it.
  boot-video.mp4 .... Gemini boot animation (10 s). Trimmed to the last 5.3 s,
                      and the handheld that slides in at 4.5 s is covered with a
                      mirrored copy of the right side of each frame.

Outputs (build_files/branding/):
  hammerdeck-logo.png / -512.png ... HD shield, transparent (icons, About screen)
  hammerdeck-logo.svg ............. same, wrapped as SVG (square)
  hammerdeck-logo-white.svg ....... white silhouette version
  watermark.png ................... boot splash: shield + HAMMERDECK OS
  wallpaper.png ................... 3840x2160 desktop / login / lock screen (emblem.png)
  startup.webm .................... Steam Gamemode boot video
  suspend.webm .................... Steam sleep animation (450x450, 1 s)

When cleaner versions come from Gemini (logo on plain black, wallpaper without
the handheld, video without the handheld), replace the source files and adjust
the crop boxes below. Needs: Pillow, numpy, opencv-python-headless, ffmpeg.
Run from the repo root:  python3 branding/prepare_assets.py
"""
import base64
import io
import os
import shutil
import subprocess
import tempfile

import cv2
import numpy as np
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "source")
OUT = os.path.join(HERE, "..", "build_files", "branding")
os.makedirs(OUT, exist_ok=True)


# ------------------------------------------------------------------ logo
def cut_shield():
    """GrabCut the HD shield out of the asset sheet (it has a dark outline)."""
    sheet = Image.open(os.path.join(SRC, "asset-sheet.jpg")).convert("RGB")
    rgb = np.array(sheet.crop((1080, 270, 1500, 690)))
    img = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
    mask = np.zeros(img.shape[:2], np.uint8)
    bgd = np.zeros((1, 65), np.float64)
    fgd = np.zeros((1, 65), np.float64)
    cv2.grabCut(img, mask, (30, 15, 360, 370), bgd, fgd, 8, cv2.GC_INIT_WITH_RECT)
    m = np.where((mask == 1) | (mask == 3), 255, 0).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(m)
    m = np.where(lab == 1 + np.argmax(st[1:, cv2.CC_STAT_AREA]), 255, 0).astype(np.uint8)
    ff = m.copy()
    h, w = m.shape
    cv2.floodFill(ff, np.zeros((h + 2, w + 2), np.uint8), (0, 0), 255)
    m = m | cv2.bitwise_not(ff)
    m = cv2.GaussianBlur(m, (3, 3), 0)
    im = Image.fromarray(np.dstack([rgb, m]))
    return im.crop(im.getbbox())


def cut_wordmark():
    """Cut the HAMMERDECK OS lettering out of the asset sheet."""
    sheet = Image.open(os.path.join(SRC, "asset-sheet.jpg")).convert("RGB")
    rgb = np.array(sheet.crop((840, 690, 1730, 895)))
    img = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    lum = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    core = ((lum > 95) | ((hsv[..., 1] > 120) & (hsv[..., 2] > 110) &
                         ((hsv[..., 0] < 10) | (hsv[..., 0] > 170)))).astype(np.uint8) * 255
    core = cv2.morphologyEx(core, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(core)
    keep = np.zeros_like(core)
    for i in range(1, n):
        x, y, w, h, a = st[i]
        if a < 40 or (x > 760 and y > 100):   # specks, background panel stripes
            continue
        keep[lab == i] = 255
    m = cv2.dilate(keep, np.ones((7, 7), np.uint8))   # include the dark outline
    inv = cv2.bitwise_not(m)
    n, lab, st, _ = cv2.connectedComponentsWithStats(inv)
    for i in range(1, n):                              # fill thin gaps inside letters
        x, y, w, h, a = st[i]
        edge = x == 0 or y == 0 or x + w >= m.shape[1] or y + h >= m.shape[0]
        if not edge and a < 900:
            m[lab == i] = 255
    m = cv2.GaussianBlur(m, (3, 3), 0)
    im = Image.fromarray(np.dstack([rgb, m]))
    return im.crop(im.getbbox())


def square(im, size, pad=0.04):
    side = max(im.size)
    canvas = Image.new("RGBA", (side, side))
    canvas.alpha_composite(im, ((side - im.width) // 2, (side - im.height) // 2))
    inner = int(size * (1 - 2 * pad))
    canvas = canvas.resize((inner, inner), Image.LANCZOS)
    out = Image.new("RGBA", (size, size))
    out.alpha_composite(canvas, ((size - inner) // 2, (size - inner) // 2))
    return out


def svg_wrap(png_img):
    buf = io.BytesIO()
    png_img.save(buf, "PNG", optimize=True)
    b64 = base64.b64encode(buf.getvalue()).decode()
    w, h = png_img.size
    return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
            f'viewBox="0 0 {w} {h}" width="{w}" height="{h}">'
            f'<image width="{w}" height="{h}" xlink:href="data:image/png;base64,{b64}"/></svg>')


def make_logos(shield, word):
    big = square(shield.resize((shield.width * 2, shield.height * 2), Image.LANCZOS)
                 .filter(ImageFilter.UnsharpMask(2, 60, 2)), 512)
    big.save(os.path.join(OUT, "hammerdeck-logo-512.png"))
    big.resize((256, 256), Image.LANCZOS).save(os.path.join(OUT, "hammerdeck-logo.png"))
    open(os.path.join(OUT, "hammerdeck-logo.svg"), "w").write(svg_wrap(big))
    # white version: keep the bright metal (letters, edges) so it still reads as the logo
    a = np.array(big).astype(np.float32)
    lum = a[..., 0] * 0.3 + a[..., 1] * 0.59 + a[..., 2] * 0.11
    white = np.zeros(a.shape, np.uint8)
    white[..., :3] = 255
    white[..., 3] = np.clip(a[..., 3] * np.clip((lum - 45) / 110, 0, 1), 0, 255).astype(np.uint8)
    open(os.path.join(OUT, "hammerdeck-logo-white.svg"), "w").write(svg_wrap(Image.fromarray(white)))
    # boot splash: shield + lettering side by side
    sh = shield.resize((int(shield.width * 110 / shield.height), 110), Image.LANCZOS)
    wd = word.resize((int(word.width * 84 / word.height), 84), Image.LANCZOS)
    wm = Image.new("RGBA", (sh.width + 18 + wd.width, 116))
    wm.alpha_composite(sh, (0, 3))
    wm.alpha_composite(wd, (sh.width + 18, (116 - wd.height) // 2))
    wm.save(os.path.join(OUT, "watermark.png"))


# ------------------------------------------------------------------ wallpaper
def make_wallpaper():
    """4K wallpaper: the HammerDeck emblem (source/emblem.png) centred on a carbon-fibre
    background with red circuit traces, a red glow and embers."""
    import math
    import random
    from PIL import ImageDraw
    W, H = 3840, 2160
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    cell = 26
    cx, cy = (x // cell).astype(int), (y // cell).astype(int)
    fx, fy = (x % cell) / cell, (y % cell) / cell
    shade = np.where(((cx + cy) % 2) == 0, np.sin(fy * math.pi), np.sin(fx * math.pi))
    base = 8 + shade * 8 + np.random.default_rng(1).normal(0, 1.1, shade.shape)
    v = np.clip(1 - 0.8 * (((x - W / 2) / W) ** 2 + ((y - H * 0.47) / H) ** 2 * 1.4), 0.22, 1)
    arr = np.stack([base * 1.06, base, base * 1.08], -1) * v[..., None]
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")
    rng = random.Random(5)
    tr = Image.new("RGBA", (W, H))
    d = ImageDraw.Draw(tr)
    for side in (-1, 1):                       # circuit traces on both sides
        for _ in range(14):
            yy = rng.randint(300, 1850)
            xx = W / 2 + side * rng.randint(900, 1250)
            pts = [(xx, yy)]
            for _ in range(rng.randint(2, 4)):
                L = rng.randint(120, 420)
                xx += side * L
                if rng.random() < 0.5:
                    yy += rng.choice([-1, 1]) * L * 0.6
                pts.append((xx, yy))
            a = rng.randint(60, 170)
            d.line(pts, fill=(255, 30, 36, a), width=rng.choice([2, 3, 4]))
            ex, ey = pts[-1]
            d.ellipse((ex - 7, ey - 7, ex + 7, ey + 7), fill=(255, 60, 60, a))
    img.alpha_composite(tr.filter(ImageFilter.GaussianBlur(5)))
    img.alpha_composite(tr)
    bloom = Image.new("RGBA", (W, H))
    ImageDraw.Draw(bloom).ellipse((W * 0.24, H * 0.1, W * 0.76, H * 0.9), fill=(190, 0, 8, 150))
    img.alpha_composite(bloom.filter(ImageFilter.GaussianBlur(300)))
    em = Image.new("RGBA", (W, H))
    d = ImageDraw.Draw(em)
    for _ in range(160):                      # embers
        ex, ey = rng.gauss(W / 2, 800), rng.gauss(H * 0.55, 450)
        r = rng.choice([2, 2, 3, 4, 5])
        d.ellipse((ex - r, ey - r, ex + r, ey + r), fill=(255, rng.randint(40, 120), 40, rng.randint(90, 230)))
    img.alpha_composite(em.filter(ImageFilter.GaussianBlur(1.2)))
    e = Image.open(os.path.join(SRC, "emblem.png")).convert("RGBA")
    s = 1240 / e.height
    e = e.resize((int(e.width * s), int(e.height * s)), Image.LANCZOS).filter(ImageFilter.UnsharpMask(2, 50, 2))
    ex, ey = (W - e.width) // 2, int(H * 0.47 - e.height / 2)
    for colour, off, blur in (((0, 0, 0, 200), (18, 26), 30), ((230, 20, 30, 140), (0, 0), 45)):
        layer = Image.new("RGBA", (W, H))
        layer.paste(colour, (ex + off[0], ey + off[1]), e.getchannel("A"))
        img.alpha_composite(layer.filter(ImageFilter.GaussianBlur(blur)))
    img.alpha_composite(e, (ex, ey))
    img.convert("RGB").save(os.path.join(OUT, "wallpaper.png"), optimize=True)


# ------------------------------------------------------------------ videos
def make_startup():
    src = os.path.join(SRC, "boot-video.mp4")
    tmp = tempfile.mkdtemp()
    subprocess.run(["ffmpeg", "-loglevel", "error", "-i", src, os.path.join(tmp, "f%04d.png")], check=True)
    first, last = 113, 240                 # 4.67 s to the end: after the handheld has landed
    x0, x1, y0, y1 = 236, 450, 126, 326    # handheld + spikes
    W = 1280
    mx0, mx1 = W - x1, W - x0               # same spot on the right side, mirrored
    h, w = y1 - y0, x1 - x0
    m = np.zeros((h, w), np.float32)
    cv2.rectangle(m, (14, 14), (w - 14, h - 14), 1, -1)
    a = cv2.GaussianBlur(m, (0, 0), 9)[..., None]
    out = os.path.join(tmp, "o")
    os.makedirs(out)
    for k, i in enumerate(range(first, last + 1)):
        f = cv2.imread(os.path.join(tmp, f"f{i:04d}.png")).astype(np.float32)
        mirror = f[y0:y1, mx0:mx1][:, ::-1]
        f[y0:y1, x0:x1] = f[y0:y1, x0:x1] * (1 - a) + mirror * a
        cv2.imwrite(os.path.join(out, f"f{k + 1:04d}.png"), np.clip(f, 0, 255).astype(np.uint8))
    start = (first - 1) / 24
    dur = (last - first + 1) / 24
    subprocess.run([
        "ffmpeg", "-loglevel", "error", "-y", "-framerate", "24", "-i", os.path.join(out, "f%04d.png"),
        "-ss", f"{start:.3f}", "-t", f"{dur:.3f}", "-i", src, "-map", "0:v", "-map", "1:a",
        "-vf", f"fade=t=in:st=0:d=0.25,fade=t=out:st={dur - 0.4:.2f}:d=0.4",
        "-af", f"afade=t=in:st=0:d=0.15,afade=t=out:st={dur - 0.5:.2f}:d=0.5",
        "-c:v", "libvpx", "-b:v", "5M", "-crf", "6", "-pix_fmt", "yuv420p",
        "-c:a", "libvorbis", "-q:a", "5", "-shortest", os.path.join(OUT, "startup.webm")], check=True)
    shutil.rmtree(tmp)


def make_suspend(shield):
    """1 s: the shield glows once, then fades to black."""
    import math
    W = 450
    logo = square(shield, 300, pad=0)
    glow = logo.filter(ImageFilter.GaussianBlur(18))
    tmp = tempfile.mkdtemp()
    for i in range(30):
        t = i / 30
        pulse = math.sin(min(1, t / 0.5) * math.pi)
        frame = Image.new("RGBA", (W, W), (6, 6, 8, 255))
        r, g, b, al = glow.split()
        al = al.point(lambda v: int(v * (0.4 + 0.8 * pulse)))
        frame.alpha_composite(Image.merge("RGBA", (r, g, b, al)), (75, 75))
        frame.alpha_composite(logo, (75, 75))
        k = max(0.0, min(1.0, (t - 0.45) / 0.55))
        frame = Image.blend(frame, Image.new("RGBA", (W, W), (0, 0, 0, 255)), k)
        frame.convert("RGB").save(os.path.join(tmp, f"f{i:04d}.png"))
    subprocess.run([
        "ffmpeg", "-loglevel", "error", "-y", "-framerate", "30", "-i", os.path.join(tmp, "f%04d.png"),
        "-f", "lavfi", "-t", "1", "-i", "anullsrc=r=48000:cl=mono",
        "-c:v", "libvpx", "-b:v", "2M", "-crf", "8", "-pix_fmt", "yuv420p",
        "-c:a", "libvorbis", "-shortest", os.path.join(OUT, "suspend.webm")], check=True)
    shutil.rmtree(tmp)


if __name__ == "__main__":
    shield = cut_shield()
    word = cut_wordmark()
    make_logos(shield, word)
    print("logos done")
    make_wallpaper()
    print("wallpaper done")
    make_suspend(shield)
    print("suspend video done")
    make_startup()
    print("startup video done")
