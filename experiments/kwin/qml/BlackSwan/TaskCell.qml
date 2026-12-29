import QtQuick
import QtQuick.Controls
import org.kde.kirigami as Kirigami

// One preview cell. It only uses the neutral window handle interface.
Rectangle {
    id: cell

    required property var handle
    required property var bar

    readonly property var preview: previewLoader.item
    readonly property var menuControl: menu
    readonly property size source: preview && preview.sourceSize.width > 0 ? preview.sourceSize
                                   : Qt.size(handle.geometry.width || 4, handle.geometry.height || 3)
    readonly property real innerHeight: Math.max(1, height - 8)

    width: Math.max(28, Math.min(bar.cellMax, Math.round(innerHeight * source.width / Math.max(1, source.height)))) + 8
    height: bar.height - 8
    y: 4
    radius: 3
    visible: handle.isWindow
    color: handle.active ? "#466eaa" : handle.minimized ? "#19191c" : "#34343a"

    Loader {
        id: previewLoader
        anchors.fill: parent
        anchors.margins: 4
        sourceComponent: cell.bar.adapter.preview
        onLoaded: {
            item.handle = Qt.binding(function() { return cell.handle })
            item.suspended = Qt.binding(function() { return cell.bar.suspended })
        }
    }

    Text {
        anchors.centerIn: parent
        visible: !cell.preview || !cell.preview.ready
        text: cell.bar.suspended ? "off" : "n/a"
        color: "#dddddd"
        font.pixelSize: 13
    }

    Kirigami.Icon {
        x: 4
        y: 4
        width: 20
        height: 20
        source: cell.handle.icon
    }

    Rectangle {
        anchors.bottom: parent.bottom
        width: parent.width
        height: 3
        color: "#5aa0ff"
        visible: !cell.handle.onAllWorkspaces && cell.handle.workspace !== cell.bar.adapter.currentDesktop
    }

    MouseArea {
        id: pointer
        anchors.fill: parent
        hoverEnabled: true
        acceptedButtons: Qt.LeftButton | Qt.MiddleButton | Qt.RightButton
        onClicked: function(mouse) {
            if (mouse.button === Qt.RightButton) menu.popup()
            else if (mouse.button === Qt.MiddleButton) cell.handle.close()
            else if (cell.handle.active && !cell.handle.minimized) cell.handle.minimize()
            else cell.handle.activate()
        }
    }

    HoverHandler { id: hovered }

    // Hover controls in the manner of the Cygnet taskbar cells.
    Row {
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        anchors.margins: 2
        spacing: 2
        visible: hovered.hovered || pointer.containsMouse
        Repeater {
            model: [["_", "minimize"], ["x", "close"]]
            Rectangle {
                required property var modelData
                width: 18
                height: 18
                color: "#e0e0e0"
                Text { anchors.centerIn: parent; text: parent.modelData[0]; color: "black"; font.pixelSize: 13 }
                TapHandler { onTapped: cell.handle[parent.modelData[1]]() }
            }
        }
    }

    Menu {
        id: menu
        parent: cell
        popupType: Popup.Window
        title: cell.handle.title
        MenuItem { text: "Activate"; onTriggered: cell.handle.activate() }
        MenuItem {
            text: cell.handle.minimized ? "Restore" : "Minimize"
            onTriggered: cell.handle.minimized ? cell.handle.restore() : cell.handle.minimize()
        }
        MenuItem { text: cell.handle.maximized ? "Unmaximize" : "Maximize"; onTriggered: cell.handle.toggleMaximized() }
        MenuItem {
            text: "Move to next workspace"
            enabled: cell.handle.canSend()
            onTriggered: cell.handle.sendTo(cell.handle.workspace === 0 ? 1 : 0)
        }
        MenuItem { text: "Close"; onTriggered: cell.handle.close() }
    }

    function menuItems() {
        var labels = []
        for (var i = 0; i < menu.count; i++) labels.push(menu.itemAt(i).text)
        return labels
    }

    function pickMenu(label) {
        for (var i = 0; i < menu.count; i++) {
            var item = menu.itemAt(i)
            if (item.text === label) {
                item.triggered()
                menu.close()
                return true
            }
        }
        menu.close()
        return false
    }
}
