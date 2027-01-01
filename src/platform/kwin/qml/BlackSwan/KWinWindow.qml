import QtQuick

// Neutral per-window handle over one TasksModel row.
QtObject {
    id: handle

    property var adapter: null

    required property int index
    required property var model

    // Keep the first non-empty KWin UUID for this handle. A brief empty
    // WinIdList must not drop the window from the taskbar inventory.
    readonly property string rawId: model.WinIdList && model.WinIdList.length ? String(model.WinIdList[0]) : ""
    property string stableId: ""
    readonly property string id: stableId !== "" ? stableId : rawId
    onRawIdChanged: if (rawId !== "") stableId = rawId
    Component.onCompleted: if (rawId !== "") stableId = rawId
    readonly property string title: String(model.display)
    readonly property string appId: String(model.AppId || "")
    readonly property string appName: String(model.AppName || appId)
    readonly property var icon: model.decoration
    readonly property bool hasIcon: icon !== undefined && icon !== null && String(icon) !== ""
    readonly property int pid: model.AppPid || 0
    readonly property bool active: !!model.IsActive
    readonly property bool minimized: !!model.IsMinimized
    readonly property bool maximized: !!model.IsMaximized
    readonly property bool fullscreen: !!model.IsFullScreen
    readonly property bool isWindow: !!model.IsWindow
    readonly property bool capturable: !model.IsExcludedFromCapture
    readonly property bool reportsNewInstance: !!model.CanLaunchNewInstance
    readonly property bool canLaunchNewInstance: reportsNewInstance
                                                || (!!adapter && adapter.canOpenNewWindow(appId))
    readonly property rect geometry: model.Geometry || Qt.rect(0, 0, 0, 0)
    readonly property var screenGeometry: model.ScreenGeometry
    readonly property int workspace: adapter ? adapter.desktopNumber(model.VirtualDesktops) : 0
    readonly property bool onAllWorkspaces: !!model.IsOnAllVirtualDesktops

    function row() { return adapter.tasks.makeModelIndex(index) }
    function activate() { adapter.tasks.requestActivate(row()) }
    function minimize() { if (!minimized) adapter.tasks.requestToggleMinimized(row()) }
    function restore() { adapter.tasks.requestActivate(row()) }
    function toggleMaximized() { adapter.tasks.requestToggleMaximized(row()) }
    function close() { adapter.tasks.requestClose(row()) }
    function newInstance() {
        if (!canLaunchNewInstance) return
        if (reportsNewInstance) adapter.tasks.requestNewInstance(row())
        else adapter.openNewWindow(appId)
    }
    function sendTo(number) {
        var ids = adapter.desktops.desktopIds
        if (number < ids.length) adapter.tasks.requestVirtualDesktops(row(), [ids[number]])
        else adapter.tasks.requestNewVirtualDesktop(row())
    }
    function canSend() { return !!model.IsVirtualDesktopsChangeable }
    function toggleCaptureExclusion() { adapter.tasks.requestToggleExcludeFromCapture(row()) }
    // Tell the compositor where this window's preview is drawn. item covers
    // the preview, and an empty rect withdraws it.
    function publishPreviewGeometry(rect, item) { adapter.tasks.requestPublishDelegateGeometry(row(), rect, item) }
}
