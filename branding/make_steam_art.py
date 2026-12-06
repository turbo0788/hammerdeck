#!/usr/bin/env python3
"""Draws the Steam library artwork for the "Retro Mode" and "Install Windows Game"
tiles that HammerDeck adds to Steam (build_files/branding/steam/). Steam uses
portrait (library grid), banner (recent games), hero (game page header) and
logo (title drawn over the hero) pictures, plus an icon.

The drawing code is system_files/usr/lib/hammerdeck/hdart.py, the same code the
Windows game installer uses on the machine for games without SteamGridDB art.
Run from the repo root:  python3 branding/make_steam_art.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tiles import ICONS, ROOT, hdart, relabel  # noqa: E402

B = os.path.join(ROOT, "build_files", "branding")
OUT = os.path.join(B, "steam")
WALLPAPER = os.path.join(B, "wallpaper.png")

relabel(os.path.join(ICONS, "input.png"), "INSTALL", os.path.join(ICONS, "install.png"))

TILES = [
    ("retro-mode", "Retro Mode", "emulation.png"),
    ("windows-installer", "Install Windows Game", "install.png"),
]

for prefix, name, icon in TILES:
    hdart.make_set(name, os.path.join(ICONS, icon), OUT, prefix, wallpaper=WALLPAPER)
print("wrote", os.path.normpath(OUT))
