import QtQuick
import org.kde.taskmanager as TaskManager
import org.kde.pipewire as PipeWire

// Live captured stream of one KWin window.
//
// Suspending releases the stream entirely. No cached image is shown in its place.
// nodeId is used instead of objectSerial so that this also runs on Plasma 6.6.
//
// KWin can announce a window to TasksModel before the screencast interface can
// find it, so a request that produces no stream is repeated a few times.
Item {
    id: root

    property var handle: null
    property bool suspended: false

    readonly property bool wanted: !!handle && handle.isWindow && handle.capturable && handle.id !== "" && !suspended
    readonly property alias source: source
    readonly property bool ready: source.ready && wanted
    readonly property size sourceSize: source.streamSize
    readonly property rect drawnRect: source.paintedRect
    readonly property string path: !ready ? "none" : (source.usingDmaBuf ? "pipewire-dmabuf" : "pipewire-shm")
    property int attempts: 0

    onWantedChanged: {
        attempts = 0
        request.uuid = ""
        retry.stop()
        if (wanted) Qt.callLater(begin)
    }

    function begin() {
        if (!wanted) return
        attempts++
        request.uuid = handle.id
        retry.restart()
    }

    Timer {
        id: retry
        interval: 250
        onTriggered: {
            if (root.wanted && request.nodeId === 0 && root.attempts < 8) {
                request.uuid = ""
                root.begin()
            }
        }
    }

    TaskManager.ScreencastingRequest {
        id: request
    }

    PipeWire.PipeWireSourceItem {
        id: source
        anchors.fill: parent
        visible: root.wanted
        nodeId: root.wanted ? request.nodeId : 0
    }
}
