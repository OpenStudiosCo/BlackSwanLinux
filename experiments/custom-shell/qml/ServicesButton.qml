import QtQuick

// Persistent taskbar control that opens the Services drawer.
Rectangle {
    id: button

    property bool open: false
    signal toggled()

    width: 48
    height: 48
    radius: 6
    color: open || pointer.containsMouse ? "#2a2a30" : "#1a1a1e"
    border.width: 1
    border.color: open ? "#5a5a64" : "#2c2c32"

    Column {
        anchors.centerIn: parent
        spacing: 5
        Repeater {
            model: 3
            Rectangle {
                width: 18
                height: 2
                radius: 1
                color: "#e6e6ea"
            }
        }
    }

    MouseArea {
        id: pointer
        anchors.fill: parent
        hoverEnabled: true
        onClicked: button.toggled()
    }
}
