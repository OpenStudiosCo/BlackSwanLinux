import QtQuick
import org.kde.taskmanager as TaskManager
import org.kde.pipewire as PipeWire
import BlackSwan.Capture 1.0

// One capture stream for one generation. A new generation creates a new
// CaptureStream, so events from an old stream keep their old generation.
//
// The item stays visible while paused because hiding a PipeWireSourceItem
// also deactivates its stream.
//
// KWin can announce a window to TasksModel before the screencast interface can
// find it, and a nested compositor can also miss the lookup briefly after a
// burst of stream creation. A request that produces no node is repeated a few
// times within this generation, matching the older KWin preview helper.
Item {
    id: stream

    required property PreviewCapture capture
    required property int generation
    required property string windowId

    // Contract used by CaptureView.
    readonly property alias source: source
    readonly property size streamSize: source.streamSize
    readonly property string transport: source.ready ? (source.usingDmaBuf ? "pipewire-dmabuf" : "pipewire-shm") : ""
    property int attempts: 0

    function begin() {
        if (stream.windowId === "")
            return
        stream.attempts++
        request.uuid = stream.windowId
        retry.restart()
    }

    TaskManager.ScreencastingRequest {
        id: request
        onNodeIdChanged: function(nodeId) {
            if (nodeId === 0) return
            retry.stop()
            source.nodeId = nodeId
            if (bridge.attach()) stream.capture.negotiated(stream.generation)
        }
    }

    Timer {
        id: retry
        interval: 250
        onTriggered: {
            if (source.nodeId === 0 && stream.attempts < 4) {
                request.uuid = ""
                stream.begin()
            }
        }
    }

    PipeWire.PipeWireSourceItem {
        id: source
        anchors.fill: parent
    }

    PipeWireBridge {
        id: bridge
        item: source
        fps: stream.capture.streamFps
        active: stream.capture.streamActive
        onFrame: function(width, height) { stream.capture.frame(stream.generation, width, height) }
        onFormatChanged: stream.capture.formatChanged(stream.generation)
        onFailed: function(error) { stream.capture.failed(stream.generation, error) }
    }

    Component.onCompleted: begin()
    Component.onDestruction: {
        retry.stop()
        request.uuid = ""
        source.nodeId = 0
    }
}
