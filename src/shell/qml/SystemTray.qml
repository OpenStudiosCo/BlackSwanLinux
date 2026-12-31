import QtQuick
import QtQuick.Controls
import "../../platform/kde/theme"

// Fixed tray on the right of the floating taskbar.
Item {
    id: tray

    required property var session
    property var look: null
    signal quickRequested()
    signal configRequested()
    signal itemActivated(string id)
    signal itemSecondary(string id)
    signal itemMenu(string id)

    readonly property var audio: session.audio
    readonly property var network: session.network
    readonly property var power: session.power
    readonly property var host: session.tray
    readonly property var items: host ? host.items : []
    readonly property int visibleItems: Math.min(4, items.length)
    readonly property bool batteryShown: power && power.present
    readonly property string audioIcon: !audio || !audio.available ? "audio-volume-muted"
                                        : audio.muted || audio.volume <= 0 ? "audio-volume-muted"
                                        : audio.volume < 0.34 ? "audio-volume-low"
                                        : audio.volume < 0.67 ? "audio-volume-medium" : "audio-volume-high"
    readonly property string networkIcon: !network || !network.available ? "network-offline"
                                          : !network.connected ? "network-offline"
                                          : network.kind === "ethernet" ? "network-wired"
                                          : network.strength >= 70 ? "network-wireless"
                                          : network.strength >= 40 ? "network-wireless-connected-75"
                                          : "network-wireless-connected-25"
    readonly property string batteryIcon: !power ? "battery-missing"
                                          : power.charging ? "battery-charging"
                                          : power.percentage <= 15 ? "battery-caution"
                                          : power.percentage <= 40 ? "battery-low"
                                          : power.percentage <= 70 ? "battery-good" : "battery-full"

    implicitWidth: row.implicitWidth
    implicitHeight: parent ? Math.max(72, parent.height - 8) : 116
    width: implicitWidth
    height: implicitHeight
    property string itemTip: ""
    property var itemTipTarget: null
    function showItemTip(text, target) {
        itemTip = text || ""
        itemTipTarget = target
    }
    function hideItemTip() {
        itemTip = ""
        itemTipTarget = null
    }

    function rectOf(item) {
        if (!item) return []
        var at = item.mapToItem(null, 0, 0)
        return [at.x, at.y, item.width, item.height]
    }

    function state() {
        var itemRects = []
        for (var i = 0; i < itemRepeater.count; i++) {
            var child = itemRepeater.itemAt(i)
            if (child && child.itemId)
                itemRects.push({ id: child.itemId, title: child.itemTitle, status: child.itemStatus,
                                 rect: tray.rectOf(child) })
        }
        return {
            rect: tray.rectOf(tray),
            clock: tray.rectOf(clock),
            indicators: tray.rectOf(indicators),
            settings: tray.rectOf(settingsButton),
            items: itemRects,
            overflow: host ? host.overflowCount : 0,
            time: session.timeText,
            date: session.dateText,
            tooltip: session.clockTooltip,
            battery: tray.batteryShown,
            audio: audio ? { available: audio.available, muted: audio.muted, volume: audio.volume, name: audio.deviceName } : {},
            network: network ? { available: network.available, connected: network.connected, kind: network.kind,
                                 name: network.name, strength: network.strength } : {},
            power: power ? { available: power.available, present: power.present, charging: power.charging,
                             percentage: power.percentage, low: power.low } : {}
        }
    }

    Row {
        id: row
        anchors.verticalCenter: parent.verticalCenter
        spacing: 8
        height: 48

        Rectangle {
            id: settingsButton
            width: 28
            height: 48
            radius: 4
            color: settingsPointer.containsMouse || settingsButton.activeFocus ? Theme.controlHover : "transparent"
            border.width: settingsButton.activeFocus ? 1 : 0
            border.color: Theme.focusRing
            activeFocusOnTab: true
            Accessible.role: Accessible.Button
            Accessible.name: "Taskbar settings"
            ThemeIcon {
                anchors.centerIn: parent
                width: 16
                height: 16
                control: "configure"
            }
            MouseArea {
                id: settingsPointer
                anchors.fill: parent
                hoverEnabled: true
                onClicked: tray.configRequested()
            }
            Keys.onPressed: function(event) {
                if (event.key === Qt.Key_Return || event.key === Qt.Key_Space) {
                    tray.configRequested()
                    event.accepted = true
                }
            }
        }

        Row {
            id: itemRow
            spacing: 2
            anchors.verticalCenter: parent.verticalCenter
            Repeater {
                id: itemRepeater
                model: tray.visibleItems
                Rectangle {
                    required property int index
                    readonly property var entry: tray.items[index]
                    readonly property string itemId: entry ? entry.id : ""
                    readonly property string itemTitle: entry ? entry.title : ""
                    readonly property string itemStatus: entry ? entry.status : ""
                    width: 24
                    height: 24
                    radius: 3
                    color: itemPointer.containsMouse || activeFocus ? Theme.controlHover : "transparent"
                    border.width: itemStatus === "NeedsAttention" ? 1 : 0
                    border.color: Theme.warning
                    activeFocusOnTab: true
                    ThemeIcon {
                        anchors.centerIn: parent
                        width: 16
                        height: 16
                        source: parent.entry && parent.entry.icon ? parent.entry.icon : "application-x-executable"
                    }
                    MouseArea {
                        id: itemPointer
                        anchors.fill: parent
                        hoverEnabled: true
                        acceptedButtons: Qt.LeftButton | Qt.RightButton | Qt.MiddleButton
                        onClicked: function(mouse) {
                            if (mouse.button === Qt.RightButton) tray.itemMenu(parent.itemId)
                            else if (mouse.button === Qt.MiddleButton) tray.itemSecondary(parent.itemId)
                            else tray.itemActivated(parent.itemId)
                        }
                    }
                    HoverHandler {
                        onHoveredChanged: {
                            if (hovered) tray.showItemTip(parent.entry && parent.entry.tooltip ? parent.entry.tooltip : parent.itemTitle, parent)
                            else tray.hideItemTip()
                        }
                    }
                    Keys.onPressed: function(event) {
                        if (event.key === Qt.Key_Return || event.key === Qt.Key_Space) {
                            tray.itemActivated(itemId)
                            event.accepted = true
                        } else if (event.key === Qt.Key_Menu) {
                            tray.itemMenu(itemId)
                            event.accepted = true
                        }
                    }
                }
            }
            Rectangle {
                visible: tray.host && tray.host.overflowCount > 0
                width: visible ? 24 : 0
                height: 24
                radius: 3
                color: Theme.control
                Text {
                    anchors.centerIn: parent
                    text: "+" + tray.host.overflowCount
                    color: Theme.controlText
                    font: Theme.text10
                }
                MouseArea {
                    anchors.fill: parent
                    onClicked: tray.quickRequested()
                }
            }
        }

        Rectangle {
            id: indicators
            width: 40
            height: 48
            radius: 4
            color: indicatorPointer.containsMouse || indicators.activeFocus ? Theme.controlHover : "transparent"
            border.width: indicators.activeFocus ? 1 : 0
            border.color: Theme.focusRing
            activeFocusOnTab: true
            Accessible.role: Accessible.Button
            Accessible.name: "Network, volume and battery"
            Grid {
                anchors.centerIn: parent
                columns: 2
                spacing: 2
                ThemeIcon { width: 16; height: 16; control: tray.networkIcon; opacity: tray.network && tray.network.available ? 1 : 0.45 }
                ThemeIcon { width: 16; height: 16; control: tray.audioIcon; opacity: tray.audio && tray.audio.available ? 1 : 0.45 }
                ThemeIcon { width: 16; height: 16; control: tray.batteryIcon; visible: tray.batteryShown }
                ThemeIcon { width: 16; height: 16; control: "go-down"; opacity: 0.8 }
            }
            MouseArea {
                id: indicatorPointer
                anchors.fill: parent
                hoverEnabled: true
                onClicked: tray.quickRequested()
            }
            Keys.onPressed: function(event) {
                if (event.key === Qt.Key_Return || event.key === Qt.Key_Space) {
                    tray.quickRequested()
                    event.accepted = true
                }
            }
        }

        Rectangle {
            id: clock
            width: Math.max(64, clockColumn.implicitWidth + 10)
            height: 48
            radius: tray.look && tray.look.treatment === "classic" ? 0 : 4
            color: clockPointer.containsMouse || clock.activeFocus ? Theme.controlHover : "transparent"
            border.width: clock.activeFocus ? 1 : 0
            border.color: Theme.focusRing
            activeFocusOnTab: true
            Accessible.role: Accessible.Button
            Accessible.name: session.clockTooltip
            Column {
                id: clockColumn
                anchors.centerIn: parent
                spacing: 0
                Text {
                    anchors.horizontalCenter: parent.horizontalCenter
                    text: session.timeText
                    color: Theme.text
                    font: tray.look && tray.look.swan ? Theme.monoFont : Theme.text13
                }
                Text {
                    anchors.horizontalCenter: parent.horizontalCenter
                    text: session.dateText
                    color: Theme.textMuted
                    font: tray.look && tray.look.swan ? Theme.monoSmall : Theme.text10
                }
            }
            MouseArea {
                id: clockPointer
                anchors.fill: parent
                hoverEnabled: true
                onClicked: tray.quickRequested()
            }
            Keys.onPressed: function(event) {
                if (event.key === Qt.Key_Return || event.key === Qt.Key_Space) {
                    tray.quickRequested()
                    event.accepted = true
                }
            }
        }
    }

    Rectangle {
        id: itemTipLabel
        visible: tray.itemTip !== "" && tray.itemTipTarget
        enabled: false
        z: 20
        readonly property point at: tray.itemTipTarget ? tray.itemTipTarget.mapToItem(tray, 0, 0) : Qt.point(0, 0)
        width: itemTipText.implicitWidth + 12
        height: itemTipText.implicitHeight + 8
        x: Math.max(0, Math.min(tray.width - width, at.x + (tray.itemTipTarget ? tray.itemTipTarget.width / 2 : 0) - width / 2))
        y: Math.max(0, at.y - height - 4)
        radius: 4
        color: Theme.surface
        border.width: 1
        border.color: Theme.separator
        Text {
            id: itemTipText
            anchors.centerIn: parent
            text: tray.itemTip
            color: Theme.text
            font: Theme.text10
        }
    }

    // The closed taskbar window is only 136 px tall, so a Qt ToolTip popup lands
    // on the clock and eats the click. Draw a mouse-transparent label instead.
    Rectangle {
        id: clockTip
        visible: clockPointer.containsMouse
        enabled: false
        z: 20
        readonly property point clockAt: clock.mapToItem(tray, 0, 0)
        width: clockTipText.implicitWidth + 12
        height: clockTipText.implicitHeight + 8
        x: Math.max(0, Math.min(tray.width - width, clockAt.x + clock.width - width))
        y: clockAt.y - height - 4
        radius: 4
        color: Theme.surface
        border.width: 1
        border.color: Theme.separator
        Text {
            id: clockTipText
            anchors.centerIn: parent
            text: session.clockTooltip
            color: Theme.text
            font: Theme.text10
        }
    }
}
