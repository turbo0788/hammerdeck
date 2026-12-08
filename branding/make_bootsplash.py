#!/usr/bin/env python3
"""
The boot screen's disk-password box: build_files/branding/plymouth/prompt.png
and bullet.png, shown by the Plymouth script when an encrypted disk needs unlocking.

(The boot and shutdown screens are drawn by make_bootscreen.py, the Steam Game Mode
videos by make_steam_videos.py. source/boot-splash.mp4 and source/startup-video.mp4,
the Gemini videos they used to come from, are kept for reference.)

Needs Pillow. Run from the repo root: python3 branding/make_bootsplash.py
"""
import os

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
STARTUP_SRC = os.path.join(HERE, "source", "startup-video.mp4")
BRANDING = os.path.join(HERE, "..", "build_files", "branding")
OUT = os.path.join(HERE, "..", "build_files", "branding", "plymouth")


def prompt_images():
    """Password box and bullet as images, so they show even without Plymouth's text plugin."""
    from PIL import ImageFont
    font = None
    for f in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
              "/usr/share/fonts/dejavu-sans-fonts/DejaVuSans-Bold.ttf",
              "/usr/share/fonts/google-noto/NotoSans-Bold.ttf"):     # HammerDeck/Bazzite has no DejaVu
        if os.path.exists(f):
            font = ImageFont.truetype(f, 26)
            break
    font = font or ImageFont.load_default()
    W, H = 640, 120
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((2, 2, W - 3, H - 3), 14, fill=(12, 8, 10, 225), outline=(215, 35, 45, 255), width=3)
    txt = "ENTER DISK PASSWORD"
    tw = d.textlength(txt, font=font)
    d.text(((W - tw) / 2, 18), txt, font=font, fill=(235, 235, 235, 255))
    d.rounded_rectangle((40, 64, W - 40, 100), 8, fill=(30, 22, 25, 255), outline=(110, 30, 36, 255), width=2)
    im.save(os.path.join(OUT, "prompt.png"))
    b = Image.new("RGBA", (18, 18), (0, 0, 0, 0))
    ImageDraw.Draw(b).ellipse((1, 1, 16, 16), fill=(235, 40, 50, 255))
    b.save(os.path.join(OUT, "bullet.png"))


if __name__ == "__main__":
    prompt_images()
