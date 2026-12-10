// One app in the pinned grid: icon above, name below.
import QtQuick
import QtQuick.Layouts
import org.kde.plasma.components as PlasmaComponents3
import org.kde.kirigami as Kirigami

Item {
    id: tile
    required property int index
    required property var model
    property var view: GridView.view
    width: view.cellWidth
    height: view.cellHeight

    Highlight {
        anchors.fill: parent
        anchors.margins: Kirigami.Units.smallSpacing
        hovered: mouse.containsMouse
        current: tile.GridView.isCurrentItem && tile.view.activeFocus
    }
    ColumnLayout {
        anchors.fill: parent
        anchors.margins: Kirigami.Units.smallSpacing * 2
        spacing: Kirigami.Units.smallSpacing
        Kirigami.Icon {
            Layout.alignment: Qt.AlignHCenter
            Layout.topMargin: Kirigami.Units.smallSpacing
            implicitWidth: Kirigami.Units.iconSizes.large
            implicitHeight: Kirigami.Units.iconSizes.large
            source: tile.model.decoration
        }
        PlasmaComponents3.Label {
            Layout.fillWidth: true
            Layout.fillHeight: true
            horizontalAlignment: Text.AlignHCenter
            verticalAlignment: Text.AlignTop
            text: tile.model.display
            wrapMode: Text.Wrap
            maximumLineCount: 2
            elide: Text.ElideRight
            font.pixelSize: Kirigami.Theme.smallFont.pixelSize * 1.05
        }
    }
    MouseArea {
        id: mouse
        anchors.fill: parent
        hoverEnabled: true
        acceptedButtons: Qt.LeftButton | Qt.RightButton
        onClicked: (m) => {
            if (m.button === Qt.RightButton) {
                tile.view.contextMenu(tile.model.favoriteId, tile, m.x, m.y)
            } else {
                tile.view.launch(tile.index)
            }
        }
    }
}
