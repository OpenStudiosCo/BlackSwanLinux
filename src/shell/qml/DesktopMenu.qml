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
    radius: look ? look.radius : 6
    color: look ? look.panel : Theme.surface
    border.width: look ? look.border : 1
    border.color: look ? look.line : Theme.separator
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
