#!/usr/bin/env python3
"""HammerDeck panel, popup and tooltip artwork, made from Breeze's at build time.

  glow_theme.py BREEZE_THEME_DIR HAMMERDECK_THEME_DIR

Breeze's soft black shadows become a red glow, and the backgrounds become fully
opaque (pure black with the HammerDeck colours, which matters on OLED screens).
Shapes, corners and margins stay Breeze's, so it keeps working as Plasma changes.
"""
import gzip
import os
import re
import sys

RED = "#ff2a2a"
GLOW = 2.4          # shadow opacity is multiplied by this ...
GLOW_MAX = 0.6      # ... up to this
FILES = ["widgets/panel-background", "dialogs/background", "widgets/tooltip",
         "widgets/background"]
VARIANTS = ["", "solid/", "translucent/", "opaque/"]


def stronger(m):
    return f"stop-opacity:{min(GLOW_MAX, float(m.group(1)) * GLOW):.3f}"


def redo_gradient(m):
    g = m.group(0)
    g = re.sub(r"stop-color:#0{3}(0{3})?\b", f"stop-color:{RED}", g)
    g = re.sub(r'stop-color="#0{3}(0{3})?"', f'stop-color="{RED}"', g)
    return re.sub(r"stop-opacity:([0-9.]+)", stronger, g)


def convert(svg):
    svg = re.sub(r"<(linear|radial)Gradient\b.*?</\1Gradient>|<(linear|radial)Gradient\b[^>]*/>",
                 redo_gradient, svg, flags=re.S)
    # opaque backgrounds: the frame pieces are drawn in the background colour at
    # 85-95 % opacity; draw them solid
    svg = re.sub(r"opacity:0\.(8|9)\d*;fill:currentColor", "opacity:1;fill:currentColor", svg)
    return svg


def main(src, dst):
    done = 0
    for v in VARIANTS:
        for f in FILES:
            p = os.path.join(src, v + f + ".svgz")
            if not os.path.exists(p):
                continue
            with gzip.open(p, "rt", encoding="utf-8") as fh:
                svg = convert(fh.read())
            out = os.path.join(dst, v + f + ".svgz")
            os.makedirs(os.path.dirname(out), exist_ok=True)
            with gzip.GzipFile(out, "wb", mtime=0) as fh:
                fh.write(svg.encode("utf-8"))
            done += 1
    print(f"glow_theme: {done} files")
    if done == 0:
        sys.exit("glow_theme: no Breeze artwork found in " + src)


if __name__ == "__main__":
    main(*sys.argv[1:3])
