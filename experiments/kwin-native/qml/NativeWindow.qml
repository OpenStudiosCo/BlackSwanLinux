import QtQuick
import org.kde.kwin as KWinCore

// Neutral per-window handle over one KWin Window.
QtObject {
    id: handle

    property var adapter: null

    required property int index
    required property var model

    readonly property var client: model.window
    readonly property string id: String(client.internalId)
    readonly property string title: String(client.caption)
    readonly property string appId: String(client.desktopFileName || client.resourceClass || "")
    readonly property string appName: String(client.resourceName || appId)
    readonly property var icon: client.icon
    // QML exposes QIcon opaquely; the test harness replaces this with QIcon::isNull.
    readonly property bool hasIcon: !!icon
    readonly property int pid: client.pid
    readonly property bool active: client.active
    readonly property bool minimized: client.minimized
    readonly property bool maximized: client.maximizeMode === 3
    // KWin's own internal windows are normal windows without a process.
    readonly property bool isWindow: pid > 0 && !client.skipTaskbar
    readonly property bool capturable: !client.excludeFromCapture
    readonly property rect geometry: Qt.rect(client.x, client.y, client.width, client.height)
    readonly property int workspace: adapter ? adapter.desktopNumber(client.desktops) : 0
    readonly property bool onAllWorkspaces: client.onAllDesktops

    function activate() {
        client.minimized = false
        KWinCore.Workspace.activeWindow = client
    }
    function minimize() { client.minimized = true }
    function restore() { activate() }
    function toggleMaximized() { client.setMaximize(!maximized, !maximized) }
    function close() { client.closeWindow() }
    function sendTo(number) {
        var all = KWinCore.Workspace.desktops
        if (number >= all.length) {
            KWinCore.Workspace.createDesktop(all.length, "BlackSwan " + (number + 1))
            all = KWinCore.Workspace.desktops
        }
        if (number < all.length) client.desktops = [all[number]]
    }
    function canSend() { return !client.onAllDesktops }
}
