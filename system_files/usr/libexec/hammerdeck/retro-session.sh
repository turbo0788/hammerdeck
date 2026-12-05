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

exec flatpak run net.retrodeck.retrodeck
