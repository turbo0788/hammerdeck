/*
 * HammerDeck start menu: opens centered on the screen above the dock, with a
 * search box, pinned apps in a grid ("All apps" lists everything) and recent
 * games, apps and files below. Right-click an app to pin or unpin it.
 * The Meta (Windows) key opens it too: it provides org.kde.plasma.launchermenu.
 */
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.components as PlasmaComponents3
import org.kde.plasma.extras as PlasmaExtras
import org.kde.kirigami as Kirigami
import org.kde.coreaddons as KCoreAddons
import org.kde.plasma.private.kicker as Kicker
import org.kde.plasma.private.sessions as Sessions

PlasmoidItem {
    id: root

    readonly property color red: "#ff2a2a"
    property Item button: null
    // pinned at first; apps that aren't installed are left out
    readonly property var defaultPins: [
        "steam.desktop", "hammerdeck-retro-mode.desktop", "org.mozilla.firefox.desktop",
        "org.kde.dolphin.desktop", "org.kde.konsole.desktop", "systemsettings.desktop",
        "hammerdeck-game-options.desktop", "io.github.turbo0788.HammerDeckUpdate.desktop", "net.lutris.Lutris.desktop",
        "com.heroicgameslauncher.hgl.desktop", "io.github.kolunmi.Bazaar.desktop", "org.kde.kcalc.desktop"
    ]

    // the button is the widget itself; the menu is its own window (below), so it
    // can open centered on the screen instead of next to the button
    preferredRepresentation: fullRepresentation
    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    activationTogglesExpanded: false
    Plasmoid.icon: Plasmoid.configuration.icon
    toolTipMainText: i18n("Start")
    toolTipSubText: i18n("Apps, games, files and settings")

    Connections {
        target: Plasmoid
        function onActivated() { menu.toggle() }
    }

    // ---- models -----------------------------------------------------------
    // (the id is not "favorites": inside the model that name is its own list)
    Kicker.SimpleFavoritesModel {
        id: favModel
        property bool loaded: false
        Component.onCompleted: {
            if (!Plasmoid.configuration.pinsSet) {
                Plasmoid.configuration.favorites = root.defaultPins
                Plasmoid.configuration.pinsSet = true
            }
            favModel.favorites = Plasmoid.configuration.favorites
            loaded = true
        }
        onFavoritesChanged: {
            if (loaded && JSON.stringify(favModel.favorites) !== JSON.stringify(Plasmoid.configuration.favorites)) {
                Plasmoid.configuration.favorites = favModel.favorites
            }
        }
    }
    // "All apps": the root model's first entry is every app, A to Z
    Kicker.RootModel {
        id: appsRoot
        appletInterface: root
        autoPopulate: false
        flat: true
        sorted: true
        showSeparators: false
        showTopLevelItems: false
        showAllApps: true
        showAllAppsCategorized: false
        showRecentApps: false
        showRecentDocs: false
        showRecentFolders: false
        showPowerSession: false
        showFavoritesPlaceholder: false
        favoritesModel: favModel
        Component.onCompleted: refresh()
    }
    readonly property var allApps: appsRoot.count > 0 ? appsRoot.modelForRow(0) : null
    Kicker.RecentUsageModel {
        id: recent
        shownItems: Kicker.RecentUsageModel.AppsAndDocs
        favoritesModel: favModel
    }
    Kicker.RunnerModel {
        id: runner
        appletInterface: root
        mergeResults: true
        favoritesModel: favModel
    }
    Sessions.SessionManagement { id: session }
    KCoreAddons.KUser { id: user }

    function launch(model, row) {
        menu.visible = false
        model.trigger(row, "", null)
    }

    // ---- the button on the dock ------------------------------------------
    fullRepresentation: MouseArea {
        id: compact
        readonly property int side: Math.max(Kirigami.Units.iconSizes.medium, root.height > 0 ? root.height : Kirigami.Units.gridUnit * 2.5)
        Layout.minimumWidth: side
        Layout.preferredWidth: side
        Layout.maximumWidth: side
        hoverEnabled: true
        activeFocusOnTab: true
        Component.onCompleted: root.button = compact
        onClicked: menu.toggle()
        Keys.onReturnPressed: menu.toggle()
        Keys.onSpacePressed: menu.toggle()

        Rectangle {
            anchors.fill: parent
            anchors.margins: Kirigami.Units.smallSpacing / 2
            radius: Kirigami.Units.cornerRadius * 3
            color: Qt.rgba(1, 0.165, 0.165, menu.visible ? 0.22 : (compact.containsMouse ? 0.16 : 0.09))
            border.width: 1
            border.color: Qt.rgba(1, 0.165, 0.165, 0.45)
        }
        Kirigami.Icon {
            anchors.fill: parent
            anchors.margins: Math.round(parent.height * 0.14)
            source: Plasmoid.icon
            active: compact.containsMouse
        }
    }

    // ---- the menu --------------------------------------------------------
    PlasmaCore.Dialog {
        id: menu
        visible: false
        location: PlasmaCore.Types.Floating
        flags: Qt.WindowStaysOnTopHint
        hideOnWindowDeactivate: true
        backgroundHints: PlasmaCore.Dialog.StandardBackground

        function toggle() {
            if (visible) {
                visible = false
                return
            }
            content.reset()
            const g = Plasmoid.containment.screenGeometry
            const w = content.width, h = content.height
            x = g.x + Math.round((g.width - w) / 2)
            let top = g.y + g.height - h - Kirigami.Units.gridUnit * 6
            if (root.button) {
                const p = root.button.mapToGlobal(0, 0)
                if (p.y > g.y + h / 2) top = p.y - h - Kirigami.Units.gridUnit * 1.5
            }
            y = Math.max(g.y + Kirigami.Units.gridUnit, top)
            visible = true
            requestActivate()
            search.forceActiveFocus()
        }

        mainItem: FocusScope {
            id: content
            width: Kirigami.Units.gridUnit * 38
            height: Kirigami.Units.gridUnit * 37
            focus: true

            property bool showAll: false
            readonly property string page: search.text.length > 0 ? "search" : (showAll ? "apps" : "home")

            function reset() {
                search.text = ""
                showAll = false
                pinned.currentIndex = 0
                allList.positionViewAtBeginning()
            }

            Keys.onEscapePressed: {
                if (search.text.length > 0) search.text = ""
                else if (showAll) showAll = false
                else menu.visible = false
            }

            ColumnLayout {
                anchors.fill: parent
                anchors.margins: Kirigami.Units.gridUnit
                anchors.bottomMargin: 0
                spacing: Kirigami.Units.largeSpacing

                PlasmaExtras.SearchField {
                    id: search
                    Layout.fillWidth: true
                    Layout.preferredHeight: Kirigami.Units.gridUnit * 2.4
                    placeholderText: i18n("Search apps, games, files and settings")
                    focus: true
                    onTextChanged: runner.query = text
                    Keys.onDownPressed: content.currentView().forceActiveFocus()
                    function go() {
                        const v = content.currentView()
                        if (v.count > 0) v.launch(content.page === "home" ? v.currentIndex : 0)
                    }
                    Keys.onReturnPressed: go()
                    Keys.onEnterPressed: go()
                }

                // section title + All apps / Back
                RowLayout {
                    Layout.fillWidth: true
                    Layout.topMargin: Kirigami.Units.smallSpacing
                    visible: content.page !== "search"
                    Kirigami.Heading {
                        level: 4
                        text: content.page === "apps" ? i18n("All apps") : i18n("Pinned")
                        Layout.fillWidth: true
                    }
                    PlasmaComponents3.Button {
                        text: content.page === "apps" ? i18n("Back") : i18n("All apps")
                        icon.name: content.page === "apps" ? "go-previous" : "go-next"
                        flat: true
                        onClicked: content.showAll = !content.showAll
                    }
                }

                // pinned apps
                GridView {
                    id: pinned
                    visible: content.page === "home"
                    Layout.fillWidth: true
                    readonly property int columns: 6
                    Layout.preferredHeight: cellHeight * Math.max(1, Math.min(3, Math.ceil(count / columns)))
                    cellWidth: Math.floor(width / columns)
                    cellHeight: Kirigami.Units.gridUnit * 5.6
                    interactive: false
                    clip: true
                    model: favModel
                    keyNavigationEnabled: true
                    delegate: Tile {}
                    function launch(i) { root.launch(favModel, i) }
                    function contextMenu(id, item, x, y) { content.openMenu(id, true, item, x, y) }
                    Keys.onReturnPressed: launch(currentIndex)
                    Keys.onUpPressed: (e) => { if (currentIndex < columns) search.forceActiveFocus(); else moveCurrentIndexUp() }
                    Keys.onDownPressed: (e) => {
                        if (currentIndex + columns >= count) { recentView.currentIndex = 0; recentView.forceActiveFocus() }
                        else moveCurrentIndexDown()
                    }
                    Keys.onPressed: (e) => content.typeToSearch(e)
                }

                RowLayout {
                    Layout.fillWidth: true
                    visible: content.page === "home"
                    Kirigami.Heading { level: 4; text: i18n("Recommended"); Layout.fillWidth: true }
                }

                // recent games, apps and files: two columns
                GridView {
                    id: recentView
                    visible: content.page === "home"
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    cellWidth: Math.floor(width / 2)
                    cellHeight: Kirigami.Units.gridUnit * 2.8
                    clip: true
                    model: recent
                    keyNavigationEnabled: true
                    delegate: ListRow {}
                    function launch(i) { root.launch(recent, i) }
                    function contextMenu(id, item, x, y) { content.openMenu(id, false, item, x, y) }
                    Keys.onReturnPressed: launch(currentIndex)
                    Keys.onUpPressed: (e) => { if (currentIndex < 2) pinned.forceActiveFocus(); else moveCurrentIndexUp() }
                    Keys.onPressed: (e) => content.typeToSearch(e)
                    PlasmaComponents3.Label {
                        anchors.centerIn: parent
                        visible: recentView.count === 0
                        text: i18n("Games, apps and files you open show up here")
                        opacity: 0.6
                    }
                }

                // all apps, A to Z
                ListView {
                    id: allList
                    visible: content.page === "apps"
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    clip: true
                    model: root.allApps
                    keyNavigationEnabled: true
                    delegate: ListRow {}
                    section.property: "display"
                    section.criteria: ViewSection.FirstCharacter
                    section.delegate: PlasmaComponents3.Label {
                        required property string section
                        text: section.toUpperCase()
                        color: root.red
                        font.bold: true
                        leftPadding: Kirigami.Units.largeSpacing
                        topPadding: Kirigami.Units.smallSpacing
                    }
                    QQC2.ScrollBar.vertical: PlasmaComponents3.ScrollBar {}
                    function launch(i) { if (root.allApps) root.launch(root.allApps, i) }
                    function contextMenu(id, item, x, y) { content.openMenu(id, false, item, x, y) }
                    Keys.onReturnPressed: launch(currentIndex)
                    Keys.onUpPressed: (e) => { if (currentIndex === 0) search.forceActiveFocus(); else decrementCurrentIndex() }
                    Keys.onPressed: (e) => content.typeToSearch(e)
                }

                // search results
                ListView {
                    id: results
                    visible: content.page === "search"
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    clip: true
                    model: runner.count > 0 ? runner.modelForRow(0) : null
                    keyNavigationEnabled: true
                    delegate: ListRow {}
                    QQC2.ScrollBar.vertical: PlasmaComponents3.ScrollBar {}
                    function launch(i) { if (model) root.launch(model, i) }
                    function contextMenu(id, item, x, y) { content.openMenu(id, false, item, x, y) }
                    Keys.onReturnPressed: launch(currentIndex)
                    Keys.onUpPressed: (e) => { if (currentIndex === 0) search.forceActiveFocus(); else decrementCurrentIndex() }
                    Keys.onPressed: (e) => content.typeToSearch(e)
                    PlasmaComponents3.Label {
                        anchors.centerIn: parent
                        visible: results.count === 0 && !runner.querying
                        text: i18n("Nothing found")
                        opacity: 0.6
                    }
                }

                // you + power
                Rectangle {
                    Layout.fillWidth: true
                    Layout.leftMargin: -Kirigami.Units.gridUnit
                    Layout.rightMargin: -Kirigami.Units.gridUnit
                    implicitHeight: 1
                    color: Qt.rgba(1, 0.165, 0.165, 0.18)
                }
                RowLayout {
                    Layout.fillWidth: true
                    Layout.preferredHeight: Kirigami.Units.gridUnit * 3.2
                    spacing: Kirigami.Units.smallSpacing
                    Kirigami.Avatar {
                        implicitWidth: Kirigami.Units.iconSizes.medium
                        implicitHeight: Kirigami.Units.iconSizes.medium
                        source: user.faceIconUrl
                        name: user.fullName || user.loginName
                    }
                    PlasmaComponents3.Label {
                        Layout.fillWidth: true
                        Layout.leftMargin: Kirigami.Units.smallSpacing
                        text: user.fullName || user.loginName
                        elide: Text.ElideRight
                    }
                    Repeater {
                        model: [
                            { icon: "system-lock-screen", tip: i18n("Lock"),      act: "lock",     can: "canLock" },
                            { icon: "system-suspend",     tip: i18n("Sleep"),     act: "sleep",    can: "canSuspend" },
                            { icon: "system-log-out",     tip: i18n("Log out"),   act: "logout",   can: "canLogout" },
                            { icon: "system-reboot",      tip: i18n("Restart"),   act: "reboot",   can: "canReboot" },
                            { icon: "system-shutdown",    tip: i18n("Shut down"), act: "shutdown", can: "canShutdown" }
                        ]
                        PlasmaComponents3.ToolButton {
                            required property var modelData
                            visible: session[modelData.can] === true || modelData.act === "lock"
                            icon.name: modelData.icon
                            icon.color: modelData.act === "shutdown" ? root.red : undefined
                            display: QQC2.AbstractButton.IconOnly
                            text: modelData.tip
                            QQC2.ToolTip.text: modelData.tip
                            QQC2.ToolTip.visible: hovered
                            QQC2.ToolTip.delay: Kirigami.Units.toolTipDelay
                            onClicked: {
                                menu.visible = false
                                switch (modelData.act) {
                                case "lock": session.lock(); break
                                case "sleep": session.suspend(); break
                                case "logout": session.requestLogout(0); break
                                case "reboot": session.requestReboot(0); break
                                case "shutdown": session.requestShutdown(0); break
                                }
                            }
                        }
                    }
                }
            }

            function currentView() {
                return page === "search" ? results : (page === "apps" ? allList : pinned)
            }
            // typing anywhere goes to the search box
            function typeToSearch(e) {
                if (e.text && e.text.trim().length > 0 && !(e.modifiers & (Qt.ControlModifier | Qt.AltModifier))) {
                    search.forceActiveFocus()
                    search.text += e.text
                    e.accepted = true
                }
            }

            property string menuId: ""
            property bool menuPinned: false
            function openMenu(id, isPinned, item, x, y) {
                if (!id) return
                menuId = id
                menuPinned = isPinned || favModel.isFavorite(id)
                const p = item.mapToItem(content, x, y)
                itemMenu.popup(content, p.x, p.y)
            }
            PlasmaComponents3.Menu {
                id: itemMenu
                PlasmaComponents3.MenuItem {
                    text: content.menuPinned ? i18n("Unpin from Start") : i18n("Pin to Start")
                    icon.name: content.menuPinned ? "window-unpin" : "window-pin"
                    onClicked: {
                        if (content.menuPinned) favModel.removeFavorite(content.menuId)
                        else favModel.addFavorite(content.menuId)
                    }
                }
            }
        }
    }
}
