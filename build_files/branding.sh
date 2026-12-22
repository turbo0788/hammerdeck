#!/bin/bash
# HammerDeck branding: name, icon, wallpaper, boot splash, Steam videos, terminal banner.
# Runs inside the image build (called from build.sh). Artwork comes from
# build_files/branding/, which branding/make_assets.py generates.
set -ouex pipefail

B=/ctx/branding

# Which HammerDeck variant this is (used in the terminal banner)
if [[ "${BASE_IMAGE:-}" == *nvidia* ]]; then
    HD_IMAGE="hammerdeck-nvidia"
else
    HD_IMAGE="hammerdeck"
fi

### 1. Name (About screen, fastfetch, boot menu entries)
# Only the display names change. ID stays "bazzite" because Bazzite's own tools check it.
sed -i -E \
    -e 's/^NAME=.*/NAME="HammerDeck"/' \
    -e 's/^PRETTY_NAME=.*/PRETTY_NAME="HammerDeck"/' \
    -e 's/^BOOTLOADER_NAME="?Bazzite/BOOTLOADER_NAME="HammerDeck/' \
    -e 's/^LOGO=.*/LOGO=hammerdeck-logo/' \
    -e 's|^HOME_URL=.*|HOME_URL="https://github.com/turbo0788/hammerdeck"|' \
    /usr/lib/os-release
if [[ -f /etc/system-release ]]; then
    sed -i 's/^Bazzite/HammerDeck/' /etc/system-release
fi

### 2. Logo icon
install -Dm644 "$B/hammerdeck-logo.svg" /usr/share/icons/hicolor/scalable/apps/hammerdeck-logo.svg
install -Dm644 "$B/hammerdeck-logo.png" /usr/share/icons/hicolor/256x256/apps/hammerdeck-logo.png
install -Dm644 "$B/hammerdeck-logo.png" /usr/share/pixmaps/hammerdeck-logo.png

### 2b. Replace Bazzite's logo in KDE (loading screen after login, start-menu button, icons)
gzip -9 -n -c "$B/hammerdeck-logo.svg" > /tmp/hammerdeck-logo.svgz
for f in /usr/share/plasma/look-and-feel/*/contents/splash/images/bazzite_logo.svgz; do
    if [[ -f "$f" ]]; then cp -f /tmp/hammerdeck-logo.svgz "$f"; fi
done
rm -f /tmp/hammerdeck-logo.svgz
find /usr/share/icons /usr/share/pixmaps -type f \
    \( -name 'bazzite-logo*' -o -name 'distributor-logo*' -o -name 'start-here*' \) 2>/dev/null |
while read -r f; do
    case "$f" in
        *white*.svg|*symbolic*.svg) cp -f "$B/hammerdeck-logo-white.svg" "$f" ;;
        *.svg)                      cp -f "$B/hammerdeck-logo.svg" "$f" ;;
        *.svgz)                     gzip -9 -n -c "$B/hammerdeck-logo.svg" > "$f" ;;
        *.png)                      cp -f "$B/hammerdeck-logo.png" "$f" ;;
    esac
done
gtk-update-icon-cache -f -t /usr/share/icons/hicolor 2>/dev/null || true

### 3. Wallpaper (desktop, lock screen and login screen all use convergence.jxl)
dnf5 install -y libjxl-utils
install -Dm644 "$B/wallpaper.png" /usr/share/wallpapers/HammerDeck/contents/images/3840x2160.png
cat > /usr/share/wallpapers/HammerDeck/metadata.json <<'EOF'
{
    "KPlugin": {
        "Authors": [{ "Name": "HammerDeck" }],
        "Id": "HammerDeck",
        "Name": "HammerDeck"
    }
}
EOF
# The default (above) is the forge artwork (branding/make_forge_wallpaper.py). The
# earlier drawn wallpaper is in the picker as "HammerDeck Neon" (true black, for
# OLED screens) and on dark stone as "HammerDeck Stone"
install -Dm644 "$B/wallpaper-neon.png" /usr/share/wallpapers/HammerDeckNeon/contents/images/3840x2160.png
cat > /usr/share/wallpapers/HammerDeckNeon/metadata.json <<'EOF'
{
    "KPlugin": {
        "Authors": [{ "Name": "HammerDeck" }],
        "Id": "HammerDeckNeon",
        "Name": "HammerDeck Neon"
    }
}
EOF
install -Dm644 "$B/wallpaper-stone.png" /usr/share/wallpapers/HammerDeckStone/contents/images/3840x2160.png
cat > /usr/share/wallpapers/HammerDeckStone/metadata.json <<'EOF'
{
    "KPlugin": {
        "Authors": [{ "Name": "HammerDeck" }],
        "Id": "HammerDeckStone",
        "Name": "HammerDeck Stone"
    }
}
EOF
# OLED screens: copies of the wallpaper moved a few pixels each way, which
# /usr/libexec/hammerdeck/oled-care turns into a slowly drifting slideshow
install -d /usr/share/hammerdeck/wallpaper-drift
install -m644 "$B"/drift/* /usr/share/hammerdeck/wallpaper-drift/
# The earlier artwork stays available in the wallpaper picker as "HammerDeck Classic"
install -Dm644 "$B/wallpaper-classic.png" /usr/share/wallpapers/HammerDeckClassic/contents/images/3840x2160.png
cat > /usr/share/wallpapers/HammerDeckClassic/metadata.json <<'EOF'
{
    "KPlugin": {
        "Authors": [{ "Name": "HammerDeck" }],
        "Id": "HammerDeckClassic",
        "Name": "HammerDeck Classic"
    }
}
EOF
rm -f /usr/share/wallpapers/convergence.jxl
cjxl "$B/wallpaper.png" /usr/share/wallpapers/convergence.jxl -d 1 -e 7

mkdir -p /usr/share/hammerdeck

### 4. Steam Gamemode boot + sleep videos
# Bazzite copies these into each user's Steam folder; replacing them swaps in ours.
VID=/usr/share/ublue-os/bazzite
install -Dm644 "$B/startup.webm" "$VID/bazzite.webm"
install -Dm644 "$B/startup.webm" "$VID/bazzite-oled.webm"
install -Dm644 "$B/suspend.webm" "$VID/bazzite-suspend.webm"
install -Dm644 "$B/suspend.webm" "$VID/bazzite-suspend-oled.webm"
# Users who already have Bazzite's videos get ours once (see hammerdeck-steam-videos.service)
sha256sum "$B/startup.webm" "$B/suspend.webm" | sha256sum | cut -c1-16 > /usr/share/hammerdeck/steam-videos.version
systemctl --global enable hammerdeck-steam-videos.service

### 5. Terminal welcome banner
MOTD=/usr/share/ublue-os/motd/template.md
if [[ -f "$MOTD" ]]; then
    sed -i \
        -e 's/^# Welcome to Bazzite/# Welcome to HammerDeck/' \
        -e "s|\`\${MOTD_IMAGE_NAME}:\${MOTD_IMAGE_BRANCH}\`|\`ghcr.io/turbo0788/${HD_IMAGE}:latest\`|" \
        "$MOTD"
    sed -i '/\[Report an issue\]/i - **** [HammerDeck on GitHub](https://github.com/turbo0788/hammerdeck)' "$MOTD"
fi

### 5b. Replace Bazzite's name in places people see it (display text only)
# Internal names (ID=bazzite, image-info.json, bazzite-* files, ujust) are left alone on purpose:
# Bazzite's own tools rely on them.
echo "ghcr.io/turbo0788/${HD_IMAGE}:latest" > /usr/share/hammerdeck/image-name
install -Dm644 "$B/hammerdeck-logo-512.png" /usr/share/pixmaps/hammerdeck-logo-512.png

# KDE "About this System" (has its own name/logo/website settings)
ABOUT=/etc/xdg/kcm-about-distrorc
if [[ -f "$ABOUT" ]]; then
    sed -i -E \
        -e 's|^Name=.*|Name=HammerDeck|' \
        -e 's|^Website=.*|Website=https://github.com/turbo0788/hammerdeck|' \
        -e 's|^LogoPath=.*|LogoPath=/usr/share/pixmaps/hammerdeck-logo-512.png|' \
        "$ABOUT"
else
    printf '[General]\nName=HammerDeck\nWebsite=https://github.com/turbo0788/hammerdeck\nLogoPath=/usr/share/pixmaps/hammerdeck-logo-512.png\n' > "$ABOUT"
fi

# Bazzite Portal (welcome / settings app) -> HammerDeck Portal. Display text only.
# Its window title is hard-coded in the app, so that edit is checked: if the edited
# program doesn't parse, the original is put back.
YP="$(command -v yafti_gtk.py || find /usr -name yafti_gtk.py -print -quit 2>/dev/null || true)"
if [[ -n "$YP" && -f "$YP" ]]; then
    cp -a "$YP" /tmp/yafti_gtk.py.orig
    sed -i \
        -e "s/^APP_TITLE = 'Bazzite Portal'\$/APP_TITLE = 'HammerDeck Portal'/" \
        -e 's/^Name=Bazzite Portal$/Name=HammerDeck Portal/' \
        -e 's/^Comment=Helps you setup Bazzite$/Comment=Helps you set up HammerDeck/' \
        "$YP"
    if ! python3 -c 'import ast,sys; ast.parse(open(sys.argv[1]).read())' "$YP"; then
        echo "HammerDeck: Portal edit didn't parse, keeping the original"
        cp -a /tmp/yafti_gtk.py.orig "$YP"
    fi
    rm -f /tmp/yafti_gtk.py.orig
fi
for d in /usr/share/applications/io.github.ublue_os.yafti_gtk.desktop /etc/skel/.config/autostart/bazzite-portal.desktop; do
    if [[ -f "$d" ]]; then
        sed -i -E \
            -e 's/^Name(\[[a-zA-Z_@]+\])?=.*/Name\1=HammerDeck Portal/' \
            -e 's/^Comment=.*/Comment=Helps you set up HammerDeck/' \
            -e '/^Comment\[[a-zA-Z_@]+\]=/d' \
            -e 's/^Keywords=bazzite;/Keywords=hammerdeck;bazzite;/' \
            "$d"
    fi
done
# Portal icon -> HammerDeck emblem
find /usr/share/icons /usr/share/pixmaps -type f -name 'io.github.ublue_os.yafti_gtk*' 2>/dev/null |
while read -r f; do
    case "$f" in
        *.svg) cp -f "$B/hammerdeck-logo.svg" "$f" ;;
        *.png) cp -f "$B/hammerdeck-logo.png" "$f" ;;
    esac
done
Y=/usr/share/yafti/yafti.yml
if [[ -f "$Y" ]]; then
    cp -a "$Y" /tmp/yafti.yml.orig
    sed -i \
        -e 's/^title: Bazzite Portal$/title: HammerDeck Portal/' \
        -e 's/description: "Get to know Bazzite"/description: "Get to know HammerDeck (built on Bazzite)"/' \
        -e 's/^  - title: "Manage Bazzite"$/  - title: "Manage HammerDeck"/' \
        "$Y"
    if ! python3 -c 'import yaml,sys; yaml.safe_load(open(sys.argv[1]))' "$Y"; then
        echo "HammerDeck: Portal menu edit didn't parse, keeping the original"
        cp -a /tmp/yafti.yml.orig "$Y"
    fi
    rm -f /tmp/yafti.yml.orig
fi

# fastfetch: HammerDeck emblem, HammerDeck image name, red colours
FF=/usr/share/ublue-os/bazzite/fastfetch.jsonc
if [[ -f "$FF" ]]; then
    sed \
        -e 's|/usr/share/ublue-os/bazzite/logo.txt|/usr/share/hammerdeck/logo.txt|' \
        -e 's|/usr/libexec/bazzite-fetch-image|/usr/libexec/hammerdeck/fetch-image|' \
        -e 's|"1": "94"|"1": "91"|' -e 's|"2": "47"|"2": "97"|' -e 's|"3": "95"|"3": "37"|' \
        -e 's|"light_blue"|"red"|g' -e 's|"magenta"|"white"|g' \
        "$FF" > /usr/share/hammerdeck/fastfetch.jsonc
fi

# Default computer name: "hammerdeck" for new installs, and once for machines still called "bazzite"
if grep -q '^DEFAULT_HOSTNAME=' /usr/lib/os-release; then
    sed -i 's/^DEFAULT_HOSTNAME=.*/DEFAULT_HOSTNAME="hammerdeck"/' /usr/lib/os-release
else
    echo 'DEFAULT_HOSTNAME="hammerdeck"' >> /usr/lib/os-release
fi
systemctl enable hammerdeck-hostname.service
systemctl enable hammerdeck-boot-menu.timer

### 7. HammerDeck desktop theme (KDE): colours, taskbar, window glow, Konsole
TH=/ctx/theme
KC="python3 $TH/kdeconf.py"

# Global Theme: a copy of Valve's Vapor theme (same layout, splash and lock screen
# behaviour Bazzite already uses) with HammerDeck's look settings swapped in.
LNF_DIR=/usr/share/plasma/look-and-feel
LNF="$LNF_DIR/com.hammerdeck.desktop"
for base in com.valve.vapor.desktop org.kde.breezedark.desktop org.kde.breeze.desktop; do
    if [[ -d "$LNF_DIR/$base" ]]; then
        cp -a "$LNF_DIR/$base" "$LNF"
        break
    fi
done
mkdir -p "$LNF/contents/previews"
rm -f "$LNF/metadata.desktop" "$LNF/contents/previews/"*
install -m644 "$TH/lnf-metadata.json" "$LNF/metadata.json"
install -m644 "$TH/lnf-defaults" "$LNF/contents/defaults"
install -m644 "$TH/preview.png" "$TH/fullscreenpreview.jpg" "$LNF/contents/previews/"
# Default desktop layout for new users: the HammerDeck dock (floating, centered,
# with the HammerDeck start menu and CPU/GPU readout). Existing users are moved
# to it once by /usr/libexec/hammerdeck/desktop-dock.
install -Dm644 /usr/share/hammerdeck/dock-layout.js "$LNF/contents/layouts/org.kde.plasma.desktop-layout.js"

# Panel, popup, notification and tooltip artwork: Breeze's shapes, pure black,
# with a red glow instead of a grey shadow
python3 "$TH/glow_theme.py" /usr/share/plasma/desktoptheme/default /usr/share/plasma/desktoptheme/hammerdeck

# Konsole profile: Valve's Vapor profile (fonts etc.) with the HammerDeck colours
KP=/usr/share/konsole/HammerDeck.profile
if [[ -f /usr/share/konsole/Vapor.profile ]]; then
    cp /usr/share/konsole/Vapor.profile "$KP"
else
    printf '[General]\nParent=FALLBACK/\n' > "$KP"
fi
$KC set "$KP" Appearance ColorScheme HammerDeck
$KC set "$KP" General Name HammerDeck

# HammerDeck icon theme: Breeze Dark with its blue turned HammerDeck red (folders,
# file types, toolbar, tray and settings icons), and the neon tiles for the main apps.
IT=/usr/share/icons/HammerDeck
install -d "$IT/apps/256"
python3 /ctx/recolor_icons.py /usr/share/icons/breeze-dark "$IT" /ctx/icons/map.txt
grep -v '^#' /ctx/icons/map.txt | while read -r src names; do
    [[ -z "$src" ]] && continue
    install -m644 "/ctx/icons/$src.png" "$IT/apps/256/hd-$src.png"
    for n in $names; do ln -sf "hd-$src.png" "$IT/apps/256/$n.png"; done
done
# Breeze's index.theme tells KDE to look only for .svg; the tiles are .png
sed -i 's/^KDE-Extensions=.*/KDE-Extensions=.svg,.png/' "$IT/index.theme"
grep -q '^KDE-Extensions=.svg,.png$' "$IT/index.theme" || echo "KDE-Extensions=.svg,.png" >> "$IT/index.theme"
gtk-update-icon-cache -f "$IT" 2>/dev/null || true
# Other apps' own icons in a HammerDeck neon tile (done per user, at login and when
# apps are installed: hammerdeck-icon-frames); this is the empty tile they go in
install -Dm644 /ctx/icons/frame.png /usr/share/hammerdeck/icon-frame.png
systemctl --global enable hammerdeck-icon-frames.service hammerdeck-icon-frames.path

# Retro Mode and Windows Game Installer: app-menu icons (outside the HammerDeck
# icon theme too) and the artwork for their Steam tiles
install -Dm644 "$B/steam/retro-mode-icon.png" /usr/share/icons/hicolor/256x256/apps/hammerdeck-retro-mode.png
install -Dm644 "$B/steam/windows-installer-icon.png" /usr/share/icons/hicolor/256x256/apps/hammerdeck-windows-installer.png
# Godmode and the claude-ubuntu distrobox launcher get pointed at these by
# apply-theme.sh; hicolor so they still show with another icon theme
install -Dm644 /ctx/icons/godmode.png /usr/share/icons/hicolor/256x256/apps/hammerdeck-godmode.png
install -Dm644 /ctx/icons/claude-ubuntu.png /usr/share/icons/hicolor/256x256/apps/hammerdeck-claude-ubuntu.png
gtk-update-icon-cache -f -t /usr/share/icons/hicolor 2>/dev/null || true
install -d /usr/share/hammerdeck/steam
install -m644 "$B"/steam/*.png /usr/share/hammerdeck/steam/

# HammerDeck sound theme (desktop sounds; anything missing falls back to Ocean)
ST=/usr/share/sounds/hammerdeck
install -d "$ST/stereo"
install -m644 "$B"/sounds/*.oga "$ST/stereo/"
cat > "$ST/index.theme" <<'EOT'
[Sound Theme]
Name=HammerDeck
Comment=HammerDeck system sounds
Inherits=ocean,freedesktop
Directories=stereo

[stereo]
OutputProfile=stereo
EOT

# System-wide defaults (new users get these; existing users get them once via
# /etc/xdg/autostart/hammerdeck-theme.desktop)
$KC set /etc/xdg/kdeglobals KDE LookAndFeelPackage com.hammerdeck.desktop
$KC set /etc/xdg/kdeglobals KDE widgetStyle Breeze
$KC set /etc/xdg/kdeglobals General ColorScheme HammerDeck
$KC set /etc/xdg/kdeglobals Icons Theme HammerDeck
$KC set /etc/xdg/kdeglobals Sounds Theme hammerdeck
$KC set /etc/xdg/kdeglobals "Desktop Entry" DefaultProfile HammerDeck.profile
$KC colors /etc/xdg/kdeglobals /usr/share/color-schemes/HammerDeck.colors
# Fonts: Rajdhani (Open Font License, /usr/share/fonts/hammerdeck), the HammerDeck OS
# lettering. It draws about 10% smaller than Noto Sans, hence 12 pt. Fixed-width text
# (terminal, code) keeps its font. A user who picked their own font keeps it.
fc-cache -f /usr/share/fonts/hammerdeck >/dev/null 2>&1 || true
HD_FONT="Rajdhani,12,-1,5,500,0,0,0,0,0,0,0,0,0,0,1"
$KC set /etc/xdg/kdeglobals General font "$HD_FONT"
$KC set /etc/xdg/kdeglobals General menuFont "$HD_FONT"
$KC set /etc/xdg/kdeglobals General toolBarFont "$HD_FONT"
$KC set /etc/xdg/kdeglobals General smallestReadableFont "Rajdhani,10,-1,5,500,0,0,0,0,0,0,0,0,0,0,1"
$KC set /etc/xdg/kdeglobals WM activeFont "Rajdhani,12,-1,5,700,0,0,0,0,0,0,0,0,0,0,1"
$KC set /etc/xdg/konsolerc "Desktop Entry" DefaultProfile HammerDeck.profile
$KC set /etc/xdg/plasmarc Theme name hammerdeck
$KC set /etc/xdg/kwinrc org.kde.kdecoration2 library org.kde.breeze
$KC set /etc/xdg/kwinrc org.kde.kdecoration2 theme Breeze
$KC set /etc/xdg/ksplashrc KSplash Theme com.hammerdeck.desktop
# Window glow: Breeze window shadows in deep red instead of black
$KC set /etc/xdg/breezerc Common ShadowColor 190,16,24
$KC set /etc/xdg/breezerc Common ShadowSize ShadowLarge
$KC set /etc/xdg/breezerc Common ShadowStrength 230

### 6. Boot screen
# Boot and shutdown keep the computer's own firmware logo on screen (the one it
# shows when it powers on), with a small spinner and the HammerDeck logo at the
# bottom: Plymouth's "bgrt" theme, which takes its spinner and logo (watermark)
# from the spinner theme. No jump from the firmware logo to a different screen, and
# a native theme with a few small images keeps the boot image lean. Machines whose
# firmware has no logo get a black screen with the spinner and HammerDeck logo.
install -Dm644 "$B/watermark.png" /usr/share/plymouth/themes/spinner/watermark.png

# The older animated HammerDeck screen (anvil and sparks; a Plymouth "script" theme,
# branding/make_bootscreen.py) stays installed but isn't used. To bring it back,
# change "bgrt" below to "hammerdeck".
T=/usr/share/plymouth/themes/hammerdeck
install -d "$T"
install -m644 /ctx/plymouth/hammerdeck.plymouth /ctx/plymouth/hammerdeck.script "$T/"
install -m644 "$B"/plymouth/*.png "$T/"
if [[ -f /usr/share/plymouth/themes/bgrt/bgrt.plymouth ]]; then
    plymouth-set-default-theme bgrt
else
    echo "WARNING: Plymouth bgrt theme missing - using spinner"
    plymouth-set-default-theme spinner
fi
echo "Boot screen theme: $(plymouth-set-default-theme)"

# The boot splash lives inside the initramfs, so rebuild it (same way Bazzite does).
KVER="$(ls /usr/lib/modules | sort -V | tail -n1)"
INITRAMFS="/usr/lib/modules/${KVER}/initramfs.img"
OS_RELEASE=/usr/lib/os-release
TMP_OS_RELEASE="$(mktemp)"
cp "$OS_RELEASE" "$TMP_OS_RELEASE"
sed -Ei -e '/^((OSTREE_)?(IMAGE_)?VERSION|PRETTY_NAME|BUILD_ID|BOOTLOADER_NAME|IMAGE_ID)=/d' "$OS_RELEASE"
# Leave out what can never be needed this early, so the boot image is much
# smaller: GRUB reads it from disk at only ~30 MB/s, and at 158 MB that was "Booting HammerDeck" on screen for 5 seconds. All of it is
# still on the system and loads normally later if some machine needs it.
#   nouveau: the open NVIDIA driver, ~100 MB of firmware. The AMD/Intel image
#     doesn't use it this early; the NVIDIA image blocks it for NVIDIA's own driver
#   radeon: old (pre-2012) AMD graphics
#   i915, xe (AMD/Intel image only): Intel graphics; those machines show the boot
#     screen with the firmware's display instead, until the system starts. The
#     NVIDIA image keeps them, and amdgpu, for laptops whose built-in Intel or AMD
#     graphics drive the screen
#   server storage, InfiniBand and network-boot cards; network, cluster and
#     other filesystems (HammerDeck's disk is btrfs); Wi-Fi; Intel sensor hub
#     and QuickAssist crypto cards
#   dracut parts for LVM, software RAID, NVDIMM, VMs' shared folders, FIPS mode
#     and smart-card disk unlocking (pkcs11/pcsc, which also pulled in ~35 MB of
#     32-bit libraries); password, FIDO2 and TPM disk unlocking stay
#   kernel-modules-extra (AMD/Intel image only): the NVIDIA driver is an add-on
#     module, so the NVIDIA image keeps it
GPU_OMIT="nouveau radeon"; EXTRA_OMIT=""
if [[ "${HD_IMAGE:-}" == "hammerdeck" ]]; then
    GPU_OMIT="nouveau radeon i915 xe"; EXTRA_OMIT="kernel-modules-extra"
fi
OMIT=(--omit-drivers "$GPU_OMIT xfs ocfs2 cifs lpfc
    3w-9xxx 3w-sas 3w-xxxx BusLogic a100u2w aacraid advansys aic79xx aic7xxx am53c974
    arcmsr atp870u bfa bnx2fc cnic csiostor dc395x dmx3191d efct esas2r esp_scsi fcoe
    fdomain fnic hpsa hptiop initio ipr ips isci leapraid libfc libfcoe libiscsi megaraid
    megaraid_mbox megaraid_mm megaraid_sas mpi3mr mpt3sas mvsas mvumi myrb myrs pm80xx
    pmcraid qedf qla1280 qla2xxx qla4xxx scsi_debug smartpqi snic stex sym53c8xx wd719x
    raid_class iscsi_boot_sysfs scsi_transport_srp ib_srp
    ib_cm ib_core iw_cm rdma_cm rtrs-client rtrs-core cxgb4 qed
    cfg80211 mac80211 mt76 mt76-connac-lib mt76-sdio mt7921-common mt7921s mt792x-lib
    9p cachefiles ceph libceph coda dlm f2fs gfs2 hfs hfsplus jfs kafs rxrpc netfs
    nfs_acl nfs_localio grace sunrpc nilfs2 ntfs3 ocfs2_dlm ocfs2_dlmfs ocfs2_nodemanager
    ocfs2_stack_o2cb ocfs2_stack_user ocfs2_stackglue orangefs ubifs cifs_md4 smb_compress
    drbd dm-vdo intel-ish-ipc intel-ishtp intel-ishtp-hid intel-ishtp-loader
    intel_qat qat_420xx qat_4xxx qat_6xxx qat_c3xxx qat_c3xxxvf qat_c62x qat_c62xvf
    qat_dh895xcc qat_dh895xccvf string_test unicode_test"
    --omit "lvm mdraid nvdimm virtfs virtiofs fips memstrack $EXTRA_OMIT pkcs11 pcsc")
DRACUT_NO_XATTR=1 /usr/bin/dracut \
    --no-hostonly \
    --kver "$KVER" \
    --reproducible \
    --add fido2 \
    "${OMIT[@]}" \
    -f "$INITRAMFS"
echo "Boot image (initramfs) size: $(du -h "$INITRAMFS" | cut -f1)"
cp "$TMP_OS_RELEASE" "$OS_RELEASE"
rm -f "$TMP_OS_RELEASE"
chmod 0600 "$INITRAMFS"
