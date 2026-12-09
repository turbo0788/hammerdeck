#!/usr/bin/env python3
"""HammerDeck icon tiles (build_files/icons/*.png, 256x256), made to be easy to tell
apart at taskbar size: a metal frame, a dark panel tinted in each tile's own colour,
and one big, bold neon symbol, without the gear and circuit clutter or a nameplate.

Only HammerDeck's own tools and generic system actions get a tile. Branded apps
(Steam, Discord, Heroic, Lutris, ...) keep their own icons: their real logo is
what people recognise. Which tile stands in for which icon name is map.txt.

    python3 branding/make_icons.py       (needs numpy, opencv-python-headless, pillow)
"""
import math
import os

import cv2
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ICONS = os.path.join(HERE, "..", "build_files", "icons")
CLAUDE_MARK = os.path.join(HERE, "source", "claude-mark.png")
S = 256          # tile size
G = 1000         # glyph drawing space (drawn big, then scaled into the tile)
GLYPH_PX = 158   # glyph box size in the tile
T = 78           # neon stroke width in glyph space (~12 px in the tile)


# ------------------------------------------------------------------ glyphs
def canvas():
    return np.zeros((G, G), np.float32)


def line(m, pts, closed=False, t=T):
    cv2.polylines(m, [np.int32(pts)], closed, 1.0, t, cv2.LINE_AA)


def arc(m, c, r, a0, a1, t=T):
    cv2.ellipse(m, (int(c[0]), int(c[1])), (int(r[0]), int(r[1])), 0, a0, a1, 1.0, t, cv2.LINE_AA)


def dot(m, c, r):
    cv2.circle(m, (int(c[0]), int(c[1])), int(r), 1.0, -1, cv2.LINE_AA)


def outline(shape, t=T):
    """Neon tube along the inside edge of a filled shape."""
    s = (shape > 0.5).astype(np.uint8)
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (t, t))
    return np.clip(shape - cv2.erode(s, k).astype(np.float32), 0, 1)


def arrowhead(m, p, d, size=150):
    d = np.array(d, np.float32) / np.linalg.norm(d)
    n = np.array([-d[1], d[0]])
    p = np.array(p, np.float32)
    tri = [p + d * size, p + n * size * 0.75, p - n * size * 0.75]
    cv2.fillPoly(m, [np.int32(tri)], 1.0, cv2.LINE_AA)


def g_power():
    m = canvas()
    arc(m, (500, 545), (310, 310), -55, 235)
    line(m, [(500, 130), (500, 500)])
    return m


def g_restart():
    m = canvas()
    c, r = (500, 520), 310
    arc(m, c, (r, r), -35, 255)
    a = math.radians(-35)
    p = (c[0] + r * math.cos(a), c[1] + r * math.sin(a))
    arrowhead(m, p, (math.sin(a), -math.cos(a)), 170)
    return m


def g_sleep():
    s = canvas()
    dot(s, (470, 520), 330)
    cut = canvas()
    dot(cut, (640, 400), 290)
    m = outline(np.clip(s - cut, 0, 1))
    for cx, cy, r in ((760, 640, 70), (840, 470, 45)):
        line(m, [(cx - r, cy), (cx + r, cy)], t=34)
        line(m, [(cx, cy - r), (cx, cy + r)], t=34)
    return m


def g_terminal():
    m = canvas()
    s = canvas()
    cv2.rectangle(s, (110, 190), (890, 810), 1.0, -1)
    m += outline(s)
    line(m, [(110, 320), (890, 320)], t=50)
    line(m, [(270, 450), (420, 560), (270, 670)])
    line(m, [(490, 680), (700, 680)])
    return np.clip(m, 0, 1)


def g_files():
    s = canvas()
    cv2.fillPoly(s, [np.int32([(120, 230), (400, 230), (470, 320), (880, 320), (880, 800), (120, 800)])], 1.0)
    m = outline(s)
    line(m, [(160, 430), (840, 430)], t=50)
    return np.clip(m, 0, 1)


def g_settings():
    s = canvas()
    c = (500, 500)
    dot(s, c, 285)
    for i in range(8):
        a = i * math.pi / 4
        d = np.array([math.cos(a), math.sin(a)])
        n = np.array([-d[1], d[0]])
        p0, p1 = np.array(c) + d * 230, np.array(c) + d * 400
        cv2.fillPoly(s, [np.int32([p0 + n * 80, p1 + n * 62, p1 - n * 62, p0 - n * 80])], 1.0, cv2.LINE_AA)
    hole = canvas()
    dot(hole, c, 115)
    return outline(np.clip(s - hole, 0, 1))


def g_monitor():
    m = canvas()
    s = canvas()
    cv2.rectangle(s, (100, 170), (900, 700), 1.0, -1)
    m += outline(s)
    line(m, [(500, 700), (500, 810)])
    line(m, [(330, 830), (670, 830)])
    line(m, [(190, 450), (340, 450), (400, 300), (490, 600), (560, 370), (610, 450), (810, 450)], t=58)
    return np.clip(m, 0, 1)


def gamepad(dy=0, k=1.0):
    def P(x, y):
        return (500 + (x - 500) * k, 500 + (y - 500) * k + dy)
    s = canvas()
    cv2.fillPoly(s, [np.int32([P(260, 330), P(740, 330), P(830, 470), P(880, 700), P(800, 760),
                               P(690, 650), P(310, 650), P(200, 760), P(120, 700), P(170, 470)])], 1.0, cv2.LINE_AA)
    s = cv2.GaussianBlur(s, (0, 0), 40)
    s = (s > 0.5).astype(np.float32)
    m = outline(s, int(T * k))
    t = int(52 * k)
    line(m, [P(255, 500), P(395, 500)], t=t)
    line(m, [P(325, 430), P(325, 570)], t=t)
    for x, y in ((660, 450), (740, 530)):
        dot(m, P(x, y), 40 * k)
    return np.clip(m, 0, 1)


def g_input():
    return gamepad(30)


def g_godmode():
    m = gamepad(110, 0.86)
    cv2.ellipse(m, (500, 215), (215, 62), 0, 0, 360, 1.0, 50, cv2.LINE_AA)
    return np.clip(m, 0, 1)


def g_install():
    m = canvas()
    line(m, [(500, 120), (500, 590)])
    line(m, [(320, 430), (500, 610), (680, 430)])
    line(m, [(150, 600), (150, 840), (850, 840), (850, 600)])
    return m


def g_emulation():
    m = canvas()
    s = canvas()
    dot(s, (500, 270), 135)
    m += outline(s)
    line(m, [(500, 405), (500, 610)])
    b = canvas()
    cv2.fillPoly(b, [np.int32([(250, 610), (750, 610), (860, 850), (140, 850)])], 1.0, cv2.LINE_AA)
    m += outline(b)
    dot(m, (700, 730), 44)
    return np.clip(m, 0, 1)


def g_browser():
    m = canvas()
    c, r = (500, 500), 360
    cv2.circle(m, c, r, 1.0, T, cv2.LINE_AA)
    cv2.ellipse(m, c, (150, r), 0, 0, 360, 1.0, 54, cv2.LINE_AA)
    line(m, [(c[0] - r, 500), (c[0] + r, 500)], t=54)
    h = int(math.sqrt(r * r - 190 * 190))
    line(m, [(500 - h, 310), (500 + h, 310)], t=48)
    line(m, [(500 - h, 690), (500 + h, 690)], t=48)
    return np.clip(m, 0, 1)


def g_discover():
    s = canvas()
    cv2.fillPoly(s, [np.int32([(200, 360), (800, 360), (850, 860), (150, 860)])], 1.0, cv2.LINE_AA)
    m = outline(s)
    arc(m, (500, 360), (150, 190), 180, 360)
    arrowhead(m, (500, 560), (0, 1), 120)
    line(m, [(500, 470), (500, 600)], t=58)
    return np.clip(m, 0, 1)


def g_portal():
    m = canvas()
    cv2.circle(m, (500, 500), 350, 1.0, T, cv2.LINE_AA)
    star = []
    for i in range(8):
        a = i * math.pi / 4 - math.pi / 2
        r = 230 if i % 2 == 0 else 70
        star.append((500 + r * math.cos(a), 500 + r * math.sin(a)))
    cv2.fillPoly(m, [np.int32(star)], 1.0, cv2.LINE_AA)
    return np.clip(m, 0, 1)


def g_update():
    """Two arrows chasing round a circle, with a download arrow in the middle."""
    m = canvas()
    c, r = (500, 500), 340
    for a0, a1 in ((200, 340), (20, 160)):
        arc(m, c, (r, r), a0, a1)
        a = math.radians(a1)
        p = (c[0] + r * math.cos(a), c[1] + r * math.sin(a))
        arrowhead(m, p, (-math.sin(a), math.cos(a)), 120)
    line(m, [(500, 300), (500, 610)])
    arrowhead(m, (500, 620), (0, 1), 130)
    return np.clip(m, 0, 1)


def g_anvil():
    """The boot screen's emblem (branding/make_bootscreen.py) as tubes: the anvil, the
    hammer striking it, and a few sparks flying off the blow."""
    import sys
    sys.path.insert(0, HERE)
    import make_bootscreen as bs
    parts = [np.array(f(), np.float32) for f in (bs.anvil_outline, bs.head_outline, bs.handle_outline)]
    allp = np.concatenate(parts)
    lo, hi = allp.min(0), allp.max(0)
    sc = 880 / (hi - lo).max()
    off = 500 - (lo + hi) / 2 * sc + np.array([0, 20])
    anvil, head, handle = (np.int32(p * sc + off) for p in parts)
    s = canvas()
    cv2.fillPoly(s, [anvil], 1.0, cv2.LINE_AA)
    m = outline(s, 66)
    ham = canvas()                       # the hammer solid, so it reads at icon size
    cv2.fillPoly(ham, [head], 1.0, cv2.LINE_AA)
    cv2.fillPoly(ham, [handle], 1.0, cv2.LINE_AA)
    gap = cv2.dilate((ham > 0.5).astype(np.uint8), np.ones((41, 41), np.uint8))
    m = np.maximum(m * (1 - gap), ham)
    sx, sy = np.array(bs.STRIKE) * sc + off
    for ang, r0, r1 in ((14, 120, 250), (42, 120, 230)):
        a = math.radians(ang)
        d = np.array([math.cos(a), -math.sin(a)])
        p0, p1 = np.array([sx, sy]) + d * r0, np.array([sx, sy]) + d * r1
        cv2.line(m, tuple(np.int32(p0)), tuple(np.int32(p1)), 1.0, 38, cv2.LINE_AA)
    return np.clip(m, 0, 1)


# ------------------------------------------------------------------ tile
def frame(accent):
    """Metal frame and panel tinted with the accent colour, at 4x, returned as float RGBA at S."""
    k = 4
    n = S * k
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)

    def rrect(m, inset, r):
        cv2.rectangle(m, (inset + r, inset), (n - 1 - inset - r, n - 1 - inset), 1.0, -1)
        cv2.rectangle(m, (inset, inset + r), (n - 1 - inset, n - 1 - inset - r), 1.0, -1)
        for cx in (inset + r, n - 1 - inset - r):
            for cy in (inset + r, n - 1 - inset - r):
                cv2.circle(m, (cx, cy), r, 1.0, -1, cv2.LINE_AA)
        return m

    outer = rrect(np.zeros((n, n), np.float32), 4 * k, 42 * k)
    inner = rrect(np.zeros((n, n), np.float32), 20 * k, 28 * k)
    rgb = np.zeros((n, n, 3), np.float32)
    # bezel: brushed gunmetal, lit from the top
    metal = 112 - 62 * (yy / n) + 6 * (cv2.resize(np.random.default_rng(3).random((n, 24)).astype(np.float32),
                                                  (n, n)) - 0.5)
    hi = np.clip(outer - np.roll(outer, (6 * k, 6 * k), (0, 1)), 0, 1)
    lo = np.clip(outer - np.roll(outer, (-6 * k, -6 * k), (0, 1)), 0, 1)
    metal += 70 * cv2.GaussianBlur(hi, (0, 0), 3 * k) - 40 * cv2.GaussianBlur(lo, (0, 0), 3 * k)
    rgb[:] = np.dstack([metal, metal * 1.02, metal * 1.08])
    # panel: near-black, glowing in the accent colour from the middle
    d = np.sqrt((xx - n / 2) ** 2 + (yy - n / 2) ** 2) / (n / 2)
    glow = np.clip(1 - d, 0, 1) ** 1.6
    panel = np.full((n, n, 3), 13, np.float32) + glow[..., None] * accent * 0.42 + accent * 0.07
    rim = np.clip(inner - cv2.erode(inner, np.ones((3 * k, 3 * k), np.uint8)), 0, 1)   # thin accent rim
    inner_shadow = cv2.GaussianBlur(inner, (0, 0), 6 * k)
    panel *= (0.55 + 0.45 * inner_shadow)[..., None]
    rgb = rgb * (1 - inner[..., None]) + panel * inner[..., None]
    rgb = rgb * (1 - rim[..., None] * 0.8) + accent * rim[..., None] * 0.8
    out = np.dstack([rgb, outer * 255])
    return cv2.resize(out, (S, S), interpolation=cv2.INTER_AREA)


def neon(tile, mask, accent, glow=1.0):
    """Adds a glyph mask (S x S, 0..1) as white-hot neon in the accent colour."""
    core_col = 0.78 * np.array([255, 252, 248], np.float32) + 0.22 * accent
    halo = np.clip(cv2.GaussianBlur(mask, (0, 0), 3.0) * 1.5 * glow, 0, 1)
    wide = np.clip(cv2.GaussianBlur(mask, (0, 0), 10) * 1.3 * glow, 0, 1)
    rgb = tile[..., :3]
    rgb = rgb + (wide[..., None] * accent * 0.55)
    rgb = rgb * (1 - halo[..., None]) + accent * halo[..., None]
    rgb = rgb * (1 - mask[..., None]) + core_col * mask[..., None]
    tile[..., :3] = np.clip(rgb, 0, 255)
    return tile


def place(glyph, size=GLYPH_PX, dy=0):
    g = cv2.resize(glyph, (size, size), interpolation=cv2.INTER_AREA)
    m = np.zeros((S, S), np.float32)
    o = (S - size) // 2
    m[o + dy:o + dy + size, o:o + size] = g
    return np.clip(m, 0, 1)


def claude_glyph(size=150):
    mark = np.asarray(Image.open(CLAUDE_MARK).getchannel("A"), np.float32) / 255   # shape is in the alpha
    return place(mark, size)


def badge_terminal(tile):
    """Small terminal badge in the bottom-right corner (for the Ubuntu container's Claude)."""
    x0, y0, x1, y1 = 158, 160, 222, 214
    b = tile[y0:y1, x0:x1, :3]
    b[:] = b * 0.15 + np.array([20, 20, 24]) * 0.85
    m = np.zeros((S, S), np.float32)
    cv2.rectangle(m, (x0, y0), (x1, y1), 1.0, 3, cv2.LINE_AA)
    cv2.polylines(m, [np.int32([(x0 + 12, y0 + 16), (x0 + 24, y0 + 27), (x0 + 12, y0 + 38)])], False, 1.0, 4, cv2.LINE_AA)
    cv2.line(m, (x0 + 31, y0 + 38), (x0 + 50, y0 + 38), 1.0, 4, cv2.LINE_AA)
    return neon(tile, m, np.array([233, 84, 32], np.float32), 0.6)


TILES = {   # name: (glyph, accent RGB)
    "power":     (g_power,     (255, 48, 48)),
    "restart":   (g_restart,   (160, 235, 60)),
    "sleep":     (g_sleep,     (120, 110, 255)),
    "terminal":  (g_terminal,  (50, 230, 110)),
    "files":     (g_files,     (255, 185, 40)),
    "settings":  (g_settings,  (100, 165, 255)),
    "monitor":   (g_monitor,   (30, 215, 230)),
    "input":     (g_input,     (185, 85, 255)),
    "godmode":   (g_godmode,   (255, 222, 80)),
    "install":   (g_install,   (50, 130, 255)),
    "emulation": (g_emulation, (255, 60, 190)),
    "browser":   (g_browser,   (255, 125, 35)),
    "discover":  (g_discover,  (30, 205, 165)),
    "portal":    (g_portal,    (255, 85, 120)),
    "anvil":     (g_anvil,     (255, 36, 36)),
    "update":    (g_update,    (255, 70, 50)),
}


def main():
    for name, (fn, acc) in TILES.items():
        acc = np.array(acc, np.float32)
        tile = neon(frame(acc), place(fn()), acc)
        Image.fromarray(tile.astype(np.uint8)).save(os.path.join(ICONS, f"{name}.png"), optimize=True)
    acc = np.array([230, 120, 75], np.float32)
    tile = neon(frame(acc), claude_glyph(), acc)
    Image.fromarray(tile.astype(np.uint8)).save(os.path.join(ICONS, "claude.png"), optimize=True)
    acc = np.array([233, 84, 32], np.float32)
    tile = badge_terminal(neon(frame(acc), claude_glyph(132), acc, 0.8))
    Image.fromarray(tile.astype(np.uint8)).save(os.path.join(ICONS, "claude-ubuntu.png"), optimize=True)
    # the empty tile other apps' own icons are put in (system_files/.../icon-frames)
    acc = np.array([255, 36, 36], np.float32)
    Image.fromarray(frame(acc).astype(np.uint8)).save(os.path.join(ICONS, "frame.png"), optimize=True)
    print("tiles:", len(TILES) + 2)


if __name__ == "__main__":
    main()
