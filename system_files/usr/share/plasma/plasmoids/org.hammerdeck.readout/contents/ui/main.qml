/*
 * HammerDeck CPU/GPU readout: temperature and usage on the dock.
 * Right-click: show temperatures / usage, hide it, open the system monitor.
 * Hidden, it takes no room; "CPU and GPU Readout" in the app menu brings it back
 * (/usr/libexec/hammerdeck/hammerdeck-readout).
 */
import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.components as PlasmaComponents3
import org.kde.plasma.plasma5support as P5Support
import org.kde.kirigami as Kirigami
import org.kde.ksysguard.sensors as Sensors

PlasmoidItem {
    id: root

    readonly property bool hidden: Plasmoid.configuration.hidden
    readonly property bool showTemps: Plasmoid.configuration.showTemps
    readonly property bool showUsage: Plasmoid.configuration.showUsage || !Plasmoid.configuration.showTemps
    readonly property color red: "#ff3b2f"
    readonly property int rate: 2000

    preferredRepresentation: fullRepresentation
    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    Plasmoid.status: hidden ? PlasmaCore.Types.HiddenStatus : PlasmaCore.Types.ActiveStatus
    toolTipMainText: i18n("CPU and GPU")
    toolTipSubText: (dgpuAsleep ? i18n("Separate graphics asleep, saving power: showing built-in graphics.") + "\n" : "")
        + i18n("Click to open the system monitor. Right-click for options.")

    Sensors.Sensor { id: cpuUse;  sensorId: "cpu/all/usage";              updateRateLimit: root.rate; enabled: !root.hidden }
    Sensors.Sensor { id: cpuTemp; sensorId: "cpu/all/maximumTemperature"; updateRateLimit: root.rate; enabled: !root.hidden }
    // Which graphics chip to show. Reading a separate (NVIDIA or AMD) chip's
    // temperature or usage wakes it from its power-saving sleep, so on a laptop it
    // would never sleep and the battery runs down. Asleep or not is in sysfs
    // (reading that doesn't wake it): while the separate chip sleeps, show the one
    // driving the screen; when a game wakes it, show it. "Separate" = not driving
    // the screen (boot_vga 0) and able to sleep (power/control "auto"); a laptop
    // switched to NVIDIA-only (MUX) has the NVIDIA chip driving the screen, and its
    // idle built-in chip can't sleep, so it shows NVIDIA. The list is in the same
    // order as the system monitor's gpu0, gpu1... (sorted by device path).
    property var gpus: []          // [{boot: drives the screen, canSleep, awake}]
    readonly property string gpuScan: "sh -c 'for c in /sys/class/drm/card[0-9]*; do "
        + "case $c in *-*) continue;; esac; d=$(readlink -f $c/device) || continue; "
        + "echo \"$d $(cat $c/device/boot_vga 2>/dev/null || echo 0) $(cat $c/device/power/control 2>/dev/null || echo on) "
        + "$(cat $c/device/power/runtime_status 2>/dev/null || echo active)\"; "
        + "done | sort | cut -d\" \" -f2-'"
    P5Support.DataSource {
        engine: "executable"
        interval: 5000
        connectedSources: root.hidden ? [] : [root.gpuScan]
        onNewData: (source, data) => {
            const list = []
            for (const l of String(data.stdout || "").trim().split("\n")) {
                const f = l.trim().split(/\s+/)
                if (f.length >= 3) list.push({ boot: f[0] === "1", canSleep: f[1] === "auto", awake: f[2] !== "suspended" })
            }
            if (JSON.stringify(list) !== JSON.stringify(root.gpus)) root.gpus = list
        }
    }
    readonly property int gpuIndex: {
        let boot = 0
        for (let i = 0; i < gpus.length; i++) {
            if (!gpus[i].boot && gpus[i].canSleep && gpus[i].awake) return i   // separate chip in use
            if (gpus[i].boot) boot = i
        }
        return boot
    }
    readonly property bool dgpuAsleep: gpus.some(g => !g.boot && g.canSleep && !g.awake)
    readonly property string gpu: "gpu/gpu" + gpuIndex
    Sensors.Sensor { id: gpuUse;  sensorId: root.gpu + "/usage";          updateRateLimit: root.rate; enabled: !root.hidden && root.gpus.length > 0 }
    Sensors.Sensor { id: gpuTemp; sensorId: root.gpu + "/temperature";    updateRateLimit: root.rate; enabled: !root.hidden && root.gpus.length > 0 }
    readonly property bool hasGpu: gpuUse.status === Sensors.Sensor.Ready

    // -1 when there is no real reading (some graphics chips report 0 °C)
    function num(sensor, isTemp) {
        if (sensor.status !== Sensors.Sensor.Ready || sensor.value === undefined || isNaN(sensor.value)) return -1
        const v = Math.round(sensor.value)
        return (isTemp && v <= 0) ? -1 : v
    }
    function line(temp, use) {
        const t = num(temp, true), u = num(use, false), parts = []
        // a chip without a temperature shows only its usage
        if (showTemps && (t >= 0 || !showUsage)) parts.push(t >= 0 ? t + "°C" : "–")
        if (showUsage) parts.push(u >= 0 ? u + "%" : "–")
        return parts.join(" · ")
    }

    P5Support.DataSource {
        id: run
        engine: "executable"
        onNewData: (source) => disconnectSource(source)
    }
    function openMonitor() {
        run.connectSource("sh -c 'if command -v plasma-systemmonitor >/dev/null; then exec plasma-systemmonitor; "
            + "else exec flatpak run io.missioncenter.MissionCenter; fi'")
    }
    function setConfig(key, value) { Plasmoid.configuration[key] = value }

    Plasmoid.contextualActions: [
        PlasmaCore.Action {
            text: i18n("Show temperatures")
            icon.name: "temperature-normal"
            checkable: true
            checked: root.showTemps
            onTriggered: root.setConfig("showTemps", !root.showTemps)
        },
        PlasmaCore.Action {
            text: i18n("Show usage")
            icon.name: "percent"
            checkable: true
            checked: Plasmoid.configuration.showUsage
            onTriggered: root.setConfig("showUsage", !Plasmoid.configuration.showUsage)
        },
        PlasmaCore.Action {
            text: i18n("Hide CPU and GPU readout")
            icon.name: "view-hidden"
            onTriggered: root.setConfig("hidden", true)
        },
        PlasmaCore.Action {
            text: i18n("Open System Monitor")
            icon.name: "utilities-system-monitor"
            onTriggered: root.openMonitor()
        }
    ]

    fullRepresentation: MouseArea {
        id: area
        visible: !root.hidden
        Layout.preferredWidth: root.hidden ? 0 : row.implicitWidth + Kirigami.Units.largeSpacing * 2
        Layout.minimumWidth: Layout.preferredWidth
        Layout.maximumWidth: Layout.preferredWidth
        Layout.fillHeight: true
        hoverEnabled: true
        onClicked: root.openMonitor()

        Rectangle {
            anchors.fill: parent
            anchors.topMargin: Kirigami.Units.smallSpacing
            anchors.bottomMargin: Kirigami.Units.smallSpacing
            radius: Kirigami.Units.cornerRadius * 2
            color: Qt.rgba(1, 0.165, 0.165, area.containsMouse ? 0.16 : 0.07)
        }

        RowLayout {
            id: row
            anchors.centerIn: parent
            spacing: Kirigami.Units.largeSpacing * 2

            Repeater {
                model: root.hasGpu ? ["CPU", "GPU"] : ["CPU"]
                ColumnLayout {
                    spacing: 0
                    readonly property bool isCpu: modelData === "CPU"
                    readonly property int temp: root.num(isCpu ? cpuTemp : gpuTemp, true)
                    PlasmaComponents3.Label {
                        text: modelData
                        color: root.red
                        font.family: "Rajdhani"
                        font.weight: Font.Bold
                        font.pixelSize: Kirigami.Theme.smallFont.pixelSize
                        font.letterSpacing: 1
                    }
                    PlasmaComponents3.Label {
                        text: isCpu ? root.line(cpuTemp, cpuUse) : root.line(gpuTemp, gpuUse)
                        // hot: the number turns red
                        color: (root.showTemps && temp >= 85) ? root.red : Kirigami.Theme.textColor
                        font.features: { "tnum": 1 }
                    }
                }
            }
        }
    }
}
