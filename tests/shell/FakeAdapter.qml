import QtQuick

// Window adapter test double that follows the contract of KWinAdapter.
QtObject {
    id: adapter

    readonly property ListModel windows: ListModel {}
    property int currentDesktop: 0
    property var actions: []

    function add(id) { windows.append({ key: id }) }
    function remove(id) {
        for (var i = 0; i < windows.count; i++)
            if (windows.get(i).key === id) { windows.remove(i); return }
    }
    function record(action, id) { actions = actions.concat([action + ":" + id]) }

    readonly property Component captureStream: Component {
        Item {
            required property var capture
            required property int generation
            required property string windowId
            readonly property var source: fakeSource
            readonly property size streamSize: Qt.size(0, 0)
            readonly property string transport: ""
            property bool retiring: false
            Item {
                id: fakeSource
                property bool ready: false
                property bool usingDmaBuf: false
                property size streamSize: Qt.size(0, 0)
                function grabToImage(callback, size) { return false }
            }
            Component.onCompleted: capture.failed(generation, "fixture capture")
        }
    }

    readonly property Component windowHandle: Component {
        QtObject {
            id: handle
            property var adapter: null
            required property int index
            required property var model

            readonly property string id: model.key
            readonly property string title: model.key
            readonly property string appId: "fake"
            readonly property string appName: "Fake"
            readonly property var icon: "application-x-executable"
            readonly property bool hasIcon: true
            readonly property int pid: 1
            property bool active: false
            property bool minimized: false
            readonly property bool maximized: false
            property bool fullscreen: false
            readonly property bool isWindow: true
            property bool capturable: true
            property bool canLaunchNewInstance: true
            readonly property rect geometry: Qt.rect(0, 0, 640, 480)
            readonly property var screenGeometry: Qt.rect(0, 0, 1280, 720)
            property int workspace: 0
            readonly property bool onAllWorkspaces: false

            function activate() { minimized = false; active = true; adapter.record("activate", id) }
            function minimize() { minimized = true; active = false; adapter.record("minimize", id) }
            function restore() { activate() }
            function toggleMaximized() {}
            function close() { adapter.record("close", id); adapter.remove(id) }
            function newInstance() { adapter.record("new", id) }
            function sendTo(number) { workspace = number }
            function canSend() { return true }
            function toggleCaptureExclusion() { capturable = !capturable }
            function publishPreviewGeometry(rect, item) {}
        }
    }
}
