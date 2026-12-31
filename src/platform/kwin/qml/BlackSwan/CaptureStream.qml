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
    property bool retiring: false

    function usableWindow(id) {
        if (!id)
            return false
        var value = id.charAt(0) === "{" && id.charAt(id.length - 1) === "}" ? id.slice(1, -1) : id
        if (value === "00000000-0000-0000-0000-000000000000")
            return false
        return /^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$/.test(value)
    }

    function cancelRequest() {
        request.uuid = undefined
    }

    onRetiringChanged: {
        if (!retiring)
            return
        retry.stop()
        cancelRequest()
    }

    function begin() {
        if (!stream.usableWindow(stream.windowId)) {
            retry.stop()
            stream.cancelRequest()
            stream.capture.failed(stream.generation, "invalid window identifier")
            return
        }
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
            if (source.nodeId !== 0)
                return
            if (stream.attempts < 4) {
                stream.cancelRequest()
                stream.begin()
                return
            }
            stream.cancelRequest()
            stream.capture.failed(stream.generation, "no capture stream was offered")
        }
    }

    PipeWire.PipeWireSourceItem {
        id: source
        anchors.fill: parent
    }

    PipeWireBridge {
        id: bridge
        item: source
        fps: stream.retiring ? 0 : stream.capture.streamFps
        active: !stream.retiring && stream.capture.streamActive
        onFrame: function(width, height) {
            if (!stream.retiring)
                stream.capture.frame(stream.generation, width, height)
        }
        onFormatChanged: {
            if (!stream.retiring)
                stream.capture.formatChanged(stream.generation)
        }
        onFailed: function(error) {
            if (!stream.retiring)
                stream.capture.failed(stream.generation, error)
        }
    }

    Component.onCompleted: begin()
    Component.onDestruction: {
        retry.stop()
        stream.cancelRequest()
        source.nodeId = 0
    }
}
