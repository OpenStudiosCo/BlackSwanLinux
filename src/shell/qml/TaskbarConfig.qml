import QtQuick
import QtQuick.Controls
import "../../platform/kde/theme"

// Taskbar presentation preferences. Suitable for later Control Panel hosting.
Rectangle {
    id: panel

    required property var config
    property var applications: []
    property var look: null
    signal dismissed()

    implicitWidth: Math.min(Screen.width - 24, Math.max(340, Theme.size(340)))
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
            defaultPresentation: config ? config.defaultPresentation : "",
            applications: config ? config.applications() : []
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
                text: "Taskbar"
                color: Theme.text
                font: Theme.text13
            }

            Text {
                text: "Preview layout"
                color: Theme.textMuted
                font: Theme.text10
            }
            ThemeComboBox {
                id: layoutBox
                width: parent.width
                model: ["Flat", "Stacked", "Angled"]
                currentIndex: {
                    var layout = config ? config.taskbarLayout : "flat"
                    return layout === "stacked" ? 1 : layout === "angled" ? 2 : 0
                }
                onActivated: if (config) config.taskbarLayout = currentText.toLowerCase()
            }

            Text {
                text: "Default presentation"
                color: Theme.textMuted
                font: Theme.text10
            }
            ThemeComboBox {
                id: defaultBox
                width: parent.width
                model: ["preview", "icon", "hidden"]
                currentIndex: Math.max(0, model.indexOf(config ? config.defaultPresentation : "preview"))
                onActivated: if (config) config.defaultPresentation = currentText
            }

            Text { text: "Height"; color: Theme.textMuted; font: Theme.text10 }
            Slider {
                width: parent.width
                from: 96
                to: 180
                stepSize: 2
                value: config ? config.taskbarHeight : 136
                onMoved: if (config) config.taskbarHeight = value
            }
            Text { text: "Surface opacity"; color: Theme.textMuted; font: Theme.text10 }
            Slider {
                width: parent.width
                from: 0.45
                to: 1
                stepSize: 0.05
                value: config ? config.taskbarOpacity : 1
                onMoved: if (config) config.taskbarOpacity = value
            }
            CheckBox {
                text: "Floating taskbar"
                checked: config ? config.taskbarFloating : true
                onToggled: if (config) config.taskbarFloating = checked
            }

            Text {
                text: "Applications"
                color: Theme.textMuted
                font: Theme.text10
            }
            Repeater {
                model: panel.applications
                Column {
                    required property string modelData
                    width: parent.width
                    spacing: 4
                    Text {
                        text: modelData
                        color: Theme.text
                        font: Theme.text11
                    }
                    ThemeComboBox {
                        width: parent.width
                        model: ["preview", "icon", "hidden"]
                        currentIndex: Math.max(0, model.indexOf(config ? config.presentation(modelData) : "preview"))
                        onActivated: if (config) config.setPresentation(modelData, currentText)
                    }
                    ThemeComboBox {
                        width: parent.width
                        model: ["default", "scale", "reflow"]
                        currentIndex: Math.max(0, model.indexOf(config ? config.preview(modelData) : "default"))
                        onActivated: if (config) config.setPreview(modelData, currentText)
                    }
                    Rectangle {
                        width: 120
                        height: 26
                        radius: 4
                        color: Theme.control
                        Text {
                            anchors.centerIn: parent
                            text: "Use default"
                            color: Theme.controlText
                            font: Theme.text10
                        }
                        MouseArea {
                            anchors.fill: parent
                            onClicked: if (config) config.clearApplication(modelData)
                        }
                    }
                }
            }

            Rectangle {
                width: 160
                height: 28
                radius: 4
                color: restorePointer.containsMouse ? Theme.controlHover : Theme.control
                Text {
                    anchors.centerIn: parent
                    text: "Restore defaults"
                    color: Theme.controlText
                    font: Theme.text10
                }
                MouseArea {
                    id: restorePointer
                    anchors.fill: parent
                    hoverEnabled: true
                    onClicked: if (config) config.restoreDefaults()
                }
            }
        }
    }

    Component.onCompleted: defaultBox.forceActiveFocus()
}
