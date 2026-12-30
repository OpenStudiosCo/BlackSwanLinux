import QtQuick
import org.kde.taskmanager as TaskManager
import org.kde.pipewire as PipeWire
import BlackSwan.Capture 1.0

// One capture stream for one generation. A new generation creates a new
// CaptureStream, so events from an old stream keep their old generation.
//
// The item stays visible while paused because hiding a PipeWireSourceItem
// also deactivates its stream.
Item {
    id: stream

    required property PreviewCapture capture
    required property int generation
    required property string windowId

    // Contract used by CaptureView.
    readonly property alias source: source
    readonly property size streamSize: source.streamSize
    readonly property string transport: source.ready ? (source.usingDmaBuf ? "pipewire-dmabuf" : "pipewire-shm") : ""

    TaskManager.ScreencastingRequest {
        id: request
        uuid: stream.windowId
        onNodeIdChanged: function(nodeId) {
            if (nodeId === 0) return
            source.nodeId = nodeId
            if (bridge.attach()) stream.capture.negotiated(stream.generation)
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

    Component.onDestruction: {
        source.nodeId = 0
        request.uuid = ""
    }
}
