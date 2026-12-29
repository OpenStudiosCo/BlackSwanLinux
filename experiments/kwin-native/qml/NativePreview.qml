import QtQuick
import org.kde.kwin as KWinCore

// In-compositor representation of one KWin window.
//
// WindowThumbnail holds an offscreen-rendering reference for as long as a client
// is assigned, and keeps its last texture after the client is cleared, so
// suspending destroys the item.
Item {
    id: root

    property var handle: null
    property bool suspended: false

    readonly property bool wanted: !!handle && handle.isWindow && handle.capturable && !suspended
    readonly property alias source: loader.item
    readonly property bool ready: wanted && !!source && !!source.client && source.implicitWidth > 0
    readonly property size sourceSize: source ? Qt.size(source.implicitWidth, source.implicitHeight) : Qt.size(0, 0)
    readonly property rect drawnRect: {
        var s = sourceSize
        if (s.width <= 0 || s.height <= 0) return Qt.rect(0, 0, 0, 0)
        var f = Math.min(width / s.width, height / s.height)
        var w = s.width * f, h = s.height * f
        return Qt.rect((width - w) / 2, (height - h) / 2, w, h)
    }
    readonly property string path: ready ? "kwin-windowthumbnail" : "none"
    property int attempts: wanted ? 1 : 0

    Loader {
        id: loader
        anchors.fill: parent
        active: root.wanted
        sourceComponent: KWinCore.WindowThumbnail {
            objectName: "nativeThumbnail"
            client: root.handle ? root.handle.client : null
        }
    }
}
