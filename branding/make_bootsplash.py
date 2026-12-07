#!/usr/bin/env python3
"""
HammerDeck Steam startup video and the boot screen's disk-password box.

(The boot and shutdown screens themselves are drawn at 4K by make_bootscreen.py.
source/boot-splash.mp4, the Gemini "anvil builds itself" video they used to be cut
from, is kept for reference.)

Steam startup video, from source/startup-video.mp4 (Gemini: a bolt hits the
emblem, the hammer strikes the anvil, the "BOOTING SYSTEM" bar fills):
  build_files/branding/startup.webm, from 1 s to the end, with fades.

Password box: build_files/branding/plymouth/prompt.png and bullet.png, shown by
the Plymouth script when an encrypted disk needs unlocking.

Needs Pillow and ffmpeg. Run from the repo root: python3 branding/make_bootsplash.py
"""
import os
import subprocess

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
STARTUP_SRC = os.path.join(HERE, "source", "startup-video.mp4")
BRANDING = os.path.join(HERE, "..", "build_files", "branding")
OUT = os.path.join(HERE, "..", "build_files", "branding", "plymouth")


def startup_video():
    start = 1.0
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                STARTUP_SRC], capture_output=True, text=True, check=True).stdout) - start
    subprocess.run([
        "ffmpeg", "-loglevel", "error", "-y", "-ss", f"{start}", "-t", f"{dur:.3f}", "-i", STARTUP_SRC,
        "-vf", f"fade=t=in:st=0:d=0.25,fade=t=out:st={dur - 0.4:.2f}:d=0.4",
        "-af", f"afade=t=in:st=0:d=0.15,afade=t=out:st={dur - 0.5:.2f}:d=0.5",
        "-c:v", "libvpx", "-b:v", "5M", "-crf", "6", "-pix_fmt", "yuv420p",
        "-c:a", "libvorbis", "-q:a", "5", os.path.join(BRANDING, "startup.webm")], check=True)
    print("startup video:", round(dur, 2), "s")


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
    startup_video()
