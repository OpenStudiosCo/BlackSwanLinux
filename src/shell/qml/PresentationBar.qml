import QtQuick
import BlackSwan.Presentation 1.0
import "../../platform/kde/theme"

// Scheduled taskbar extended with presentation behaviour.
ScheduledBar {
    id: bar

    readonly property alias presentation: controller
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
    function publishPreviewGeometry() { publisher.restart() }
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
        case "manager":
            if (!bar.servicesHost || !bar.servicesHost.openManager) return { ok: false, error: "manager unavailable" }
            if (id === "open") bar.servicesHost.openManager(arg || "Overview")
            else if (id === "close") bar.servicesHost.closeManager()
            else if (id === "view") bar.servicesHost.openManager(arg)
            else if (id === "panel") bar.servicesHost.setManagerPanel(arg)
            else if (id === "query") bar.servicesHost.setManagerQuery(arg)
            else if (id === "select") bar.servicesHost.selectManager(arg)
            else if (id === "expand") bar.servicesHost.expandManager(arg)
            return bar.servicesHost.managerState()
        case "wallpaper":
            if (!bar.servicesHost || !bar.servicesHost.wallpaperState) return { ok: false, error: "wallpaper unavailable" }
            if (id === "image") bar.servicesHost.desktopConfig.wallpaperImage = arg
            else if (id === "mode") bar.servicesHost.desktopConfig.wallpaperMode = arg
            else if (id === "color") bar.servicesHost.desktopConfig.backgroundColor = arg
            else if (id === "restore") bar.servicesHost.desktopConfig.restoreAppearance()
            return bar.servicesHost.wallpaperState()
        case "desktop":
            if (!bar.servicesHost) return { ok: false, error: "desktop unavailable" }
            if (id === "menu") {
                var menu = bar.servicesHost.desktopSurface.desktopMenu
                if (arg.indexOf(",") >= 0) {
                    var at = arg.split(",")
                    menu.x = parseInt(at[0])
                    menu.y = parseInt(at[1])
                    menu.visible = true
                } else {
                    menu.visible = arg !== "0"
                }
            }
            else if (id === "action") bar.servicesHost.desktopAction(arg)
            else if (id === "treatment") bar.servicesHost.desktopConfig.treatment = arg
            else if (id === "height") bar.servicesHost.desktopConfig.taskbarHeight = parseInt(arg)
            else if (id === "layout") bar.servicesHost.desktopConfig.taskbarLayout = arg
            else if (id === "restore") bar.servicesHost.desktopConfig.restoreAppearance()
            return { ok: true, menu: bar.servicesHost.desktopSurface.desktopMenu.visible, treatment: bar.servicesHost.desktopConfig.treatment,
                     height: bar.servicesHost.desktopConfig.taskbarHeight }
        case "launch":
            if (!bar.servicesHost || !bar.servicesHost.launchOperation)
                return { ok: false, error: "launch unavailable" }
            return bar.servicesHost.launchOperation(id, arg, "")
        case "theme":
            var applied = true
            if (id === "scheme") applied = Theme.session.applyColorScheme(arg)
            else if (id === "icons") applied = Theme.session.applyIconTheme(arg)
            else if (id === "font") {
                var at = arg.lastIndexOf(":")
                applied = Theme.session.applyFont(arg.substring(0, at), parseInt(arg.substring(at + 1)))
            } else if (id === "fixed") {
                var fat = arg.lastIndexOf(":")
                applied = Theme.session.applyFixedFont(arg.substring(0, fat), parseInt(arg.substring(fat + 1)))
            } else if (id === "accent") {
                applied = Theme.session.applyAccentColor(arg)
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
        case "tray":
            if (!bar.servicesHost || !bar.servicesHost.trayState) return { ok: false, error: "tray unavailable" }
            if (id === "quick") bar.servicesHost.setQuickOpen(arg !== "0")
            else if (id === "config") bar.servicesHost.setConfigOpen(arg !== "0")
            else if (id === "audio") {
                var audio = arg.split(",")
                bar.servicesHost.session.testAudio(parseFloat(audio[0]), audio[1] === "1", audio[2] || "")
            } else if (id === "network") {
                var net = arg.split(",")
                bar.servicesHost.session.testNetwork(net[0] === "1", net[1] === "1", net[2] || "", net[3] || "", parseInt(net[4] || "-1"))
            } else if (id === "power") {
                var power = arg.split(",")
                bar.servicesHost.session.testPower(power[0] === "1", power[1] === "1", power[2] === "1", parseInt(power[3] || "-1"), parseInt(power[4] || "-1"))
            } else if (id === "add") bar.servicesHost.session.testTrayAdd(arg.split(",")[0], arg.split(",")[1] || arg, arg.split(",")[2] || "Active")
            else if (id === "remove") bar.servicesHost.session.testTrayRemove(arg)
            else if (id === "restart") bar.servicesHost.session.testRestart()
            else if (id === "clock") bar.servicesHost.session.refreshClock()
            else if (id === "activate") bar.servicesHost.session.tray.activate(arg)
            else if (id === "secondary") bar.servicesHost.session.tray.secondaryActivate(arg)
            else if (id === "menu") bar.servicesHost.openTrayMenu(arg)
            else if (id === "pick") bar.servicesHost.session.tray.triggerMenu(bar.servicesHost.trayMenuId, parseInt(arg))
            var tray = bar.servicesHost.trayState()
            tray.action = bar.servicesHost.session.testTrayAction()
            return tray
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
