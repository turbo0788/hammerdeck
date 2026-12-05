#!/usr/bin/env python3
"""
HammerDeck desktop sound theme, made from scratch with numpy (no samples).

Writes build_files/branding/sounds/*.oga (Ogg Vorbis, 48 kHz stereo):
  desktop-login ...... sub-bass charge, hydraulic hiss + metal clamp, energy swell
  desktop-logout ..... descending sweep, power-down click
  dialog-warning ..... pulsing double beep (also battery-low / battery-caution)
  dialog-error ....... lower double beep
  dialog-information . short bright digital click-ping
  message-new-instant  two-note chime
  device-added ....... rising two-tone blip
  device-removed ..... falling two-tone blip
  button-pressed ..... high-transient digital click

Needs numpy and ffmpeg. Run from the repo root: python3 branding/make_sounds.py
"""
import os
import subprocess
import tempfile
import wave

import numpy as np

SR = 48000
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "build_files", "branding", "sounds")
rng = np.random.default_rng(7)


def t_(d):
    return np.arange(int(d * SR)) / SR


def env_adsr(n, a=0.005, r=0.05):
    e = np.ones(n)
    na, nr = int(a * SR), int(r * SR)
    if na:
        e[:na] = np.linspace(0, 1, na)
    if nr:
        e[-nr:] *= np.linspace(1, 0, nr)
    return e


def sweep(f0, f1, d, shape="sin"):
    t = t_(d)
    f = f0 * (f1 / f0) ** (t / d)
    ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) if shape == "sin" else np.tanh(3 * np.sin(ph))


def lowpass(x, fc):
    a = np.exp(-2 * np.pi * fc / SR)
    y = np.zeros_like(x)
    acc = 0.0
    for i, v in enumerate(x):
        acc = (1 - a) * v + a * acc
        y[i] = acc
    return y


def highpass(x, fc):
    return x - lowpass(x, fc)


def metal(d, freqs=(392, 1013, 1597, 2311, 3477), decay=6.0):
    t = t_(d)
    s = sum(np.sin(2 * np.pi * f * t + rng.uniform(0, 6)) * np.exp(-t * decay * (1 + k * 0.6)) / (1 + k * 0.4)
            for k, f in enumerate(freqs))
    return s


def place(buf, x, at, gain=1.0):
    i = int(at * SR)
    n = min(len(x), len(buf) - i)
    buf[i:i + n] += x[:n] * gain


def beep(f, d, square=0.35):
    t = t_(d)
    s = np.sin(2 * np.pi * f * t) + square * np.sin(2 * np.pi * 3 * f * t) / 3
    return s * env_adsr(len(t), 0.004, 0.03)


def login():
    b = np.zeros(int(2.4 * SR))
    # sub-bass charge with swell
    t = t_(1.0)
    sub = sweep(32, 58, 1.0) * (t / 1.0) ** 1.6
    place(b, sub, 0.0, 0.9)
    # rising whine
    wh = sweep(180, 900, 0.95) * (t_(0.95) / 0.95) ** 2 * 0.25
    place(b, wh, 0.0, 0.5)
    # hydraulic hiss
    n = rng.normal(0, 1, int(0.35 * SR))
    hiss = highpass(lowpass(n, 6000), 1500) * np.exp(-t_(0.35) * 9)
    place(b, hiss, 0.95, 0.55)
    # clamp: thump + metal clank
    th = np.sin(2 * np.pi * 55 * t_(0.4)) * np.exp(-t_(0.4) * 11)
    place(b, th, 1.0, 1.0)
    place(b, metal(1.2), 1.0, 0.45)
    # energy swell (shimmer) after the clamp
    sw = sum(np.sin(2 * np.pi * f * t_(1.3)) for f in (440, 660, 880.5, 1320)) / 4
    sw *= np.sin(np.pi * np.clip(t_(1.3) / 1.3, 0, 1)) ** 2
    place(b, sw, 1.05, 0.22)
    return b


def logout():
    d = 1.2
    s = sweep(900, 55, d) * np.exp(-t_(d) * 1.2) * 0.6
    s += sweep(450, 28, d) * np.exp(-t_(d) * 1.0) * 0.4
    b = np.zeros(int(1.45 * SR))
    place(b, s * env_adsr(len(s), 0.01, 0.2), 0.0)
    click = rng.normal(0, 1, int(0.012 * SR)) * np.exp(-t_(0.012) * 400)
    place(b, highpass(click, 2000), 1.2, 0.8)
    place(b, np.sin(2 * np.pi * 70 * t_(0.12)) * np.exp(-t_(0.12) * 40), 1.2, 0.6)
    return b


def double_beep(f):
    b = np.zeros(int(0.42 * SR))
    place(b, beep(f, 0.09), 0.0, 0.6)
    place(b, beep(f, 0.09), 0.17, 0.6)
    return b


def click():
    n = int(0.06 * SR)
    tr = highpass(rng.normal(0, 1, int(0.004 * SR)), 3000) * np.exp(-t_(0.004) * 900)
    b = np.zeros(n)
    place(b, tr, 0.0, 0.7)
    place(b, np.sin(2 * np.pi * 2600 * t_(0.05)) * np.exp(-t_(0.05) * 90), 0.001, 0.35)
    return b


def ping():
    b = click()
    b = np.concatenate([b, np.zeros(int(0.15 * SR))])
    place(b, np.sin(2 * np.pi * 1760 * t_(0.2)) * np.exp(-t_(0.2) * 18), 0.01, 0.3)
    return b


def chime():
    b = np.zeros(int(0.6 * SR))
    for at, f in ((0.0, 988), (0.11, 1319)):
        place(b, (np.sin(2 * np.pi * f * t_(0.45)) + 0.3 * np.sin(2 * np.pi * 2 * f * t_(0.45))) * np.exp(-t_(0.45) * 8), at, 0.35)
    return b


def blip(f0, f1):
    b = np.zeros(int(0.3 * SR))
    place(b, beep(f0, 0.07, 0.2), 0.0, 0.45)
    place(b, beep(f1, 0.09, 0.2), 0.09, 0.45)
    return b


def save(name, x):
    x = x / max(1e-6, np.abs(x).max()) * 0.85
    # slight stereo width: tiny delay on the right channel
    d = int(0.0004 * SR)
    st = np.stack([x, np.concatenate([np.zeros(d), x[:-d]])], axis=1)
    pcm = (st * 32767).astype(np.int16)
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
        tmp = f.name
    with wave.open(tmp, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-c:a", "libvorbis", "-q:a", "6",
                    os.path.join(OUT, name + ".oga")], check=True)
    os.unlink(tmp)


def main():
    os.makedirs(OUT, exist_ok=True)
    warn = double_beep(1250)
    sounds = {
        "desktop-login": login(),
        "desktop-logout": logout(),
        "dialog-warning": warn,
        "battery-low": warn,
        "battery-caution": warn,
        "dialog-error": double_beep(620),
        "dialog-information": ping(),
        "message-new-instant": chime(),
        "device-added": blip(880, 1320),
        "device-removed": blip(1320, 880),
        "button-pressed": click(),
    }
    for k, v in sounds.items():
        save(k, v)
    print("sounds:", len(sounds))


if __name__ == "__main__":
    main()
