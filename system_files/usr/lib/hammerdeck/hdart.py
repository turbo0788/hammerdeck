"""HammerDeck Steam artwork: a game's icon and name on the HammerDeck background,
in chrome-and-red lettering. Used at runtime by windows-installer (for games
without SteamGridDB art) and by branding/make_steam_art.py (Retro Mode tile)."""
import os
import textwrap
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

WALLPAPER = "/usr/share/wallpapers/HammerDeck/contents/images/3840x2160.png"
# Rajdhani Bold, the HammerDeck OS lettering; Noto Sans Condensed Black if it's missing
FONTS = ("/usr/share/fonts/hammerdeck/Rajdhani-Bold.ttf",
         "/usr/share/fonts/google-noto/NotoSans-CondensedBlack.ttf")
RED = (230, 30, 40)


def font(size):
    for path in FONTS:
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            pass
    return ImageFont.load_default()


def background(w, h, wallpaper=WALLPAPER):
    """The HammerDeck wallpaper, blurred and darkened so it reads as texture."""
    try:
        wp = Image.open(wallpaper).convert("RGB")
    except OSError:
        wp = Image.new("RGB", (w, h), (20, 20, 22))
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
    """One line of text in chrome with a red outline and glow, on transparency."""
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
    stops = [(0.0, (255, 255, 255)), (0.45, (190, 194, 200)), (0.52, (70, 74, 80)),
             (0.75, (160, 165, 172)), (1.0, (235, 238, 242))]
    grad = Image.new("RGB", (1, h))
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


def title_block(text, max_w, max_h, upper=True):
    """Text wrapped onto up to 5 lines and scaled to fit in max_w x max_h."""
    text = text.upper() if upper else text
    best = None
    for width in (8, 10, 12, 16, 20, 28, 40):
        lines = textwrap.wrap(text, width) or [text]
        if len(lines) > 5:
            continue
        rendered = [title(line, 160) for line in lines]
        bw = max(r.width for r in rendered)
        bh = sum(r.height for r in rendered) - (len(rendered) - 1) * 70  # overlap the padding
        scale = min(max_w / bw, max_h / bh, 1.0)
        area = scale * scale * bw * bh  # pick the layout that makes the text biggest
        if best is None or area > best[0]:
            best = (area, scale, rendered, bw, bh)
    _, scale, rendered, bw, bh = best
    block = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    y = 0
    for r in rendered:
        block.alpha_composite(r, ((bw - r.width) // 2, y))
        y += r.height - 70
    return block.resize((max(1, round(bw * scale)), max(1, round(bh * scale))), Image.LANCZOS)


def paste_center(img, layer, cx, cy):
    img.alpha_composite(layer, (round(cx - layer.width / 2), round(cy - layer.height / 2)))


def glowing(icon, size):
    """An icon scaled to size, with a red glow behind it."""
    t = icon.convert("RGBA").resize((size, size), Image.LANCZOS)
    out = Image.new("RGBA", (size + size // 2, size + size // 2), (0, 0, 0, 0))
    mask = Image.new("L", out.size, 0)
    mask.paste(t.getchannel("A"), (size // 4, size // 4))
    out.paste(Image.new("RGBA", out.size, RED + (255,)), (0, 0), mask.filter(ImageFilter.GaussianBlur(size / 10)))
    out.alpha_composite(t, (size // 4, size // 4))
    return out


def make_set(name, icon_path, out_dir, prefix, wallpaper=WALLPAPER):
    """Writes <prefix>-portrait/-banner/-hero/-logo.png (and -icon.png if an icon is given)
    to out_dir. Returns {"portrait"|"banner"|"hero"|"logo": path}."""
    os.makedirs(out_dir, exist_ok=True)
    icon = None
    if icon_path:
        try:
            icon = Image.open(icon_path)
        except OSError:
            icon = None
    paths = {k: os.path.join(out_dir, f"{prefix}-{k}.png") for k in ("portrait", "banner", "hero", "logo")}

    p = background(600, 900, wallpaper)
    if icon:
        paste_center(p, glowing(icon, 380 if icon.width >= 128 else 240), 300, 340)
        paste_center(p, title_block(name, 560, 300), 300, 720)
    else:
        paste_center(p, title_block(name, 560, 600), 300, 450)
    p.convert("RGB").save(paths["portrait"])

    b = background(920, 430, wallpaper)
    if icon:
        paste_center(b, glowing(icon, 300 if icon.width >= 128 else 200), 210, 215)
        paste_center(b, title_block(name, 520, 360), 620, 215)
    else:
        paste_center(b, title_block(name, 840, 360), 460, 215)
    b.convert("RGB").save(paths["banner"])

    h = background(1920, 620, wallpaper)  # no text: Steam draws the logo over it
    if icon:
        paste_center(h, glowing(icon, 440 if icon.width >= 128 else 300), 1640, 310)
    h.convert("RGB").save(paths["hero"])

    title_block(name, 1200, 400).save(paths["logo"])
    if icon:
        icon.convert("RGBA").save(os.path.join(out_dir, f"{prefix}-icon.png"))
    return paths
