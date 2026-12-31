import QtQuick
import BlackSwan.Capture 1.0

// Representation of one capture: the live stream or a stored snapshot.
//
// The snapshot is a downscaled copy taken with grabToImage. ShaderEffectSource
// was tried first and lost its contents once the stream item was destroyed.
// Dropping the cache destroys the image item.
Item {
    id: view

    required property PreviewCapture capture
    property Component streamFactory: null

    property Item stream: null
    property Item cache: null
    property size sourceSize: Qt.size(0, 0)

    readonly property bool live: capture.content === "live" && !!stream
    readonly property rect drawnRect: {
        var s = sourceSize
        if (s.width <= 0 || s.height <= 0) return Qt.rect(0, 0, 0, 0)
        var f = Math.min(width / s.width, height / s.height)
        var w = s.width * f, h = s.height * f
        return Qt.rect((width - w) / 2, (height - h) / 2, w, h)
    }
    readonly property string path: stream && stream.transport !== "" ? stream.transport : (cache ? "cached" : "none")

    Item {
        id: holder
        anchors.fill: parent
        opacity: view.live ? 1 : 0
    }

    Component {
        id: cacheComponent
        Image {
            fillMode: Image.Stretch
            cache: false
            visible: false
            source: ""
        }
    }

    function retireStream(item) {
        if (!item)
            return
        var cell = capture.parent
        var yard = cell && cell.bar ? cell.bar.graveyard : null
        if (yard)
            yard.retire(item)
        else
            item.destroy()
    }

    function syncStream() {
        var g = capture.generation
        if (stream && stream.generation !== g) {
            var old = stream
            stream = null
            retireStream(old)
        }
        if (g !== 0 && !stream && capture.streamWindow && streamFactory) {
            stream = streamFactory.createObject(holder, { capture: capture, generation: g, windowId: capture.streamWindow })
            if (stream)
                stream.anchors.fill = holder
        }
    }

    function dropCache() {
        if (cache) {
            cache.visible = false
            cache.destroy()
            cache = null
        }
        if (!stream) sourceSize = Qt.size(0, 0)
    }

    Connections {
        target: view.capture
        function onStreamChanged() { view.syncStream() }
        function onCacheDropped() { view.dropCache() }
        function onSnapshotRequested(generation, snapshot) {
            if (!view.stream || view.stream.generation !== generation) {
                view.capture.snapshotFailed(generation, snapshot, "no stream to snapshot")
                return
            }
            var dpr = Screen.devicePixelRatio
            var size = Qt.size(Math.max(1, Math.round(view.width * dpr)), Math.max(1, Math.round(view.height * dpr)))
            var started = view.stream.source.grabToImage(function(result) {
                if (!view.capture.awaitsSnapshot(generation, snapshot)) return
                if (!result || String(result.url) === "") {
                    view.capture.snapshotFailed(generation, snapshot, "snapshot produced no image")
                    return
                }
                if (!view.cache) {
                    view.cache = cacheComponent.createObject(view, {})
                    view.cache.anchors.fill = view
                }
                view.cache.source = result.url
                if (view.cache.status === Image.Error) {
                    view.capture.snapshotFailed(generation, snapshot, "snapshot could not be stored")
                    return
                }
                view.capture.snapshotted(generation, snapshot)
            }, size)
            if (!started) view.capture.snapshotFailed(generation, snapshot, "snapshot could not start")
        }
    }

    Connections {
        target: view.stream
        function onStreamSizeChanged() {
            var s = view.stream.streamSize
            if (s.width > 0 && (s.width !== view.sourceSize.width || s.height !== view.sourceSize.height))
                view.sourceSize = s
        }
    }

    Binding {
        target: view.cache
        property: "visible"
        value: view.capture.cached && !view.live
        when: !!view.cache
    }

    Component.onCompleted: syncStream()
    Component.onDestruction: {
        if (stream) {
            var old = stream
            stream = null
            retireStream(old)
        }
    }
}
