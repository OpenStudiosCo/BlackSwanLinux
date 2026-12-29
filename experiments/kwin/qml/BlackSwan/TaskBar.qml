import QtQuick

// Horizontal taskbar of persistent window previews over a compositor adapter.
Item {
    id: bar

    required property var adapter
    property bool suspended: false
    property var cells: []
    property url testHarness: ""

    Loader {
        active: bar.testHarness.toString() !== ""
        source: bar.testHarness
        onLoaded: item.bar = bar
    }

    readonly property real cellMax: {
        var n = Math.max(1, cells.length)
        return Math.max(8, Math.min((height - 16) * 2, (width - 8) / n - 12))
    }

    implicitWidth: row.width + 8
    implicitHeight: 116
    height: implicitHeight

    Row {
        id: row
        anchors.horizontalCenter: parent.horizontalCenter
        height: parent.height
        spacing: 4
    }

    Component {
        id: cellComponent
        TaskCell {}
    }

    Instantiator {
        id: handles
        model: bar.adapter.windows
        delegate: bar.adapter.windowHandle
        onObjectAdded: function(index, handle) {
            handle.adapter = bar.adapter
            var cell = cellComponent.createObject(row, { handle: handle, bar: bar })
            bar.cells.push(cell)
            bar.reindex()
        }
        onObjectRemoved: function(index, handle) {
            for (var i = 0; i < bar.cells.length; i++) {
                if (bar.cells[i].handle === handle) {
                    var cell = bar.cells.splice(i, 1)[0]
                    cell.destroy()
                    break
                }
            }
            bar.reindex()
        }
    }

    function reindex() {
        cells.sort(function(a, b) { return a.handle.index - b.handle.index })
        cellsChanged()
    }

    function find(id) {
        for (var i = 0; i < cells.length; i++)
            if (cells[i].handle.id === id) return cells[i]
        return null
    }

    function snapshot() {
        var list = []
        for (var i = 0; i < cells.length; i++) {
            var c = cells[i], h = c.handle, p = c.preview
            if (!h.isWindow) continue
            var drawn = p ? p.mapToItem(null, p.drawnRect.x, p.drawnRect.y) : Qt.point(0, 0)
            var size = p ? p.drawnRect : Qt.rect(0, 0, 0, 0)
            list.push({
                id: h.id, title: h.title, app_id: h.appId, app_name: h.appName,
                icon: h.hasIcon ? "window" : "", pid: h.pid, active: h.active,
                minimized: h.minimized, maximized: h.maximized, workspace: h.workspace,
                geometry: [h.geometry.x, h.geometry.y, h.geometry.width, h.geometry.height],
                cell: [c.mapToItem(null, 0, 0).x, c.mapToItem(null, 0, 0).y, c.width, c.height],
                preview: {
                    ready: p ? p.ready : false,
                    source: p ? [p.sourceSize.width, p.sourceSize.height] : [0, 0],
                    drawn: [drawn.x, drawn.y, size.width, size.height],
                    path: p ? p.path : "none",
                    attempts: p ? p.attempts : 0
                }
            })
        }
        return list
    }

    // Test entry point; every action below is also reachable from the UI.
    function command(verb, id, arg) {
        if (verb === "list") return JSON.stringify({ ok: true, suspended: suspended, workspace: adapter.currentDesktop, windows: snapshot() })
        if (verb === "suspend") { suspended = id === "1"; return JSON.stringify({ ok: true }) }
        var c = find(id)
        if (!c) return JSON.stringify({ ok: false, error: "unknown window" })
        var h = c.handle
        switch (verb) {
        case "activate": h.activate(); break
        case "minimize": h.minimize(); break
        case "restore": h.restore(); break
        case "maximize": h.toggleMaximized(); break
        case "close": h.close(); break
        case "send": h.sendTo(parseInt(arg)); break
        case "menu":
            c.menuControl.popup()
            return JSON.stringify({ ok: true, open: c.menuControl.visible, items: c.menuItems() })
        case "menu_pick": return JSON.stringify({ ok: c.pickMenu(arg) })
        default: return JSON.stringify({ ok: false, error: "unknown command" })
        }
        return JSON.stringify({ ok: true })
    }

    function previewOf(id) {
        var c = find(id)
        return c ? c.preview : null
    }
}
