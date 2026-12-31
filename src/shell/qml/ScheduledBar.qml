import QtQuick
import BlackSwan.Capture 1.0
import "../../platform/kde/theme"

// Taskbar whose previews are driven by the capture runtime.
Item {
    id: bar

    required property var adapter
    property var cells: []
    property string testHarness: ""
    property string hoverOverride: ""
    // Benchmarks ignore the host pointer so that hover priority is deterministic.
    property bool pointerHover: true
    property real viewportX: 0
    property int output: 0
    property var servicesHost: null
    property bool servicesOpen: false
    property bool taskbarShown: true
    // Optional replacement for the preview cell and the width available to cells.
    property Component cellDelegate: null
    property real availableWidth: 0
    // Optional hooks for shells that extend this bar.
    property var describeCell: null
    property var extendCommand: null
    readonly property alias runtime: runtime

    CaptureRuntime {
        id: runtime
        taskbarVisible: bar.taskbarShown
        taskbarOutput: bar.output
    }

    StreamGraveyard {
        id: graveyard
    }
    readonly property alias graveyard: graveyard

    Connections {
        target: bar.Window.window
        function onFrameSwapped() { runtime.swapped() }
    }

    Loader {
        active: bar.testHarness !== ""
        source: bar.testHarness
        onLoaded: item.bar = bar
    }

    readonly property real cellMax: {
        var n = 0
        for (var i = 0; i < cells.length; i++)
            if (cells[i].visible) n++
        n = Math.max(1, n)
        var room = availableWidth > 0 ? availableWidth : width
        return Math.max(40, Math.min((height - 16) * 2, (room - 8) / n - 12))
    }

    property int preferredHeight: 116
    property int cellSpacing: 4
    implicitWidth: row.width + 8
    implicitHeight: preferredHeight
    height: implicitHeight
    clip: true

    readonly property bool overflowing: row.width + 8 > width + 0.5
    readonly property real maxViewport: Math.max(0, flick.contentWidth - flick.width)
    readonly property bool canScrollLeft: overflowing && viewportX > 1
    readonly property bool canScrollRight: overflowing && viewportX < maxViewport - 1

    function clampViewport(x) {
        var next = overflowing ? Math.max(0, Math.min(maxViewport, x)) : 0
        if (Math.abs(flick.contentX - next) > 0.5) flick.contentX = next
        viewportX = flick.contentX
    }

    function reveal(cell) {
        if (!cell) return
        if (!overflowing) {
            clampViewport(0)
            return
        }
        var at = cell.mapToItem(flick, 0, 0)
        if (at.x < 4) clampViewport(viewportX + at.x - 4)
        else if (at.x + cell.width > flick.width - 4) clampViewport(viewportX + at.x + cell.width - flick.width + 4)
    }

    function overflowState() {
        var origin = flick.mapToItem(null, 0, 0)
        return { active: overflowing, viewport: viewportX, max: maxViewport,
                 left: canScrollLeft, right: canScrollRight,
                 area: [origin.x, origin.y, flick.width, flick.height] }
    }

    Flickable {
        id: flick
        anchors.fill: parent
        clip: true
        contentWidth: Math.max(width, row.width + 8)
        contentHeight: height
        flickableDirection: Flickable.HorizontalFlick
        boundsBehavior: Flickable.StopAtBounds
        interactive: bar.overflowing
        onContentXChanged: bar.viewportX = contentX
        onWidthChanged: bar.clampViewport(contentX)
        onContentWidthChanged: bar.clampViewport(contentX)

        WheelHandler {
            acceptedDevices: PointerDevice.Mouse | PointerDevice.TouchPad
            onWheel: function(event) {
                var delta = event.pixelDelta.x !== 0 ? event.pixelDelta.x
                            : event.pixelDelta.y !== 0 ? event.pixelDelta.y
                            : event.angleDelta.x !== 0 ? event.angleDelta.x / 2
                            : event.angleDelta.y / 2
                bar.clampViewport(bar.viewportX - delta)
            }
        }

        Row {
            id: row
            x: bar.overflowing ? 4 : Math.max(4, (flick.width - width) / 2)
            height: flick.height
            spacing: bar.cellSpacing
        }
    }

    Rectangle {
        anchors.left: parent.left
        anchors.top: parent.top
        anchors.bottom: parent.bottom
        width: 18
        visible: bar.canScrollLeft
        gradient: Gradient {
            orientation: Gradient.Horizontal
            GradientStop { position: 0; color: Theme.surface }
            GradientStop { position: 1; color: "transparent" }
        }
    }
    Rectangle {
        anchors.right: parent.right
        anchors.top: parent.top
        anchors.bottom: parent.bottom
        width: 18
        visible: bar.canScrollRight
        gradient: Gradient {
            orientation: Gradient.Horizontal
            GradientStop { position: 0; color: "transparent" }
            GradientStop { position: 1; color: Theme.surface }
        }
    }

    Component {
        id: cellComponent
        ScheduledCell {}
    }

    Instantiator {
        model: bar.adapter.windows
        delegate: bar.adapter.windowHandle
        onObjectAdded: function(index, handle) {
            handle.adapter = bar.adapter
            bar.cells.push((bar.cellDelegate || cellComponent).createObject(row, { handle: handle, bar: bar }))
            bar.cellsChanged()
        }
        onObjectRemoved: function(index, handle) {
            for (var i = 0; i < bar.cells.length; i++) {
                if (bar.cells[i].handle === handle) {
                    var cell = bar.cells.splice(i, 1)[0]
                    cell.capture.close()
                    cell.destroy()
                    break
                }
            }
            bar.cellsChanged()
        }
    }

    function outputOf(geometry) {
        if (!geometry) return 0
        var screens = Qt.application.screens
        for (var i = 0; i < screens.length; i++)
            if (screens[i].virtualX === geometry.x && screens[i].virtualY === geometry.y) return i
        return 0
    }

    function find(id) {
        for (var i = 0; i < cells.length; i++)
            if (cells[i].handle.id === id) return cells[i]
        return null
    }

    function snapshot() {
        var list = []
        for (var i = 0; i < cells.length; i++) {
            var c = cells[i], h = c.handle, v = c.view
            if (!h.isWindow) continue
            var p = c.capture.report()
            var d = v.drawnRect, at = v.mapToItem(null, d.x, d.y)
            p.ready = p.content === "live"
            p.source = [v.sourceSize.width, v.sourceSize.height]
            p.drawn = [at.x, at.y, d.width, d.height]
            p.path = v.path
            var o = c.mapToItem(null, 0, 0)
            list.push({
                id: h.id, title: h.title, app_id: h.appId, pid: h.pid, active: h.active,
                minimized: h.minimized, workspace: h.workspace, fullscreen: h.fullscreen,
                geometry: [h.geometry.x, h.geometry.y, h.geometry.width, h.geometry.height],
                cell: [o.x, o.y, c.width, c.height], preview: p
            })
            if (describeCell) describeCell(c, list[list.length - 1])
        }
        return list
    }

    function policy(name, limit) {
        if (name === "scheduled") return runtime.setOverride("")
        if (name === "limited") return runtime.setOverride("limited", limit)
        var dash = name.indexOf("-")
        if (dash > 0) {
            var kind = name.substring(0, dash)
            return runtime.setOverride(kind === "rate" ? "limited" : kind, parseFloat(name.substring(dash + 1)))
        }
        return runtime.setOverride(name)
    }

    // Entry point for instrumentation. Every verb maps onto a runtime or window action.
    function command(verb, id, arg) {
        if (extendCommand) {
            var extended = extendCommand(verb, id, arg)
            if (extended) return JSON.stringify(extended)
        }
        var ok = { ok: true }
        switch (verb) {
        case "list":
            return JSON.stringify({ ok: true, workspace: adapter.currentDesktop, visible: taskbarShown,
                                    locked: runtime.locked, overflow: overflowState(), windows: snapshot() })
        case "policy":
            return JSON.stringify({ ok: policy(id, parseFloat(arg) || 10), policy: runtime.describe() })
        case "configure": return JSON.stringify({ ok: runtime.configure(id, arg) })
        case "retain": runtime.retainStream = id === "1"; return JSON.stringify(ok)
        case "bar": taskbarShown = id === "1"; visible = taskbarShown; return JSON.stringify(ok)
        case "pointer": pointerHover = id === "1"; return JSON.stringify(ok)
        case "hover": hoverOverride = id === "-" ? "" : id; return JSON.stringify(ok)
        case "scroll":
            clampViewport(parseFloat(id))
            return JSON.stringify({ ok: true, overflow: overflowState() })
        case "reveal":
            reveal(find(id))
            return JSON.stringify({ ok: true, overflow: overflowState() })
        case "battery": runtime.batterySaving = id === "1"; return JSON.stringify(ok)
        case "pressure": runtime.pressure = parseFloat(id); return JSON.stringify(ok)
        case "services":
            if (!servicesHost) return JSON.stringify({ ok: false, error: "services unavailable" })
            if (id === "list") return JSON.stringify(servicesHost.servicesState())
            if (id === "open") { servicesHost.setServicesOpen(true); return JSON.stringify(servicesHost.servicesState()) }
            if (id === "close") { servicesHost.setServicesOpen(false); return JSON.stringify(servicesHost.servicesState()) }
            if (id === "launch") {
                var launched = servicesHost.launchApplication(arg)
                var state = servicesHost.servicesState()
                state.ok = launched
                return JSON.stringify(state)
            }
            if (id === "activate") {
                var activated = servicesHost.activateWindow ? servicesHost.activateWindow(arg) : false
                var activatedState = servicesHost.servicesState()
                activatedState.ok = activated
                return JSON.stringify(activatedState)
            }
            if (id === "show") {
                var shown = servicesHost.showApplication ? servicesHost.showApplication(arg) : false
                var shownState = servicesHost.servicesState()
                shownState.ok = shown
                return JSON.stringify(shownState)
            }
            return JSON.stringify({ ok: false, error: "unknown services command" })
        }
        var c = find(id)
        if (!c) return JSON.stringify({ ok: false, error: "unknown window" })
        var h = c.handle
        switch (verb) {
        case "activate": h.activate(); break
        case "minimize": h.minimize(); break
        case "restore": h.restore(); break
        case "close": h.close(); break
        case "retry": c.capture.retry(); break
        case "exclude": h.toggleCaptureExclusion(); break
        case "rebind": c.identityOverride = arg === "-" ? "" : arg; break
        case "fail": c.capture.failed(c.capture.generation, "injected failure"); break
        default: return JSON.stringify({ ok: false, error: "unknown command" })
        }
        return JSON.stringify(ok)
    }
}
