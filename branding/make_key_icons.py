#!/usr/bin/env python3
"""Keyboard-key pictures for ES-DE's button prompts (the bar at the bottom of
Retro Mode) when no controller is connected.

ES-DE only has controller pictures (Xbox, PlayStation, Switch, SNES). The
HammerDeck theme swaps these keycaps in through help-keyboard.xml; retro-input
picks that or help-controller.xml each time Retro Mode starts.

White on transparent: the theme tints them (helpsystem iconColor), like ES-DE's
own icons. Keys are ES-DE's keyboard defaults.

    python3 branding/make_key_icons.py      (needs Pillow and HD_ROBOTO, the Roboto
                                             variable font; default in ~/.cache)
"""
import os
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "system_files/usr/share/hammerdeck/es-de/hammerdeck-es-de/images/keys")
FONT = os.environ.get("HD_ROBOTO", os.path.expanduser("~/.cache/hammerdeck-branding/fonts/Roboto.ttf"))

H = 96            # picture height; ES-DE scales it to the prompt bar's height
LINE = 7          # keycap outline
PAD = 22          # space either side of the label
GAP = 10          # between two keycaps in one picture

# ES-DE prompt name -> keycaps (a label, or "<up>" "<down>" "<left>" "<right>")
KEYS = {
    "button_a_XBOX": ["ENTER"], "button_b_XBOX": ["BKSP"],
    "button_x_XBOX": ["DEL"], "button_y_XBOX": ["INS"],
    "button_back_XBOX": ["F1"], "button_start_XBOX": ["ESC"],
    "button_back_XBOX360": ["F1"], "button_start_XBOX360": ["ESC"],
    "button_l": ["PGUP"], "button_r": ["PGDN"], "button_lr": ["PGUP", "PGDN"],
    "button_lt": ["HOME"], "button_rt": ["END"],
    "thumbstick_click": ["F2"],
    "dpad_updown": ["<up>", "<down>"], "dpad_leftright": ["<left>", "<right>"],
    "dpad_all": ["<up>", "<down>", "<left>", "<right>"],
}


def font():
    f = ImageFont.truetype(FONT, 44)
    try:
        f.set_variation_by_axes([700])          # bold, if it's the variable font
    except Exception:
        pass
    return f


def arrow(d, box, way):
    x0, y0, x1, y1 = box
    cx, cy, r = (x0 + x1) / 2, (y0 + y1) / 2, 17
    pts = {"up": [(cx, cy - r), (cx + r, cy + r * .7), (cx - r, cy + r * .7)],
           "down": [(cx, cy + r), (cx + r, cy - r * .7), (cx - r, cy - r * .7)],
           "left": [(cx - r, cy), (cx + r * .7, cy - r), (cx + r * .7, cy + r)],
           "right": [(cx + r, cy), (cx - r * .7, cy - r), (cx - r * .7, cy + r)]}[way]
    d.polygon(pts, fill="white")


def keycap_width(label, f):
    if label.startswith("<"):
        return H
    return max(H, int(f.getlength(label)) + 2 * PAD)


def draw(name, labels, f):
    widths = [keycap_width(x, f) for x in labels]
    img = Image.new("RGBA", (sum(widths) + GAP * (len(labels) - 1), H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    x = 0
    for label, w in zip(labels, widths):
        box = (x + LINE / 2, LINE / 2, x + w - LINE / 2, H - LINE / 2)
        d.rounded_rectangle(box, radius=20, outline="white", width=LINE)
        if label.startswith("<"):
            arrow(d, box, label[1:-1])
        else:
            d.text(((box[0] + box[2]) / 2, H / 2 + 2), label, font=f, fill="white", anchor="mm")
        x += w + GAP
    img.save(os.path.join(OUT, f"{name}.png"), optimize=True)


def main():
    os.makedirs(OUT, exist_ok=True)
    f = font()
    for name, labels in KEYS.items():
        draw(name, labels, f)
    # the theme include that uses them
    lines = "\n".join(f'            <customButtonIcon button="{n}">./images/keys/{n}.png</customButtonIcon>'
                      for n in KEYS)
    xml = f"""<!-- Keyboard keys in the button prompts (no controller connected). Written by
     branding/make_key_icons.py; retro-input copies it to help-icons.xml. -->
<theme>
    <view name="system, gamelist">
        <helpsystem name="help">
{lines}
        </helpsystem>
    </view>
</theme>
"""
    with open(os.path.join(os.path.dirname(OUT), "..", "help-keyboard.xml"), "w") as fh:
        fh.write(xml)
    print(f"{len(KEYS)} key pictures in {OUT}")


if __name__ == "__main__":
    main()
