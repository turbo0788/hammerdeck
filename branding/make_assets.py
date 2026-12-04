#!/usr/bin/env python3
"""
HammerDeck branding generator.

Builds every HammerDeck artwork file from the three source SVGs in this folder
(hammer.svg, anvil.svg, glow.svg, sparks.svg):

  ../build_files/branding/hammerdeck-logo.svg / .png ... app / About-screen icon
  ../build_files/branding/hammerdeck-logo-square.svg ... KDE loading screen, start menu
  ../build_files/branding/hammerdeck-logo-white.svg .... white logo variant
  ../build_files/branding/watermark.png ................ boot splash logo (bottom of the boot screen)
  ../build_files/branding/wallpaper.png ................ 3840x2160 desktop / login / lock screen
  ../build_files/branding/startup.webm ................. Steam Gamemode boot video (1280x800, 4 s)
  ../build_files/branding/suspend.webm ................. Steam sleep animation (450x450, 1 s)

Needs: python3 with Pillow + numpy, rsvg-convert, ffmpeg (libvpx + libvorbis).
Run:  python3 make_assets.py
"""
import math
import os
import random
import re
import shutil
import subprocess
import tempfile

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "build_files", "branding")
os.makedirs(OUT, exist_ok=True)

RED = (255, 43, 43)
WHITE = (255, 255, 255)
PAD = 200            # source pieces are rendered with 200 units of padding on every side
SRC = 512            # source SVG coordinate space
PIVOT = (236, 250)   # logo pose: hammer rotated -18 deg around this point
POSE_DEG = 18        # PIL rotates counter-clockwise for positive angles

FONT_DIRS = ["/usr/share/fonts/opentype/inter", "/usr/share/fonts/inter",
             "/usr/share/fonts/truetype/inter", HERE]


def font(name, size):
    for d in FONT_DIRS:
        p = os.path.join(d, name)
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.truetype("DejaVuSans-Bold.ttf", size)


WORD_FONT = "InterDisplay-BlackItalic.otf"


# ---------------------------------------------------------------- SVG pieces
def svg_body(name):
    s = open(os.path.join(HERE, name)).read()
    return re.search(r"<svg[^>]*>(.*)</svg>", s, re.S).group(1)


def render_piece(name, scale):
    """Render a source SVG with padding so it can be rotated without clipping."""
    size = int((SRC + 2 * PAD) * scale)
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{-PAD} {-PAD} '
           f'{SRC + 2 * PAD} {SRC + 2 * PAD}" width="{size}" height="{size}">'
           f'{svg_body(name)}</svg>')
    with tempfile.NamedTemporaryFile("w", suffix=".svg", delete=False) as f:
        f.write(svg)
        tmp = f.name
    png = tmp + ".png"
    subprocess.run(["rsvg-convert", tmp, "-o", png], check=True)
    img = Image.open(png).convert("RGBA")
    os.remove(tmp)
    os.remove(png)
    return img


def to_px(pt, scale):
    return ((pt[0] + PAD) * scale, (pt[1] + PAD) * scale)


def rotate_about(img, deg, center):
    return img.rotate(deg, resample=Image.BICUBIC, center=center)


def rot_point(p, deg, c):
    """Rotate point p counter-clockwise (screen coords) by deg around c, matching PIL."""
    a = math.radians(-deg)
    x, y = p[0] - c[0], p[1] - c[1]
    return (c[0] + x * math.cos(a) - y * math.sin(a), c[1] + x * math.sin(a) + y * math.cos(a))


class Pieces:
    def __init__(self, scale):
        self.s = scale
        self.hammer_up = render_piece("hammer.svg", scale)
        self.anvil = render_piece("anvil.svg", scale)
        self.spark_lines = render_piece("sparks.svg", scale)
        self.glow = render_piece("glow.svg", scale)
        self.pivot_px = to_px(PIVOT, scale)
        self.hammer_pose = rotate_about(self.hammer_up, POSE_DEG, self.pivot_px)
        # play-button centre in the posed hammer (triangle centroid + translate(0 20))
        tri = ((206 + 292 + 206) / 3, (148 + 200 + 252) / 3 + 20)
        self.play_px = rot_point(to_px(tri, scale), POSE_DEG, self.pivot_px)
        self.impact_px = to_px((236, 356), scale)

    @property
    def size(self):
        return self.hammer_up.size

    def logo(self, glow=1.0, lines=True):
        img = Image.new("RGBA", self.size)
        img.alpha_composite(self.anvil)
        if glow > 0:
            img.alpha_composite(scale_alpha(self.glow, glow))
        if lines:
            img.alpha_composite(self.spark_lines)
        img.alpha_composite(self.hammer_pose)
        return img


def scale_alpha(img, k):
    if k == 1:
        return img
    r, g, b, a = img.split()
    a = a.point(lambda v: max(0, min(255, int(v * k))))
    return Image.merge("RGBA", (r, g, b, a))


def crop_logo(img, scale):
    """Crop a padded logo render to the logo's bounding box (source 30..482 x -10..470)."""
    x0, y0 = to_px((30, -10), scale)
    x1, y1 = to_px((482, 470), scale)
    return img.crop((int(x0), int(y0), int(x1), int(y1)))


def glow_layer(img, radius, strength=1.0):
    g = img.filter(ImageFilter.GaussianBlur(radius))
    return scale_alpha(g, strength)


# ---------------------------------------------------------------- wordmark
def wordmark(height, underline=1.0):
    """'HAMMER' white + 'DECK' red in heavy italic, with a circuit-trace underline."""
    f = font(WORD_FONT, height)
    w1 = f.getlength("HAMMER")
    w2 = f.getlength("DECK")
    gap = height * 0.06
    W = int(w1 + gap + w2 + height * 0.4)
    H = int(height * 1.55)
    img = Image.new("RGBA", (W, H))
    d = ImageDraw.Draw(img)
    d.text((height * 0.1, 0), "HAMMER", font=f, fill=WHITE)
    d.text((height * 0.1 + w1 + gap, 0), "DECK", font=f, fill=RED)
    if underline > 0:
        y = int(height * 1.32)
        lw = max(2, height // 22)
        full = W - height * 0.2
        pts = [(height * 0.1, y), (height * 0.1 + full * 0.45, y),
               (height * 0.1 + full * 0.45 + height * 0.18, y - height * 0.18),
               (height * 0.1 + full, y - height * 0.18)]
        # draw only the first `underline` fraction of the polyline
        segs = list(zip(pts, pts[1:]))
        lens = [math.dist(a, b) for a, b in segs]
        remain = sum(lens) * underline
        for (a, b), L in zip(segs, lens):
            if remain <= 0:
                break
            t = min(1, remain / L)
            d.line([a, (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)], fill=RED, width=lw)
            remain -= L
    return img


# ---------------------------------------------------------------- static assets
def make_icon():
    logo_svg = open(os.path.join(HERE, "logo.svg")).read()
    open(os.path.join(OUT, "hammerdeck-logo.svg"), "w").write(logo_svg)
    # Square version (for KDE's loading screen and the start-menu button)
    square = re.sub(r'viewBox="[^"]*" width="\d+" height="\d+"',
                    'viewBox="16 -10 480 480" width="480" height="480"', logo_svg, count=1)
    open(os.path.join(OUT, "hammerdeck-logo-square.svg"), "w").write(square)
    # All-white version (for places that use a white "symbolic" logo)
    body = re.search(r"<svg[^>]*>(.*)</svg>", square, re.S).group(1)
    white = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="16 -10 480 480" width="480" height="480">'
             '<defs><filter id="w"><feColorMatrix type="matrix" values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 0 1 0"/></filter>'
             '<mask id="cut"><rect x="-100" y="-100" width="700" height="700" fill="#fff"/>'
             '<path d="M206 148 L292 200 L206 252 Z" fill="#000" transform="rotate(-18 236 250) translate(0 20)"/></mask></defs>'
             f'<g mask="url(#cut)"><g filter="url(#w)">{body}</g></g></svg>')
    open(os.path.join(OUT, "hammerdeck-logo-white.svg"), "w").write(white)
    p = Pieces(2.0)
    logo = crop_logo(p.logo(), 2.0)
    side = max(logo.size)
    sq = Image.new("RGBA", (side, side))
    sq.alpha_composite(logo, ((side - logo.width) // 2, (side - logo.height) // 2))
    sq.resize((256, 256), Image.LANCZOS).save(os.path.join(OUT, "hammerdeck-logo.png"))
    sq.resize((512, 512), Image.LANCZOS).save(os.path.join(OUT, "hammerdeck-logo-512.png"))


def make_watermark():
    """Boot-splash logo: small hammer + wordmark, on transparent (boot screen is black)."""
    p = Pieces(0.5)
    logo = crop_logo(p.logo(), 0.5)
    logo = logo.resize((int(logo.width * 78 / logo.height), 78), Image.LANCZOS)
    wm = wordmark(40)
    W = logo.width + 14 + wm.width
    H = 84
    img = Image.new("RGBA", (W, H))
    img.alpha_composite(logo, (0, (H - logo.height) // 2))
    img.alpha_composite(wm, (logo.width + 14, (H - wm.height) // 2 + 4))
    img.save(os.path.join(OUT, "watermark.png"))


def carbon(W, H, cell=28, seed=1):
    """Dark carbon-fibre weave."""
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    cx = (x // cell).astype(int)
    cy = (y // cell).astype(int)
    fx = (x % cell) / cell
    fy = (y % cell) / cell
    horiz = ((cx + cy) % 2 == 0)
    shade = np.where(horiz, np.sin(fy * math.pi), np.sin(fx * math.pi))
    base = 9 + shade * 9
    rng = np.random.default_rng(seed)
    base += rng.normal(0, 1.2, base.shape)
    arr = np.clip(np.stack([base * 1.05, base, base * 1.1], -1), 0, 255).astype(np.uint8)
    return Image.fromarray(arr, "RGB").convert("RGBA")


def make_wallpaper():
    W, H = 3840, 2160
    img = carbon(W, H)
    # vignette
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    v = 1 - 0.75 * (((x - W * 0.68) / W) ** 2 + ((y - H * 0.5) / H) ** 2 * 1.6)
    v = np.clip(v, 0.25, 1)
    arr = np.array(img).astype(np.float32)
    arr[..., :3] *= v[..., None]
    img = Image.fromarray(arr.clip(0, 255).astype(np.uint8))
    # red light streaks
    streaks = Image.new("RGBA", (W, H))
    d = ImageDraw.Draw(streaks)
    rng = random.Random(7)
    for i in range(9):
        x0 = rng.randint(-400, W)
        width = rng.choice([3, 4, 6, 10, 18])
        alpha = rng.randint(50, 150)
        d.line([(x0, H + 50), (x0 + 1500, -50)], fill=(255, 30, 30, alpha), width=width)
    streaks = streaks.filter(ImageFilter.GaussianBlur(6))
    img.alpha_composite(streaks)
    # red bloom behind the logo
    bloom = Image.new("RGBA", (W, H))
    ImageDraw.Draw(bloom).ellipse((W * 0.53, H * 0.2, W * 0.88, H * 0.85), fill=(200, 0, 0, 120))
    img.alpha_composite(bloom.filter(ImageFilter.GaussianBlur(260)))
    # logo
    scale = 2.6
    p = Pieces(scale)
    logo = crop_logo(p.logo(), scale)
    lx = int(W * 0.705 - logo.width / 2)
    ly = int(H * 0.47 - logo.height / 2)
    img.alpha_composite(glow_layer(logo, 40, 0.6), (lx, ly))
    img.alpha_composite(logo, (lx, ly))
    wm = wordmark(150)
    img.alpha_composite(wm, (int(W * 0.705 - wm.width / 2), ly + logo.height + 40))
    img.convert("RGB").save(os.path.join(OUT, "wallpaper.png"), optimize=True)


# ---------------------------------------------------------------- video
def ease_in(t):
    return t * t * t


def ease_out(t):
    return 1 - (1 - t) ** 3


def clamp01(t):
    return max(0.0, min(1.0, t))


class Spark:
    def __init__(self, rng, origin, s):
        ang = math.radians(rng.uniform(200, 340))  # upward fan
        speed = rng.uniform(250, 900) * s
        self.x, self.y = origin[0] + rng.uniform(-60, 60) * s, origin[1]
        self.vx, self.vy = math.cos(ang) * speed, math.sin(ang) * speed
        self.life = rng.uniform(0.5, 1.3)
        self.w = rng.choice([2, 2, 3, 4])

    def pos(self, t, g):
        return (self.x + self.vx * t, self.y + self.vy * t + 0.5 * g * t * t)


def spark_colour(f):
    # white -> orange -> red, fading
    if f < 0.25:
        c = (255, 255, int(255 - f * 4 * 155))
    elif f < 0.6:
        c = (255, int(255 - (f - 0.25) / 0.35 * 175), 60)
    else:
        c = (255, int(80 - (f - 0.6) / 0.4 * 60), 30)
    return c + (int(255 * (1 - f) ** 0.7),)


def render_animation(W, H, seconds, fps, scale, logo_cy, word_h, word_y, swing_end, word_at,
                     fade_from, path, with_word=True, ghosts=4, n_sparks=70, swing_deg=62):
    rng = random.Random(42)
    p = Pieces(scale)
    pw, ph = p.size
    # place the padded piece canvas so the logo is centred
    logo_cx_src = 256
    ox = W / 2 - (logo_cx_src + PAD) * scale
    oy = logo_cy - (235 + PAD) * scale
    swing_pivot = (p.pivot_px[0] + 260 * scale, p.pivot_px[1] - 420 * scale)
    sparks = [Spark(rng, p.impact_px, scale) for _ in range(n_sparks)]
    grav = 1400 * scale
    wm_full = wordmark(word_h, underline=1.0) if with_word else None
    frames = int(seconds * fps)
    flash_map = None
    tmpdir = tempfile.mkdtemp()
    play_glow = Image.new("RGBA", (int(70 * scale * 2), int(70 * scale * 2)))
    ImageDraw.Draw(play_glow).ellipse((0, 0, play_glow.width - 1, play_glow.height - 1), fill=(255, 255, 255, 255))
    play_glow = play_glow.filter(ImageFilter.GaussianBlur(28 * scale))
    for i in range(frames):
        t = i / fps
        frame = Image.new("RGBA", (W, H), (6, 6, 8, 255))
        scene = Image.new("RGBA", (pw, ph))
        # anvil fades up early
        scene.alpha_composite(scale_alpha(p.anvil, clamp01(t / 0.25)))
        since = t - swing_end
        if since >= 0:
            heat = 1.8 * math.exp(-since * 2.2) + 1.0 * (1 - math.exp(-since * 3))
            scene.alpha_composite(scale_alpha(p.glow, min(heat, 2.5)))
            if heat > 1.05:
                hot = scale_alpha(p.glow, (heat - 1) * 0.9).filter(ImageFilter.GaussianBlur(10 * scale))
                scene.alpha_composite(hot)
            # static spark lines return once the particles die down
            scene.alpha_composite(scale_alpha(p.spark_lines, clamp01((since - 0.9) / 0.5)))
        # hammer
        if since < 0:
            u = clamp01(t / swing_end)
            delta = swing_deg * (1 - ease_in(u))
            for gidx in range(ghosts, 0, -1):
                du = clamp01(u - gidx * 0.035)
                gd = swing_deg * (1 - ease_in(du))
                ghost = rotate_about(p.hammer_pose, -gd, swing_pivot)
                scene.alpha_composite(scale_alpha(ghost, 0.10 * (ghosts - gidx + 1) / ghosts * u))
            hammer = rotate_about(p.hammer_pose, -delta, swing_pivot)
            scene.alpha_composite(scale_alpha(hammer, clamp01(t / 0.15)))
        else:
            scene.alpha_composite(p.hammer_pose)
            flare = math.exp(-since * 6)
            if flare > 0.02:
                gx = int(p.play_px[0] - play_glow.width / 2)
                gy = int(p.play_px[1] - play_glow.height / 2)
                scene.alpha_composite(scale_alpha(play_glow, flare * 0.55), (gx, gy))
        # sparks
        if since >= 0:
            d = ImageDraw.Draw(scene)
            for s in sparks:
                if since > s.life:
                    continue
                f = since / s.life
                a = s.pos(since, grav)
                b = s.pos(max(0, since - 0.035), grav)
                d.line([b, a], fill=spark_colour(f), width=max(1, int(s.w * scale * 1.6)))
        # glow pass + composite
        frame.alpha_composite(glow_layer(scene, 14 * scale, 0.55), (int(ox), int(oy)))
        frame.alpha_composite(scene, (int(ox), int(oy)))
        # wordmark stamp
        if with_word and t >= word_at:
            k = clamp01((t - word_at) / 0.16)
            sc = 1.35 - 0.35 * ease_out(k)
            ul = clamp01((t - word_at - 0.2) / 0.45)
            wm = wordmark(word_h, underline=ul)
            wm = wm.resize((int(wm.width * sc), int(wm.height * sc)), Image.LANCZOS)
            wm = scale_alpha(wm, k)
            frame.alpha_composite(glow_layer(wm, 10, 0.5 * k), (int(W / 2 - wm.width / 2), int(word_y - wm.height / 2)))
            frame.alpha_composite(wm, (int(W / 2 - wm.width / 2), int(word_y - wm.height / 2)))
        # impact flash + shake
        shake = 0
        if since >= 0:
            flash = 1.0 * math.exp(-since * 14)
            if flash > 0.01:
                if flash_map is None:
                    ix, iy = ox + p.impact_px[0], oy + p.impact_px[1]
                    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
                    rr = ((xx - ix) ** 2 + ((yy - iy) * 1.4) ** 2) / (0.42 * W) ** 2
                    m = np.exp(-rr)[..., None] * np.array([255, 228, 210], np.float32)
                    flash_map = m
                lit = (flash_map * flash).clip(0, 255).astype(np.uint8)
                frame = ImageChops.screen(frame.convert("RGB"), Image.fromarray(lit, "RGB")).convert("RGBA")
            shake = 14 * math.exp(-since * 9) * (W / 1280)
        if with_word and t >= word_at:
            shake += 6 * math.exp(-(t - word_at) * 12) * (W / 1280)
        if shake > 0.5:
            dx, dy = rng.uniform(-shake, shake), rng.uniform(-shake, shake)
            frame = ImageChops.offset(frame, int(dx), int(dy))
        # fade out
        if t >= fade_from:
            k = clamp01((t - fade_from) / (seconds - fade_from))
            frame = Image.blend(frame, Image.new("RGBA", (W, H), (0, 0, 0, 255)), k)
        frame.convert("RGB").save(os.path.join(tmpdir, f"f{i:04d}.png"))
    return tmpdir


def synth_audio(path, seconds, impact, stamp=None, sr=48000):
    """Whoosh into an anvil clang, plus a low thump when the wordmark lands."""
    n = int(seconds * sr)
    t = np.arange(n) / sr
    out = np.zeros(n)
    rng = np.random.default_rng(3)
    # whoosh: band-limited noise swelling into the impact
    noise = rng.normal(0, 1, n)
    k = np.ones(40) / 40
    whoosh = np.convolve(noise, k, mode="same") - np.convolve(noise, np.ones(400) / 400, mode="same")
    env = np.clip((t - (impact - 0.55)) / 0.55, 0, 1) ** 2 * (t < impact)
    out += whoosh * env * 0.5
    # clang: inharmonic partials with fast decay
    m = t >= impact
    tt = t[m] - impact
    clang = np.zeros_like(tt)
    for f, a, dcy in [(523, 1.0, 2.2), (1187, 0.7, 3.0), (1693, 0.55, 3.6), (2459, 0.4, 4.5),
                      (3310, 0.3, 6.0), (4127, 0.2, 7.5), (180, 0.6, 9.0)]:
        clang += a * np.sin(2 * np.pi * f * tt) * np.exp(-dcy * tt)
    clang += rng.normal(0, 1, tt.shape) * np.exp(-tt * 40) * 0.8   # strike transient
    out[m] += clang * 0.45
    if stamp is not None:
        m2 = t >= stamp
        t2 = t[m2] - stamp
        out[m2] += np.sin(2 * np.pi * 70 * t2) * np.exp(-t2 * 14) * 0.5
    out /= max(1e-9, np.abs(out).max())
    out *= 0.8
    # fade the tail
    out *= np.clip((seconds - t) / 0.4, 0, 1)
    pcm = (out * 32767).astype(np.int16)
    import wave
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm.tobytes())


def encode(frames_dir, fps, wav, out):
    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps),
        "-i", os.path.join(frames_dir, "f%04d.png"), "-i", wav,
        "-c:v", "libvpx", "-b:v", "4M", "-crf", "8", "-pix_fmt", "yuv420p",
        "-c:a", "libvorbis", "-q:a", "5", "-shortest", out], check=True)


def make_startup():
    fps, secs = 30, 4.0
    frames = render_animation(W=1280, H=800, seconds=secs, fps=fps, scale=1.12,
                              logo_cy=305, word_h=84, word_y=688, swing_end=0.9,
                              word_at=1.6, fade_from=3.6, path=None)
    wav = os.path.join(frames, "a.wav")
    synth_audio(wav, secs, impact=0.9, stamp=1.6)
    encode(frames, fps, wav, os.path.join(OUT, "startup.webm"))
    shutil.rmtree(frames)


def make_suspend():
    """1 s: logo glows once, then fades to black."""
    fps, secs, W = 30, 1.0, 450
    p = Pieces(0.75)
    logo = crop_logo(p.logo(), 0.75)
    tmpdir = tempfile.mkdtemp()
    for i in range(int(secs * fps)):
        t = i / fps
        frame = Image.new("RGBA", (W, W), (6, 6, 8, 255))
        pulse = math.sin(min(1, t / 0.5) * math.pi)
        lx, ly = (W - logo.width) // 2, (W - logo.height) // 2
        frame.alpha_composite(glow_layer(logo, 16, 0.4 + 0.8 * pulse), (lx, ly))
        frame.alpha_composite(logo, (lx, ly))
        k = clamp01((t - 0.45) / 0.55)
        frame = Image.blend(frame, Image.new("RGBA", (W, W), (0, 0, 0, 255)), k)
        frame.convert("RGB").save(os.path.join(tmpdir, f"f{i:04d}.png"))
    wav = os.path.join(tmpdir, "a.wav")
    n = int(48000 * secs)
    import wave
    with wave.open(wav, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(48000)
        w.writeframes(np.zeros(n, np.int16).tobytes())
    encode(tmpdir, fps, wav, os.path.join(OUT, "suspend.webm"))
    shutil.rmtree(tmpdir)


if __name__ == "__main__":
    make_icon()
    print("icon done")
    make_watermark()
    print("watermark done")
    make_wallpaper()
    print("wallpaper done")
    make_suspend()
    print("suspend video done")
    make_startup()
    print("startup video done")
