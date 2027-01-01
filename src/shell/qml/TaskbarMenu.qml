import QtQuick
import "../../platform/kde/theme"

// Context menu for taskbar arrangement, size and presentation.
Rectangle {
    id: menu

    property var look: null
    property var config: null
    signal dismissed()

    readonly property var compositionItems: [
        { id: "compact", label: "Compact" },
        { id: "full-width", label: "Full Width" },
        { id: "floating-islands", label: "Floating Islands" }
    ]
    readonly property var heightItems: [
        { id: 80, label: "Small (80 px)" },
        { id: 104, label: "Medium (104 px)" },
        { id: 136, label: "Large (136 px)" },
        { id: 168, label: "Spacious (168 px)" }
    ]
    readonly property var layoutItems: [
        { id: "flat", label: "Flat" },
        { id: "stacked", label: "Stacked" },
        { id: "angled", label: "Angled" }
    ]

    width: 220
    property real limit: 0
    implicitHeight: column.height + 8
    height: Math.max(8, Math.min(implicitHeight, limit > 0 ? limit : implicitHeight))
    clip: implicitHeight > height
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

    function applyHeight(value) {
        if (config)
            config.taskbarHeight = value
        menu.dismissed()
    }

    Flickable {
        id: flick
        anchors.fill: parent
        anchors.margins: 4
        clip: true
        contentWidth: width
        contentHeight: column.height
        boundsBehavior: Flickable.StopAtBounds
        Column {
            id: column
            width: flick.width
            spacing: 1

            Text { width: parent.width; height: 22; leftPadding: 8; text: "Arrangement"; color: Theme.textMuted; font: Theme.text10; verticalAlignment: Text.AlignVCenter }
            Repeater {
                model: menu.compositionItems
                Rectangle {
                    required property var modelData
                    width: parent.width
                    height: 28
                    radius: 3
                    color: pointer.containsMouse ? Theme.rowHover : "transparent"
                    Text {
                        anchors.verticalCenter: parent.verticalCenter
                        x: 8
                        text: (menu.config && menu.config.taskbarComposition === modelData.id ? "✓  " : "    ") + modelData.label
                        color: Theme.text
                        font: Theme.text11
                    }
                    MouseArea {
                        id: pointer
                        anchors.fill: parent
                        hoverEnabled: true
                        onClicked: {
                            if (menu.config)
                                menu.config.taskbarComposition = modelData.id
                            menu.dismissed()
                        }
                    }
                }
            }

            Text { width: parent.width; height: 22; leftPadding: 8; text: "Size"; color: Theme.textMuted; font: Theme.text10; verticalAlignment: Text.AlignVCenter }
            Repeater {
                model: menu.heightItems
                Rectangle {
                    required property var modelData
                    width: parent.width
                    height: 28
                    radius: 3
                    color: sizePointer.containsMouse ? Theme.rowHover : "transparent"
                    Text {
                        anchors.verticalCenter: parent.verticalCenter
                        x: 8
                        text: (menu.config && menu.config.taskbarHeight === modelData.id ? "✓  " : "    ") + modelData.label
                        color: Theme.text
                        font: Theme.text11
                    }
                    MouseArea {
                        id: sizePointer
                        anchors.fill: parent
                        hoverEnabled: true
                        onClicked: menu.applyHeight(modelData.id)
                    }
                }
            }

            Text { width: parent.width; height: 22; leftPadding: 8; text: "Presentation"; color: Theme.textMuted; font: Theme.text10; verticalAlignment: Text.AlignVCenter }
            Repeater {
                model: menu.layoutItems
                Rectangle {
                    required property var modelData
                    width: parent.width
                    height: 28
                    radius: 3
                    color: layoutPointer.containsMouse ? Theme.rowHover : "transparent"
                    Text {
                        anchors.verticalCenter: parent.verticalCenter
                        x: 8
                        text: (menu.config && menu.config.taskbarLayout === modelData.id ? "✓  " : "    ") + modelData.label
                        color: Theme.text
                        font: Theme.text11
                    }
                    MouseArea {
                        id: layoutPointer
                        anchors.fill: parent
                        hoverEnabled: true
                        onClicked: {
                            if (menu.config)
                                menu.config.taskbarLayout = modelData.id
                            menu.dismissed()
                        }
                    }
                }
            }

            Rectangle {
                width: parent.width
                height: 28
                radius: 3
                color: settingsPointer.containsMouse ? Theme.rowHover : "transparent"
                Text {
                    anchors.verticalCenter: parent.verticalCenter
                    x: 8
                    text: "Taskbar settings"
                    color: Theme.text
                    font: Theme.text11
                }
                MouseArea {
                    id: settingsPointer
                    anchors.fill: parent
                    hoverEnabled: true
                    onClicked: {
                        menu.dismissed()
                        if (menu.config)
                            menu.settingsRequested()
                    }
                }
            }
        }
    }

    signal settingsRequested()
    Keys.onEscapePressed: menu.dismissed()
}
