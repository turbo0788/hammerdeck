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
    readonly property color red: "#ff2a2a"
    readonly property int rate: 2000

    preferredRepresentation: fullRepresentation
    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    Plasmoid.status: hidden ? PlasmaCore.Types.HiddenStatus : PlasmaCore.Types.ActiveStatus
    toolTipMainText: i18n("CPU and GPU")
    toolTipSubText: i18n("Click to open the system monitor. Right-click for options.")

    Sensors.Sensor { id: cpuUse;  sensorId: "cpu/all/usage";              updateRateLimit: root.rate; enabled: !root.hidden }
    Sensors.Sensor { id: cpuTemp; sensorId: "cpu/all/maximumTemperature"; updateRateLimit: root.rate; enabled: !root.hidden }
    // On a computer with built-in and separate graphics, the separate one is gpu1
    Sensors.Sensor { id: gpu1Use; sensorId: "gpu/gpu1/usage";             updateRateLimit: root.rate; enabled: !root.hidden }
    Sensors.Sensor { id: gpu0Use; sensorId: "gpu/gpu0/usage";             updateRateLimit: root.rate; enabled: !root.hidden }
    readonly property string gpu: gpu1Use.status === Sensors.Sensor.Ready ? "gpu/gpu1" : "gpu/gpu0"
    readonly property bool hasGpu: gpu1Use.status === Sensors.Sensor.Ready || gpu0Use.status === Sensors.Sensor.Ready
    Sensors.Sensor { id: gpuTemp; sensorId: root.gpu + "/temperature";    updateRateLimit: root.rate; enabled: !root.hidden }
    readonly property var gpuUse: gpu1Use.status === Sensors.Sensor.Ready ? gpu1Use : gpu0Use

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
                        font.bold: true
                        font.pixelSize: Kirigami.Theme.smallFont.pixelSize * 0.9
                        font.letterSpacing: 1
                    }
                    PlasmaComponents3.Label {
                        text: isCpu ? root.line(cpuTemp, cpuUse) : root.line(gpuTemp, root.gpuUse)
                        // hot: the number turns red
                        color: (root.showTemps && temp >= 85) ? root.red : Kirigami.Theme.textColor
                        font.features: { "tnum": 1 }
                    }
                }
            }
        }
    }
}
