#!/bin/bash
# HammerDeck Retro Mode client: runs RetroDECK full screen inside the Gamescope
# session set up by gamescope-session-plus (see sessions.d/hammerdeck-retro).
# When this exits, the session returns to Steam Gamemode.

if ! flatpak info net.retrodeck.retrodeck >/dev/null 2>&1; then
    # First boot may still be downloading RetroDECK in the background.
    zenity --warning --no-wrap --timeout=15 --title="Retro Mode" \
        --text="RetroDECK is still being installed.\n\nGoing back to Gamemode. Try Retro Mode again in a few minutes." \
        2>/dev/null || sleep 5
    exit 0
fi

# Put the Steam library (and the HammerDeck menu: Game Mode, Desktop, Restart,
# Power Off) into ES-DE. Takes well under a second.
/usr/libexec/hammerdeck/es-sync || true

# Start Steam quietly in the background, so Steam games start quickly from ES-DE
# and controllers get their Steam Input layouts. It has no window of its own.
if command -v steam >/dev/null && ! pgrep -x steam >/dev/null; then
    steam -silent >/dev/null 2>&1 &
fi

exec flatpak run net.retrodeck.retrodeck
