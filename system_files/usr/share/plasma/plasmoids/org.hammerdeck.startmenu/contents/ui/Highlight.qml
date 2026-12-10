// HammerDeck selection: a faint red fill with a red edge.
import QtQuick
import org.kde.kirigami as Kirigami

Rectangle {
    property bool hovered: false
    property bool current: false
    radius: Kirigami.Units.cornerRadius * 2
    color: Qt.rgba(1, 0.165, 0.165, current ? 0.16 : (hovered ? 0.10 : 0))
    border.width: current ? 1 : 0
    border.color: Qt.rgba(1, 0.165, 0.165, 0.55)
}
