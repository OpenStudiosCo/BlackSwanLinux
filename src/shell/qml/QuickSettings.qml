import QtQuick
import QtQuick.Controls
import "../../platform/kde/theme"

// Compact quick settings opened from the tray.
Rectangle {
    id: panel

    required property var session
    property var look: null
    signal dismissed()
    signal configureRequested()

    readonly property var audio: session.audio
    readonly property var network: session.network
    readonly property var power: session.power
    readonly property int rowHeight: Math.max(32, Theme.size(32))

    implicitWidth: Math.min(Screen.width - 24, Math.max(320, Theme.size(320)))
    implicitHeight: Math.min(limit > 0 ? limit : 420, column.implicitHeight + 16)
    width: implicitWidth
    height: implicitHeight
    property real limit: 0
    radius: look && look.swan ? 0 : look ? look.radius : 6
    color: look && look.swan ? "transparent" : look ? look.panel : Theme.surface
    border.width: look && look.swan ? 0 : look ? look.border : 1
    border.color: look ? look.line : Theme.separator
    SwanSurface {
        anchors.fill: parent
        visible: !!(panel.look && panel.look.swan)
        silhouette: true
        fill: panel.look ? panel.look.panel : Theme.surface
        stroke: panel.look ? panel.look.edge : Theme.separator
        strokeWidth: 1
        z: -1
    }
    clip: true
    focus: true

    function state() {
        var at = panel.mapToItem(null, 0, 0)
        return {
            open: panel.visible,
            rect: [at.x, at.y, panel.width, panel.height],
            volume: audio ? audio.volume : 0,
            muted: audio ? audio.muted : false,
            audioAvailable: audio ? audio.available : false,
            networkAvailable: network ? network.available : false,
            powerPresent: power ? power.present : false
        }
    }

    Keys.onPressed: function(event) {
        if (event.key === Qt.Key_Escape) {
            panel.dismissed()
            event.accepted = true
        }
    }

    Flickable {
        anchors.fill: parent
        anchors.margins: 8
        contentWidth: width
        contentHeight: column.height
        boundsBehavior: Flickable.StopAtBounds
        clip: true

        Column {
            id: column
            width: parent.width
            spacing: 8

            Text {
                text: "Quick settings"
                color: Theme.text
                font: Theme.text13
            }

            Text {
                visible: !audio || !audio.available
                text: "Audio is unavailable."
                color: Theme.textMuted
                font: Theme.text11
            }

            Column {
                width: parent.width
                spacing: 4
                visible: audio && audio.available
                Text {
                    text: audio && audio.deviceName ? audio.deviceName : "Output"
                    color: Theme.text
                    font: Theme.text11
                }
                Row {
                    width: parent.width
                    spacing: 8
                    Rectangle {
                        width: 32
                        height: 32
                        radius: 4
                        color: mutePointer.containsMouse ? Theme.controlHover : Theme.control
                        ThemeIcon {
                            anchors.centerIn: parent
                            width: 16
                            height: 16
                            control: audio && audio.muted ? "audio-volume-muted" : "audio-volume-high"
                        }
                        MouseArea {
                            id: mutePointer
                            anchors.fill: parent
                            hoverEnabled: true
                            onClicked: if (audio) audio.setMuted(!audio.muted)
                        }
                    }
                    Slider {
                        id: volumeSlider
                        width: parent.width - 40
                        from: 0
                        to: 1
                        value: audio ? audio.volume : 0
                        enabled: audio && audio.available
                        onMoved: if (audio) audio.setVolume(value)
                    }
                }
                ThemeComboBox {
                    width: parent.width
                    visible: audio && audio.devices.length > 1
                    model: audio ? audio.devices : []
                    textRole: "name"
                    currentIndex: {
                        if (!audio) return -1
                        for (var i = 0; i < audio.devices.length; i++)
                            if (audio.devices[i].id === audio.deviceId) return i
                        return 0
                    }
                    onActivated: if (audio && audio.devices[index]) audio.setDevice(audio.devices[index].id)
                }
            }

            Column {
                width: parent.width
                spacing: 4
                Text {
                    text: !network || !network.available ? "Network unavailable"
                          : network.connected ? (network.name || "Connected") : "Disconnected"
                    color: Theme.text
                    font: Theme.text11
                }
                Text {
                    visible: network && network.available
                    text: network ? ((network.kind || "network") + (network.strength >= 0 ? " · " + network.strength + "%" : "")) : ""
                    color: Theme.textMuted
                    font: Theme.text10
                }
                Repeater {
                    model: network && network.available ? network.networks : []
                    Text {
                        required property var modelData
                        text: modelData.name + (modelData.strength >= 0 ? " · " + modelData.strength + "%" : "")
                        color: Theme.textMuted
                        font: Theme.text10
                    }
                }
                Rectangle {
                    visible: network && network.available
                    width: 120
                    height: 28
                    radius: 4
                    color: scanPointer.containsMouse ? Theme.controlHover : Theme.control
                    Text {
                        anchors.centerIn: parent
                        text: "Find networks"
                        color: Theme.controlText
                        font: Theme.text10
                    }
                    MouseArea {
                        id: scanPointer
                        anchors.fill: parent
                        hoverEnabled: true
                        onClicked: if (network) network.requestScan()
                    }
                }
            }

            Column {
                width: parent.width
                spacing: 2
                visible: power && power.present
                Text {
                    text: power ? (power.percentage + "% · " + (power.charging ? "Charging" : "On battery")) : ""
                    color: power && power.low ? Theme.warning : Theme.text
                    font: Theme.text11
                }
                Text {
                    visible: power && power.remainingSeconds > 0
                    text: power ? (Math.round(power.remainingSeconds / 60) + " min remaining") : ""
                    color: Theme.textMuted
                    font: Theme.text10
                }
                Repeater {
                    model: power && power.devices.length > 1 ? power.devices : []
                    Text {
                        required property var modelData
                        text: (modelData.name || "Battery") + " · " + modelData.percentage + "%"
                        color: Theme.textMuted
                        font: Theme.text10
                    }
                }
            }

            Flow {
                width: parent.width
                spacing: 6
                Repeater {
                    model: [
                        { text: "Sound", module: "kcm_pulseaudio" },
                        { text: "Network", module: "kcm_networkmanagement" },
                        { text: "Power", module: "kcm_powerdevilprofilesconfig" },
                        { text: "Taskbar", module: "" }
                    ]
                    Rectangle {
                        required property var modelData
                        width: 88
                        height: 28
                        radius: 4
                        color: shortcut.containsMouse ? Theme.controlHover : Theme.control
                        Text {
                            anchors.centerIn: parent
                            text: modelData.text
                            color: Theme.controlText
                            font: Theme.text10
                        }
                        MouseArea {
                            id: shortcut
                            anchors.fill: parent
                            hoverEnabled: true
                            onClicked: {
                                if (modelData.module === "") panel.configureRequested()
                                else session.openSettings(modelData.module)
                            }
                        }
                    }
                }
            }
        }
    }

    Component.onCompleted: if (audio && audio.available) volumeSlider.forceActiveFocus()
}
