import QtQuick
import QtQuick.Controls
import "../../platform/kde/theme"

// Structural title-bearing housing for a live application blade.
// The bezel belongs to the projected display. Capture content stays independent.
Item {
    id: bezel

    required property var cell
    property bool revealed: cell ? cell.titlesRevealed : false
    property bool emphasised: cell && (cell.hovered || cell.activeFocus
                                       || (cell.handle && cell.handle.active))
    property bool alongProjectedEdge: true
    readonly property bool projected: !!(cell && (cell.isometricCard || cell.perspectiveCard))
    readonly property bool sharpen: projected && revealed
                                    && (!cell.config || cell.config.bladeTitleSharpness !== false)
    readonly property real titleScale: Math.max(2, Screen.devicePixelRatio)
    readonly property font titleFont: {
        var value = Qt.font(Theme.text13)
        value.hintingPreference = projected ? Font.PreferNoHinting : Font.PreferDefaultHinting
        return value
    }

    readonly property bool retractedIdentity: !!(cell && cell.housing && cell.housing.retractable
                                                 && cell.housing.progress < 0.98)
    opacity: revealed || retractedIdentity ? 1 : 0
    enabled: revealed || retractedIdentity
    clip: true
    antialiasing: true
    smooth: true
    layer.enabled: sharpen
    layer.smooth: true
    layer.textureSize: Qt.size(Math.max(1, Math.ceil(width * titleScale)),
                               Math.max(1, Math.ceil(height * titleScale)))
    Behavior on opacity {
        enabled: !cell || !cell.config || cell.config.animations
        NumberAnimation { duration: 140; easing.type: Easing.OutCubic }
    }

    Rectangle {
        anchors.fill: parent
        color: Theme.neon ? Qt.rgba(0.10, 0.05, 0.16, 0.94)
               : Theme.light ? Qt.rgba(0.96, 0.94, 0.91, 0.96)
               : Qt.rgba(0.08, 0.08, 0.10, 0.96)
        opacity: 1
    }

    Rectangle {
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: cell && cell.bezelOnLower ? parent.bottom : undefined
        anchors.top: cell && !cell.bezelOnLower ? parent.top : undefined
        height: 1
        color: Theme.neon ? Theme.illumination
               : Theme.light ? Theme.mix(Theme.accent, Theme.text, 0.35)
               : Theme.accent
        opacity: emphasised ? 0.78 : (Theme.neon ? 0.38 : 0.26)
    }

    ThemeIcon {
        id: icon
        width: Math.max(10, parent.height - 6)
        height: width
        anchors.verticalCenter: parent.verticalCenter
        anchors.left: parent.left
        anchors.leftMargin: 4
        source: cell && cell.handle ? (cell.handle.icon || "") : ""
        visible: source !== "" && (bezel.retractedIdentity || parent.width > width + 36)
        smooth: true
    }

    Text {
        id: label
        anchors.left: icon.visible ? icon.right : parent.left
        anchors.right: parent.right
        anchors.top: parent.top
        anchors.bottom: parent.bottom
        anchors.leftMargin: icon.visible ? 4 : 5
        anchors.rightMargin: 5
        verticalAlignment: Text.AlignVCenter
        horizontalAlignment: Text.AlignLeft
        elide: Text.ElideMiddle
        textFormat: Text.PlainText
        visible: bezel.revealed
        text: cell ? cell.titleText : ""
        font: bezel.titleFont
        renderType: bezel.projected ? Text.QtRendering : Text.NativeRendering
        color: {
            if (emphasised)
                return Theme.neon ? Theme.illumination : Theme.accent
            if (Theme.neon)
                return Theme.mix(Theme.text, Theme.illumination, 0.18)
            if (Theme.light)
                return "#1b1f24"
            return Theme.text
        }
        style: bezel.projected ? Text.Normal
               : (Theme.neon && cell && cell.config && cell.config.effectsLevel !== "off" ? Text.Outline : Text.Normal)
        styleColor: Theme.neon ? Qt.rgba(0.08, 0.04, 0.12, 0.85) : Qt.rgba(0, 0, 0, 0.45)
    }

    Text {
        anchors.fill: label
        anchors.topMargin: 1
        visible: !bezel.projected && !Theme.neon
        verticalAlignment: Text.AlignVCenter
        horizontalAlignment: label.horizontalAlignment
        elide: Text.ElideMiddle
        textFormat: Text.PlainText
        text: label.text
        font: bezel.titleFont
        renderType: Text.NativeRendering
        color: Qt.rgba(0, 0, 0, Theme.light ? 0.28 : 0.48)
        z: -1
    }

    MouseArea {
        anchors.fill: parent
        acceptedButtons: Qt.LeftButton | Qt.RightButton | Qt.MiddleButton
        onPressed: if (cell) cell.pointerHeld = true
        onReleased: function(mouse) {
            if (!cell)
                return
            cell.pointerHeld = false
            cell.forceActiveFocus()
            if (mouse.button === Qt.MiddleButton) cell.handle.close()
            else if (mouse.button === Qt.RightButton) cell.openMenu()
            else cell.activateFromPointer()
        }
        onCanceled: if (cell) cell.pointerHeld = false
    }

    HoverHandler {
        id: hover
        onHoveredChanged: if (cell) cell.syncHoverLatch()
    }

    ToolTip.visible: hover.hovered && label.truncated
    ToolTip.text: cell ? cell.accessibleName : ""
    ToolTip.delay: 400
}
