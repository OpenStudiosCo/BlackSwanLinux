import QtQuick
import "../../platform/kde/theme"

Rectangle {
    id: menu

    property var look: null
    property var actions: []
    signal chosen(string id)
    signal dismissed()

    width: 196
    height: Math.max(8, column.height + 8)
    radius: look && look.swan ? 0 : look ? look.radius : 6
    color: look && look.swan ? "transparent" : look ? look.panel : Theme.surface
    border.width: look && look.swan ? 0 : look ? look.border : 1
    border.color: look ? look.line : Theme.separator
    SwanSurface {
        anchors.fill: parent
        visible: !!(menu.look && menu.look.swan)
        silhouette: true
        fill: menu.look ? menu.look.panel : Theme.surface
        stroke: menu.look ? menu.look.edge : Theme.separator
        strokeWidth: 1
    }
    visible: false
    z: 8

    Column {
        id: column
        x: 4
        y: 4
        width: parent.width - 8
        Repeater {
            model: menu.actions
            Rectangle {
                required property var modelData
                width: parent.width
                height: 28
                radius: Math.max(0, (menu.look ? menu.look.radius : 6) - 4)
                color: pointer.containsMouse ? Theme.rowHover : "transparent"
                Text {
                    anchors.verticalCenter: parent.verticalCenter
                    x: 8
                    text: modelData.label
                    color: Theme.text
                    font: Theme.text11
                }
                MouseArea {
                    id: pointer
                    anchors.fill: parent
                    hoverEnabled: true
                    onClicked: {
                        menu.chosen(modelData.id)
                        menu.dismissed()
                    }
                }
            }
        }
    }

    Keys.onEscapePressed: menu.dismissed()
}
