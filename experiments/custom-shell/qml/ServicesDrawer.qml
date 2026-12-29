import QtQuick
import org.kde.kirigami as Kirigami

// Compact application list shown above the taskbar.
Rectangle {
    id: drawer

    required property var applications
    // Optional KDE theme roles. Without them the M3.2 colours are used.
    property var theme: null
    // Optional limit on the drawer height. The list scrolls beyond it.
    property real limit: 0
    signal chosen(string id)

    readonly property int rowHeight: theme ? Math.max(36, theme.size(36)) : 36
    readonly property int pad: 8
    implicitWidth: theme ? Math.min(Screen.width - 24, Math.max(248, theme.size(248))) : 248
    readonly property real contentHeight: Math.min(8 + applications.length * rowHeight, 8 + 9 * rowHeight)
    implicitHeight: limit > 0 ? Math.min(contentHeight, limit) : contentHeight
    width: implicitWidth
    height: implicitHeight
    radius: 6
    color: theme ? theme.surface : "#16161a"
    border.width: 1
    border.color: theme ? theme.separator : "#2c2c32"
    clip: true

    Flickable {
        anchors.fill: parent
        anchors.margins: 4
        contentWidth: width
        contentHeight: column.height
        boundsBehavior: Flickable.StopAtBounds
        clip: true

        Column {
            id: column
            width: parent.width

            Repeater {
                model: drawer.applications
                delegate: Rectangle {
                    id: row
                    required property var modelData
                    width: column.width
                    height: drawer.rowHeight
                    radius: 4
                    color: !pointer.containsMouse ? "transparent" : drawer.theme ? drawer.theme.rowHover : "#ffffff14"

                    Kirigami.Icon {
                        x: 8
                        anchors.verticalCenter: parent.verticalCenter
                        width: 22
                        height: 22
                        source: row.modelData.icon
                        readonly property int revision: drawer.theme ? drawer.theme.session.iconRevision : 0
                        // Re-polish to pick up a new icon theme.
                        onRevisionChanged: {
                            smooth = false
                            smooth = true
                        }
                    }

                    Text {
                        anchors.left: parent.left
                        anchors.leftMargin: 38
                        anchors.right: parent.right
                        anchors.rightMargin: 8
                        anchors.verticalCenter: parent.verticalCenter
                        text: row.modelData.name
                        color: drawer.theme ? drawer.theme.text : "#ececf0"
                        font: drawer.theme ? drawer.theme.text13 : Qt.font({ pixelSize: 13 })
                        elide: Text.ElideRight
                    }

                    MouseArea {
                        id: pointer
                        anchors.fill: parent
                        hoverEnabled: true
                        onClicked: drawer.chosen(row.modelData.id)
                    }
                }
            }
        }
    }

    function rowRect(id) {
        for (var i = 0; i < column.children.length; i++) {
            var row = column.children[i]
            if (row.modelData && row.modelData.id === id) {
                var p = row.mapToItem(null, 0, 0)
                return [p.x, p.y, row.width, row.height]
            }
        }
        return []
    }
}
