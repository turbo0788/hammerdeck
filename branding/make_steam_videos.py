#!/usr/bin/env python3
"""
HammerDeck Steam Game Mode videos, animated from the 4K boot screen's own layers
(build_files/branding/plymouth/*.png, drawn by make_bootscreen.py), so Game Mode's
start-up and sleep animations match the boot and shutdown screens.

  build_files/branding/startup.webm   3840x2160, ~6.3 s: the stone fades in, the
      anvil appears, the neon flickers on with an electric buzz, HAMMERDECK OS
      lights up, "SYSTEM INITIALIZING" and the bar fill, then it fades out.
  build_files/branding/suspend.webm   450x450, 1 s: the neon anvil flickers out
      with a power-down sound.

Same timeline as build_files/plymouth/hammerdeck.script (50 ticks a second).
Sounds are synthesized with numpy, like make_sounds.py.

Needs numpy, Pillow and ffmpeg (libvpx-vp9, libvorbis).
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


def startup_audio(dur):
    buf = np.zeros(int(dur * SR))
    t = tt(dur)
    # low power-up swell as the stone fades in
    swell = np.sin(2 * math.pi * (45 + 15 * t / dur) * t) * np.clip(t / 1.2, 0, 1) * 0.35
    swell *= np.clip((dur - t) / 0.6, 0, 1)
    buf += swell
    flicker_buzz(buf, 60, 1.0)      # neon ignites
    flicker_buzz(buf, 95, 0.6)      # title
    # steady neon hum once lit
    on = (t > 90 / TPS)
    hum = sum(np.sin(2 * math.pi * 120 * k * t) / k for k in (1, 2, 3)) * 0.06 * on
    buf += hum * np.clip((dur - t) / 0.6, 0, 1)
    # bright rising tone while the bar fills, then a soft chime
    a, b = 130 / TPS, 280 / TPS
    m = (t >= a) & (t < b)
    f = 300 + 500 * ((t - a) / (b - a)).clip(0, 1)
    rise = np.sin(2 * math.pi * np.cumsum(f) / SR) * m * 0.08
    buf += rise
    ch = tt(1.2)
    chime = (np.sin(2 * math.pi * 880 * ch) + 0.5 * np.sin(2 * math.pi * 1320 * ch)) * np.exp(-ch * 4) * 0.35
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


def main():
    L = layout()
    bg = np.asarray(Image.open(os.path.join(LAYERS, "bg.png")).convert("RGB").resize((W, H), Image.BICUBIC),
                    np.float32) / 255.0
    lay = {n: load(n + ".png") for n in ("anvil", "neon", "glow", "title", "sub-boot", "dot", "bar", "spark", "ember")}
    sub_w, sub_h = lay["sub-boot"].shape[1], lay["sub-boot"].shape[0]
    dot_h = lay["dot"].shape[0]

    # embers: same behaviour as the script
    NE = 28
    ex = rng.random(NE) * W
    ey = 1200 + rng.random(NE) * 960
    ev = 3 + rng.random(NE) * 6
    ep = rng.random(NE) * 6.28
    eb = 0.4 + rng.random(NE) * 0.6
    state = {"tick": 0.0, "prog": 0.0}

    END = 315                          # ticks: 6.3 s
    n_frames = int(END / TPS * FPS)

    def startup_frame(i):
        t = i * TPS / FPS
        dt = t - state["tick"]
        state["tick"] = t
        fade_out = 1 - ramp(t, 285, END)
        c = Canvas(W, H)
        fade = ramp(t, 0, 40) * fade_out
        c.px[:] = bg * fade
        c.put(lay["anvil"], L["anvil_x"], L["anvil_y"], ramp(t, 15, 65) * fade_out)
        breathe = 0.78 + 0.22 * math.sin(t / 30)
        n = flicker(t - 60) * fade_out
        c.put(lay["glow"], L["glow_x"], L["glow_y"], n * breathe * 0.9)
        c.put(lay["neon"], L["neon_x"], L["neon_y"], n)
        c.put(lay["title"], L["title_x"], L["title_y"], flicker(t - 95) * (0.9 + 0.1 * math.sin(t / 30)) * fade_out)
        s = ramp(t, 120, 150) * fade_out
        c.put(lay["sub-boot"], L["sub_boot_x"], L["sub_boot_y"], s)
        k = int(t // 20) % 4
        for d in range(3):
            if k > d:
                c.put(lay["dot"], L["sub_boot_x"] + sub_w + 10 + d * 34, L["sub_boot_y"] + sub_h - dot_h, s)
        c.put(lay["bar"], L["bar_x"], L["bar_y"], s)
        target = ramp(t, 130, 280)
        state["prog"] += (target - state["prog"]) * (1 - 0.95 ** dt)
        sx = L["bar_x"] + 20 + L["bar_w"] * state["prog"] - lay["spark"].shape[1] / 2
        sy = L["bar_y"] + lay["bar"].shape[0] / 2 - lay["spark"].shape[0] / 2
        c.put(lay["spark"], sx, sy, s * (0.8 + 0.2 * math.sin(t / 4)))
        for j in range(NE):
            ey[j] -= ev[j] * dt
            if ey[j] < 700:
                ex[j], ey[j] = rng.random() * W, 2160 + rng.random() * 200
            x = ex[j] + 40 * math.sin(ep[j] + t / 25)
            life = min(1, (ey[j] - 700) / 1460)
            c.put(lay["ember"], x, ey[j], fade * life * eb[j])
        return c.frame()

    encode(startup_frame, n_frames, (W, H), startup_audio(END / TPS), os.path.join(OUT, "startup.webm"))

    # suspend: the anvil + neon, square crop around the anvil, scaled to 450x450
    ax, ay = L["glow_x"], L["glow_y"]
    gw, gh = lay["glow"].shape[1], lay["glow"].shape[0]
    side = max(gw, gh)
    cx, cy = ax + gw / 2, ay + gh / 2
    box = (int(cx - side / 2), int(cy - side / 2))
    S = 450
    SDUR = 50                          # ticks: 1 s

    def suspend_frame(i):
        t = i * TPS / FPS
        c = Canvas(side, side)
        out = 1 - ramp(t, 30, 50)
        nf = 0 if t >= 30 else 1 - flicker(t)
        c.put(lay["anvil"], L["anvil_x"] - box[0], L["anvil_y"] - box[1], out)
        c.put(lay["glow"], L["glow_x"] - box[0], L["glow_y"] - box[1], nf * 0.8)
        c.put(lay["neon"], L["neon_x"] - box[0], L["neon_y"] - box[1], nf)
        img = Image.fromarray(c.frame()).resize((S, S), Image.LANCZOS)
        return np.asarray(img)

    encode(suspend_frame, int(SDUR / TPS * FPS), (S, S), suspend_audio(SDUR / TPS),
           os.path.join(OUT, "suspend.webm"))


if __name__ == "__main__":
    main()
