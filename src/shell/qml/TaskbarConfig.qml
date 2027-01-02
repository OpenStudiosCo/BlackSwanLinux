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

    implicitWidth: Math.min(Screen.width - 24, Math.max(360, Theme.size(360)))
    implicitHeight: Math.min(limit > 0 ? limit : 480, column.implicitHeight + 16)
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

    function compositionIndex() {
        var value = config ? config.taskbarComposition : "compact"
        return value === "full-width" ? 1 : value === "floating-islands" ? 2 : 0
    }

    function heightIndex() {
        var value = config ? config.taskbarHeight : 136
        if (value <= 92) return 0
        if (value <= 120) return 1
        if (value <= 152) return 2
        return 3
    }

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
                text: "Appearance and taskbar"
                color: Theme.text
                font: Theme.text13
            }

            Text {
                text: "Appearance"
                color: Theme.textMuted
                font: Theme.text10
            }
            ThemeComboBox {
                width: parent.width
                model: ["Dark", "Light", "Neon"]
                currentIndex: config && config.appearanceMode === "light" ? 1
                              : config && config.appearanceMode === "neon" ? 2 : 0
                onActivated: if (config) config.appearanceMode = currentText.toLowerCase()
            }

            Text {
                text: "Placement"
                color: Theme.textMuted
                font: Theme.text10
            }
            ThemeComboBox {
                width: parent.width
                model: ["Bottom", "Top", "Left", "Right"]
                currentIndex: {
                    var edge = config ? config.taskbarEdge : "bottom"
                    return edge === "top" ? 1 : edge === "left" ? 2 : edge === "right" ? 3 : 0
                }
                onActivated: if (config) config.taskbarEdge = currentText.toLowerCase()
            }

            Text {
                text: "Arrangement"
                color: Theme.textMuted
                font: Theme.text10
            }
            Text {
                width: parent.width
                wrapMode: Text.WordWrap
                text: "Compact keeps a content-sized dock. Full Width spans the screen. Floating Islands separate Services, tasks and system controls."
                color: Theme.textMuted
                font: Theme.text10
            }
            Row {
                spacing: 8
                Repeater {
                    model: [
                        { id: "compact", label: "Compact" },
                        { id: "full-width", label: config && (config.taskbarEdge === "left" || config.taskbarEdge === "right") ? "Full Height" : "Full Width" },
                        { id: "floating-islands", label: "Islands" }
                    ]
                    Rectangle {
                        required property var modelData
                        width: 72
                        height: 36
                        radius: 4
                        color: previewPointer.containsMouse ? Theme.controlHover : Theme.control
                        border.width: config && config.taskbarComposition === modelData.id ? 2 : 1
                        border.color: config && config.taskbarComposition === modelData.id ? Theme.accent : Theme.separator
                        Item {
                            anchors.fill: parent
                            anchors.margins: 8
                            Rectangle {
                                visible: modelData.id !== "floating-islands"
                                anchors.bottom: parent.bottom
                                anchors.horizontalCenter: parent.horizontalCenter
                                width: modelData.id === "full-width" ? parent.width : parent.width * 0.62
                                height: 8
                                radius: 2
                                color: Theme.textMuted
                            }
                            Row {
                                visible: modelData.id === "floating-islands"
                                anchors.bottom: parent.bottom
                                anchors.horizontalCenter: parent.horizontalCenter
                                spacing: 4
                                Rectangle { width: 10; height: 8; radius: 2; color: Theme.textMuted }
                                Rectangle { width: 18; height: 8; radius: 2; color: Theme.textMuted }
                                Rectangle { width: 10; height: 8; radius: 2; color: Theme.textMuted }
                            }
                        }
                        Text {
                            anchors.horizontalCenter: parent.horizontalCenter
                            anchors.top: parent.top
                            anchors.topMargin: 2
                            text: modelData.label
                            color: Theme.controlText
                            font: Theme.text10
                        }
                        MouseArea {
                            id: previewPointer
                            anchors.fill: parent
                            hoverEnabled: true
                            onClicked: if (config) config.taskbarComposition = modelData.id
                        }
                    }
                }
            }
            ThemeComboBox {
                id: compositionBox
                width: parent.width
                model: ["Compact", config && (config.taskbarEdge === "left" || config.taskbarEdge === "right") ? "Full Height" : "Full Width", "Floating Islands"]
                currentIndex: panel.compositionIndex()
                onActivated: if (config) {
                    config.taskbarComposition = currentIndex === 1 ? "full-width"
                                                : currentIndex === 2 ? "floating-islands" : "compact"
                }
            }

            Text {
                text: "Thickness"
                color: Theme.textMuted
                font: Theme.text10
            }
            Text {
                width: parent.width
                wrapMode: Text.WordWrap
                text: "Small 80 px, Medium 104 px, Large 136 px, Spacious 168 px. Adaptive follows the logical desktop size. Thickness changes launcher, previews, clock and tray together."
                color: Theme.textMuted
                font: Theme.text10
            }
            ThemeComboBox {
                id: heightBox
                width: parent.width
                model: ["Small (80 px)", "Medium (104 px)", "Large (136 px)", "Spacious (168 px)", "Adaptive"]
                currentIndex: config && config.taskbarSizing === "adaptive" ? 4 : panel.heightIndex()
                onActivated: if (config) {
                    if (currentIndex === 4) {
                        config.taskbarSizing = "adaptive"
                    } else {
                        config.taskbarSizing = "manual"
                        config.taskbarHeight = currentIndex === 0 ? 80 : currentIndex === 1 ? 104
                                               : currentIndex === 3 ? 168 : 136
                    }
                }
            }

            Text { text: "Visual effects"; color: Theme.textMuted; font: Theme.text10 }
            ThemeComboBox {
                width: parent.width
                model: ["Off", "Subtle", "Cinematic"]
                currentIndex: config && config.effectsLevel === "off" ? 0 : config && config.effectsLevel === "cinematic" ? 2 : 1
                onActivated: if (config) config.effectsLevel = currentText.toLowerCase()
            }
            Text { text: "Glow intensity"; color: Theme.textMuted; font: Theme.text10 }
            Slider {
                width: parent.width
                from: 0
                to: 1
                stepSize: 0.05
                value: config ? config.glowIntensity : 0.55
                onMoved: if (config) config.glowIntensity = value
            }
            CheckBox {
                text: "Reactive illumination"
                checked: config ? config.reactiveIllumination : true
                onToggled: if (config) config.reactiveIllumination = checked
            }
            CheckBox {
                text: "Application materialisation"
                checked: config ? config.materialisation : true
                onToggled: if (config) config.materialisation = checked
            }
            CheckBox {
                text: "Spatial stack transitions"
                checked: config ? config.stackTransitions : true
                onToggled: if (config) config.stackTransitions = checked
            }
            Text {
                text: "Taskbar visibility"
                color: Theme.textMuted
                font: Theme.text10
            }
            ThemeComboBox {
                width: parent.width
                model: ["Screen edge", "Taskbar boundary", "Always visible"]
                currentIndex: config && config.taskbarVisibility === "always" ? 2
                              : config && config.taskbarVisibility === "taskbar_boundary" ? 1 : 0
                onActivated: if (config) config.taskbarVisibility = currentIndex === 2 ? "always"
                                                         : currentIndex === 1 ? "taskbar_boundary" : "screen_edge"
            }
            CheckBox {
                text: "Blade backplate"
                checked: config ? config.bladeBackplate : true
                onToggled: if (config) config.bladeBackplate = checked
            }
            Text {
                text: "Retracted exposure"
                color: Theme.textMuted
                font: Theme.text10
            }
            ThemeComboBox {
                id: exposureBox
                width: parent.width
                property bool custom: config && config.retractedExposure !== 32 && config.retractedExposure !== 48
                                      && config.retractedExposure !== 64 && config.retractedExposure !== 80
                model: ["Compact (32 px)", "Standard (48 px)", "Open tips (64 px)", "Tall tips (80 px)", "Custom"]
                currentIndex: {
                    if (!config) return 2
                    if (custom) return 4
                    if (config.retractedExposure === 32) return 0
                    if (config.retractedExposure === 48) return 1
                    if (config.retractedExposure === 64) return 2
                    if (config.retractedExposure === 80) return 3
                    return 4
                }
                onActivated: {
                    if (!config) return
                    custom = currentIndex === 4
                    if (currentIndex === 0) config.retractedExposure = 32
                    else if (currentIndex === 1) config.retractedExposure = 48
                    else if (currentIndex === 2) config.retractedExposure = 64
                    else if (currentIndex === 3) config.retractedExposure = 80
                }
            }
            SpinBox {
                width: parent.width
                visible: exposureBox.currentIndex === 4
                from: 16
                to: 96
                value: config ? config.retractedExposure : 64
                onValueModified: if (config) config.retractedExposure = value
            }
            Text {
                text: "Reveal delay"
                color: Theme.textMuted
                font: Theme.text10
            }
            Slider {
                width: parent.width
                from: 0
                to: 2000
                stepSize: 50
                value: config ? config.revealDelayMs : 1000
                onMoved: if (config) config.revealDelayMs = value
            }
            Text {
                text: "Retraction delay"
                color: Theme.textMuted
                font: Theme.text10
            }
            Slider {
                width: parent.width
                from: 0
                to: 2000
                stepSize: 50
                value: config ? config.retractDelayMs : 500
                onMoved: if (config) config.retractDelayMs = value
            }
            Text {
                text: "Blade titles"
                color: Theme.textMuted
                font: Theme.text10
            }
            ThemeComboBox {
                width: parent.width
                model: ["On interaction", "Always", "Never"]
                currentIndex: config && config.bladeTitles === "always" ? 1
                              : config && config.bladeTitles === "never" ? 2 : 0
                onActivated: if (config) {
                    config.bladeTitles = currentIndex === 1 ? "always"
                                         : currentIndex === 2 ? "never" : "interaction"
                }
            }
            CheckBox {
                text: "Sharp blade titles"
                checked: config ? config.bladeTitleSharpness : true
                onToggled: if (config) config.bladeTitleSharpness = checked
            }
            Text {
                width: parent.width
                wrapMode: Text.WordWrap
                text: "Supersamples projected Angled titles so the lettering stays crisp. Turn this off to save graphics memory."
                color: Theme.textMuted
                font: Theme.text10
            }

            Text {
                text: "Presentation"
                color: Theme.textMuted
                font: Theme.text10
            }
            Text {
                width: parent.width
                wrapMode: Text.WordWrap
                text: "Flat, Stacked and Angled change how live previews sit in the Tasks region. They do not change arrangement or size."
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
                text: "Angled style"
                color: Theme.textMuted
                font: Theme.text10
                visible: config && config.taskbarLayout === "angled"
            }
            Text {
                width: parent.width
                wrapMode: Text.WordWrap
                visible: config && config.taskbarLayout === "angled"
                text: "Isometric keeps cards parallel. Perspective turns cards toward a shared focal point."
                color: Theme.textMuted
                font: Theme.text10
            }
            ThemeComboBox {
                id: angledStyleBox
                width: parent.width
                visible: config && config.taskbarLayout === "angled"
                model: ["Isometric", "Perspective"]
                currentIndex: config && config.taskbarAngledStyle === "perspective" ? 1 : 0
                onActivated: if (config) config.taskbarAngledStyle = currentText.toLowerCase()
            }

            Text {
                text: "Isometric geometry"
                color: Theme.textMuted
                font: Theme.text10
                visible: config && config.taskbarLayout === "angled" && config.taskbarAngledStyle !== "perspective"
            }
            ThemeComboBox {
                width: parent.width
                visible: config && config.taskbarLayout === "angled" && config.taskbarAngledStyle !== "perspective"
                model: ["Taskbar", "Reference"]
                currentIndex: config && config.taskbarIsometricPreset === "reference" ? 1 : 0
                onActivated: if (config) config.applyIsometricPreset(currentText.toLowerCase())
            }
            ThemeComboBox {
                width: parent.width
                visible: config && config.taskbarLayout === "angled" && config.taskbarAngledStyle !== "perspective"
                model: ["Restrained", "Illuminated"]
                currentIndex: config && config.taskbarIsometricMaterial === "illuminated" ? 1 : 0
                onActivated: if (config) config.taskbarIsometricMaterial = currentText.toLowerCase()
            }
            Text { text: "Face angle"; color: Theme.textMuted; font: Theme.text10
                   visible: config && config.taskbarLayout === "angled" && config.taskbarAngledStyle !== "perspective" }
            Slider {
                width: parent.width
                visible: config && config.taskbarLayout === "angled" && config.taskbarAngledStyle !== "perspective"
                from: 8
                to: 36
                stepSize: 1
                value: config && config.taskbarIsometricFace > 0 ? config.taskbarIsometricFace : 30
                onMoved: if (config) config.taskbarIsometricFace = value
            }
            Text { text: "Thickness"; color: Theme.textMuted; font: Theme.text10
                   visible: config && config.taskbarLayout === "angled" && config.taskbarAngledStyle !== "perspective" }
            Slider {
                width: parent.width
                visible: config && config.taskbarLayout === "angled" && config.taskbarAngledStyle !== "perspective"
                from: 1
                to: 8
                stepSize: 0.5
                value: config && config.taskbarIsometricThickness > 0 ? config.taskbarIsometricThickness : 3
                onMoved: if (config) config.taskbarIsometricThickness = value
            }
            Text { text: "Depth separation"; color: Theme.textMuted; font: Theme.text10
                   visible: config && config.taskbarLayout === "angled" && config.taskbarAngledStyle !== "perspective" }
            Slider {
                width: parent.width
                visible: config && config.taskbarLayout === "angled" && config.taskbarAngledStyle !== "perspective"
                from: 4
                to: 36
                stepSize: 1
                value: config && config.taskbarIsometricDepth > 0 ? config.taskbarIsometricDepth : 14
                onMoved: if (config) config.taskbarIsometricDepth = value
            }
            Text { text: "Vertical rise"; color: Theme.textMuted; font: Theme.text10
                   visible: config && config.taskbarLayout === "angled" && config.taskbarAngledStyle !== "perspective" }
            Slider {
                width: parent.width
                visible: config && config.taskbarLayout === "angled" && config.taskbarAngledStyle !== "perspective"
                from: 0
                to: 20
                stepSize: 1
                value: config && config.taskbarIsometricRise > 0 ? config.taskbarIsometricRise : 7
                onMoved: if (config) config.taskbarIsometricRise = value
            }
            Text { text: "Overlap"; color: Theme.textMuted; font: Theme.text10
                   visible: config && config.taskbarLayout === "angled" && config.taskbarAngledStyle !== "perspective" }
            Slider {
                width: parent.width
                visible: config && config.taskbarLayout === "angled" && config.taskbarAngledStyle !== "perspective"
                from: 0.12
                to: 0.58
                stepSize: 0.02
                value: config && config.taskbarIsometricOverlap > 0 ? config.taskbarIsometricOverlap
                       : (config && config.taskbarIsometricPreset === "reference" ? 0.42 : 0.34)
                onMoved: if (config) config.taskbarIsometricOverlap = value
            }
            Text { text: "Hover lift"; color: Theme.textMuted; font: Theme.text10
                   visible: config && config.taskbarLayout === "angled" && config.taskbarAngledStyle !== "perspective" }
            Slider {
                width: parent.width
                visible: config && config.taskbarLayout === "angled" && config.taskbarAngledStyle !== "perspective"
                from: 4
                to: 20
                stepSize: 1
                value: config && config.taskbarIsometricHoverLift > 0 ? config.taskbarIsometricHoverLift : 12
                onMoved: if (config) config.taskbarIsometricHoverLift = value
            }
            Text { text: "Hover forward"; color: Theme.textMuted; font: Theme.text10
                   visible: config && config.taskbarLayout === "angled" && config.taskbarAngledStyle !== "perspective" }
            Slider {
                width: parent.width
                visible: config && config.taskbarLayout === "angled" && config.taskbarAngledStyle !== "perspective"
                from: 4
                to: 16
                stepSize: 1
                value: config && config.taskbarIsometricHoverForward > 0 ? config.taskbarIsometricHoverForward : 8
                onMoved: if (config) config.taskbarIsometricHoverForward = value
            }
            Text { text: "Edge luminance"; color: Theme.textMuted; font: Theme.text10
                   visible: config && config.taskbarLayout === "angled" && config.taskbarAngledStyle !== "perspective" }
            Slider {
                width: parent.width
                visible: config && config.taskbarLayout === "angled" && config.taskbarAngledStyle !== "perspective"
                from: 0.2
                to: 1
                stepSize: 0.02
                value: config && config.taskbarIsometricEdge > 0 ? config.taskbarIsometricEdge
                       : (config && config.taskbarIsometricMaterial === "illuminated" ? 0.92 : 0.55)
                onMoved: if (config) config.taskbarIsometricEdge = value
            }
            Rectangle {
                width: 180
                height: 26
                radius: 4
                visible: config && config.taskbarLayout === "angled" && config.taskbarAngledStyle !== "perspective"
                color: Theme.control
                Text {
                    anchors.centerIn: parent
                    text: "Reset isometric defaults"
                    color: Theme.controlText
                    font: Theme.text10
                }
                MouseArea {
                    anchors.fill: parent
                    onClicked: if (config) config.restoreIsometricDefaults()
                }
            }

            Text {
                text: "Perspective tuning"
                color: Theme.textMuted
                font: Theme.text10
                visible: config && config.taskbarLayout === "angled" && config.taskbarAngledStyle === "perspective"
            }
            Text { text: "Yaw"; color: Theme.textMuted; font: Theme.text10
                   visible: config && config.taskbarLayout === "angled" && config.taskbarAngledStyle === "perspective" }
            Slider {
                width: parent.width
                visible: config && config.taskbarLayout === "angled" && config.taskbarAngledStyle === "perspective"
                from: 0
                to: 60
                stepSize: 1
                value: config ? config.taskbarAngledYaw : 0
                onMoved: if (config) config.taskbarAngledYaw = value
            }
            Text { text: "Pitch"; color: Theme.textMuted; font: Theme.text10
                   visible: config && config.taskbarLayout === "angled" && config.taskbarAngledStyle === "perspective" }
            Slider {
                width: parent.width
                visible: config && config.taskbarLayout === "angled" && config.taskbarAngledStyle === "perspective"
                from: 0
                to: 24
                stepSize: 1
                value: config ? config.taskbarAngledPitch : 0
                onMoved: if (config) config.taskbarAngledPitch = value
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

            Text { text: "Surface opacity"; color: Theme.textMuted; font: Theme.text10 }
            Slider {
                width: parent.width
                from: 0.45
                to: 1
                stepSize: 0.05
                value: config ? config.taskbarOpacity : 1
                onMoved: if (config) config.taskbarOpacity = value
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

    Component.onCompleted: compositionBox.forceActiveFocus()
}
