#!/usr/bin/env python3
"""HammerDeck icon theme: Breeze Dark with its blue turned HammerDeck red.

Runs in the image build (branding.sh). Every Breeze Dark icon that has Breeze's blue in
it (folders, file types, toolbar and tray icons, settings pages, KDE's own apps) is
copied into /usr/share/icons/HammerDeck with each blue swapped for the red of the same
lightness, so the light and dark parts of every icon stay as Breeze drew them. Icons
with no blue are left to Breeze Dark (the theme inherits it). All sizes and aliases of
a recoloured icon are copied together, so a 16 px icon never falls back to a scaled
64 px one. Icons listed in icons/map.txt are skipped: their neon tiles win.

    recolor_icons.py SRC_THEME_DIR DST_THEME_DIR MAP_TXT
"""
import colorsys
import os
import re
import sys

SRC, DST, MAP = sys.argv[1:4]
HEX = re.compile(r"#([0-9a-fA-F]{6})\b")
RED_HUE = 357 / 360            # HammerDeck red, 230,30,40
EXACT = {"3daee9": "e61e28", "3daee6": "e61e28", "1d99f3": "d81a24"}   # Breeze's accents


def is_blue(h, s):
    return 0.50 <= h <= 0.66 and s > 0.30


def red(m):
    hx = m.group(1).lower()
    if hx in EXACT:
        return "#" + EXACT[hx]
    r, g, b = (int(hx[i:i + 2], 16) / 255 for i in (0, 2, 4))
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    if not is_blue(h, s):
        return m.group(0)
    if l > 0.8:                 # pale blue tints (screens, paper) go neutral, not pink
        s *= 0.3
    r, g, b = colorsys.hls_to_rgb(RED_HUE, l, min(1.0, s * 1.05))
    return "#%02x%02x%02x" % (round(r * 255), round(g * 255), round(b * 255))


def has_blue(text):
    for hx in HEX.findall(text):
        r, g, b = (int(hx[i:i + 2], 16) / 255 for i in (0, 2, 4))
        h, l, s = colorsys.rgb_to_hls(r, g, b)
        if is_blue(h, s) and 0.12 < l < 0.92:
            return True
    return False


def stem(name):
    return name.rsplit(".", 1)[0]


skip = set()
for line in open(MAP):
    if line.strip() and not line.startswith("#"):
        skip.update(line.split()[1:])

# 1. which icon names have blue in any size
entries = []                    # (reldir, name, is_link)
blue = set()
for d, dirs, files in os.walk(SRC):
    rel = os.path.relpath(d, SRC)
    for f in files + [x for x in dirs if os.path.islink(os.path.join(d, x))]:
        p = os.path.join(d, f)
        entries.append((rel, f, os.path.islink(p)))
        if not os.path.islink(p) and f.endswith(".svg"):
            with open(p, errors="ignore") as fh:
                if has_blue(fh.read()):
                    blue.add(stem(f))

# aliases (links) whose target is a blue icon are blue too; follow chains
links = {}
for rel, f, link in entries:
    if link:
        links[(rel, f)] = os.path.normpath(os.path.join(rel, os.readlink(os.path.join(SRC, rel, f))))
changed = True
while changed:
    changed = False
    for (rel, f), tgt in links.items():
        if stem(f) not in blue and stem(os.path.basename(tgt)) in blue:
            blue.add(stem(f))
            changed = True
blue -= skip

# 2. copy every size and alias of those names, recoloured
n = 0
for rel, f, link in entries:
    if stem(f) not in blue or f == "index.theme":
        continue
    src, dst = os.path.join(SRC, rel, f), os.path.join(DST, rel, f)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if os.path.lexists(dst):
        os.remove(dst)
    if link:
        os.symlink(os.readlink(src), dst)
    elif f.endswith(".svg"):
        with open(src, errors="ignore") as fh:
            text = fh.read()
        with open(dst, "w") as fh:
            fh.write(HEX.sub(red, text))
        n += 1
    else:
        with open(src, "rb") as a, open(dst, "wb") as b:
            b.write(a.read())

# links whose target wasn't copied would be broken: drop them (Breeze Dark has them)
for d, dirs, files in os.walk(DST):
    for f in files + dirs:
        p = os.path.join(d, f)
        if os.path.islink(p) and not os.path.exists(p):
            os.remove(p)

# 3. index.theme: Breeze Dark's folders (so sizes and scales match) plus the tiles
out, dirs_line = [], None
section = None
for line in open(os.path.join(SRC, "index.theme")):
    line = line.rstrip("\n")
    if line.startswith("["):
        section = line
    if section == "[Icon Theme]":
        if re.match(r"(Name|Comment)(\[.*\])?=", line) or line.startswith(("Inherits=", "Example=")):
            continue
        if line.startswith("Directories="):
            line += ",apps/256"
        if line == "[Icon Theme]":
            out += [line, "Name=HammerDeck", "Comment=Breeze Dark in HammerDeck red, with neon app tiles",
                    "Inherits=breeze-dark,breeze,hicolor"]
            continue
    out.append(line)
out += ["", "[apps/256]", "Size=256", "MinSize=16", "MaxSize=512", "Context=Applications", "Type=Scalable"]
with open(os.path.join(DST, "index.theme"), "w") as fh:
    fh.write("\n".join(out) + "\n")
print(f"HammerDeck icons: {len(blue)} Breeze icons recoloured ({n} files)")
