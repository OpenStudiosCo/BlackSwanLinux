import QtQuick
import "../../platform/kde/theme"

// Debug controls for the presentation experiment. Loaded only with --debug.
Column {
    id: controls

    required property var controller
    readonly property int normal: 280
    readonly property int slow: 2000

    width: 112
    spacing: 4

    component Toggle: Rectangle {
        property string text
        property bool on: false
        signal clicked()
        width: 112
        height: 32
        radius: 4
        color: on ? Theme.accent : pointer.containsMouse ? Theme.controlHover : Theme.control
        border.width: 1
        border.color: on ? Theme.focusRing : Theme.separator
        Text {
            anchors.centerIn: parent
            text: parent.text
            color: parent.on ? Theme.accentText : Theme.controlText
            font: Theme.text11
        }
        MouseArea {
            id: pointer
            anchors.fill: parent
            hoverEnabled: true
            onClicked: parent.clicked()
        }
    }

    Toggle {
        text: "Default: " + controls.controller.defaultMode
        on: controls.controller.defaultMode === "reflow"
        onClicked: controls.controller.defaultMode = controls.controller.defaultMode === "reflow" ? "scale" : "reflow"
    }
    Toggle {
        text: controls.controller.animations ? "Animations on" : "Animations off"
        on: controls.controller.animations
        onClicked: controls.controller.animations = !controls.controller.animations
    }
    Toggle {
        text: controls.controller.duration >= controls.slow ? "Slow motion on" : "Slow motion off"
        on: controls.controller.duration >= controls.slow
        onClicked: controls.controller.duration = controls.controller.duration >= controls.slow ? controls.normal : controls.slow
    }
}
