// One line in a list (recent items, all apps, search results): icon, name, detail.
import QtQuick
import QtQuick.Layouts
import org.kde.plasma.components as PlasmaComponents3
import org.kde.kirigami as Kirigami

Item {
    id: row
    required property int index
    required property var model
    property var view: ListView.view || GridView.view
    width: view.cellWidth !== undefined ? view.cellWidth : view.width
    height: Kirigami.Units.gridUnit * 2.6
    readonly property string detail: (model.description && model.description !== model.display) ? model.description : ""

    Highlight {
        anchors.fill: parent
        anchors.margins: 2
        hovered: mouse.containsMouse
        current: (row.ListView.isCurrentItem || row.GridView.isCurrentItem) && row.view.activeFocus
    }
    RowLayout {
        anchors.fill: parent
        anchors.leftMargin: Kirigami.Units.largeSpacing
        anchors.rightMargin: Kirigami.Units.largeSpacing
        spacing: Kirigami.Units.largeSpacing
        Kirigami.Icon {
            implicitWidth: Kirigami.Units.iconSizes.medium
            implicitHeight: Kirigami.Units.iconSizes.medium
            source: row.model.decoration
        }
        ColumnLayout {
            Layout.fillWidth: true
            spacing: 0
            PlasmaComponents3.Label {
                Layout.fillWidth: true
                text: row.model.display
                elide: Text.ElideRight
            }
            PlasmaComponents3.Label {
                Layout.fillWidth: true
                visible: row.detail !== ""
                text: row.detail
                elide: Text.ElideMiddle
                opacity: 0.65
                font.pixelSize: Kirigami.Theme.smallFont.pixelSize
            }
        }
    }
    MouseArea {
        id: mouse
        anchors.fill: parent
        hoverEnabled: true
        acceptedButtons: Qt.LeftButton | Qt.RightButton
        onClicked: (m) => {
            if (m.button === Qt.RightButton) {
                row.view.contextMenu(row.model.favoriteId || "", row, m.x, m.y)
            } else {
                row.view.launch(row.index)
            }
        }
    }
}
