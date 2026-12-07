#!/bin/bash
# Keeps the GRUB boot menu out of the way: Fedora's "auto-hide" shows the menu
# only after a boot that didn't finish (or when Shift/Esc is held at power-on),
# so the laptop goes straight from the Dell logo to the HammerDeck boot screen.
#
# Run a minute after each boot: marks this boot as successful (Gaming Mode
# doesn't run Fedora's own desktop timer that normally does this) and makes
# sure auto-hide is on. Same as Bazzite's "ujust configure-grub hide": value 2
# hides the menu even when GRUB sees more than one system to boot (value 1 kept
# showing it, because the two HammerDeck versions and "UEFI Firmware Settings"
# count as that).
# To always show the menu again:  sudo grub2-editenv - unset menu_auto_hide
set -u
command -v grub2-editenv >/dev/null 2>&1 || exit 0
ENV=/boot/grub2/grubenv

# Already set? Then there's nothing to write.
if grub2-editenv "$ENV" list 2>/dev/null | grep -qx 'menu_auto_hide=2' &&
   grub2-editenv "$ENV" list 2>/dev/null | grep -qx 'boot_success=1'; then
    exit 0
fi

# /boot is mounted read-only on this system: open it for the moment it takes to
# write the setting, then close it again (greenboot does the same).
remounted=0
if findmnt -no OPTIONS /boot 2>/dev/null | grep -qw ro; then
    mount -o remount,rw /boot && remounted=1
fi
trap '[[ $remounted == 1 ]] && mount -o remount,ro /boot' EXIT

grub2-editenv "$ENV" set menu_auto_hide=2 boot_success=1 || echo "could not write $ENV"
grub2-editenv "$ENV" list
