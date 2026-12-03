#!/bin/bash
# PlayForge branding: name, icon, wallpaper, boot splash, Steam videos, terminal banner.
# Runs inside the image build (called from build.sh). Artwork comes from
# build_files/branding/, which branding/make_assets.py generates.
set -ouex pipefail

B=/ctx/branding

# Which PlayForge variant this is (used in the terminal banner)
if [[ "${BASE_IMAGE:-}" == *nvidia* ]]; then
    PF_IMAGE="playforge-nvidia"
else
    PF_IMAGE="playforge"
fi

### 1. Name (About screen, fastfetch, boot menu entries)
# Only the display names change. ID stays "bazzite" because Bazzite's own tools check it.
sed -i -E \
    -e 's/^NAME=.*/NAME="PlayForge"/' \
    -e 's/^PRETTY_NAME=.*/PRETTY_NAME="PlayForge"/' \
    -e 's/^BOOTLOADER_NAME="?Bazzite/BOOTLOADER_NAME="PlayForge/' \
    -e 's/^LOGO=.*/LOGO=playforge-logo/' \
    -e 's|^HOME_URL=.*|HOME_URL="https://github.com/turbo0788/playforge"|' \
    /usr/lib/os-release
if [[ -f /etc/system-release ]]; then
    sed -i 's/^Bazzite/PlayForge/' /etc/system-release
fi

### 2. Logo icon
install -Dm644 "$B/playforge-logo.svg" /usr/share/icons/hicolor/scalable/apps/playforge-logo.svg
install -Dm644 "$B/playforge-logo.png" /usr/share/icons/hicolor/256x256/apps/playforge-logo.png
install -Dm644 "$B/playforge-logo.png" /usr/share/pixmaps/playforge-logo.png

### 3. Wallpaper (desktop, lock screen and login screen all use convergence.jxl)
dnf5 install -y libjxl-utils
install -Dm644 "$B/wallpaper.png" /usr/share/wallpapers/PlayForge/contents/images/3840x2160.png
cat > /usr/share/wallpapers/PlayForge/metadata.json <<'EOF'
{
    "KPlugin": {
        "Authors": [{ "Name": "PlayForge" }],
        "Id": "PlayForge",
        "Name": "PlayForge"
    }
}
EOF
rm -f /usr/share/wallpapers/convergence.jxl
cjxl "$B/wallpaper.png" /usr/share/wallpapers/convergence.jxl -d 1 -e 7

mkdir -p /usr/share/playforge

### 4. Steam Gamemode boot + sleep videos
# Bazzite copies these into each user's Steam folder; replacing them swaps in ours.
VID=/usr/share/ublue-os/bazzite
install -Dm644 "$B/startup.webm" "$VID/bazzite.webm"
install -Dm644 "$B/startup.webm" "$VID/bazzite-oled.webm"
install -Dm644 "$B/suspend.webm" "$VID/bazzite-suspend.webm"
install -Dm644 "$B/suspend.webm" "$VID/bazzite-suspend-oled.webm"
# Users who already have Bazzite's videos get ours once (see playforge-steam-videos.service)
sha256sum "$B/startup.webm" "$B/suspend.webm" | sha256sum | cut -c1-16 > /usr/share/playforge/steam-videos.version
systemctl --global enable playforge-steam-videos.service

### 5. Terminal welcome banner
MOTD=/usr/share/ublue-os/motd/template.md
if [[ -f "$MOTD" ]]; then
    sed -i \
        -e 's/^# Welcome to Bazzite/# Welcome to PlayForge/' \
        -e "s|\`\${MOTD_IMAGE_NAME}:\${MOTD_IMAGE_BRANCH}\`|\`ghcr.io/turbo0788/${PF_IMAGE}:latest\`|" \
        "$MOTD"
    sed -i '/\[Report an issue\]/i - **** [PlayForge on GitHub](https://github.com/turbo0788/playforge)' "$MOTD"
fi

### 6. Boot splash logo (bottom of the boot screen)
install -Dm644 "$B/watermark.png" /usr/share/plymouth/themes/spinner/watermark.png

# The boot splash lives inside the initramfs, so rebuild it (same way Bazzite does).
KVER="$(ls /usr/lib/modules | sort -V | tail -n1)"
INITRAMFS="/usr/lib/modules/${KVER}/initramfs.img"
OS_RELEASE=/usr/lib/os-release
TMP_OS_RELEASE="$(mktemp)"
cp "$OS_RELEASE" "$TMP_OS_RELEASE"
sed -Ei -e '/^((OSTREE_)?(IMAGE_)?VERSION|PRETTY_NAME|BUILD_ID|BOOTLOADER_NAME|IMAGE_ID)=/d' "$OS_RELEASE"
DRACUT_NO_XATTR=1 /usr/bin/dracut \
    --no-hostonly \
    --kver "$KVER" \
    --reproducible \
    --add fido2 \
    -f "$INITRAMFS"
cp "$TMP_OS_RELEASE" "$OS_RELEASE"
rm -f "$TMP_OS_RELEASE"
chmod 0600 "$INITRAMFS"
