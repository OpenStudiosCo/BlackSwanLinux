import QtQuick
import "../../platform/kde/theme"

Rectangle {
    id: menu

    property var look: null
    property var actions: []
    signal chosen(string id)
    signal dismissed()

    width: 196
    height: Math.max(8, Math.min(column.height + 8, parent ? Math.max(32, parent.height - 16) : column.height + 8))
    clip: column.height + 8 > height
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
    focus: visible

    Flickable {
        id: flick
        anchors.fill: parent
        anchors.margins: 4
        clip: true
        contentWidth: width
        contentHeight: column.height
        boundsBehavior: Flickable.StopAtBounds
        flickableDirection: Flickable.VerticalFlick
        Column {
            id: column
            width: flick.width
            Repeater {
                model: menu.actions
                Rectangle {
                    required property var modelData
                    width: parent.width
                    height: Math.max(28, label.implicitHeight + 10)
                    radius: Math.max(0, (menu.look ? menu.look.radius : 6) - 4)
                    color: pointer.containsMouse ? Theme.rowHover : "transparent"
                    Text {
                        id: label
                        anchors.verticalCenter: parent.verticalCenter
                        x: 8
                        width: parent.width - 16
                        elide: Text.ElideRight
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
    }

    Keys.onEscapePressed: menu.dismissed()
}
