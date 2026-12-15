"""HammerDeck's forge look, from the default wallpaper (source/wallpaper-forge.jpg):

  forge_title(text, cap)  the HAMMERDECK lettering: wide, squared letters with cut
                          corners (Chakra Petch Bold, widened a little), a brushed
                          gunmetal face, a bright bevel, a red-hot rim and a red glow.
                          Drawn in code, so it is sharp at any size and on any
                          background. Returns an RGBA image (numpy), cropped.
  emblem(width)           the hammer striking the anvil with the lettering on it, cut
                          out of the wallpaper (masks from make_forge_masks.py): for
                          dark screens (boot screen, Retro Mode, Steam videos).

Font: Chakra Petch Bold from github.com/google/fonts (ofl/chakrapetch), Open Font
License; HD_CHAKRA points at it (default: ~/.cache/hammerdeck-branding/fonts).
Needs numpy, opencv-python-headless and pillow.
"""
import os

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
WALLPAPER = os.path.join(HERE, "source", "wallpaper-forge.jpg")
FONT = os.environ.get("HD_CHAKRA", os.path.expanduser(
    "~/.cache/hammerdeck-branding/fonts/ChakraPetch-Bold.ttf"))
WIDEN = 1.10          # the wallpaper's letters are a little wider than the font's
TRACK = 0.06          # letter spacing, in cap heights

RIM = np.array([255, 62, 40], np.float32)
RIM_DARK = np.array([150, 14, 12], np.float32)
GLOW = np.array([255, 40, 24], np.float32)


def _disk(r):
    r = max(1, int(round(r)))
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))


def _mask(text, cap):
    """Glyph mask (float 0..1) with the cap height `cap` pixels, padded for the effects."""
    f = ImageFont.truetype(FONT, int(cap * 1.42))
    probe = ImageDraw.Draw(Image.new("L", (1, 1)))
    capbox = probe.textbbox((0, 0), "H", font=f)
    scale = cap / (capbox[3] - capbox[1])
    f = ImageFont.truetype(FONT, max(4, int(round(cap * 1.42 * scale))))
    track = TRACK * cap
    widths = [probe.textlength(c, font=f) for c in text]
    pad = int(cap * 0.5)
    w = int(sum(widths) + track * (len(text) - 1)) + 2 * pad
    m = Image.new("L", (w, int(cap * 1.6) + 2 * pad))
    d = ImageDraw.Draw(m)
    x = pad
    for c, cw in zip(text, widths):
        d.text((x, pad + cap * 0.3 + cap), c, font=f, fill=255, anchor="ls")
        x += cw + track
    m = m.resize((int(m.width * WIDEN), m.height), Image.LANCZOS)
    return np.asarray(m, np.float32) / 255


def forge_title(text, cap, glow=True, seed=3):
    """The lettering as RGBA (uint8 numpy array), cap height `cap` pixels."""
    rng = np.random.default_rng(seed)
    m = _mask(text, cap)
    h, w = m.shape
    rim_w, bevel_w, outline_w = cap * 0.04, cap * 0.032, cap * 0.02
    grown = cv2.dilate(m, _disk(rim_w))
    outer = cv2.dilate(m, _disk(rim_w + outline_w))
    face = cv2.erode(m, _disk(bevel_w))

    # light from the top left: a bevel lit on its upper-left side
    gx = cv2.Sobel(cv2.GaussianBlur(m, (0, 0), bevel_w * 0.6), cv2.CV_32F, 1, 0)
    gy = cv2.Sobel(cv2.GaussianBlur(m, (0, 0), bevel_w * 0.6), cv2.CV_32F, 0, 1)
    lit = np.clip((gx + gy) / (np.abs(gx) + np.abs(gy) + 1e-4), -1, 1)   # +1 facing up-left

    ys = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    # gunmetal face: lighter at the top, brushed streaks, a few scratches
    base = 84 - 36 * np.clip((ys - 0.3) / 0.6, 0, 1) + np.zeros((h, w), np.float32)
    streak = cv2.GaussianBlur(rng.normal(0, 1, (h, w)).astype(np.float32), (0, 0), sigmaX=cap * 0.4, sigmaY=0.6)
    base += streak / (streak.std() + 1e-4) * 6
    scratch = np.zeros((h, w), np.float32)
    for _ in range(int(w * h / (cap * cap) * 6)):
        x0, y0 = rng.uniform(0, w), rng.uniform(0, h)
        a, L = rng.uniform(-0.5, 0.5), rng.uniform(0.05, 0.3) * cap
        cv2.line(scratch, (int(x0), int(y0)), (int(x0 + L * np.cos(a)), int(y0 + L * np.sin(a))), 1.0, 1)
    base += cv2.GaussianBlur(scratch, (0, 0), 0.6) * 28
    face_rgb = np.dstack([base, base, base * 1.04])

    bevel = np.clip(m - face, 0, 1)
    bev_v = 128 + 90 * lit                                  # bright steel / shadowed steel
    bevel_rgb = np.dstack([bev_v, bev_v * 0.97, bev_v * 0.97])

    rim = np.clip(grown - m, 0, 1)
    t = np.clip(ys * 1.3 - 0.15, 0, 1)[..., None]
    rim_rgb = RIM * (1 - t) + RIM_DARK * t + 0 * rim[..., None]
    hot = cv2.GaussianBlur(rim, (0, 0), rim_w * 0.5)[..., None]   # white-hot core of the rim
    rim_rgb = rim_rgb * (1 - 0.35 * hot) + np.array([255, 190, 150], np.float32) * 0.35 * hot

    outline = np.clip(outer - grown, 0, 1)

    rgb = np.zeros((h, w, 3), np.float32)
    a = np.zeros((h, w), np.float32)
    def put(layer_rgb, alpha):
        nonlocal rgb, a
        rgb = rgb * (1 - alpha[..., None]) + layer_rgb * alpha[..., None]
        a = a * (1 - alpha) + alpha
    if glow:
        g = cv2.GaussianBlur(outer, (0, 0), cap * 0.18) * 0.75 + cv2.GaussianBlur(outer, (0, 0), cap * 0.05) * 0.4
        put(np.broadcast_to(GLOW, (h, w, 3)), np.clip(g, 0, 1) * 0.85)
    put(np.broadcast_to(np.array([22, 8, 8], np.float32), (h, w, 3)), outline)
    put(rim_rgb, rim)
    put(bevel_rgb, np.clip(m, 0, 1))
    put(face_rgb, face)
    out = np.dstack([np.clip(rgb, 0, 255), np.clip(a * 255, 0, 255)]).astype(np.uint8)
    ys_, xs_ = np.nonzero(out[..., 3] > 2)
    return out[ys_.min():ys_.max() + 1, xs_.min():xs_.max() + 1]


def _soft(m, sigma=2.5):
    m = cv2.GaussianBlur(m.astype(np.float32) / 255, (0, 0), sigma)
    return np.clip((m - 0.5) * 3 + 0.5, 0, 1)              # smooth, slightly soft edge


def emblem(width=None, glow=True):
    """The wallpaper's hammer striking the anvil (with its HAMMERDECK lettering), cut
    out, with the flash of the blow between them and a faint red glow around it for
    dark backgrounds. RGBA (uint8). Masks: make_forge_masks.py."""
    im = cv2.cvtColor(cv2.imread(WALLPAPER), cv2.COLOR_BGR2RGB)
    h_, w_ = im.shape[:2]
    anvil = _soft(cv2.imread(os.path.join(HERE, "source", "forge-anvil-mask.png"), 0))
    hammer = _soft(cv2.imread(os.path.join(HERE, "source", "forge-hammer-mask.png"), 0))
    yy, xx = np.mgrid[0:h_, 0:w_].astype(np.float32)
    hammer *= np.clip(yy / 150, 0, 1) ** 1.3                # the arm fades out upwards
    # the blow: the bright flash, lightning and sparks around the strike point
    lum = im.max(axis=2).astype(np.float32) / 255
    d = np.sqrt(((xx - 1335) / 470) ** 2 + ((yy - 488) / 120) ** 2)
    flash = np.clip((lum - 0.55) / 0.35, 0, 1) * np.clip((1 - d) / 0.45, 0, 1)
    a = np.maximum(np.maximum(anvil, hammer), flash)
    ys, xs = np.nonzero(a > 0.02)
    pad = 90
    y0, y1 = max(0, ys.min() - pad), min(h_, ys.max() + pad)
    x0, x1 = max(0, xs.min() - pad), min(w_, xs.max() + pad)
    c = im[y0:y1, x0:x1].astype(np.float32)
    a = a[y0:y1, x0:x1]
    if glow:
        g = cv2.GaussianBlur(np.maximum(anvil, hammer)[y0:y1, x0:x1], (0, 0), 28) * 0.55
        ga = np.clip(g * (1 - a), 0, 1)
        rgb = (c * a[..., None] + GLOW * ga[..., None]) / np.maximum(a + ga, 1e-4)[..., None]
        alpha = np.clip(a + ga, 0, 1)
    else:
        rgb, alpha = c, a
    out = np.dstack([np.clip(rgb, 0, 255), alpha * 255]).astype(np.uint8)
    if width:
        h, w = out.shape[:2]
        out = cv2.resize(out, (width, round(h * width / w)), interpolation=cv2.INTER_AREA)
    return out


def emblem_layers():
    """The emblem in separate pieces for animation, all the same size as emblem() and
    lined up with it: anvil (with the lettering), hammer, flash (the blow) and glow
    (the red glow around them). Float RGBA 0..1, straight alpha."""
    im = cv2.cvtColor(cv2.imread(WALLPAPER), cv2.COLOR_BGR2RGB)
    h_, w_ = im.shape[:2]
    anvil = _soft(cv2.imread(os.path.join(HERE, "source", "forge-anvil-mask.png"), 0))
    hammer = _soft(cv2.imread(os.path.join(HERE, "source", "forge-hammer-mask.png"), 0))
    yy, xx = np.mgrid[0:h_, 0:w_].astype(np.float32)
    hammer *= np.clip(yy / 150, 0, 1) ** 1.3
    lum = im.max(axis=2).astype(np.float32) / 255
    d = np.sqrt(((xx - 1335) / 470) ** 2 + ((yy - 488) / 120) ** 2)
    flash = np.clip((lum - 0.55) / 0.35, 0, 1) * np.clip((1 - d) / 0.45, 0, 1)
    flash *= 1 - np.maximum(anvil, hammer)          # only what's between and around them
    a = np.maximum(np.maximum(anvil, hammer), flash)
    ys, xs = np.nonzero(a > 0.02)
    pad = 90
    y0, y1 = max(0, ys.min() - pad), min(h_, ys.max() + pad)
    x0, x1 = max(0, xs.min() - pad), min(w_, xs.max() + pad)
    c = im[y0:y1, x0:x1].astype(np.float32) / 255
    out = {}
    for name, m in (("anvil", anvil), ("hammer", hammer), ("flash", flash)):
        out[name] = np.dstack([c, m[y0:y1, x0:x1]]).astype(np.float32)
    g = cv2.GaussianBlur(np.maximum(anvil, hammer)[y0:y1, x0:x1], (0, 0), 28) * 0.55
    out["glow"] = np.dstack([np.broadcast_to(GLOW / 255, g.shape + (3,)), np.clip(g, 0, 1)]).astype(np.float32)
    return out


if __name__ == "__main__":           # a preview sheet
    import sys
    t = forge_title("HAMMERDECK", 160)
    t2 = forge_title("HAMMERDECK OS", 60)
    b = emblem(1200)
    W = max(t.shape[1], b.shape[1]) + 80
    sheet = Image.new("RGB", (W, t.shape[0] + t2.shape[0] + b.shape[0] + 240), (8, 8, 10))
    y = 40
    for part in (t, t2, b):
        p = Image.fromarray(part)
        sheet.paste(p, ((W - p.width) // 2, y), p)
        y += p.height + 60
    sheet.save(sys.argv[1] if len(sys.argv) > 1 else "forge-preview.png")
