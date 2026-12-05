#!/bin/bash
# Applies the HammerDeck desktop theme ONCE per user (runs at desktop login).
# New users already get it as the default; this is for accounts that existed before.
# After it has run, the user's own theme choices are never touched again.
# It does not change the panel/taskbar layout or the wallpaper.
set -u
DIR="$HOME/.local/share/hammerdeck"
KW=$(command -v kwriteconfig6 || command -v kwriteconfig5 || true)

# Step 2 (added later): HammerDeck icons and sounds, once, also for users who
# already had step 1.
if [[ ! -f "$DIR/theme-v2" ]]; then
    if [[ -x /usr/libexec/plasma-changeicons ]]; then
        /usr/libexec/plasma-changeicons HammerDeck || true
    elif [[ -n "$KW" ]]; then
        "$KW" --file kdeglobals --group Icons --key Theme HammerDeck
    fi
    [[ -n "$KW" ]] && "$KW" --file kdeglobals --group Sounds --key Theme hammerdeck
    mkdir -p "$DIR"
    touch "$DIR/theme-v2"
fi

STAMP="$DIR/theme-v1"
[[ -f "$STAMP" ]] && exit 0

if command -v plasma-apply-lookandfeel >/dev/null; then
    plasma-apply-lookandfeel --apply com.hammerdeck.desktop || true
fi
command -v plasma-apply-colorscheme >/dev/null && plasma-apply-colorscheme HammerDeck || true
command -v plasma-apply-desktoptheme >/dev/null && plasma-apply-desktoptheme hammerdeck || true

if [[ -n "$KW" ]]; then
    "$KW" --file konsolerc --group "Desktop Entry" --key DefaultProfile HammerDeck.profile
    "$KW" --file kwinrc --group org.kde.kdecoration2 --key library org.kde.breeze
    "$KW" --file kwinrc --group org.kde.kdecoration2 --key theme Breeze
fi
# Ask KWin to reload window decorations (glow + title bars)
QD=$(command -v qdbus6 || command -v qdbus || true)
[[ -n "$QD" ]] && "$QD" org.kde.KWin /KWin reconfigure >/dev/null 2>&1 || true

mkdir -p "$(dirname "$STAMP")"
touch "$STAMP"
