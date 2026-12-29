import QtQuick
import org.kde.kirigami as Kirigami

// Compact application list shown above the taskbar.
Rectangle {
    id: drawer

    required property var applications
    signal chosen(string id)

    readonly property int rowHeight: 36
    readonly property int pad: 8
    implicitWidth: 248
    implicitHeight: Math.min(8 + applications.length * rowHeight, 8 + 9 * rowHeight)
    width: implicitWidth
    height: implicitHeight
    radius: 6
    color: "#16161a"
    border.width: 1
    border.color: "#2c2c32"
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
                    color: pointer.containsMouse ? "#ffffff14" : "transparent"

                    Kirigami.Icon {
                        x: 8
                        anchors.verticalCenter: parent.verticalCenter
                        width: 22
                        height: 22
                        source: row.modelData.icon
                    }

                    Text {
                        anchors.left: parent.left
                        anchors.leftMargin: 38
                        anchors.right: parent.right
                        anchors.rightMargin: 8
                        anchors.verticalCenter: parent.verticalCenter
                        text: row.modelData.name
                        color: "#ececf0"
                        font.pixelSize: 13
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
