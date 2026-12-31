import QtQuick
import "../../platform/kde/theme"

// Compact overlay button drawn on a taskbar preview.
Rectangle {
    id: control

    required property string icon
    required property string label
    signal activated()

    width: 22
    height: 22
    radius: 3
    activeFocusOnTab: visible
    Keys.onPressed: function(event) {
        if (event.key === Qt.Key_Return || event.key === Qt.Key_Space) {
            control.activated()
            event.accepted = true
        }
    }
    color: pointer.containsMouse || control.activeFocus
           ? Qt.rgba(Theme.control.r, Theme.control.g, Theme.control.b, 0.96)
           : Qt.rgba(Theme.mix(Theme.control, Theme.surface, 0.18).r,
                     Theme.mix(Theme.control, Theme.surface, 0.18).g,
                     Theme.mix(Theme.control, Theme.surface, 0.18).b, 0.92)
    border.width: 1
    border.color: control.activeFocus ? Theme.focusRing
                  : pointer.containsMouse ? Theme.mix(Theme.control, Theme.text, 0.55)
                  : Theme.mix(Theme.control, Theme.text, 0.38)

    ThemeIcon {
        anchors.centerIn: parent
        width: 14
        height: 14
        control: parent.icon
        color: control.icon === "dialog-close" ? Theme.failure : Theme.controlText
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
