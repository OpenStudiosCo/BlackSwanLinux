import QtQuick
import QtQuick.Controls
import "../../platform/kde/theme"

// System region: tray items, status, clock, date and settings.
Item {
    id: tray

    required property var session
    property var look: null
    property int clockPx: 18
    property int datePx: 11
    property int iconPx: 20
    property int hitPx: 28
    property int clockMinWidth: 72
    property bool twoRow: false
    property bool vertical: false
    property real maxWidth: 0
    readonly property real clockCeiling: {
        if (maxWidth <= 0)
            return 10000
        if (twoRow)
            return Math.max(clockMinWidth, maxWidth)
        var used = settingsButton.width + itemRow.width + indicators.width + row.spacing * 3
        return Math.max(clockMinWidth, maxWidth - used)
    }
    readonly property real naturalClock: Math.max(clockMinWidth, timeLabel.implicitWidth + 12,
                                                  dateLabel.implicitWidth + 12)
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

    implicitWidth: {
        if (vertical)
            return Math.max(hitPx + 8, clockMinWidth)
        var natural = twoRow ? Math.max(stackedClockHost.width, statusRow.implicitWidth)
                             : row.implicitWidth
        return maxWidth > 0 ? Math.min(natural, maxWidth) : natural
    }
    implicitHeight: vertical ? verticalColumn.implicitHeight + 8
                    : Math.max(hitPx, clockPx + datePx + 8)
    width: implicitWidth
    height: implicitHeight
    clip: maxWidth > 0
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
        var repeater = tray.twoRow ? stackedItems : itemRepeater
        for (var i = 0; i < repeater.count; i++) {
            var child = repeater.itemAt(i)
            if (child && child.itemId)
                itemRects.push({ id: child.itemId, title: child.itemTitle, status: child.itemStatus,
                                 rect: tray.rectOf(child) })
        }
        var clockItem = tray.twoRow ? stackedClockHost : clock
        var settingsItem = tray.twoRow ? statusRow.children[0] : settingsButton
        var indicatorsItem = tray.twoRow ? statusRow.children[statusRow.children.length - 1] : indicators
        return {
            rect: tray.rectOf(tray),
            clock: tray.rectOf(clockItem),
            indicators: tray.rectOf(indicatorsItem),
            settings: tray.rectOf(settingsItem),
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

    component TrayIconButton: Rectangle {
        id: iconButton
        property string itemId: ""
        property string itemTitle: ""
        property string itemStatus: ""
        property var entry: null
        width: tray.hitPx
        height: tray.hitPx
        radius: 4
        color: itemPointer.containsMouse || activeFocus ? Theme.controlHover : "transparent"
        border.width: itemStatus === "NeedsAttention" ? 1 : 0
        border.color: Theme.warning
        activeFocusOnTab: true
        ThemeIcon {
            anchors.centerIn: parent
            width: tray.iconPx
            height: tray.iconPx
            source: iconButton.entry && iconButton.entry.icon ? iconButton.entry.icon : "application-x-executable"
        }
        MouseArea {
            id: itemPointer
            anchors.fill: parent
            hoverEnabled: true
            acceptedButtons: Qt.LeftButton | Qt.RightButton | Qt.MiddleButton
            onClicked: function(mouse) {
                if (mouse.button === Qt.RightButton)
                    tray.itemMenu(iconButton.itemId)
                else if (mouse.button === Qt.MiddleButton)
                    tray.itemSecondary(iconButton.itemId)
                else
                    tray.itemActivated(iconButton.itemId)
            }
        }
        HoverHandler {
            onHoveredChanged: {
                if (hovered) tray.showItemTip(iconButton.entry && iconButton.entry.tooltip ? iconButton.entry.tooltip : iconButton.itemTitle, iconButton)
                else tray.hideItemTip()
            }
        }
        Keys.onPressed: function(event) {
            if (event.key === Qt.Key_Return || event.key === Qt.Key_Space) {
                tray.itemActivated(iconButton.itemId)
                event.accepted = true
            } else if (event.key === Qt.Key_Menu) {
                tray.itemMenu(iconButton.itemId)
                event.accepted = true
            }
        }
    }

    Row {
        id: row
        visible: !tray.twoRow && !tray.vertical
        anchors.verticalCenter: parent.verticalCenter
        spacing: 6
        height: parent.height

        Rectangle {
            id: settingsButton
            width: tray.hitPx
            height: parent.height
            radius: 4
            color: settingsPointer.containsMouse || settingsButton.activeFocus ? Theme.controlHover : "transparent"
            border.width: settingsButton.activeFocus ? 1 : 0
            border.color: Theme.focusRing
            activeFocusOnTab: true
            Accessible.role: Accessible.Button
            Accessible.name: "Taskbar settings"
            ThemeIcon {
                anchors.centerIn: parent
                width: tray.iconPx
                height: tray.iconPx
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
                model: tray.twoRow ? 0 : tray.visibleItems
                TrayIconButton {
                    required property int index
                    entry: tray.items[index]
                    itemId: entry ? entry.id : ""
                    itemTitle: entry ? entry.title : ""
                    itemStatus: entry ? entry.status : ""
                }
            }
            Rectangle {
                visible: tray.host && tray.host.overflowCount > 0 && !tray.twoRow
                width: visible ? tray.hitPx : 0
                height: tray.hitPx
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
            width: Math.max(tray.hitPx + 8, tray.iconPx * 2 + 10)
            height: parent.height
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
                ThemeIcon { width: tray.iconPx; height: tray.iconPx; control: tray.networkIcon; opacity: tray.network && tray.network.available ? 1 : 0.45 }
                ThemeIcon { width: tray.iconPx; height: tray.iconPx; control: tray.audioIcon; opacity: tray.audio && tray.audio.available ? 1 : 0.45 }
                ThemeIcon { width: tray.iconPx; height: tray.iconPx; control: tray.batteryIcon; visible: tray.batteryShown }
                ThemeIcon { width: tray.iconPx; height: tray.iconPx; control: "go-down"; opacity: 0.8 }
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
            width: Math.max(tray.clockMinWidth, Math.min(tray.naturalClock, tray.clockCeiling))
            height: parent.height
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
                    id: timeLabel
                    width: clock.width - 12
                    anchors.horizontalCenter: parent.horizontalCenter
                    horizontalAlignment: Text.AlignHCenter
                    elide: Text.ElideRight
                    text: session.timeText
                    color: Theme.text
                    font: Qt.font({ family: tray.look && tray.look.swan ? Theme.monoFamily : Theme.uiFamily,
                                    pixelSize: Theme.size(tray.clockPx) })
                }
                Text {
                    id: dateLabel
                    anchors.horizontalCenter: parent.horizontalCenter
                    text: session.dateText
                    color: Theme.textMuted
                    font: Qt.font({ family: tray.look && tray.look.swan ? Theme.monoFamily : Theme.uiFamily,
                                    pixelSize: Theme.size(tray.datePx) })
                    elide: Text.ElideRight
                    width: clock.width - 12
                    horizontalAlignment: Text.AlignHCenter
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

    Column {
        id: stacked
        visible: tray.twoRow && !tray.vertical
        anchors.verticalCenter: parent.verticalCenter
        anchors.horizontalCenter: parent.horizontalCenter
        spacing: 2

        Row {
            id: statusRow
            spacing: 4
            anchors.horizontalCenter: parent.horizontalCenter
            Rectangle {
                width: tray.hitPx
                height: tray.hitPx
                radius: 4
                color: stackedSettingsPointer.containsMouse ? Theme.controlHover : "transparent"
                ThemeIcon {
                    anchors.centerIn: parent
                    width: tray.iconPx
                    height: tray.iconPx
                    control: "configure"
                }
                MouseArea {
                    id: stackedSettingsPointer
                    anchors.fill: parent
                    hoverEnabled: true
                    onClicked: tray.configRequested()
                }
            }
            Repeater {
                id: stackedItems
                model: tray.twoRow ? tray.visibleItems : 0
                TrayIconButton {
                    required property int index
                    entry: tray.items[index]
                    itemId: entry ? entry.id : ""
                    itemTitle: entry ? entry.title : ""
                    itemStatus: entry ? entry.status : ""
                }
            }
            Rectangle {
                visible: tray.host && tray.host.overflowCount > 0 && tray.twoRow
                width: visible ? tray.hitPx : 0
                height: tray.hitPx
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
            Rectangle {
                width: Math.max(tray.hitPx + 8, tray.iconPx * 2 + 10)
                height: tray.hitPx
                radius: 4
                color: stackedIndicatorPointer.containsMouse ? Theme.controlHover : "transparent"
                Grid {
                    anchors.centerIn: parent
                    columns: 2
                    spacing: 2
                    ThemeIcon { width: tray.iconPx; height: tray.iconPx; control: tray.networkIcon; opacity: tray.network && tray.network.available ? 1 : 0.45 }
                    ThemeIcon { width: tray.iconPx; height: tray.iconPx; control: tray.audioIcon; opacity: tray.audio && tray.audio.available ? 1 : 0.45 }
                    ThemeIcon { width: tray.iconPx; height: tray.iconPx; control: tray.batteryIcon; visible: tray.batteryShown }
                    ThemeIcon { width: tray.iconPx; height: tray.iconPx; control: "go-down"; opacity: 0.8 }
                }
                MouseArea {
                    id: stackedIndicatorPointer
                    anchors.fill: parent
                    hoverEnabled: true
                    onClicked: tray.quickRequested()
                }
            }
        }

        Rectangle {
            id: stackedClockHost
            width: Math.max(tray.clockMinWidth, Math.min(tray.naturalClock, tray.clockCeiling))
            height: tray.clockPx + tray.datePx + 6
            anchors.horizontalCenter: parent.horizontalCenter
            radius: 4
            color: stackedClockPointer.containsMouse ? Theme.controlHover : "transparent"
            Column {
                id: stackedClock
                anchors.centerIn: parent
                Text {
                    width: stackedClockHost.width - 12
                    anchors.horizontalCenter: parent.horizontalCenter
                    horizontalAlignment: Text.AlignHCenter
                    elide: Text.ElideRight
                    text: session.timeText
                    color: Theme.text
                    font: Qt.font({ family: tray.look && tray.look.swan ? Theme.monoFamily : Theme.uiFamily,
                                    pixelSize: Theme.size(tray.clockPx) })
                }
                Text {
                    width: stackedClockHost.width - 12
                    anchors.horizontalCenter: parent.horizontalCenter
                    horizontalAlignment: Text.AlignHCenter
                    elide: Text.ElideRight
                    text: session.dateText
                    color: Theme.textMuted
                    font: Qt.font({ family: tray.look && tray.look.swan ? Theme.monoFamily : Theme.uiFamily,
                                    pixelSize: Theme.size(tray.datePx) })
                }
            }
            MouseArea {
                id: stackedClockPointer
                anchors.fill: parent
                hoverEnabled: true
                onClicked: tray.quickRequested()
            }
        }
    }

    Column {
        id: verticalColumn
        visible: tray.vertical
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.top: parent.top
        anchors.topMargin: 4
        spacing: 4
        width: Math.max(tray.clockMinWidth, tray.hitPx * 2 + 8)

        Rectangle {
            width: Math.min(parent.width - 4, Math.max(tray.hitPx + 8, tray.clockMinWidth * 0.7))
            height: tray.clockPx + tray.datePx + 8
            anchors.horizontalCenter: parent.horizontalCenter
            radius: 4
            color: verticalClockPointer.containsMouse ? Theme.controlHover : "transparent"
            Column {
                anchors.centerIn: parent
                Text {
                    width: parent.parent.width - 8
                    horizontalAlignment: Text.AlignHCenter
                    elide: Text.ElideRight
                    text: session.timeText
                    color: Theme.neon ? Theme.illumination : Theme.text
                    font: Qt.font({ family: tray.look && tray.look.swan ? Theme.monoFamily : Theme.uiFamily,
                                    pixelSize: Theme.size(Math.max(12, tray.clockPx - 4)) })
                }
                Text {
                    width: parent.parent.width - 8
                    horizontalAlignment: Text.AlignHCenter
                    elide: Text.ElideRight
                    text: session.dateText
                    color: Theme.textMuted
                    font: Qt.font({ family: tray.look && tray.look.swan ? Theme.monoFamily : Theme.uiFamily,
                                    pixelSize: Theme.size(Math.max(9, tray.datePx - 1)) })
                }
            }
            MouseArea {
                id: verticalClockPointer
                anchors.fill: parent
                hoverEnabled: true
                onClicked: tray.quickRequested()
            }
        }
        Flow {
            width: parent.width
            spacing: 2
            Repeater {
                model: tray.vertical ? tray.visibleItems : 0
                TrayIconButton {
                    required property int index
                    entry: tray.items[index]
                    itemId: entry ? entry.id : ""
                    itemTitle: entry ? entry.title : ""
                    itemStatus: entry ? entry.status : ""
                }
            }
        }
        Rectangle {
            width: tray.hitPx
            height: tray.hitPx
            anchors.horizontalCenter: parent.horizontalCenter
            radius: 4
            color: verticalSettingsPointer.containsMouse ? Theme.controlHover : "transparent"
            ThemeIcon {
                anchors.centerIn: parent
                width: tray.iconPx
                height: tray.iconPx
                control: "configure"
            }
            MouseArea {
                id: verticalSettingsPointer
                anchors.fill: parent
                hoverEnabled: true
                onClicked: tray.configRequested()
            }
        }
        Rectangle {
            width: Math.max(tray.hitPx + 8, tray.iconPx * 2 + 10)
            height: tray.hitPx
            anchors.horizontalCenter: parent.horizontalCenter
            radius: 4
            color: verticalIndicatorPointer.containsMouse ? Theme.controlHover : "transparent"
            Grid {
                anchors.centerIn: parent
                columns: 2
                spacing: 2
                ThemeIcon { width: tray.iconPx; height: tray.iconPx; control: tray.networkIcon; opacity: tray.network && tray.network.available ? 1 : 0.45 }
                ThemeIcon { width: tray.iconPx; height: tray.iconPx; control: tray.audioIcon; opacity: tray.audio && tray.audio.available ? 1 : 0.45 }
                ThemeIcon { width: tray.iconPx; height: tray.iconPx; control: tray.batteryIcon; visible: tray.batteryShown }
                ThemeIcon { width: tray.iconPx; height: tray.iconPx; control: "go-down"; opacity: 0.8 }
            }
            MouseArea {
                id: verticalIndicatorPointer
                anchors.fill: parent
                hoverEnabled: true
                onClicked: tray.quickRequested()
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

    Rectangle {
        id: clockTip
        visible: (clockPointer.containsMouse || stackedClockPointer.containsMouse)
        enabled: false
        z: 20
        readonly property point clockAt: (tray.twoRow ? stackedClockHost : clock).mapToItem(tray, 0, 0)
        width: clockTipText.implicitWidth + 12
        height: clockTipText.implicitHeight + 8
        x: Math.max(0, Math.min(tray.width - width, clockAt.x + (tray.twoRow ? stackedClockHost.width : clock.width) - width))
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
