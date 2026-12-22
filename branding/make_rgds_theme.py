#!/usr/bin/env python3
"""
Artwork for HammerDeck DS: the Batocera menu theme for the Anbernic RG DS (two
640x480 screens; Batocera's menu is on the top one).

Made from the HammerDeck intro video (branding/source/hammerdeck-intro.mp4: the
hammer striking the anvil in the forge) and the wallpaper's metal lettering
(forge.py), so the RG DS looks like the rest of HammerDeck.

Writes into rg-ds/hammerdeck-ds/ (drawn at 1280x960, twice the screen, so it stays
sharp if the RG DS is plugged into a TV):
  art/bg-system.jpg     the forge, blurred and darkened, behind the system carousel
  art/bg-list.jpg       the same, darker, behind the game lists
  art/band.png          neon band behind the carousel (when there's no system art)
  art/fade-system.png   dark-red fade over a system's artwork, with a neon line
                        under the logo (the CoinOPS-style system screen)
  art/fade-list.png     darkens a system's artwork behind its game list
  art/panel-list.png    neon panels for the game list and the game picture
  art/panel-basic.png   one wide panel (game list with no pictures)
  art/menu-frame.png    the menus' frame (nine-patch)
  logos/*.png           the systems' names in the HammerDeck metal lettering
  fonts/                Rajdhani (Open Font License), the HammerDeck OS lettering
and rg-ds/splash/hammerdeck.mp4 / .png, the start-up video and picture (640x480),
and rg-ds/boot/hammerdeck/boot-logo.png, the boot logo (see rg-ds/boot/boot-custom.sh).

The theme's XML is written by hand. Needs numpy, Pillow and opencv-python (the
branding venv), ffmpeg, and Chakra Petch Bold (the HammerDeck lettering in the
artwork) from github.com/google/fonts (ofl/chakrapetch) in HD_FONTS
(default ~/.cache/hammerdeck-branding/fonts). The theme's text font, Rajdhani, comes
from system_files/usr/share/fonts/hammerdeck. Run from anywhere:
    python3 branding/make_rgds_theme.py
"""
import os
import shutil
import subprocess
import tempfile

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import forge        # the wallpaper's metal lettering

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
VIDEO = os.path.join(HERE, "source", "hammerdeck-intro.mp4")
OUT = os.path.join(ROOT, "rg-ds")
THEME = os.path.join(OUT, "hammerdeck-ds")
FONTS = os.environ.get("HD_FONTS", os.path.expanduser("~/.cache/hammerdeck-branding/fonts"))
W, H = 1280, 960
RED = (255, 42, 42)

# Batocera system names -> what the carousel shows
SYSTEMS = {
    "nds": "NINTENDO DS",
    "gba": "GAME BOY ADVANCE",
    "gbc": "GAME BOY COLOR",
    "gb": "GAME BOY",
    "snes": "SUPER NINTENDO",
    "n64": "NINTENDO 64",
    "nes": "NINTENDO",
    "favorites": "FAVORITES",
    "lastplayed": "LAST PLAYED",
    "allgames": "ALL GAMES",
    "hammerdeck": "HAMMERDECK",
}


def frame(t):
    """One frame of the intro at t seconds, cropped to 4:3, as RGB at W x H."""
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "f.png")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(t), "-i", VIDEO, "-frames:v", "1",
                        "-vf", f"crop=ih*4/3:ih,scale={W}:{H}:flags=lanczos", p], check=True)
        return Image.open(p).convert("RGB")


def vignette(img, strength):
    xs = np.linspace(-1, 1, img.width)[None, :]
    ys = np.linspace(-1, 1, img.height)[:, None]
    v = np.clip(1 - strength * (xs ** 2 + ys ** 2) / 2, 0, 1)
    a = np.asarray(img, np.float32) * v[..., None]
    return Image.fromarray(a.astype(np.uint8))


def backgrounds():
    f = frame(7.5)
    sys_bg = f.filter(ImageFilter.GaussianBlur(7))
    sys_bg = Image.eval(sys_bg, lambda v: int(v * 0.55))
    save_jpg(vignette(sys_bg, 0.9), "art/bg-system.jpg")
    list_bg = f.filter(ImageFilter.GaussianBlur(18))
    list_bg = Image.eval(list_bg, lambda v: int(v * 0.26))
    save_jpg(vignette(list_bg, 1.0), "art/bg-list.jpg")


def save_jpg(img, rel):
    path = os.path.join(THEME, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    img.save(path, quality=88, optimize=True, progressive=True)
    print(f"{rel}: {img.width}x{img.height}, {os.path.getsize(path) / 1e3:.0f} kB")


def save_png(img, rel):
    path = os.path.join(THEME, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    img.save(path, optimize=True)
    print(f"{rel}: {img.width}x{img.height}, {os.path.getsize(path) / 1e3:.0f} kB")


def chamfer(box, c):
    x0, y0, x1, y1 = box
    return [(x0 + c, y0), (x1, y0), (x1, y1 - c), (x1 - c, y1), (x0, y1), (x0, y0 + c)]


def neon_panels(boxes, size=(W, H), c=26, fill=180):
    """Dark chamfered panels with a red neon edge and a soft glow (RGBA)."""
    w, h = size
    glow = Image.new("RGBA", size, (0, 0, 0, 0))
    g = ImageDraw.Draw(glow)
    for b in boxes:
        g.line(chamfer(b, c) + [chamfer(b, c)[0]], fill=RED + (200,), width=10, joint="curve")
    glow = glow.filter(ImageFilter.GaussianBlur(9))
    img = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for b in boxes:
        d.polygon(chamfer(b, c), fill=(8, 6, 7, fill))
    img = Image.alpha_composite(glow, img)
    d = ImageDraw.Draw(img)
    for b in boxes:
        pts = chamfer(b, c)
        d.line(pts + [pts[0]], fill=RED + (235,), width=3, joint="curve")
        # bright nodes on two corners, like the boot screen's circuit traces
        for (x, y) in (pts[0], pts[3]):
            d.ellipse((x - 5, y - 5, x + 5, y + 5), fill=(255, 120, 120, 255))
    return img


def band():
    """The dark band behind the carousel, fading out to the sides, with neon edges."""
    a = np.zeros((H, W), np.float32)
    y0, y1 = int(0.33 * H), int(0.67 * H)
    xs = np.linspace(0, 1, W)
    a[y0:y1] = np.clip(np.minimum(xs, 1 - xs) / 0.18, 0, 1)[None, :] * 0.7
    rgba = np.zeros((H, W, 4), np.uint8)
    rgba[..., 3] = (a * 255).astype(np.uint8)
    img = Image.fromarray(rgba, "RGBA")
    lines = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lines)
    for y in (y0, y1):
        d.line((0, y, W, y), fill=RED + (255,), width=3)
    glow = lines.filter(ImageFilter.GaussianBlur(8))
    fade = np.clip(np.minimum(xs, 1 - xs) / 0.25, 0, 1)
    out = Image.alpha_composite(img, glow)
    out = Image.alpha_composite(out, lines)
    arr = np.asarray(out).copy()
    arr[..., 3] = np.maximum(arr[..., 3] * (0.25 + 0.75 * fade[None, :]), 0).astype(np.uint8)
    save_png(Image.fromarray(arr, "RGBA"), "art/band.png")


def fades():
    """Over each system's artwork (copied from the CoinOPS theme by
    install-to-card): a fade from the left and the bottom so the logo and the
    text read clearly, and a red neon line under the logo; and a plain dark
    layer for the game lists."""
    xs = np.linspace(0, 1, W)[None, :]
    ys = np.linspace(0, 1, H)[:, None]
    left = 0.92 * (1 - np.clip(xs / 0.66, 0, 1)) ** 1.3
    bottom = 0.9 * np.clip((ys - 0.5) / 0.5, 0, 1) ** 1.2
    top = 0.55 * (1 - np.clip(ys / 0.16, 0, 1))
    a = 1 - (1 - left) * (1 - bottom) * (1 - top)
    rgba = np.zeros((H, W, 4), np.uint8)
    rgba[..., :3] = (10, 4, 5)
    rgba[..., 3] = (a * 255).astype(np.uint8)
    img = Image.fromarray(rgba, "RGBA")
    line = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    y = int(0.535 * H)
    ImageDraw.Draw(line).line((int(0.045 * W), y, int(0.62 * W), y), fill=RED + (255,), width=4)
    img = Image.alpha_composite(img, line.filter(ImageFilter.GaussianBlur(7)))
    img = Image.alpha_composite(img, line)
    save_png(img, "art/fade-system.png")
    save_png(Image.new("RGBA", (W, H), (10, 4, 5, 190)), "art/fade-list.png")


def menu_frame():
    """A small nine-patch for the menus: dark, chamfered, red edge."""
    s = 96
    img = neon_panels([(16, 16, s - 16, s - 16)], size=(s, s), c=14, fill=240)
    save_png(img, "art/menu-frame.png")


def logos():
    for name, text in SYSTEMS.items():
        rgba = forge.forge_title(text, 80)
        save_png(Image.fromarray(rgba, "RGBA"), f"logos/{name}.png")


def fonts():
    d = os.path.join(THEME, "fonts")
    os.makedirs(d, exist_ok=True)
    src = os.path.join(ROOT, "system_files", "usr", "share", "fonts", "hammerdeck")
    for f in ("Rajdhani-Medium.ttf", "Rajdhani-SemiBold.ttf", "Rajdhani-Bold.ttf"):
        shutil.copyfile(os.path.join(src, f), os.path.join(d, f))
    shutil.copyfile(os.path.join(src, "OFL-Rajdhani.txt"), os.path.join(d, "OFL.txt"))
    print("fonts: Rajdhani")


def splash():
    """The intro at the RG DS's 640x480 (4:3 middle of the 16:9 video), and one
    frame of it for boards that show a picture instead of a video. Cut to its first
    6 s (the strike and the glow), fading out: Batocera waits for the whole video
    before it loads the menu."""
    d = os.path.join(OUT, "splash")
    os.makedirs(d, exist_ok=True)
    vf = "crop=ih*4/3:ih,scale=640:480:flags=lanczos,fade=t=out:st=5.4:d=0.6,format=yuv420p"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", VIDEO, "-t", "6", "-vf", vf,
                    "-af", "afade=t=out:st=5.2:d=0.8", "-c:v", "libx264",
                    "-profile:v", "main", "-preset", "slow", "-crf", "20", "-r", "24",
                    "-c:a", "aac", "-b:a", "128k", "-ac", "2", "-movflags", "+faststart",
                    os.path.join(d, "hammerdeck.mp4")], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "7", "-i", VIDEO, "-frames:v", "1",
                    "-vf", "crop=ih*4/3:ih,scale=640:480:flags=lanczos",
                    os.path.join(d, "hammerdeck.png")], check=True)
    print("splash: hammerdeck.mp4, hammerdeck.png (640x480)")
    # Batocera's boot logo (top screen, while the video plays on the bottom one):
    # the lettering lit up, at twice the screen size (Batocera crops it to fit)
    os.makedirs(os.path.join(OUT, "boot", "hammerdeck"), exist_ok=True)
    frame(7).save(os.path.join(OUT, "boot", "hammerdeck", "boot-logo.png"), optimize=True)
    print("boot logo: boot/hammerdeck/boot-logo.png (1280x960)")


def main():
    backgrounds()
    band()
    fades()
    # game list (left) and picture + description (right), below the header
    save_png(neon_panels([(36, 150, 700, 870), (730, 150, 1244, 870)]), "art/panel-list.png")
    save_png(neon_panels([(36, 150, 1244, 870)]), "art/panel-basic.png")
    menu_frame()
    logos()
    fonts()
    splash()


if __name__ == "__main__":
    main()
