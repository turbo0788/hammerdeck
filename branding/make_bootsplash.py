#!/usr/bin/env python3
"""
HammerDeck boot screen, shutdown screen (Plymouth) and Steam startup video.

Boot screen, from source/boot-splash.mp4 (Gemini, 1280x720, 24 fps, 10 s: an
anvil builds itself out of metal plates and circuit lines, a red burst, then
HAMMERDECK OS / SYSTEM INITIALIZING...):
  build_files/branding/plymouth/frame-N.png, 120 frames at 12 fps, 1920x1080
  (enlarged once here with Lanczos plus a light sharpen, which looks crisper than
  Plymouth enlarging a smaller frame at boot), 256 colours, plus prompt.png and
  bullet.png for the disk-password box. The Plymouth script plays them once and
  then loops the calm last second until the desktop is ready.

Shutdown screen, also from source/boot-splash.mp4: played backwards from the end
(the anvil comes apart into plates and circuit lines) with "SHUTTING DOWN..." in
place of "SYSTEM INITIALIZING...", then a fade to black:
  build_files/branding/plymouth-off/off-N.png, 108 frames at 12 fps. These live
  outside the boot theme folder (installed to /usr/share/hammerdeck/plymouth-off)
  so they don't make the boot image bigger; Plymouth only needs them at shutdown.

Steam startup video, from source/startup-video.mp4 (Gemini: a bolt hits the
emblem, the hammer strikes the anvil, the "BOOTING SYSTEM" bar fills):
  build_files/branding/startup.webm, from 1 s to the end, with fades.

Needs Pillow, numpy, opencv, ffmpeg. Run from the repo root: python3 branding/make_bootsplash.py
"""
import glob
import os
import shutil
import subprocess
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
BOOT_SRC = os.path.join(HERE, "source", "boot-splash.mp4")
STARTUP_SRC = os.path.join(HERE, "source", "startup-video.mp4")
BRANDING = os.path.join(HERE, "..", "build_files", "branding")
OUT = os.path.join(HERE, "..", "build_files", "branding", "plymouth")

FRAME = (1920, 1080)         # boot and shutdown frame size (the source video is 1280x720)



def enlarge(im):
    """A source frame at FRAME size: Lanczos, then a light sharpen so the
    enlarged edges stay crisp."""
    im = im.resize(FRAME, Image.LANCZOS)
    return im.filter(ImageFilter.UnsharpMask(radius=1.6, percent=55, threshold=2))


def load_frames(tmp, src):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, os.path.join(tmp, "%03d.png")], check=True)
    return sorted(glob.glob(os.path.join(tmp, "*.png")))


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


def boot_frames():
    tmp = tempfile.mkdtemp()
    try:
        paths = load_frames(tmp, BOOT_SRC)
        if os.path.isdir(OUT):
            shutil.rmtree(OUT)
        os.makedirs(OUT)
        for k, i in enumerate(range(0, len(paths), 2)):          # 24 -> 12 fps
            fr = enlarge(Image.open(paths[i]).convert("RGB"))
            fr = fr.quantize(256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.FLOYDSTEINBERG)
            fr.save(os.path.join(OUT, f"frame-{k}.png"), optimize=True)
        print("boot frames:", len(os.listdir(OUT)))
    finally:
        shutil.rmtree(tmp)


def _font(size, weight=700, width=80):
    from PIL import ImageFont
    # Roboto variable font (google/fonts: ofl/roboto/Roboto[wdth,wght].ttf); HD_ROBOTO overrides the path
    rob = os.environ.get("HD_ROBOTO", "/usr/share/fonts/truetype/google-fonts/ofl/roboto/Roboto[wdth,wght].ttf")
    if os.path.exists(rob):
        f = ImageFont.truetype(rob, size)
        f.set_variation_by_axes([weight, width])
        return f
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf",
              "/usr/share/fonts/dejavu-sans-fonts/DejaVuSansCondensed-Bold.ttf"):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def shutdown_frames():
    """The boot video backwards from the end, with "SHUTTING DOWN..." in place of
    "SYSTEM INITIALIZING...", then a fade to black."""
    import cv2
    out = os.path.join(BRANDING, "plymouth-off")
    text = "SHUTTING DOWN..."
    # The grey subtitle sits under the red neon title and shrinks/moves as the
    # camera pulls back, so it is found again in every frame.
    X0, Y0, X1, Y1 = 400, 555, 880, 662

    def find(bgr):
        """Bounding box of the bright grey subtitle, or None when it's too dim to see."""
        box = bgr[Y0:Y1, X0:X1].astype(int)
        sub = (box.min(axis=2) > 120) & ((box.max(axis=2) - box.min(axis=2)) < 45)   # light grey, not red neon
        if sub.sum() < 150:
            return None
        ys, xs = np.nonzero(sub)
        w, h = xs.max() - xs.min() + 1, ys.max() - ys.min() + 1
        if not (250 <= w <= 460 and 12 <= h <= 34 and 9 <= w / h <= 28):    # glare or smoke, not the line
            return None
        return xs.min() + X0, ys.min() + Y0, xs.max() + X0, ys.max() + Y0

    def retitle(bgr, bbox, scale):
        bx0, by0, bx1, by1 = bbox
        # letters inside the box, bright or faint (it fades in and out): thin strokes
        # brighter and greyer than what's right around them
        x0, y0, x1, y1 = bx0 - 6, by0 - 6, bx1 + 7, by1 + 7
        r = bgr[y0:y1, x0:x1].astype(int)
        lo = r.min(axis=2).astype(np.uint8)
        top = cv2.morphologyEx(lo, cv2.MORPH_TOPHAT, np.ones((11, 11), np.uint8))
        sub = ((top > 14) | (lo > 120)) & ((r.max(axis=2) - r.min(axis=2)) < 60)
        mask = np.zeros(bgr.shape[:2], np.uint8)
        mask[y0:y1, x0:x1] = sub.astype(np.uint8) * 255
        mask = cv2.dilate(mask, np.ones((5, 5), np.uint8))
        level = float(lo[sub].mean()) if sub.any() else 0.0
        alpha = int(np.clip((level - 50) / 150, 0, 1) * 255)    # follows the subtitle's fade
        im = enlarge(Image.fromarray(cv2.cvtColor(cv2.inpaint(bgr, mask, 5, cv2.INPAINT_TELEA), cv2.COLOR_BGR2RGB)))
        if alpha < 8:
            return im
        # drawn at full size, same cap height and centre as the old lettering
        font = _font(max(8, round((by1 - by0 + 1) * 1.38 * scale)), weight=500, width=100)
        layer = Image.new("RGBA", im.size)
        d = ImageDraw.Draw(layer)
        bb = d.textbbox((0, 0), text, font=font)
        cx, cy = ((bx0 + bx1) / 2 + 0.5) * scale - 0.5, ((by0 + by1) / 2 + 0.5) * scale - 0.5
        d.text((cx - (bb[2] - bb[0]) / 2 - bb[0], cy - (bb[3] - bb[1]) / 2 - bb[1]), text,
               font=font, fill=(222, 222, 226, alpha))
        im = im.convert("RGBA")
        im.alpha_composite(layer)
        return im.convert("RGB")

    tmp = tempfile.mkdtemp()
    try:
        paths = load_frames(tmp, BOOT_SRC)
        scale = FRAME[0] / Image.open(paths[0]).size[0]
        if os.path.isdir(out):
            shutil.rmtree(out)
        os.makedirs(out)
        seq = list(range(len(paths) - 1, 40 - 1, -2))            # backwards from the end, 12 fps
        srcs = [cv2.imread(paths[i]) for i in seq]
        boxes = [find(b) for b in srcs]
        # Keep only detections that look like the whole line (the dots too, the usual
        # width-to-height ratio, near where the neighbours put it), then let the box
        # follow the camera smoothly: centre and height are interpolated between them.
        ratios = [(b[2] - b[0]) / (b[3] - b[1]) for b in boxes if b]
        r_med = float(np.median(ratios))
        good = [k for k, b in enumerate(boxes)
                if b and abs((b[2] - b[0]) / (b[3] - b[1]) - r_med) / r_med < 0.12]
        cys = np.array([(boxes[k][1] + boxes[k][3]) / 2 for k in good])
        good = [k for k, c in zip(good, cys) if abs(c - np.median(cys[max(0, good.index(k) - 4):good.index(k) + 5])) < 10]
        g = np.array(good)
        cx = np.array([(boxes[k][0] + boxes[k][2]) / 2 for k in good])
        cy = np.array([(boxes[k][1] + boxes[k][3]) / 2 for k in good])
        hh = np.array([boxes[k][3] - boxes[k][1] for k in good])
        last_seen = int(g.max())
        frames = []
        for k, b in enumerate(srcs):
            if k > last_seen + 6:              # earlier in the video: no subtitle yet
                frames.append(enlarge(Image.fromarray(cv2.cvtColor(b, cv2.COLOR_BGR2RGB))))
                continue
            x, y, h = (float(np.interp(k, g, v)) for v in (cx, cy, hh))
            w = h * r_med
            bbox = (round(x - w / 2), round(y - h / 2), round(x + w / 2), round(y + h / 2))
            frames.append(retitle(b, bbox, scale))
        last = frames[-1]
        for k in range(1, 9):                                    # fade to black
            frames.append(Image.blend(last, Image.new("RGB", last.size), k / 8))
        for k, fr in enumerate(frames):
            fr = fr.quantize(256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.FLOYDSTEINBERG)
            fr.save(os.path.join(out, f"off-{k}.png"), optimize=True)
        print("shutdown frames:", len(frames))
    finally:
        shutil.rmtree(tmp)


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
    boot_frames()
    shutdown_frames()
    prompt_images()
    startup_video()
