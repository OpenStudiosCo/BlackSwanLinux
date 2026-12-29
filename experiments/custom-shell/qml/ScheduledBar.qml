import QtQuick
import BlackSwan.Capture 1.0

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
        var n = Math.max(1, cells.length)
        var room = availableWidth > 0 ? availableWidth : width
        return Math.max(40, Math.min((height - 16) * 2, (room - 8) / n - 12))
    }

    implicitWidth: row.width + 8
    implicitHeight: 116
    height: implicitHeight
    clip: true

    Row {
        id: row
        x: Math.max(4, (bar.width - width) / 2) - bar.viewportX
        height: parent.height
        spacing: 4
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
                minimized: h.minimized, workspace: h.workspace, fullscreen: !!h.model.IsFullScreen,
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
                                    locked: runtime.locked, windows: snapshot() })
        case "policy":
            return JSON.stringify({ ok: policy(id, parseFloat(arg) || 10), policy: runtime.describe() })
        case "configure": return JSON.stringify({ ok: runtime.configure(id, arg) })
        case "retain": runtime.retainStream = id === "1"; return JSON.stringify(ok)
        case "bar": taskbarShown = id === "1"; visible = taskbarShown; return JSON.stringify(ok)
        case "pointer": pointerHover = id === "1"; return JSON.stringify(ok)
        case "hover": hoverOverride = id === "-" ? "" : id; return JSON.stringify(ok)
        case "scroll": viewportX = parseFloat(id); return JSON.stringify(ok)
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
        case "exclude": adapter.tasks.requestToggleExcludeFromCapture(h.row()); break
        case "rebind": c.identityOverride = arg === "-" ? "" : arg; break
        case "fail": c.capture.failed(c.capture.generation, "injected failure"); break
        default: return JSON.stringify({ ok: false, error: "unknown command" })
        }
        return JSON.stringify(ok)
    }
}
