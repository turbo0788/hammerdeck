#!/usr/bin/env python3
"""
HammerDeck branding: turns the Gemini artwork in branding/source/ into the
files the image build uses (build_files/branding/).

Sources (branding/source/):
  asset-sheet.jpg ... Gemini "Branding & OS utility assets" sheet. The HD shield
                      and the HAMMERDECK OS lettering are cut out of its center.
  wallpaper.jpg ..... Gemini hammer + HD + HAMMERDECK artwork. The handheld's
                      Steam Deck parts (trackpad, pill buttons, speaker grilles) are
                      painted out, and its right half (stick + buttons) is covered
                      with a HammerDeck armour plate.
  boot-video.mp4 .... Gemini boot animation (10 s). Trimmed to the last 5.3 s,
                      and the handheld that slides in at 4.5 s is covered with a
                      mirrored copy of the right side of each frame.

Outputs (build_files/branding/):
  hammerdeck-logo.png / -512.png ... HD shield, transparent (icons, About screen)
  hammerdeck-logo.svg ............. same, wrapped as SVG (square)
  hammerdeck-logo-white.svg ....... white silhouette version
  watermark.png ................... boot splash: shield + HAMMERDECK OS
  wallpaper.png ................... 3840x2160 desktop / login / lock screen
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
def rrect(mask, x0, y0, x1, y1, r):
    cv2.rectangle(mask, (x0 + r, y0), (x1 - r, y1), 255, -1)
    cv2.rectangle(mask, (x0, y0 + r), (x1, y1 - r), 255, -1)
    for c in [(x0 + r, y0 + r), (x1 - r, y0 + r), (x0 + r, y1 - r), (x1 - r, y1 - r)]:
        cv2.circle(mask, c, r, 255, -1)


def armor_plate(im):
    """Cover the handheld's right half (where its stick and buttons were) with an
    angular armour plate in the HammerDeck style, so nothing reads as a game console."""
    import math
    from PIL import ImageDraw
    x0, y0, x1, y1 = 1678, 394, 1902, 758
    pw, ph = x1 - x0, y1 - y0
    rng = np.random.default_rng(7)
    g = np.linspace(0, 1, ph)[:, None]
    col = np.array([50, 50, 56]) * (1 - g)[..., None] + np.array([20, 20, 24]) * g[..., None]
    col = np.repeat(col, pw, axis=1)
    brush = cv2.GaussianBlur(rng.normal(0, 1, (ph, pw)).astype(np.float32), (0, 0), sigmaX=12, sigmaY=0.6)
    col = col + brush[..., None] * 6 + rng.normal(0, 2.2, (ph, pw, 1))
    plate = Image.fromarray(np.clip(col, 0, 255).astype(np.uint8)).convert("RGBA")
    d = ImageDraw.Draw(plate)
    c, ins, s = 18, 16, 8
    poly = [(ins + c, ins), (pw - ins - c, ins), (pw - ins, ins + c), (pw - ins, ph - ins - c),
            (pw - ins - c, ph - ins), (ins + c, ph - ins), (ins, ph - ins - c), (ins, ins + c)]
    d.polygon(poly, fill=(34, 34, 40, 255), outline=(10, 10, 12, 255))
    glow = Image.new("RGBA", (pw, ph))
    gd = ImageDraw.Draw(glow)
    seam = [(ins + c + s, ins + s), (pw - ins - c - s, ins + s), (pw - ins - s, ins + c + s),
            (pw - ins - s, ph - ins - c - s), (pw - ins - c - s, ph - ins - s), (ins + c + s, ph - ins - s),
            (ins + s, ph - ins - c - s), (ins + s, ins + c + s)]
    gd.line(seam + [seam[0]], fill=(230, 30, 40, 255), width=3)
    cx, cy = pw // 2, 108

    def hexagon(r):
        return [(cx + r * math.cos(math.radians(60 * i + 30)), cy + r * math.sin(math.radians(60 * i + 30)))
                for i in range(6)]
    d.polygon(hexagon(40), fill=(22, 22, 26, 255), outline=(70, 70, 78, 255))
    gd.polygon(hexagon(24), fill=(230, 30, 40, 255))
    for i in range(5):
        yy = 200 + i * 22
        gd.polygon([(52, yy), (pw - 52, yy), (pw - 60, yy + 9), (60, yy + 9)], fill=(220, 28, 38, 255))
    soft = glow.filter(ImageFilter.GaussianBlur(7))
    plate.alpha_composite(soft)
    plate.alpha_composite(soft)
    plate.alpha_composite(glow)
    ImageDraw.Draw(plate).polygon(hexagon(9), fill=(255, 150, 150, 255))
    # wear: blotches, grain, scratches, bevel
    reg = np.array(plate.convert("RGB")).astype(np.float32)
    rng = np.random.default_rng(11)
    blot = cv2.GaussianBlur(rng.normal(0, 1, (ph, pw)).astype(np.float32), (0, 0), 9)
    blot = (blot - blot.min()) / (blot.max() - blot.min())
    reg *= (0.82 + 0.25 * blot)[..., None]
    reg += rng.normal(0, 3.5, reg.shape)
    sc = np.zeros((ph, pw), np.uint8)
    for _ in range(26):
        x = int(rng.integers(0, pw)); y = int(rng.integers(0, ph))
        L = int(rng.integers(8, 30)); a = rng.uniform(-0.6, 0.6)
        cv2.line(sc, (x, y), (int(x + L * np.cos(a)), int(y + L * np.sin(a))), 255, 1)
    reg += (sc[..., None] / 255.0) * 28
    for i in range(5):
        reg[i, :] += (5 - i) * 7
        reg[ph - 1 - i, :] -= (5 - i) * 6
    plate = Image.fromarray(np.clip(reg, 0, 255).astype(np.uint8))
    m = Image.new("L", (pw, ph), 0)
    md = ImageDraw.Draw(m)
    md.rounded_rectangle((0, 0, pw - 1, ph - 1), radius=34, fill=255)
    md.rectangle((0, 0, 40, ph), fill=255)
    md.rectangle((0, ph - 40, pw, ph), fill=255)
    im = im.copy()
    im.paste(plate, (x0, y0), m.filter(ImageFilter.GaussianBlur(2)))
    return im


def make_wallpaper():
    orig = cv2.imread(os.path.join(SRC, "wallpaper.jpg"))
    img = orig.astype(np.float32)
    H, W = img.shape[:2]
    body = np.zeros((H, W), np.uint8)
    cv2.rectangle(body, (1600, 400), (1830, 775), 255, -1)

    def plane_fill(src, mask):
        ring = (cv2.dilate(mask, np.ones((25, 25), np.uint8)) &
                ~cv2.dilate(mask, np.ones((11, 11), np.uint8)) & body)
        ys, xs = np.nonzero(ring)
        A = np.c_[xs, ys, np.ones_like(xs)]
        filled = src.copy()
        yy, xx = np.nonzero(cv2.dilate(mask, np.ones((11, 11), np.uint8)))
        for ch in range(3):
            v = src[ys, xs, ch]
            keep = np.abs(v - np.median(v)) < 25
            coef, *_ = np.linalg.lstsq(A[keep], v[keep], rcond=None)
            filled[yy, xx, ch] = coef[0] * xx + coef[1] * yy + coef[2]
        return filled

    out = img.copy()
    total = np.zeros((H, W), np.uint8)
    # trackpad, pill button under it, small pill button at the top
    for box in [(1688, 546, 1822, 674, 18), (1690, 678, 1768, 716, 12), (1766, 418, 1817, 444, 8)]:
        m = np.zeros((H, W), np.uint8)
        rrect(m, *box)
        f = plane_fill(img, m)
        a = cv2.GaussianBlur(cv2.dilate(m, np.ones((9, 9), np.uint8)), (15, 15), 0)[..., None] / 255.0
        out = out * (1 - a) + f * a
        total |= m
    small = np.zeros((H, W), np.uint8)
    rrect(small, 1695, 728, 1772, 770, 6)   # right speaker grille
    rrect(small, 810, 728, 872, 772, 6)     # left speaker grille
    for c in [(1849, 443), (1818, 476), (1880, 478), (1849, 510)]:   # button letters
        cv2.circle(small, c, 9, 255, -1)
    out = cv2.inpaint(np.clip(out, 0, 255).astype(np.uint8), small, 7, cv2.INPAINT_TELEA).astype(np.float32)
    g = cv2.GaussianBlur(cv2.dilate(total | small, np.ones((9, 9), np.uint8)), (9, 9), 0)[..., None] / 255.0
    out = np.clip(out + np.random.default_rng(1).normal(0, 5, out.shape) * g, 0, 255).astype(np.uint8)
    im = armor_plate(Image.fromarray(cv2.cvtColor(out, cv2.COLOR_BGR2RGB)))
    tw = round(H * 16 / 9)
    x = (W - tw) // 2
    im = im.crop((x, 0, x + tw, H)).resize((3840, 2160), Image.LANCZOS)
    im = im.filter(ImageFilter.UnsharpMask(radius=2, percent=60, threshold=2))
    im.save(os.path.join(OUT, "wallpaper.png"), optimize=True)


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
