import QtQuick
import BlackSwan.Presentation 1.0
import "../../platform/kde/theme"

// Scheduled taskbar extended with presentation behaviour.
ScheduledBar {
    id: bar

    readonly property alias presentation: controller
    property var config: null
    cellDelegate: presentationCell
    property Item menuHost: null
    property bool menuOpen: false
    property real menuHeight: 0
    property real menuLimit: 0

    PresentationController {
        id: controller
    }

    function moveFocus(cell, step) {
        var visible = []
        for (var i = 0; i < cells.length; i++)
            if (cells[i].handle.isWindow && cells[i].visible) visible.push(cells[i])
        var at = visible.indexOf(cell)
        if (at < 0 || !visible.length) return
        var next = visible[(at + step + visible.length) % visible.length]
        next.forceActiveFocus()
        bar.reveal(next)
    }

    function scaleOf(geometry) {
        var screen = Qt.application.screens[outputOf(geometry)]
        return screen ? screen.devicePixelRatio : 1
    }

    // One coalescing timer publishes every cell's landing geometry, as the
    // Plasma task manager does.
    function publishLater() { publisher.restart() }
    Timer {
        id: publisher
        interval: 16
        onTriggered: {
            for (var i = 0; i < bar.cells.length; i++) bar.cells[i].publish()
        }
    }
    onViewportXChanged: publishLater()
    onWidthChanged: publishLater()
    onCellsChanged: publishLater()
    Connections {
        target: bar.Window.window
        function onXChanged() { bar.publishLater() }
        function onYChanged() { bar.publishLater() }
        function onHeightChanged() { bar.publishLater() }
    }

    Component {
        id: presentationCell
        PresentationCell {}
    }

    describeCell: function(c, entry) {
        entry.maximized = c.handle.maximized
        entry.elsewhere = c.elsewhere
        entry.look = c.look()
        entry.controls = c.controls()
        entry.presentation = c.presentation.report()
        entry.presentation.published = c.published
        entry.application_id = c.applicationId
        entry.representation = c.representation
        entry.hidden = c.representation === "hidden"
    }

    extendCommand: function(verb, id, arg) {
        switch (verb) {
        case "layout":
            return bar.servicesHost ? bar.servicesHost.layoutState() : { ok: false, error: "layout unavailable" }
        case "theme":
            var applied = true
            if (id === "scheme") applied = Theme.session.applyColorScheme(arg)
            else if (id === "icons") applied = Theme.session.applyIconTheme(arg)
            else if (id === "font") {
                var at = arg.lastIndexOf(":")
                applied = Theme.session.applyFont(arg.substring(0, at), parseInt(arg.substring(at + 1)))
            }
            return { ok: applied, theme: Theme.describe() }
        case "presentation":
            if (id === "default") controller.defaultMode = arg
            else if (id === "animations") controller.animations = arg === "1"
            else if (id === "duration") controller.duration = parseInt(arg)
            else if (id === "target") {
                var t = arg.split("x")
                controller.setTarget(parseFloat(t[0]), parseFloat(t[1]))
            }
            return { ok: true, presentation: controller.describe() }
        case "config":
            if (!config) return { ok: false, error: "config unavailable" }
            if (id === "reload") config.reload()
            return { ok: !!config.loaded, path: config.path, error: config.error, text: config.describe() }
        case "activate":
        case "restore":
        case "minimize":
        case "choice":
        case "representation":
        case "menu":
        case "focus":
        case "close":
        case "new":
            var c = bar.find(id)
            if (!c) return { ok: false, error: "unknown window" }
            if (verb === "minimize") c.hide()
            else if (verb === "choice") c.setPreviewChoice(arg)
            else if (verb === "representation") c.setRepresentation(arg)
            else if (verb === "focus") c.forceActiveFocus()
            else if (verb === "close") c.handle.close()
            else if (verb === "new") c.handle.newInstance()
            else if (verb === "menu") {
                var picked = true
                if (arg && arg.indexOf("limit:") === 0) bar.menuLimit = parseFloat(arg.substring(6))
                else if (arg === "open") c.openMenu()
                else if (arg === "close") c.closeMenu()
                else if (arg) picked = c.pickMenu(arg)
                return { ok: picked, items: c.menuState(), height: c.menu.implicitHeight, layout: c.menuLayout() }
            }
            else c.show()
            return { ok: true }
        }
        return null
    }
}
