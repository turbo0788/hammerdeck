#!/bin/bash
# HammerDeck Retro Mode: runs RetroDECK full screen inside Gamescope,
# like a dedicated Batocera box. Quitting RetroDECK ends the session.
#
# EXPERIMENTAL — test on real hardware before relying on it.

if ! flatpak info net.retrodeck.retrodeck >/dev/null 2>&1; then
    # RetroDECK not installed yet (first boot may still be downloading it).
    # Exiting returns to the login screen; pick Gamemode or try again later.
    echo "RetroDECK is not installed yet." >&2
    exit 1
fi

exec gamescope --fullscreen -- flatpak run net.retrodeck.retrodeck
