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

# Steam is NOT started here: inside a Gamescope session the Steam client takes
# over the screen and input (as it does in Game Mode), which hid ES-DE and left
# nothing to click. Steam games chosen in ES-DE are played in Game Mode instead
# (es-launch), which comes back here when the game closes.

# HammerDeck's start-up screen instead of RetroDECK's (which RetroDECK copies back on
# every start, so es-splash keeps ours in place while it starts up).
/usr/libexec/hammerdeck/es-splash --guard 20 &

# The background scraper's progress box (shows only while it's scraping), drawn by
# Gamescope over ES-DE
/usr/libexec/hammerdeck/scraper-overlay &

# The clock in 12-hour time (ES-DE's own can only be 24-hour): ES-DE's is turned
# off for this session and put back on when ES-DE quits
/usr/libexec/hammerdeck/retro-clock prepare || true
/usr/libexec/hammerdeck/retro-clock &

# Keyboard controls for the PS2, PS3, Xbox and 3DS emulators while no controller
# is connected; the controller setup again as soon as one is (retro-input).
/usr/libexec/hammerdeck/retro-input apply >/dev/null 2>&1 || true
/usr/libexec/hammerdeck/retro-input watch >/dev/null 2>&1 &

# Hold Select on a game: its edit screen, where Y scrapes it
/usr/libexec/hammerdeck/retro-edit >/dev/null 2>&1 &

# (not exec'd, so the clock setting can be put back; a stop signal from the
# session is passed on to RetroDECK)
flatpak run net.retrodeck.retrodeck &
rd=$!
trap 'kill -TERM $rd 2>/dev/null' TERM INT HUP
wait $rd
status=$?
wait $rd 2>/dev/null
/usr/libexec/hammerdeck/retro-clock restore || true
exit $status
