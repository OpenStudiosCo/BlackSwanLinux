import QtQuick
import org.kde.kirigami as Kirigami

// Compact application list shown above the taskbar.
Rectangle {
    id: drawer

    required property var applications
    property var windows: []
    // Optional KDE theme roles. Without them the M3.2 colours are used.
    property var theme: null
    // Optional icon for each row. It receives the application's icon as source.
    property Component iconComponent: null
    // Optional limit on the drawer height. The list scrolls beyond it.
    property real limit: 0
    signal chosen(string id)
    signal windowChosen(string id)
    signal windowShown(string id)

    readonly property int rowHeight: theme ? Math.max(36, theme.size(36)) : 36
    readonly property int pad: 8
    readonly property int rowCount: applications.length + windows.length
    implicitWidth: theme ? Math.min(Screen.width - 24, Math.max(248, theme.size(248))) : 248
    readonly property real contentHeight: Math.min(8 + rowCount * rowHeight, 8 + 9 * rowHeight)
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

                    Loader {
                        x: 8
                        anchors.verticalCenter: parent.verticalCenter
                        width: 22
                        height: 22
                        sourceComponent: drawer.iconComponent || plainIcon
                        onLoaded: item.source = Qt.binding(function() { return row.modelData.icon })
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

            Repeater {
                model: drawer.windows
                delegate: Rectangle {
                    id: hiddenRow
                    required property var modelData
                    width: column.width
                    height: drawer.rowHeight
                    radius: 4
                    color: !hiddenPointer.containsMouse ? "transparent" : drawer.theme ? drawer.theme.rowHover : "#ffffff14"

                    Loader {
                        x: 8
                        anchors.verticalCenter: parent.verticalCenter
                        width: 22
                        height: 22
                        sourceComponent: drawer.iconComponent || plainIcon
                        onLoaded: item.source = Qt.binding(function() { return hiddenRow.modelData.icon })
                    }

                    Text {
                        anchors.left: parent.left
                        anchors.leftMargin: 38
                        anchors.right: showButton.left
                        anchors.rightMargin: 8
                        anchors.verticalCenter: parent.verticalCenter
                        text: hiddenRow.modelData.name
                        color: drawer.theme ? drawer.theme.text : "#ececf0"
                        font: drawer.theme ? drawer.theme.text13 : Qt.font({ pixelSize: 13 })
                        elide: Text.ElideRight
                    }

                    Text {
                        id: showButton
                        anchors.right: parent.right
                        anchors.rightMargin: 8
                        anchors.verticalCenter: parent.verticalCenter
                        text: "Show"
                        color: drawer.theme ? drawer.theme.accent : "#8cb4ff"
                        font: drawer.theme ? drawer.theme.text13 : Qt.font({ pixelSize: 13 })
                        MouseArea {
                            anchors.fill: parent
                            onClicked: drawer.windowShown(hiddenRow.modelData.id)
                        }
                    }

                    MouseArea {
                        id: hiddenPointer
                        anchors.fill: parent
                        anchors.rightMargin: showButton.width + 16
                        hoverEnabled: true
                        onClicked: drawer.windowChosen(hiddenRow.modelData.id)
                    }
                }
            }
        }
    }

    Component {
        id: plainIcon
        // The M3.2 shell's icon.
        Kirigami.Icon {}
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
