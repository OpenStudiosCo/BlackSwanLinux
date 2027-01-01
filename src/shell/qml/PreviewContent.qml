import QtQuick
import BlackSwan.Capture 1.0
import "../../platform/kde/theme"

// Reusable window preview surface. Taskbar chrome stays on the cell.
Item {
    id: content

    required property var cell
    readonly property alias view: preview
    readonly property var capture: cell ? cell.capture : null
    readonly property string placeholderText: placeholder.visible ? placeholder.text : ""
    readonly property string labelText: tag.visible ? label.text : ""
    readonly property bool iconVisible: icon.visible
    readonly property var labelRect: tag.visible ? [tag.x, tag.y, tag.width, tag.height] : []
    readonly property var placeholderRect: placeholder.visible
                                          ? [placeholder.x, placeholder.y, placeholder.width, placeholder.height] : []

    CaptureView {
        id: preview
        anchors.fill: parent
        anchors.margins: cell.config && cell.config.previewPadding !== undefined ? cell.config.previewPadding : 5
        anchors.bottomMargin: (cell.config && cell.config.previewPadding !== undefined ? cell.config.previewPadding : 5)
                              + (cell.handle.active ? 3 : 0)
        capture: cell.capture
        streamFactory: cell.bar.adapter.captureStream
        visible: cell.representation === "preview"
        opacity: cell.presentation.inFlight ? 0
                        : cell.capture.content === "cached" || cell.capture.content === "stale" ? 0.6 : 1
    }

    Text {
        id: placeholder
        anchors.centerIn: parent
        width: Math.min(implicitWidth, Math.max(0, content.width - 8))
        height: Math.min(implicitHeight, Math.max(0, content.height - 8))
        clip: implicitHeight > height
        verticalAlignment: Text.AlignVCenter
        elide: Text.ElideRight
        visible: cell.representation === "preview" && cell.capture.content === "none" && !cell.presentation.inFlight
        text: !cell.capture.eligible ? "hidden" : cell.capture.state === "failed" ? "failed"
              : cell.capture.mode === "suspended" ? "off" : "..."
        color: Theme.text
        font: Theme.text13
    }

    Rectangle {
        id: tag
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        anchors.margins: 4
        width: Math.min(label.implicitWidth + 6, Math.max(0, content.width - 8))
        height: Math.min(label.implicitHeight + 2, Math.max(0, content.height - 8))
        clip: label.implicitHeight + 2 > height
        radius: 2
        color: Theme.overlay
        visible: cell.representation === "preview" && label.text !== "" && content.width >= 36 && !cell.presentation.inFlight
        Text {
            id: label
            anchors.centerIn: parent
            width: Math.min(implicitWidth, Math.max(0, tag.width - 6))
            elide: Text.ElideRight
            text: ({ intermittent: "periodic", cached: "cached", stale: "stale" })[cell.capture.content] || ""
            color: Theme.warning
            font: Theme.text10
        }
    }

    ThemeIcon {
        id: icon
        x: cell.representation === "icon" ? (content.width - width) / 2 : 6
        y: cell.representation === "icon" ? (content.height - height) / 2 - (cell.handle.active ? 1 : 0) : 6
        width: cell.representation === "icon" ? Math.min(52, content.height - 36) : 18
        height: width
        source: cell.handle.icon || ""
        visible: !cell.presentation.inFlight && !!cell.handle.icon
    }
}
