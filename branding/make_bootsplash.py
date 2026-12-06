#!/usr/bin/env python3
"""
HammerDeck boot screen (Plymouth) and Steam startup video.

Boot screen, from source/boot-splash.mp4 (Gemini, 1280x720, 24 fps, 10 s: the
hammer strikes the anvil, then HAMMERDECK OS and a "BOOTING SYSTEM" bar fill):
  build_files/branding/plymouth/frame-N.png, 120 frames at 12 fps, 1920x1080
  (enlarged once here with Lanczos plus a light sharpen, which looks crisper than
  Plymouth enlarging a smaller frame at boot), 256 colours (keeps the boot image
  smaller: about 85 MB), plus prompt.png and bullet.png for
  the disk-password box. The Plymouth script plays them once and then loops
  the calm last second (full bar) until the desktop is ready.

Shutdown screen, also from source/boot-splash.mp4: the second half played
backwards (the bar drains, the strike un-happens) with "SHUTTING DOWN..."\nin place of "BOOTING SYSTEM...", then a fade to black:
  build_files/branding/plymouth-off/off-N.png, 80 frames at 12 fps. These live
  outside the boot theme folder (installed to /usr/share/hammerdeck/plymouth-off)
  so they don't make the boot image bigger; Plymouth only needs them at shutdown.

Steam startup video, from source/startup-video.mp4 (Gemini, lightning hits the
logo): build_files/branding/startup.webm, the last 6 s with fades. That video
shows a Steam Deck icon at the top left from about 4 s on. Its controls are
redrawn as a generic handheld (D-pad and stick on the left, four face buttons
and stick on the right): the Deck's look is worked out from the frames
themselves (the darkest value of each pixel over the last 4.5 s, so passing
lightning is left out), a new version of that look is drawn, and each frame
gets the difference added. The lightning that crosses it stays. The video's
misspelt "HAMMERDECK Linuk" line gets the "x" from "Linux OS" in place of its "k".

Needs Pillow, numpy, ffmpeg. Run from the repo root: python3 branding/make_bootsplash.py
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
BOX = (230, 115, 460, 315)   # area around the handheld icon (x0, y0, x1, y1)
APPEARS = 99                 # first frame (1-based) where the icon starts fading in


def enlarge(im):
    """A source frame at FRAME size: Lanczos, then a light sharpen so the
    enlarged edges stay crisp."""
    im = im.resize(FRAME, Image.LANCZOS)
    return im.filter(ImageFilter.UnsharpMask(radius=1.6, percent=55, threshold=2))


def load_frames(tmp, src):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, os.path.join(tmp, "%03d.png")], check=True)
    return sorted(glob.glob(os.path.join(tmp, "*.png")))


def icon_strength(crops, bg, deck):
    """How visible the icon is in each frame (0..1), by projecting onto the icon's look."""
    d = (deck - bg)
    sil = np.abs(d).max(axis=2) > 6
    dd = d[sil].ravel()
    out = []
    for i, f in enumerate(crops):
        if i + 1 < APPEARS:
            out.append(0.0)
            continue
        v = (f - bg)[sil].ravel()
        out.append(float(np.clip((v * dd).sum() / max((dd * dd).sum(), 1), 0, 1)))
    return out


def new_icon(deck):
    """The icon with its side panels repainted as a generic handheld."""
    H, W = deck.shape[:2]
    S = 4
    mk = Image.new("L", (W * S, H * S), 0)
    d = ImageDraw.Draw(mk)
    d.rounded_rectangle((30 * S, 64 * S, 191 * S, 126 * S), 10 * S, fill=255)
    d.rectangle((61 * S, 0, 160 * S, H * S), fill=0)          # keep the screen
    mk = mk.resize((W, H), Image.LANCZOS)
    yy = np.arange(H)[:, None].repeat(W, 1).astype(np.float32)
    t = np.clip((yy - 64) / 62, 0, 1)[..., None]
    body = np.array([62, 52, 55], np.float32) * (1 - t) + np.array([34, 24, 27], np.float32) * t
    body += np.random.default_rng(0).normal(0, 2.2, body.shape)

    ov = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    g = ImageDraw.Draw(ov)
    red, dark = (215, 35, 45, 255), (26, 20, 22, 255)

    def R(*v):
        return tuple(round(x * S) for x in v)

    def cross(cx, cy, a, b):
        for r in ((cx - b, cy - a, cx + b, cy + a), (cx - a, cy - b, cx + a, cy + b)):
            g.rectangle(R(*r), fill=red)
        for r in ((cx - b + 1, cy - a + 1, cx + b - 1, cy + a - 1), (cx - a + 1, cy - b + 1, cx + a - 1, cy + b - 1)):
            g.rectangle(R(*r), fill=dark)

    def stick(cx, cy, r):
        g.ellipse(R(cx - r - 2, cy - r - 2, cx + r + 2, cy + r + 2), fill=(40, 32, 35, 255))
        g.ellipse(R(cx - r, cy - r, cx + r, cy + r), fill=dark, outline=red, width=S)
        g.ellipse(R(cx - r + 3, cy - r + 3, cx + r - 3, cy + r - 3), fill=(50, 42, 45, 255))

    cross(45.5, 81, 8, 3)
    stick(45.5, 108, 7)
    for dx, dy in ((0, -6), (-6, 0), (6, 0), (0, 6)):
        g.ellipse(R(176 + dx - 3, 81 + dy - 3, 176 + dx + 3, 81 + dy + 3), fill=dark, outline=red, width=S)
    stick(176, 108, 7)

    glow = ov.filter(ImageFilter.GaussianBlur(3 * S)).resize((W, H), Image.LANCZOS)
    ov = ov.resize((W, H), Image.LANCZOS)
    M = np.array(mk, np.float32)[..., None] / 255
    new = deck * (1 - M) + body * M
    ga = np.array(glow).astype(np.float32)
    new += ga[..., :3] * (ga[..., 3:] / 255) * 0.35 * M
    oa = np.array(ov).astype(np.float32)
    A = oa[..., 3:] / 255
    new = new * (1 - A) + oa[..., :3] * A
    return new, np.maximum(M[..., 0], A[..., 0])[..., None]


K_BOX = (700, 541, 714, 557)   # the "k" of the misspelt "HAMMERDECK Linuk" line (x0, y0, x1, y1)
X_SHIFT = (63, 25)             # from there up-left to the "x" of "Linux OS" in the line above
K_REF = 103                    # a frame (1-based) where both lines are clean and fully shown
K_LAST = 200                   # after this the line fades into "SYSTEM OPERATIONAL": leave it


def linux_fix(paths):
    """Turns "Linuk" into "Linux": the k is painted out and the x from "Linux OS"
    (same font and size) is put in its place. Returns the change for the k's box
    and how strongly it applies to each frame (the line fades in and out)."""
    import cv2
    x0, y0, x1, y1 = K_BOX
    dx, dy = X_SHIFT
    ref = cv2.imread(paths[K_REF - 1])

    def lettering(box):
        bx0, by0, bx1, by1 = box
        r = ref[by0:by1, bx0:bx1].astype(int)
        m = np.zeros(ref.shape[:2], np.uint8)
        m[by0:by1, bx0:bx1] = ((r.min(axis=2) > 70) & (r.max(axis=2) - r.min(axis=2) < 70)) * 255
        return cv2.dilate(m, np.ones((3, 3), np.uint8))

    R = ref.astype(np.float32)
    mk = lettering(K_BOX)
    no_k = cv2.inpaint(ref, mk, 3, cv2.INPAINT_TELEA).astype(np.float32)
    xbox = (x0 - dx, y0 - dy, x1 - dx, y1 - dy)
    mx = lettering(xbox)
    no_x = cv2.inpaint(ref, mx, 3, cv2.INPAINT_TELEA).astype(np.float32)
    x_add = (R - no_x)[xbox[1]:xbox[3], xbox[0]:xbox[2]] * (mx[xbox[1]:xbox[3], xbox[0]:xbox[2]] > 0)[..., None]
    delta = no_k[y0:y1, x0:x1] + x_add - R[y0:y1, x0:x1]

    # strength per frame: how much of the reference k is there (grey only, so
    # red lightning passing over doesn't count)
    k_ref = (R - no_k).min(axis=2)[y0:y1, x0:x1]
    sel = mk[y0:y1, x0:x1] > 0
    bg = R.min(axis=2)[y0:y1, x0:x1] - k_ref
    strength = []
    for n, p in enumerate(paths):
        if n + 1 > K_LAST:
            strength.append(0.0)
            continue
        f = cv2.imread(p).astype(np.float32).min(axis=2)[y0:y1, x0:x1]
        s = ((f - bg)[sel] * k_ref[sel]).sum() / max((k_ref[sel] ** 2).sum(), 1)
        strength.append(float(np.clip(s, 0, 1)))
    return delta[..., ::-1], strength          # BGR -> RGB


def startup_video():
    tmp = tempfile.mkdtemp()
    try:
        paths = load_frames(tmp, STARTUP_SRC)
        x0, y0, x1, y1 = BOX
        crops = [np.array(Image.open(p).convert("RGB"))[y0:y1, x0:x1].astype(np.float32) for p in paths]
        bg = np.mean(crops[0:30], axis=0)
        deck = np.min(np.stack(crops[130:240]), axis=0)
        alpha = icon_strength(crops, bg, deck)
        new, P = new_icon(deck)
        delta = (new - deck) * P
        k_delta, k_strength = linux_fix(paths)
        kx0, ky0, kx1, ky1 = K_BOX
        first = 97                                  # last 6 s (frames 97..240)
        out = os.path.join(tmp, "o")
        os.makedirs(out)
        for k, i in enumerate(range(first - 1, len(paths))):
            im = np.array(Image.open(paths[i]).convert("RGB")).astype(np.float32)
            im[y0:y1, x0:x1] += delta * alpha[i]
            im[ky0:ky1, kx0:kx1] += k_delta * k_strength[i]
            Image.fromarray(im.clip(0, 255).astype(np.uint8)).save(os.path.join(out, f"f{k + 1:04d}.png"))
        start = (first - 1) / 24
        dur = (len(paths) - first + 1) / 24
        subprocess.run([
            "ffmpeg", "-loglevel", "error", "-y", "-framerate", "24", "-i", os.path.join(out, "f%04d.png"),
            "-ss", f"{start:.3f}", "-t", f"{dur:.3f}", "-i", STARTUP_SRC, "-map", "0:v", "-map", "1:a?",
            "-vf", f"fade=t=in:st=0:d=0.25,fade=t=out:st={dur - 0.4:.2f}:d=0.4",
            "-af", f"afade=t=in:st=0:d=0.15,afade=t=out:st={dur - 0.5:.2f}:d=0.5",
            "-c:v", "libvpx", "-b:v", "5M", "-crf", "6", "-pix_fmt", "yuv420p",
            "-c:a", "libvorbis", "-q:a", "5", "-shortest", os.path.join(BRANDING, "startup.webm")], check=True)
        print("startup video:", round(dur, 2), "s")
    finally:
        shutil.rmtree(tmp)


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


def _font(size):
    from PIL import ImageFont
    # Roboto variable font (google/fonts: ofl/roboto/Roboto[wdth,wght].ttf); HD_ROBOTO overrides the path
    rob = os.environ.get("HD_ROBOTO", "/usr/share/fonts/truetype/google-fonts/ofl/roboto/Roboto[wdth,wght].ttf")
    if os.path.exists(rob):
        f = ImageFont.truetype(rob, size)
        f.set_variation_by_axes([700, 80])          # bold, a bit condensed
        return f
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf",
              "/usr/share/fonts/dejavu-sans-fonts/DejaVuSansCondensed-Bold.ttf"):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def shutdown_frames():
    """The boot video's second half backwards with "SHUTTING DOWN..." in place of
    "BOOTING SYSTEM...", then a fade to black."""
    import cv2
    out = os.path.join(BRANDING, "plymouth-off")
    tmp = tempfile.mkdtemp()
    try:
        paths = load_frames(tmp, BOOT_SRC)
        seq = list(range(len(paths) - 1, 96 - 1, -2))[:72]      # backwards from the end, 12 fps
        # The "BOOTING SYSTEM..." lettering (light grey, about 213x16 px) drifts a few
        # pixels during the video, so it is found again in every frame: a mask taken
        # from one frame leaves bits of the old text showing in the others.
        x0, y0, x1, y1 = 525, 518, 758, 552
        k5 = np.ones((7, 7), np.uint8)

        def lettering(bgr):
            r = bgr[y0:y1, x0:x1].astype(int)
            m = np.zeros(bgr.shape[:2], np.uint8)
            m[y0:y1, x0:x1] = ((r.min(axis=2) > 110) & (r.max(axis=2) - r.min(axis=2) < 50)) * 255
            return m

        def faint(bgr):
            """Dim lettering too (it fades in near the start of the video): thin
            strokes that are greyer and brighter than what's right around them."""
            r = bgr[y0:y1, x0:x1].astype(int)
            lo = r.min(axis=2).astype(np.uint8)
            top = cv2.morphologyEx(lo, cv2.MORPH_TOPHAT, np.ones((9, 9), np.uint8))
            m = np.zeros(bgr.shape[:2], np.uint8)
            m[y0:y1, x0:x1] = ((top > 18) & (r.max(axis=2) - r.min(axis=2) < 60)) * 255
            return m

        calm = lettering(cv2.imread(paths[-1]))
        srcs = [cv2.imread(paths[i]) for i in seq]
        masks = [cv2.dilate(lettering(b) | faint(b) | calm, k5) for b in srcs]
        # centre of the lettering per frame; frames where it can't be measured (the
        # flash, sparks across it) take the neighbours' value
        centres = []
        for b in srcs:
            ys, xs = np.nonzero(lettering(b))
            ok = len(xs) > 300 and 195 <= xs.max() - xs.min() <= 225 and 12 <= ys.max() - ys.min() <= 20
            centres.append(((xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2) if ok else None)
        known = [k for k, c in enumerate(centres) if c]
        for k, c in enumerate(centres):
            if c is None:
                a = max([j for j in known if j < k], default=None)
                b = min([j for j in known if j > k], default=None)
                a, b = (a if a is not None else b), (b if b is not None else a)
                t = 0 if a == b else (k - a) / (b - a)
                centres[k] = tuple(centres[a][n] * (1 - t) + centres[b][n] * t for n in (0, 1))
        # the old lettering is painted out at the source size, the frame enlarged,
        # and the new text drawn at full size so it's sharp
        scale = FRAME[0] / srcs[0].shape[1]
        font = _font(round(22 * scale))
        text = "SHUTTING DOWN..."

        def retitle(bgr, mask, centre):
            bgr = cv2.inpaint(bgr, mask, 5, cv2.INPAINT_TELEA)
            im = enlarge(Image.fromarray(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)))
            d = ImageDraw.Draw(im)
            bb = d.textbbox((0, 0), text, font=font)
            cx, cy = ((centre[0] + 0.5) * scale - 0.5, (centre[1] + 0.5) * scale - 0.5)
            d.text((cx - (bb[2] - bb[0]) / 2 - bb[0], cy - (bb[3] - bb[1]) / 2 - bb[1]), text,
                   font=font, fill=(214, 214, 218))
            return im

        if os.path.isdir(out):
            shutil.rmtree(out)
        os.makedirs(out)
        frames = [retitle(b, m, c) for b, m, c in zip(srcs, masks, centres)]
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
