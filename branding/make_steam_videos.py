#!/usr/bin/env python3
"""
HammerDeck Steam Game Mode videos: the forge emblem (forge.py) and the 4K boot screen's layers
(build_files/branding/plymouth/*.png, drawn by make_bootscreen.py), so Game Mode's
start-up and sleep animations match the boot and shutdown screens.

  build_files/branding/startup.webm   3840x2160, ~5.2 s: on black, a streak of light
      whooshes across, the wallpaper's hammer (forge.py) drops onto the HAMMERDECK
      anvil with a flash and a clang, the blow lights the anvil's cracks up with an
      electric buzz, "SYSTEM INITIALIZING" and the bar fill, then it fades out.
  build_files/branding/suspend.webm   450x450, 1 s: the emblem's glow flickers out
      with a power-down sound and it fades into the dark.

Same timeline as build_files/plymouth/hammerdeck.script (50 ticks a second).
Sounds are synthesized with numpy, like make_sounds.py.

Needs numpy, Pillow, opencv-python-headless and ffmpeg (libvpx-vp9, libvorbis).
Run from the repo root: python3 branding/make_steam_videos.py
"""
import math
import os
import re
import subprocess
import tempfile
import wave

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LAYERS = os.path.join(ROOT, "build_files", "branding", "plymouth")
SCRIPT = os.path.join(ROOT, "build_files", "plymouth", "hammerdeck.script")
OUT = os.path.join(ROOT, "build_files", "branding")

W, H = 3840, 2160
FPS = 30
TPS = 50                       # Plymouth ticks per second
SR = 48000
FLICK = [0, 0.8, 0, 0, 1, 0.2, 0.9, 0.4, 1, 1]   # 3 ticks each, as in the script
rng = np.random.default_rng(11)


# ---------- timeline helpers (same as the Plymouth script) ----------

def flicker(t):
    if t < 0:
        return 0.0
    k = int(t // 3)
    return 1.0 if k >= len(FLICK) else FLICK[k]


def ramp(t, a, b):
    return 0.0 if t <= a else 1.0 if t >= b else (t - a) / (b - a)


def layout():
    s = open(SCRIPT).read()
    pos = {k: int(v) for k, v in re.findall(r"L_(\w+?) = (-?\d+);", s)}
    return pos


def load(name):
    a = np.asarray(Image.open(os.path.join(LAYERS, name)).convert("RGBA"), np.float32) / 255.0
    return a


class Canvas:
    def __init__(self, w, h):
        self.px = np.zeros((h, w, 3), np.float32)

    def put(self, layer, x, y, op):
        if op <= 0.003:
            return
        h, w = layer.shape[:2]
        x, y = int(round(x)), int(round(y))
        H_, W_ = self.px.shape[:2]
        x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, W_), min(y + h, H_)
        if x0 >= x1 or y0 >= y1:
            return
        src = layer[y0 - y:y1 - y, x0 - x:x1 - x]
        a = src[..., 3:4] * op
        dst = self.px[y0:y1, x0:x1]
        dst += (src[..., :3] - dst) * a

    def frame(self):
        return (np.clip(self.px, 0, 1) * 255).astype(np.uint8)


# ---------- sound ----------

def tt(d):
    return np.arange(int(d * SR)) / SR


def place(buf, x, at):
    i = int(at * SR)
    n = min(len(x), len(buf) - i)
    if n > 0:
        buf[i:i + n] += x[:n]


def lowpass(x, fc):
    a = math.exp(-2 * math.pi * fc / SR)
    y = np.empty_like(x)
    acc = 0.0
    for i, v in enumerate(x):  # short sounds only; plain loop is fine
        acc = (1 - a) * v + a * acc
        y[i] = acc
    return y


def buzz(d, level=1.0):
    """Neon-tube buzz: 120 Hz with harmonics and crackle."""
    t = tt(d)
    x = sum(np.sin(2 * math.pi * 120 * k * t + k) / k for k in range(1, 9))
    x = x * 0.25 + rng.normal(0, 0.15, len(t)) * (rng.random(len(t)) < 0.02)
    e = np.minimum(1, np.minimum(t / 0.004, (d - t) / 0.01).clip(0))
    return x * e * level


def write_wav(path, x):
    x = np.clip(x / max(1e-6, np.abs(x).max()) * 0.85, -1, 1)
    st = np.stack([x, x], 1)
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((st * 32767).astype("<i2").tobytes())


def flicker_buzz(buf, at_tick, level):
    for k, v in enumerate(FLICK):
        if v > 0.1:
            place(buf, buzz(3 / TPS * 0.9, level * v), (at_tick + 3 * k) / TPS)


def clang(d=1.6):
    """The hammer hitting the anvil: bright inharmonic ring with a sharp attack."""
    t = tt(d)
    x = sum(a * np.sin(2 * math.pi * f * t) * np.exp(-t * k)
            for f, a, k in ((523, 1.0, 3.0), (1187, 0.7, 4.5), (1930, 0.5, 6), (2876, 0.35, 8), (4110, 0.2, 11)))
    hit = rng.standard_normal(len(t)) * np.exp(-t * 60) * 0.8
    return (x * 0.32 + hit * 0.4) * np.clip(t / 0.002, 0, 1)


def whoosh(d):
    t = tt(d)
    n = lowpass(rng.standard_normal(len(t)), 2500)
    env = np.sin(np.pi * np.clip(t / d, 0, 1)) ** 2
    return n * env * 0.25


def startup_audio(dur):
    buf = np.zeros(int(dur * SR))
    t = tt(dur)
    place(buf, whoosh(8 / TPS + 0.1), 0)                 # the streak of light
    place(buf, clang(), 8 / TPS)                         # the hammer strikes
    flicker_buzz(buf, 8, 0.8)                            # neon ignites
    # steady neon hum once lit
    on = (t > 38 / TPS)
    hum = sum(np.sin(2 * math.pi * 120 * k * t) / k for k in (1, 2, 3)) * 0.05 * on
    buf += hum * np.clip((dur - t) / 0.6, 0, 1)
    # bright rising tone while the bar fills, then a soft chime
    a, b = BAR_A / TPS, BAR_B / TPS
    m = (t >= a) & (t < b)
    f = 300 + 500 * ((t - a) / (b - a)).clip(0, 1)
    rise = np.sin(2 * math.pi * np.cumsum(f) / SR) * m * 0.07
    buf += rise
    ch = tt(1.2)
    chime = (np.sin(2 * math.pi * 880 * ch) + 0.5 * np.sin(2 * math.pi * 1320 * ch)) * np.exp(-ch * 4) * 0.3
    place(buf, chime, b)
    return buf


def suspend_audio(dur):
    buf = np.zeros(int(dur * SR))
    t = tt(dur)
    f = 900 * np.exp(-t * 3)
    sweep = np.sin(2 * math.pi * np.cumsum(f) / SR) * np.exp(-t * 3) * 0.4
    buf += sweep
    flicker_buzz(buf, 0, 0.7)
    return buf


# ---------- video ----------

def encode(frames_fn, n, size, audio, out):
    with tempfile.TemporaryDirectory() as tmp:
        wav = os.path.join(tmp, "a.wav")
        write_wav(wav, audio)
        p = subprocess.Popen([
            "ffmpeg", "-loglevel", "error", "-y",
            "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{size[0]}x{size[1]}", "-r", str(FPS), "-i", "-",
            "-i", wav,
            "-c:v", "libvpx-vp9", "-b:v", "0", "-crf", "30", "-row-mt", "1", "-deadline", "good",
            "-cpu-used", "4", "-pix_fmt", "yuv420p",
            "-c:a", "libvorbis", "-q:a", "5", "-shortest", out], stdin=subprocess.PIPE)
        for i in range(n):
            p.stdin.write(frames_fn(i).tobytes())
        p.stdin.close()
        if p.wait():
            raise SystemExit("ffmpeg failed")
    print(f"{os.path.relpath(out, ROOT)}: {os.path.getsize(out) / 1e6:.1f} MB")


BAR_A, BAR_B = 85, 225          # ticks: the bar fills


def scaled(rgba, k):
    """Resize a float straight-alpha RGBA layer by k (premultiplied, no dark fringes)."""
    import cv2
    h, w = rgba.shape[:2]
    pm = rgba.copy()
    pm[..., :3] *= pm[..., 3:4]
    pm = cv2.resize(pm, (max(1, round(w * k)), max(1, round(h * k))), interpolation=cv2.INTER_AREA)
    pm[..., :3] /= np.maximum(pm[..., 3:4], 1e-6)
    return np.clip(pm, 0, 1)


def ease_in(x):
    return x * x


def main():
    import forge
    L = layout()
    lay = {n: load(n + ".png") for n in ("sub-boot", "dot", "bar", "spark", "streak", "flash")}
    # the forge emblem (the wallpaper's hammer and anvil), in pieces
    EH = 640                                        # emblem height at 4K, above the subtitle
    parts = forge.emblem_layers()
    k = EH / parts["anvil"].shape[0]
    em = {n: scaled(v, k) for n, v in parts.items()}
    ew = em["anvil"].shape[1]
    ex, ey = (W - ew) / 2, L["sub_boot_y"] - 50 - EH
    fa = em["flash"][..., 3]
    ys, xs = np.nonzero(fa > 0.3)
    hx, hy = ex + xs.mean(), ey + ys.mean()          # where the hammer hits
    sub_w, sub_h = lay["sub-boot"].shape[1], lay["sub-boot"].shape[0]
    dot_h = lay["dot"].shape[0]
    state = {"tick": 0.0, "prog": 0.0}

    END = 260                          # ticks: 5.2 s
    n_frames = int(END / TPS * FPS)
    LIFT = 260                         # how high the hammer starts above the anvil

    def hammer_y(t):
        if t < 8:                                   # falls, faster and faster, strikes at 8
            return -LIFT * (1 - ease_in(ramp(t, 0, 8)))
        if t < 34:                                  # a small bounce back, then settles
            return -26 * math.sin(math.pi * ramp(t, 8, 34))
        return 0.0

    def startup_frame(i):
        t = i * TPS / FPS
        dt = t - state["tick"]
        state["tick"] = t
        fade_out = 1 - ramp(t, 235, END)
        c = Canvas(W, H)
        lit = ramp(t, 8, 26)                        # the blow lights the anvil up
        breathe = 0.82 + 0.18 * math.sin(t / 30)
        c.put(em["glow"], ex, ey, lit * breathe * fade_out)
        c.put(em["anvil"] * np.array([0.35 + 0.65 * lit] * 3 + [1], np.float32), ex, ey,
              ramp(t, 0, 8) * fade_out)
        c.put(em["hammer"], ex, ey + hammer_y(t), ramp(t, 0, 5) * fade_out)
        c.put(em["flash"], ex, ey, ramp(t, 7.5, 8.5) * (0.55 + 0.45 * (1 - ramp(t, 9, 60))) * fade_out)
        fl = lay["flash"]
        c.put(fl, hx - fl.shape[1] / 2, hy - fl.shape[0] / 2, ramp(t, 7, 8) * (1 - ramp(t, 10, 45)))
        st = lay["streak"]
        c.put(st, hx - st.shape[1] / 2, hy - st.shape[0] / 2, ramp(t, 0, 6) * (1 - ramp(t, 8, 34)))
        s = ramp(t, 70, 95) * fade_out
        c.put(lay["sub-boot"], L["sub_boot_x"], L["sub_boot_y"], s)
        kk = int(t // 20) % 4
        for d in range(3):
            if kk > d:
                c.put(lay["dot"], L["sub_boot_x"] + sub_w + 6 + d * 19, L["sub_boot_y"] + sub_h - dot_h, s)
        c.put(lay["bar"], L["bar_x"], L["bar_y"], s)
        target = ramp(t, BAR_A, BAR_B)
        state["prog"] += (target - state["prog"]) * (1 - 0.95 ** dt)
        sx = L["bar_x"] + 20 + L["bar_w"] * state["prog"] - lay["spark"].shape[1] / 2
        sy = L["bar_y"] + lay["bar"].shape[0] / 2 - lay["spark"].shape[0] / 2
        c.put(lay["spark"], sx, sy, s * (0.8 + 0.2 * math.sin(t / 4)))
        return c.frame()

    encode(startup_frame, n_frames, (W, H), startup_audio(END / TPS), os.path.join(OUT, "startup.webm"))

    # suspend: the emblem in a square, 450x450: the glow and the blow's flash go out
    # with the power-down sound, then the hammer and anvil fade into the dark
    S = 450
    SDUR = 50                          # ticks: 1 s
    ks = (S * 0.92) / max(parts["anvil"].shape[:2])
    sm = {n: scaled(v, ks) for n, v in parts.items()}
    sx0 = (S - sm["anvil"].shape[1]) / 2
    sy0 = (S - sm["anvil"].shape[0]) / 2

    def suspend_frame(i):
        t = i * TPS / FPS
        c = Canvas(S, S)
        out = 1 - ramp(t, 30, 50)
        nf = 0 if t >= 30 else 1 - flicker(t)
        c.put(sm["glow"], sx0, sy0, nf * 0.9)
        c.put(sm["anvil"] * np.array([0.4 + 0.6 * nf] * 3 + [1], np.float32), sx0, sy0, out)
        c.put(sm["hammer"], sx0, sy0, out)
        c.put(sm["flash"], sx0, sy0, nf)
        return c.frame()

    encode(suspend_frame, int(SDUR / TPS * FPS), (S, S), suspend_audio(SDUR / TPS),
           os.path.join(OUT, "suspend.webm"))


if __name__ == "__main__":
    main()
