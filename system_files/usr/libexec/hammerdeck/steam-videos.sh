#!/bin/bash
# Puts the HammerDeck Steam boot/sleep videos in this user's Steam folder.
# Runs once per video version, so users who already had Bazzite's videos get ours.
# Respects Bazzite's opt-out: `ujust configure-override-videos disable`.
set -u

VERSION_FILE=/usr/share/hammerdeck/steam-videos.version
[[ -f "$VERSION_FILE" ]] || exit 0
VERSION="$(cat "$VERSION_FILE")"
STAMP="$HOME/.local/share/hammerdeck/steam-videos-$VERSION"
[[ -f "$STAMP" ]] && exit 0

OVR="$HOME/.local/share/Steam/config/uioverrides/movies"
SRC=/usr/share/ublue-os/bazzite

if [[ ! -f "$OVR/bazzite_novideo" && ! -f "$HOME/homebrew/plugins/SDH-AnimationChanger/main.py" ]]; then
    mkdir -p "$OVR"
    for f in bigpicture_startup deck_startup oled_startup steam_os_startup; do
        cp -f "$SRC/bazzite.webm" "$OVR/$f.webm"
    done
    for f in deck-suspend-animation-from-throbber oled-suspend-animation-from-throbber \
             steam_os_suspend_from_throbber deck-suspend-animation oled-suspend-animation steam_os_suspend; do
        cp -f "$SRC/bazzite-suspend.webm" "$OVR/$f.webm"
    done
fi

mkdir -p "$(dirname "$STAMP")"
rm -f "$HOME"/.local/share/hammerdeck/steam-videos-*
touch "$STAMP"
