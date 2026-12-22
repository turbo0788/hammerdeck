#!/bin/bash
# Applies the HammerDeck desktop theme ONCE per user (runs at desktop login).
# New users already get it as the default; this is for accounts that existed before.
# After it has run, the user's own theme choices are never touched again.
# The panel layout is switched to the HammerDeck dock once (desktop-dock).
set -u
DIR="$HOME/.local/share/hammerdeck"
KW=$(command -v kwriteconfig6 || command -v kwriteconfig5 || true)

# Every login: a few launchers point at a picture file instead of an icon name, so
# the icon theme can't restyle them. Point them at their HammerDeck icon (also in
# hicolor, so other icon themes still show it). Their installers rewrite these
# files, hence every login. Only the original picture is replaced: if the user
# picked a different icon, it stays.
APPS="$HOME/.local/share/applications"
relinked=0
relink() {   # launcher file, original Icon= value, HammerDeck icon name
    local f="$APPS/$1"
    if [[ -f "$f" ]] && grep -qxF "Icon=$2" "$f"; then
        sed -i "s|^Icon=$2\$|Icon=$3|" "$f" && relinked=1
    fi
}
relink godmode.desktop "$HOME/.local/share/godmode-app/godmode.png" hammerdeck-godmode
relink claude-ubuntu.desktop "$HOME/.local/share/icons/distrobox/ubuntu.png" hammerdeck-claude-ubuntu
if [[ $relinked == 1 ]]; then
    SY=$(command -v kbuildsycoca6 || command -v kbuildsycoca5 || true)
    [[ -n "$SY" ]] && "$SY" >/dev/null 2>&1 || true
fi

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

# Step 3 (added later): the colors went true black for OLED screens. Plasma keeps
# its own copy of a color scheme's colors, so re-apply HammerDeck once, but only
# for users who still use it.
if [[ ! -f "$DIR/theme-v3" ]]; then
    if [[ -f "$DIR/theme-v1" ]] && command -v plasma-apply-colorscheme >/dev/null \
        && grep -qx "ColorScheme=HammerDeck" "$HOME/.config/kdeglobals" 2>/dev/null; then
        # applying the scheme that's already set does nothing: switch away and back
        plasma-apply-colorscheme BreezeDark >/dev/null 2>&1 || true
        plasma-apply-colorscheme HammerDeck >/dev/null 2>&1 || true
    fi
    mkdir -p "$DIR"
    touch "$DIR/theme-v3"
fi

# Step 4 (added later): the Rajdhani font (set for KDE in /etc/xdg/kdeglobals). GTK
# apps keep their own copy of the font, so pass it on once, but only to users who
# never picked a font of their own and still have the old default.
if [[ ! -f "$DIR/theme-v4" ]]; then
    if ! grep -qE '^font=' "$HOME/.config/kdeglobals" 2>/dev/null; then
        for ini in "$HOME/.config/gtk-3.0/settings.ini" "$HOME/.config/gtk-4.0/settings.ini"; do
            [[ -f "$ini" ]] || continue
            grep -qE '^gtk-font-name=Noto Sans, *1[01]$' "$ini" \
                && sed -i 's/^gtk-font-name=.*/gtk-font-name=Rajdhani, Medium 12/' "$ini"
        done
    fi
    mkdir -p "$DIR"
    touch "$DIR/theme-v4"
fi

# The HammerDeck dock (floating, centered, start menu, CPU/GPU readout): once per
# user, in the background (it waits for the desktop to be up). New users already
# have it; their own layout changes afterwards are never touched.
[[ -x /usr/libexec/hammerdeck/desktop-dock ]] && /usr/libexec/hammerdeck/desktop-dock &

# OLED screens: screen off when idle and a slowly drifting wallpaper (once per
# user; in the background, it waits for the desktop to be up)
[[ -x /usr/libexec/hammerdeck/oled-care ]] && /usr/libexec/hammerdeck/oled-care &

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
QD=$(command -v qdbus6 || command -v qdbus-qt6 || command -v qdbus || true)
[[ -n "$QD" ]] && "$QD" org.kde.KWin /KWin reconfigure >/dev/null 2>&1 || true

mkdir -p "$(dirname "$STAMP")"
touch "$STAMP"
