import QtQuick
import org.kde.kirigami as Kirigami
import BlackSwan.Capture 1.0

// One taskbar cell. Geometry and behaviour live here; the capture runtime
// decides when the preview is updated.
Rectangle {
    id: cell

    required property var handle
    required property var bar
    property string identityOverride: ""

    readonly property alias capture: capture
    readonly property alias view: view
    readonly property size source: view.sourceSize.width > 0 ? view.sourceSize
                                   : Qt.size(handle.geometry.width || 4, handle.geometry.height || 3)
    readonly property real innerHeight: Math.max(1, height - 8)

    width: Math.max(28, Math.min(bar.cellMax, Math.round(innerHeight * source.width / Math.max(1, source.height)))) + 8
    height: bar.height - 8
    y: 4
    onWidthChanged: if (bar && bar.relayout) bar.relayout()
    radius: 3
    visible: handle.isWindow
    color: handle.active ? "#466eaa" : handle.minimized ? "#19191c" : "#34343a"

    PreviewCapture {
        id: capture
        runtime: cell.bar.runtime
        excluded: !cell.handle.capturable
        windowId: cell.handle.isWindow ? (cell.identityOverride || cell.handle.id) : ""
        hovered: (cell.bar.pointerHover && pointer.containsMouse) || cell.bar.hoverOverride === cell.handle.id
        focused: cell.handle.active
        minimized: cell.handle.minimized
        otherWorkspace: !cell.handle.onAllWorkspaces && cell.handle.workspace !== cell.bar.adapter.currentDesktop
        fullscreen: cell.handle.fullscreen
        output: cell.bar.outputOf(cell.handle.screenGeometry)
        previewVisible: cell.x + cell.width > cell.bar.viewportX && cell.x < cell.bar.viewportX + cell.bar.width
    }

    CaptureView {
        id: view
        anchors.fill: parent
        anchors.margins: 4
        capture: cell.capture
        streamFactory: cell.bar.adapter.captureStream
        opacity: cell.capture.content === "cached" || cell.capture.content === "stale" ? 0.6 : 1
    }

    Text {
        anchors.centerIn: parent
        visible: cell.capture.content === "none"
        text: !cell.capture.eligible ? "hidden" : cell.capture.state === "failed" ? "failed"
              : cell.capture.mode === "suspended" ? "off" : "..."
        color: "#dddddd"
        font.pixelSize: 13
    }

    // Content label: live content carries none.
    Rectangle {
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        anchors.margins: 4
        width: label.implicitWidth + 6
        height: label.implicitHeight + 2
        radius: 2
        color: "#c0000000"
        visible: label.text !== "" && cell.width >= 36
        Text {
            id: label
            anchors.centerIn: parent
            text: ({ intermittent: "periodic", cached: "cached", stale: "stale" })[cell.capture.content] || ""
            color: "#f0d080"
            font.pixelSize: 10
        }
    }

    Kirigami.Icon {
        x: 4
        y: 4
        width: 20
        height: 20
        source: cell.handle.icon || ""
        visible: !!cell.handle.icon
    }

    Rectangle {
        anchors.bottom: parent.bottom
        width: parent.width
        height: 3
        color: "#5aa0ff"
        visible: !cell.handle.onAllWorkspaces && cell.handle.workspace !== cell.bar.adapter.currentDesktop
    }

    MouseArea {
        id: pointer
        anchors.fill: parent
        hoverEnabled: true
        acceptedButtons: Qt.LeftButton | Qt.MiddleButton
        onClicked: function(mouse) {
            if (mouse.button === Qt.MiddleButton) cell.handle.close()
            else if (cell.handle.active && !cell.handle.minimized) cell.handle.minimize()
            else cell.handle.activate()
        }
    }

    Component.onDestruction: capture.close()
}
