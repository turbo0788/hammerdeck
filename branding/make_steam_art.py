#!/usr/bin/env python3
"""Draws the Steam library artwork for the "Retro Mode" shortcut that HammerDeck
adds to Steam (build_files/branding/steam/). Steam uses five pictures per game:
portrait (library grid), banner (recent games), hero (big header on the game
page), logo (title drawn over the hero) and icon.
Run from the repo root:  python3 branding/make_steam_art.py"""
import os
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
B = os.path.join(ROOT, "build_files", "branding")
OUT = os.path.join(B, "steam")
TILE = os.path.join(ROOT, "build_files", "icons", "emulation.png")
FONT = "/usr/share/fonts/google-noto/NotoSans-CondensedBlack.ttf"
RED = (230, 30, 40)


def font(size):
    try:
        return ImageFont.truetype(FONT, size)
    except OSError:
        return ImageFont.load_default()


def background(w, h):
    """The HammerDeck wallpaper, blurred and darkened so it reads as texture."""
    wp = Image.open(os.path.join(B, "wallpaper.png")).convert("RGB")
    scale = max(w / wp.width, h / wp.height)
    wp = wp.resize((round(wp.width * scale), round(wp.height * scale)), Image.LANCZOS)
    x, y = (wp.width - w) // 2, (wp.height - h) // 2
    img = wp.crop((x, y, x + w, y + h)).filter(ImageFilter.GaussianBlur(max(w, h) / 90))
    img = ImageEnhance.Brightness(img).enhance(0.45)
    # red glow in the middle, dark vignette at the edges
    glow = Image.new("L", (w, h), 0)
    ImageDraw.Draw(glow).ellipse((w * 0.15, h * 0.15, w * 0.85, h * 0.85), fill=120)
    glow = glow.filter(ImageFilter.GaussianBlur(max(w, h) / 6))
    img = Image.composite(Image.new("RGB", (w, h), (120, 10, 16)), img, glow)
    vig = Image.new("L", (w, h), 0)
    ImageDraw.Draw(vig).rectangle((0, 0, w, h), outline=255, width=max(w, h) // 10)
    vig = vig.filter(ImageFilter.GaussianBlur(max(w, h) / 12))
    return Image.composite(Image.new("RGB", (w, h), (0, 0, 0)), img, vig).convert("RGBA")


def title(text, size):
    """'RETRO MODE' in chrome with a red outline and glow, on transparency."""
    f = font(size)
    pad = size // 2
    l, t, r, b = f.getbbox(text)
    w, h = r - l + pad * 2, b - t + pad * 2
    pos = (pad - l, pad - t)
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).text(pos, text, font=f, fill=255)
    outline = Image.new("L", (w, h), 0)
    ImageDraw.Draw(outline).text(pos, text, font=f, fill=255, stroke_width=max(2, size // 14))
    # chrome: light at the top, dark band in the middle, light again at the bottom
    grad = Image.new("RGB", (1, h))
    stops = [(0.0, (255, 255, 255)), (0.45, (190, 194, 200)), (0.52, (70, 74, 80)), (0.75, (160, 165, 172)), (1.0, (235, 238, 242))]
    top, bottom = pad, h - pad
    for y in range(h):
        p = min(max((y - top) / max(bottom - top, 1), 0), 1)
        for (p0, c0), (p1, c1) in zip(stops, stops[1:]):
            if p0 <= p <= p1:
                k = (p - p0) / (p1 - p0)
                grad.putpixel((0, y), tuple(round(a + (b2 - a) * k) for a, b2 in zip(c0, c1)))
                break
    grad = grad.resize((w, h))
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    glow = outline.filter(ImageFilter.GaussianBlur(size / 6))
    out.paste(Image.new("RGBA", (w, h), RED + (255,)), (0, 0), glow)
    out.paste(Image.new("RGBA", (w, h), (90, 6, 10, 255)), (0, 0), outline)
    out.paste(grad, (0, 0), mask)
    return out


def paste_center(img, layer, cx, cy):
    img.alpha_composite(layer, (round(cx - layer.width / 2), round(cy - layer.height / 2)))


def tile(size):
    t = Image.open(TILE).convert("RGBA").resize((size, size), Image.LANCZOS)
    shadow = Image.new("RGBA", (size + size // 2, size + size // 2), (0, 0, 0, 0))
    sm = Image.new("L", shadow.size, 0)
    sm.paste(t.getchannel("A"), (size // 4, size // 4))
    shadow.paste(Image.new("RGBA", shadow.size, RED + (255,)), (0, 0), sm.filter(ImageFilter.GaussianBlur(size / 10)))
    shadow.alpha_composite(t, (size // 4, size // 4))
    return shadow


def fit(layer, max_w):
    if layer.width <= max_w:
        return layer
    return layer.resize((max_w, round(layer.height * max_w / layer.width)), Image.LANCZOS)


def main():
    os.makedirs(OUT, exist_ok=True)

    p = background(600, 900)
    paste_center(p, tile(380), 300, 360)
    paste_center(p, fit(title("RETRO", 150), 560), 300, 670)
    paste_center(p, fit(title("MODE", 150), 560), 300, 800)
    p.convert("RGB").save(os.path.join(OUT, "retro-mode-portrait.png"))

    b = background(920, 430)
    paste_center(b, tile(300), 210, 215)
    paste_center(b, fit(title("RETRO", 140), 520), 620, 150)
    paste_center(b, fit(title("MODE", 140), 520), 620, 285)
    b.convert("RGB").save(os.path.join(OUT, "retro-mode-banner.png"))

    # Hero: no text (Steam draws the logo over it), keep the middle fairly clear
    h = background(1920, 620)
    paste_center(h, tile(440), 1640, 310)
    h.convert("RGB").save(os.path.join(OUT, "retro-mode-hero.png"))

    fit(title("RETRO MODE", 220), 1200).save(os.path.join(OUT, "retro-mode-logo.png"))
    Image.open(TILE).convert("RGBA").save(os.path.join(OUT, "retro-mode-icon.png"))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
