#!/bin/bash
# HammerDeck image build script — runs once inside the container build.
set -ouex pipefail

### 1. Copy our files (services, scripts, sessions, lists) into the image
cp -avf "/ctx/system_files"/. /

chmod 0755 /usr/libexec/hammerdeck/*

### 2. Extra RPM packages
# Keep this short: Bazzite already ships Steam, Gamescope, Lutris, MangoHud, etc.
# Anything added here is baked into the image for every machine.
dnf5 install -y \
    p7zip \
    p7zip-plugins

### 3. Services
# Installs the Flatpak apps from /usr/share/hammerdeck/flatpaks.list two minutes
# after boot (Flatpaks live in /var, so they can't be baked in at build time).
systemctl enable hammerdeck-flatpaks.timer
# Per-user setup at login: Retro Mode ROM/BIOS folders, and the "Retro Mode",
# "RetroDECK" and "Install Windows Game" tiles in Steam (with artwork)
systemctl --global enable hammerdeck-user-setup.service
# HammerDeck Update (the app in the menu): checks for a new HammerDeck every 6 hours
# and shows a notification with an "Update Now" button; updates install in the
# background (system-update, through uupd) and are used after a restart
systemctl enable hammerdeck-update-check.timer
# Intel graphics: boot settings against scrambled-screen glitches (once per machine)
systemctl enable hammerdeck-intel-display-fix.service
systemctl --global enable hammerdeck-update-notify.path hammerdeck-update-notify.service
# Background game-art scraper for Retro Mode (Skyscraper, built in the Containerfile):
# looks for games without art 10 minutes after login and every 3 hours
systemctl --global enable hammerdeck-scraper.timer
# Bazzite's own updater app does the same job; keep one "update" app in the menu
if [[ -f /usr/share/applications/io.github.rfrench3.bazzite-updater.desktop ]]; then
    echo "NoDisplay=true" >> /usr/share/applications/io.github.rfrench3.bazzite-updater.desktop
fi

### 3a. Faster boot (each one measured on the laptop with systemd-analyze)
# systemd-nsresourced (user-namespace manager for unprivileged systemd containers;
# podman, distrobox and Flatpak don't use it) spends ~6 s loading BPF programs at
# every boot, and every service with its own user account (DNS first) waits for it
# to answer a user lookup. Turn it off; "sudo systemctl enable --now
# systemd-nsresourced.socket" brings it back.
systemctl disable systemd-nsresourced.socket
# Greenboot's health check waits for the network (3-4 s) only for its DNS check,
# which Bazzite turns off in /etc/greenboot/greenboot.conf. Drop the wait while that
# check is off.
if grep -q '^DISABLED_HEALTHCHECKS=.*01_repository_dns_check.sh' /etc/greenboot/greenboot.conf 2>/dev/null; then
    rm -f /usr/lib/systemd/system/greenboot-healthcheck.service.d/10-network-online.conf
fi
# Bazzite's IWD migration runs every boot and reloads systemd (~1.2 s, holding up
# Wi-Fi). Run it once per version of the script instead.
if [[ -f /usr/libexec/bazzite-iwd-migration ]]; then
    h="$(sha256sum /usr/libexec/bazzite-iwd-migration | cut -c1-12)"
    mkdir -p /usr/lib/systemd/system/bazzite-iwd-migration.service.d
    printf '%s\n' '[Unit]' \
        "ConditionPathExists=!/var/lib/hammerdeck/iwd-migration-$h.done" \
        '[Service]' \
        'ExecStartPost=/usr/bin/mkdir -p /var/lib/hammerdeck' \
        "ExecStartPost=/usr/bin/touch /var/lib/hammerdeck/iwd-migration-$h.done" \
        > /usr/lib/systemd/system/bazzite-iwd-migration.service.d/50-hammerdeck-once.conf
fi

# AMD graphics: "seamless boot" keeps the boot screen up while the amdgpu driver
# takes over the display, instead of a ~2 s black gap (auto only turns it on for
# newer chips; tested on the laptop's Ryzen 5500U / Lucienne). Both images: on
# the NVIDIA one it's for laptops like the ROG Strix G713RC, whose Ryzen graphics
# drive the screen in hybrid mode; machines without AMD graphics ignore it.
# To turn it off on a machine: sudo rpm-ostree kargs --append=amdgpu.seamless=0
mkdir -p /usr/lib/bootc/kargs.d
printf '%s\n' 'kargs = ["amdgpu.seamless=1"]' > /usr/lib/bootc/kargs.d/10-hammerdeck-amdgpu.toml

# NVIDIA image: "NVIDIA X Server Settings" loads its saved settings at every login,
# but it only works on an X11 desktop; HammerDeck's desktop and Game Mode are
# Wayland, so it always failed (a failed service at every login). nvidia-settings
# itself stays installed.
rm -f /etc/xdg/autostart/nvidia-settings-load.desktop

# NVIDIA image: sleep. Bazzite turns on the driver's S0ix power management, which
# powers the GPU right down during s2idle sleep. On laptops whose screen is wired
# straight to the NVIDIA GPU (ROG Strix G713RC in Ultimate / dGPU mode) it
# sometimes never came back: no wake, then "GPU lost from the bus" at the next
# start. Off, the driver uses its ordinary suspend path instead (video memory is
# still saved; a little more battery is used while asleep). The file name sorts
# after Bazzite's nvidia*.conf, so this value is the one the driver gets.
# To undo on a machine: echo "options nvidia NVreg_EnableS0ixPowerManagement=1" |
#   sudo tee /etc/modprobe.d/zz-hammerdeck-nvidia-sleep.conf
if [ -e /usr/lib/modprobe.d/nvidia-power.conf ] || [ -e /usr/lib/modprobe.d/nvidia.conf ]; then
    printf '%s\n' '# HammerDeck: see build_files/build.sh' \
        'options nvidia NVreg_EnableS0ixPowerManagement=0' \
        > /usr/lib/modprobe.d/zz-hammerdeck-nvidia-sleep.conf
fi

### 3b. Double-clicking a Windows .exe/.msi opens the HammerDeck Windows Game Installer
# (/etc/xdg/mimeapps.list already exists in Bazzite with one entry; add ours to it)
MA=/etc/xdg/mimeapps.list
[[ -f "$MA" ]] || printf '[Default Applications]\n' > "$MA"
grep -q '^\[Default Applications\]' "$MA" || printf '\n[Default Applications]\n' >> "$MA"
for t in application/x-ms-dos-executable application/x-msdownload application/x-msi \
         application/vnd.microsoft.portable-executable; do
    sed -i "\|^$t=|d" "$MA"
    sed -i "/^\[Default Applications\]/a $t=hammerdeck-windows-installer.desktop" "$MA"
done

### 4. HammerDeck branding (name, logo, wallpaper, boot splash, Steam videos)
/ctx/branding.sh

### 5. Version info
mkdir -p /usr/share/hammerdeck
cat > /usr/share/hammerdeck/image-info.json <<EOF
{
  "name": "HammerDeck",
  "base": "${BASE_IMAGE:-unknown}",
  "built": "$(date -u +%Y-%m-%dT%H:%M:%SZ)"
}
EOF
