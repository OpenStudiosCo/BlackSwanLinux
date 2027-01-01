import QtQuick
import "../../platform/kde/theme"

// Persistent taskbar control that opens the Services manager.
Rectangle {
    id: button

    property bool open: false
    property var theme: null
    property var look: null
    property int iconSize: 18
    property bool showLabel: false
    signal toggled()

    width: 48
    height: 48
    radius: look && look.swan ? 0 : 6
    activeFocusOnTab: true
    Accessible.role: Accessible.Button
    Accessible.name: "Services"
    Keys.onPressed: function(event) {
        if (event.key === Qt.Key_Return || event.key === Qt.Key_Space) {
            button.toggled()
            event.accepted = true
        }
    }
    color: look && look.swan ? "transparent"
           : theme ? (open || pointer.containsMouse ? theme.controlHover : theme.control)
           : open || pointer.containsMouse ? "#2a2a30" : "#1a1a1e"
    border.width: look && look.swan ? 0 : 1
    border.color: theme ? (open ? theme.focusRing : theme.separator) : open ? "#5a5a64" : "#2c2c32"

    SwanSurface {
        anchors.fill: parent
        visible: !!(look && look.swan)
        radiusTopLeft: 5
        radiusTopRight: 15
        radiusBottomRight: 5
        radiusBottomLeft: 5
        fill: theme ? (open || pointer.containsMouse ? theme.rowHover : look.rail) : "#191e21"
        stroke: button.activeFocus && theme ? theme.focusRing
                : open && theme ? theme.accent
                : pointer.containsMouse && theme ? theme.separator
                : "transparent"
        strokeWidth: button.activeFocus || open || pointer.containsMouse ? 2 : 0
    }

    Column {
        anchors.centerIn: parent
        spacing: Math.max(4, Math.round(button.iconSize * 0.22))
        Repeater {
            model: 3
            Rectangle {
                width: button.iconSize
                height: Math.max(2, Math.round(button.iconSize / 9))
                radius: 1
                color: button.theme ? button.theme.controlText : "#e6e6ea"
            }
        }
        Text {
            visible: button.showLabel
            anchors.horizontalCenter: parent.horizontalCenter
            text: "Services"
            color: button.theme ? button.theme.text : "#e6e6ea"
            font: Theme.text10
        }
    }

    MouseArea {
        id: pointer
        anchors.fill: parent
        hoverEnabled: true
        onClicked: button.toggled()
    }
}
