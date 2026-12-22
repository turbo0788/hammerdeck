#!/bin/bash
# HammerDeck DS (Anbernic RG DS): HammerDeck's pictures in place of Batocera's, and a
# start-up without the black gap.
#
# Batocera runs /boot/boot-custom.sh first thing at start-up (S00bootcustom). The
# system is a read-only image with a RAM layer on top, so what this changes lasts
# until the next restart and is redone every boot; Batocera updates keep this file.
#
# Installed by rg-ds/install-to-card in the HammerDeck repo. A boot-custom.sh that
# was already on the card is kept as boot-custom.sh.before-hammerdeck-ds and still runs.

if [ "$1" = "start" ]; then
    if [ -f /boot/hammerdeck/boot-logo.png ]; then
        # The boot logo (S03system-splash, drawn on the top screen while the start-up
        # video plays on the bottom one) and the menu's loading screen (the progress
        # bar while the games load, also shown when the menu restarts or shuts down).
        cp -f /boot/hammerdeck/boot-logo.png /usr/share/batocera/splash/boot-logo.png 2>/dev/null
        cp -f /boot/hammerdeck/boot-logo.png /usr/share/emulationstation/resources/logo.png 2>/dev/null
    fi

    # Faster start-up: Batocera's storage scan (S11share) went through the RG DS's
    # built-in Android memory (eMMC) at every start, its boot areas and a dozen Android
    # partitions, ~9 s, only to mount them where nothing uses them. A copy of its disk
    # rule in /etc (which udev reads instead of the one in /lib; udev starts at S05,
    # after this) sends it SD cards only. If Batocera changes the rule, the copy is
    # just the same as theirs.
    storage_rule=/lib/udev/rules.d/99-external-storage.rules
    if [ -f "${storage_rule}" ] && [ ! -e /etc/udev/rules.d/99-external-storage.rules ]; then
        mkdir -p /etc/udev/rules.d
        sed -E 's/^(KERNEL=="mmcblk\*",[[:space:]]+SUBSYSTEM=="block",)([[:space:]]+ACTION=="add",)/\1 ATTRS{type}=="SD",\2/' \
            "${storage_rule}" > /etc/udev/rules.d/99-external-storage.rules 2>/dev/null
    fi

    # Start-up timer: seconds since the kernel started, at each step, in
    # /userdata/system/logs/hammerdeck-boot-times.log (with the kernel's own log next
    # to it), so a slow start can be looked at on the PC afterwards. The time before
    # the kernel (the RG DS's boot loader) isn't counted.
    # Also every program the start-up runs, with the time it was first seen (checked
    # every 0.1 s), in hammerdeck-boot-trace.log: it shows which step is slow.
    (
        seen=" "
        end=""
        for i in $(seq 900); do
            up=$(cut -d' ' -f1 /proc/uptime)
            for p in /proc/[0-9]*; do
                pid=${p#/proc/}
                case "${seen}" in *" ${pid} "*) continue ;; esac
                seen="${seen}${pid} "
                cmd=$(tr '\0' ' ' < "${p}/cmdline" 2>/dev/null | cut -c1-120)
                [ -n "${cmd}" ] && echo "${up}  ${cmd}"
            done >> /var/run/hammerdeck-boot-trace
            if [ -e /var/run/hammerdeck-boot-done ]; then
                [ -n "${end}" ] || end=$((i + 30))
                [ "${i}" -ge "${end}" ] && break
            fi
            sleep 0.1
        done
        mkdir -p /userdata/system/logs
        cp /var/run/hammerdeck-boot-trace /userdata/system/logs/hammerdeck-boot-trace.log 2>/dev/null
    ) </dev/null >/dev/null 2>&1 &
    (
        t() { echo "$(cut -d' ' -f1 /proc/uptime)  $1" >> /var/run/hammerdeck-boot-times; }
        t "boot-custom.sh (first start-up step)"
        for i in $(seq 1200); do
            [ -n "${lab}" ] || { pidof labwc >/dev/null && lab=1 && t "labwc (the screen manager) started"; }
            [ -n "${es}" ] || { pidof emulationstation >/dev/null && es=1 && t "menu (EmulationStation) started loading"; }
            if [ -e /tmp/emulationstation.ready ] || curl -s -m 1 -o /dev/null http://localhost:1234/isIdle 2>/dev/null; then
                t "menu ready"
                break
            fi
            sleep 0.1
        done
        mkdir -p /userdata/system/logs
        { date; cat /var/run/hammerdeck-boot-times; } > /userdata/system/logs/hammerdeck-boot-times.log 2>/dev/null
        dmesg > /userdata/system/logs/hammerdeck-dmesg.log 2>/dev/null
        touch /var/run/hammerdeck-boot-done
    ) </dev/null >/dev/null 2>&1 &

    # The black gap: the start-up video plays on the bottom screen (DSI-1), which is
    # switched off when it ends and back on once labwc runs. Batocera waits only 2 s
    # for it to come back; on the RG DS it takes longer, so the menu started with the
    # top screen alone, then Batocera saw the bottom screen arrive, closed the menu and
    # started it again on both: a black screen and a second load of every game list.
    # labwc's autostart runs /usr/share/labwc/autostart_<model> before it starts the
    # menu; this one waits for the bottom screen (up to 8 s more), so the menu starts
    # once, on both screens.
    model=$(batocera-model 2>/dev/null)
    case "${model}" in
        Anbernic_RG_DS*)
            quirk="/usr/share/labwc/autostart_${model}"
            if [ ! -e "${quirk}" ] && cat > "${quirk}" 2>/dev/null <<'EOF'
#!/bin/bash
# Written at start-up by HammerDeck's /boot/boot-custom.sh: wait for the bottom screen.
output=$(batocera-settings-get-master splash.screen.output) || exit 0
[ -n "${output}" ] || exit 0
for i in $(seq 80); do
    wlr-randr 2>/dev/null | grep -q "^${output} " && exit 0
    # ask again every 2 s, in case the first request was missed
    if [ $((i % 20)) -eq 0 ]; then
        for status in /sys/class/drm/card*-"${output}"/status; do
            [ -w "${status}" ] && echo detect > "${status}"
        done
    fi
    sleep 0.1
done
echo "HammerDeck: ${output} did not come back in 8 s" >> /userdata/system/logs/display.log
exit 0
EOF
            then
                chmod 755 "${quirk}"
            fi
            ;;
    esac
fi

if [ -f /boot/boot-custom.sh.before-hammerdeck-ds ]; then
    bash /boot/boot-custom.sh.before-hammerdeck-ds "$1"
fi
