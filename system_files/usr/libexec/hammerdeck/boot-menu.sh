#!/bin/bash
# Keeps the GRUB boot menu out of the way: Fedora's "auto-hide" shows the menu
# only after a boot that didn't finish (or when Shift/Esc is held at power-on),
# so the laptop goes straight from the Dell logo to the HammerDeck boot screen.
#
# Run a minute after each boot: marks this boot as successful (Gaming Mode
# doesn't run Fedora's own desktop timer that normally does this) and makes
# sure auto-hide is on. Same as Bazzite's "ujust configure-grub hide".
# To always show the menu again:  sudo grub2-editenv - unset menu_auto_hide
command -v grub2-editenv >/dev/null 2>&1 || exit 0
grub2-editenv - set menu_auto_hide=1 boot_success=1 || exit 0
