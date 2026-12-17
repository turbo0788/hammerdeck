#!/bin/bash
# HammerDeck DS (Anbernic RG DS): HammerDeck's picture as Batocera's boot logo.
#
# Batocera runs /boot/boot-custom.sh first thing at start-up (S00bootcustom), before
# it draws its logo (S03system-splash, from /usr/share/batocera/splash/boot-logo.png).
# The system is a read-only image with a RAM layer on top, so the copy below lasts
# until the next restart and is redone every boot; Batocera updates keep this file.
# On the RG DS the logo stays on the top screen while the start-up video plays on
# the bottom one.
#
# Installed by rg-ds/install-to-card in the HammerDeck repo. A boot-custom.sh that
# was already on the card is kept as boot-custom.sh.before-hammerdeck-ds and still runs.

if [ "$1" = "start" ] && [ -f /boot/hammerdeck/boot-logo.png ]; then
    cp -f /boot/hammerdeck/boot-logo.png /usr/share/batocera/splash/boot-logo.png 2>/dev/null
fi

if [ -f /boot/boot-custom.sh.before-hammerdeck-ds ]; then
    bash /boot/boot-custom.sh.before-hammerdeck-ds "$1"
fi
