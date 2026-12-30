import QtQuick
import "../../platform/kde/theme"

// Compact overlay button drawn on a taskbar preview.
Rectangle {
    id: control

    required property string icon
    required property string label
    signal activated()

    width: 21
    height: 21
    radius: 3
    color: pointer.containsMouse || control.activeFocus ? Theme.control : Theme.surface
    border.width: 1
    border.color: control.activeFocus ? Theme.focusRing : Theme.separator

    ThemeIcon {
        anchors.centerIn: parent
        width: 15
        height: 15
        control: parent.icon
        color: control.icon === "dialog-close" ? Theme.failure : Theme.overlayText
    }

    MouseArea {
        id: pointer
        anchors.fill: parent
        hoverEnabled: true
        onClicked: control.activated()
    }

    Accessible.role: Accessible.Button
    Accessible.name: label
    Accessible.onPressAction: control.activated()
}
