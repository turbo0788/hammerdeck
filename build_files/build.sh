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
# Installs the Flatpak apps from /usr/share/hammerdeck/flatpaks.list on boot
# (Flatpaks live in /var, so they can't be baked in at build time).
systemctl enable hammerdeck-flatpaks.service
# Per-user setup at login: Retro Mode ROM/BIOS folders, and the "Retro Mode",
# "RetroDECK" and "Install Windows Game" tiles in Steam (with artwork)
systemctl --global enable hammerdeck-user-setup.service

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
