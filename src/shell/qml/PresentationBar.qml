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
    property var placement: null

    PresentationController {
        id: controller
    }

    function nudgeCell(cell, delta) {
        if (!bar.organisation || !cell) return
        bar.organisation.moveBy(bar.entryIdForCell(cell), delta)
        bar.applyOrganisation()
        bar.relayout()
        if (bar.servicesHost && bar.servicesHost.saveOrganisation)
            bar.servicesHost.saveOrganisation()
    }

    function stackAction(cell) {
        if (!bar.organisation || !cell) return
        if (cell.stackId) {
            bar.organisation.detach(cell.handle.id)
        } else {
            var visible = bar.visibleCells()
            var at = visible.indexOf(cell)
            var other = visible[at + 1] || visible[at - 1]
            if (other) bar.organisation.group(cell.handle.id, other.handle.id)
        }
        bar.applyOrganisation()
        bar.relayout()
        if (bar.servicesHost && bar.servicesHost.saveOrganisation)
            bar.servicesHost.saveOrganisation()
    }

    function ungroupStack(stackId) {
        if (!bar.organisation) return
        bar.organisation.ungroup(stackId)
        if (bar.expandedStack === stackId) {
            bar.expandedStack = ""
            bar.expandedRepresentative = ""
        }
        bar.applyOrganisation()
        bar.relayout()
        if (bar.servicesHost && bar.servicesHost.saveOrganisation)
            bar.servicesHost.saveOrganisation()
    }

    function collapseStack() {
        if (bar.expandedStack === "")
            return
        bar.expandedStack = ""
        bar.expandedRepresentative = ""
        bar.applyOrganisation()
        bar.relayout()
        if (bar.servicesHost && bar.servicesHost.syncStackFlyout)
            bar.servicesHost.syncStackFlyout()
    }

    function toggleStack(stackId) {
        if (bar.expandedStack === stackId) {
            bar.collapseStack()
            return
        }
        if (bar.servicesHost && bar.servicesHost.dismissTransient)
            bar.servicesHost.dismissTransient("stack")
        else if (bar.expandedStack !== "")
            bar.collapseStack()
        var representative = bar.find(bar.representativeId(stackId))
        if (representative && bar.servicesHost && bar.servicesHost.stackFlyoutAnchor !== undefined) {
            var host = bar.Window.window
            var at = representative.mapToItem(host && host.contentItem ? host.contentItem : null, 0, 0)
            bar.servicesHost.stackFlyoutAnchor = bar.vertical ? at.y + representative.height / 2
                                                             : at.x + representative.width / 2
        }
        bar.expandedRepresentative = bar.representativeId(stackId)
        bar.expandedStack = stackId
        bar.applyOrganisation()
        bar.relayout()
        if (bar.servicesHost && bar.servicesHost.syncStackFlyout)
            bar.servicesHost.syncStackFlyout()
        if (bar.servicesHost && bar.servicesHost.focusDismiss)
            bar.servicesHost.focusDismiss()
    }

    function closeMenus() {
        for (var i = 0; i < cells.length; i++)
            if (cells[i].closeMenu) cells[i].closeMenu()
        menuOpen = false
    }

    function moveFocus(cell, step) {
        var visible = []
        for (var i = 0; i < cells.length; i++)
            if (bar.cellPresentedOnTaskbar ? bar.cellPresentedOnTaskbar(cells[i])
                    : (cells[i].handle.isWindow && cells[i].visible)) visible.push(cells[i])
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
        entry.title_visible = !!(c.titlesShown)
        entry.title_rect = c.titleWindowRect ? c.titleWindowRect() : []
        entry.title_polygon = c.titleWindowPolygon ? c.titleWindowPolygon() : []
        entry.face_polygon = c.renderedFaceWindowPolygon ? c.renderedFaceWindowPolygon() : []
        entry.accessible_name = c.accessibleName || ""
        entry.hovered = !!c.hovered
        entry.z = c.z
        entry.active = !!(c.handle && c.handle.active)
    }

    extendCommand: function(verb, id, arg) {
        switch (verb) {
        case "layout":
            return bar.servicesHost ? bar.servicesHost.layoutState() : { ok: false, error: "layout unavailable" }
        case "showdesktop":
            if (!bar.servicesHost || !bar.servicesHost.showDesktopControl) return { ok: false, error: "show desktop unavailable" }
            if (id === "toggle") bar.servicesHost.showDesktopControl.toggle()
            else if (id === "1" || id === "show") bar.servicesHost.showDesktopControl.setActive(true)
            else if (id === "0" || id === "restore") bar.servicesHost.showDesktopControl.setActive(false)
            else bar.servicesHost.showDesktopControl.refresh()
            return { ok: true, active: bar.servicesHost.showDesktopControl.active, available: bar.servicesHost.showDesktopControl.available }
        case "inventory":
            return bar.inventorySnapshot()
        case "organise":
            if (!bar.organisation) return { ok: false, error: "organisation unavailable" }
            if (id === "move") {
                var move = (arg || "").split(",")
                bar.organisation.move(move[0], parseInt(move[1]))
            } else if (id === "nudge") {
                var nudge = (arg || "").split(",")
                bar.organisation.moveBy(nudge[0], parseInt(nudge[1]))
            } else if (id === "group") {
                var pair = (arg || "").split(",")
                bar.organisation.group(pair[0], pair[1])
            } else if (id === "add") {
                var add = (arg || "").split(",")
                bar.organisation.addToStack(add[0], add[1])
            } else if (id === "detach") bar.organisation.detach(arg)
            else if (id === "ungroup") bar.organisation.ungroup(arg)
            else if (id === "expand") bar.toggleStack(arg)
            else if (id === "collapse") bar.collapseStack()
            bar.applyOrganisation()
            bar.relayout()
            if (bar.servicesHost.saveOrganisation) bar.servicesHost.saveOrganisation()
            return { ok: true, entries: bar.organisation.entries, order: bar.organisation.orderedWindowIds() }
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
                    bar.servicesHost.desktopSurface.placeDesktopMenu(parseInt(at[0]), parseInt(at[1]))
                } else if (arg === "0" || arg === "1") {
                    menu.visible = arg === "1"
                }
            }
            else if (id === "action") bar.servicesHost.desktopAction(arg)
            else if (id === "treatment") bar.servicesHost.desktopConfig.treatment = arg
            else if (id === "height") bar.servicesHost.desktopConfig.taskbarHeight = parseInt(arg)
            else if (id === "layout") bar.servicesHost.desktopConfig.taskbarLayout = arg
            else if (id === "angled") bar.servicesHost.desktopConfig.taskbarAngledStyle = arg
            else if (id === "angled_yaw") bar.servicesHost.desktopConfig.taskbarAngledYaw = parseFloat(arg)
            else if (id === "angled_pitch") bar.servicesHost.desktopConfig.taskbarAngledPitch = parseFloat(arg)
            else if (id === "isometric_preset") bar.servicesHost.desktopConfig.applyIsometricPreset(arg)
            else if (id === "isometric_material") bar.servicesHost.desktopConfig.taskbarIsometricMaterial = arg
            else if (id === "isometric_face") bar.servicesHost.desktopConfig.taskbarIsometricFace = parseFloat(arg)
            else if (id === "isometric_reset") bar.servicesHost.desktopConfig.restoreIsometricDefaults()
            else if (id === "composition") bar.servicesHost.desktopConfig.taskbarComposition = arg
            else if (id === "edge") bar.servicesHost.desktopConfig.taskbarEdge = arg
            else if (id === "sizing") bar.servicesHost.desktopConfig.taskbarSizing = arg
            else if (id === "appearance") bar.servicesHost.desktopConfig.appearanceMode = arg
            else if (id === "effects") bar.servicesHost.desktopConfig.effectsLevel = arg
            else if (id === "glow") bar.servicesHost.desktopConfig.glowIntensity = parseFloat(arg)
            else if (id === "reactive") bar.servicesHost.desktopConfig.reactiveIllumination = arg === "1" || arg === "true"
            else if (id === "materialisation") bar.servicesHost.desktopConfig.materialisation = arg === "1" || arg === "true"
            else if (id === "stack_transitions") bar.servicesHost.desktopConfig.stackTransitions = arg === "1" || arg === "true"
            else if (id === "titles") {
                if (arg === "interaction" || arg === "always" || arg === "never")
                    bar.servicesHost.desktopConfig.bladeTitles = arg
                else
                    bar.servicesHost.desktopConfig.showWindowTitles = arg === "1" || arg === "true"
            }
            else if (id === "blade_titles") bar.servicesHost.desktopConfig.bladeTitles = arg
            else if (id === "blade_title_sharpness") bar.servicesHost.desktopConfig.bladeTitleSharpness = arg === "1" || arg === "true"
            else if (id === "visibility") bar.servicesHost.desktopConfig.taskbarVisibility = arg
            else if (id === "backplate") bar.servicesHost.desktopConfig.bladeBackplate = arg === "1" || arg === "true" || arg === "enabled"
            else if (id === "exposure") bar.servicesHost.desktopConfig.retractedExposure = parseInt(arg)
            else if (id === "reveal_delay") bar.servicesHost.desktopConfig.revealDelayMs = parseInt(arg)
            else if (id === "retract_delay") bar.servicesHost.desktopConfig.retractDelayMs = parseInt(arg)
            else if (id === "restore") bar.servicesHost.desktopConfig.restoreAppearance()
            var desktopMenu = bar.servicesHost.desktopSurface.desktopMenu
            var menuScreen = []
            if (desktopMenu.visible) {
                var mapped = desktopMenu.mapToGlobal(0, 0)
                menuScreen = [mapped.x, mapped.y, desktopMenu.width, desktopMenu.height]
            }
            return { ok: true, menu: desktopMenu.visible, menu_screen: menuScreen,
                     treatment: bar.servicesHost.desktopConfig.treatment,
                     height: bar.servicesHost.desktopConfig.taskbarHeight,
                     composition: bar.servicesHost.desktopConfig.taskbarComposition,
                     layout: bar.servicesHost.desktopConfig.taskbarLayout,
                     angled_style: bar.servicesHost.desktopConfig.taskbarAngledStyle,
                     isometric_preset: bar.servicesHost.desktopConfig.taskbarIsometricPreset,
                     isometric_material: bar.servicesHost.desktopConfig.taskbarIsometricMaterial,
                     isometric_face: bar.servicesHost.desktopConfig.taskbarIsometricFace,
                     edge: bar.servicesHost.desktopConfig.taskbarEdge,
                     sizing: bar.servicesHost.desktopConfig.taskbarSizing,
                     appearance: bar.servicesHost.desktopConfig.appearanceMode,
                     effects: bar.servicesHost.desktopConfig.effectsLevel,
                     glow: bar.servicesHost.desktopConfig.glowIntensity,
                     reactive: bar.servicesHost.desktopConfig.reactiveIllumination,
                     materialisation: bar.servicesHost.desktopConfig.materialisation,
                     stack_transitions: bar.servicesHost.desktopConfig.stackTransitions,
                     show_window_titles: bar.servicesHost.desktopConfig.showWindowTitles,
                     blade_titles: bar.servicesHost.desktopConfig.bladeTitles,
                     blade_title_sharpness: bar.servicesHost.desktopConfig.bladeTitleSharpness,
                     taskbar_visibility: bar.servicesHost.desktopConfig.taskbarVisibility,
                     blade_backplate: bar.servicesHost.desktopConfig.bladeBackplate,
                     retracted_exposure: bar.servicesHost.desktopConfig.retractedExposure,
                     reveal_delay_ms: bar.servicesHost.desktopConfig.revealDelayMs,
                     retract_delay_ms: bar.servicesHost.desktopConfig.retractDelayMs }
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
            else if (verb === "representation") {
                c.setRepresentation(arg)
                bar.applyOrganisation()
                bar.relayout()
            }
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
