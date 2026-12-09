#!/bin/bash
# Keeps the GRUB boot menu out of the way, so the laptop goes straight from the
# Dell logo to the HammerDeck boot screen. The menu only shows after a boot that
# didn't finish, for 5 seconds, so an older HammerDeck can still be picked.
#
# This system boots with bootupd's fixed grub.cfg, which has no Fedora "auto-hide"
# code (menu_auto_hide does nothing there; it always showed the menu for a second).
# That grub.cfg does read /boot/grub2/user.cfg before it resets boot_success, so
# user.cfg (below) hides the menu when the last boot went well.
#
# Runs a minute after each boot: marks this boot as successful (Gaming Mode
# doesn't run Fedora's own desktop timer that normally does this), writes
# user.cfg if it's missing or different, and keeps menu_auto_hide set too (in
# case a later grub.cfg has Fedora's auto-hide code again).
# To see the menu on the next boot (e.g. to pick the previous HammerDeck):
#   sudo grub2-editenv - set menu_show_once_timeout=10
set -u
command -v grub2-editenv >/dev/null 2>&1 || exit 0
ENV=/boot/grub2/grubenv

USERCFG=/boot/grub2/user.cfg
WANT='# HammerDeck (boot-menu.sh): no boot menu after a good boot; 5 seconds after a failed one.
if [ "${boot_success}" = "1" ]; then
  set timeout_style=hidden
  set timeout=0
else
  set timeout_style=menu
  set timeout=5
fi'

# Already set? Then there's nothing to write.
if grub2-editenv "$ENV" list 2>/dev/null | grep -qx 'menu_auto_hide=2' &&
   grub2-editenv "$ENV" list 2>/dev/null | grep -qx 'boot_success=1' &&
   [[ "$(cat "$USERCFG" 2>/dev/null)" == "$WANT" ]]; then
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
if [[ -d /boot/grub2 && "$(cat "$USERCFG" 2>/dev/null)" != "$WANT" ]]; then
    printf '%s\n' "$WANT" > "$USERCFG.tmp" && mv -f "$USERCFG.tmp" "$USERCFG" && echo "wrote $USERCFG"
fi
grub2-editenv "$ENV" list
