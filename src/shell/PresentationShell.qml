import QtQuick
import QtCore
import org.kde.layershell 1.0 as LayerShell
import BlackSwan 1.0
import BlackSwan.Presentation 1.0
import BlackSwan.Services 1.0
import BlackSwan.Config 1.0
import BlackSwan.Session 1.0
import "qml"
import "../platform/kde/theme"

// M3.3 experimental taskbar with responsive presentation.
Window {
    id: shell

    property string testHarness: ""
    readonly property int closedHeight: desktopConfig.taskbarHeight
    readonly property string composition: desktopConfig.taskbarComposition || "compact"
    readonly property bool islands: composition === "floating-islands"
    readonly property bool fullWidth: composition === "full-width"
    readonly property bool floatingBar: !fullWidth
    property bool servicesOpen: false
    property bool quickOpen: false
    property bool configOpen: false
    property bool managerOpen: false
    property bool taskbarMenuOpen: false
    readonly property var session: DesktopSession
    readonly property var showDesktopControl: showDesktop
    readonly property var desktopSurface: desktop
    // Composition supplies the window adapter. Tests inject a fixture adapter.
    property var adapter: null

    visible: true
    flags: Qt.FramelessWindowHint
    color: "transparent"
    readonly property int expectedWidth: fullWidth || islands ? Screen.width : Screen.width - 24
    width: expectedWidth
    // A configure sent before an output scale change can leave the old width.
    property int widthRetries: 0
    onWidthChanged: if (width !== expectedWidth && widthRetries < 3) {
        widthRetries++
        Qt.callLater(function() { shell.width = Qt.binding(function() { return shell.expectedWidth }) })
    }
    Screen.onWidthChanged: widthRetries = 0
    PopupPlacement {
        id: popupPlacement
    }

    TaskbarOrganisation {
        id: organisation
    }

    TaskbarMetrics {
        id: metricsEngine
    }

    readonly property int visibleTaskCount: {
        organisation.revision
        bar.organisationTick
        bar.presentedTaskCount
        bar.cells
        if (bar.presentedTaskCount !== undefined)
            return bar.presentedTaskCount
        if (bar.logicalTaskCount)
            return bar.logicalTaskCount()
        if (bar.visibleCells)
            return bar.visibleCells().length
        var n = 0
        for (var i = 0; i < bar.cells.length; i++)
            if (bar.cells[i].handle && bar.cells[i].handle.isWindow && bar.cells[i].representation !== "hidden"
                    && !bar.cells[i].flyoutMember) n++
        return n
    }

    readonly property var metrics: metricsEngine.compute({
        composition: composition,
        height: closedHeight,
        screenWidth: Screen.width,
        screenHeight: Screen.height,
        margin: desktopConfig.taskbarMargin
    })
    readonly property int chromeHeight: metrics.chromeHeight
    // Keep the bar on the bottom edge when the layer surface grows for menus.
    readonly property real barY: height - closedHeight + metrics.chromeY
    readonly property real tasksFloor: visibleTaskCount > 0 ? Math.max(48, metrics.tasksMin || 48) : 0
    // Keep a reachable Tasks strip when the user's font enlarges the clock.
    readonly property real systemCeiling: {
        var floor = Math.max(48, tasksFloor)
        var show = metrics.showDesktop + 8 + debugWidth
        if (islands) {
            var centre = visibleTaskCount > 0 ? floor + metrics.pad * 2 : 0
            var gaps = metrics.islandGap * (visibleTaskCount > 0 ? 2 : 1)
            var room = width - metrics.edge * 2 - leftIslandWidth - centre - gaps - metrics.pad * 2
            return Math.max(show + metrics.clockWidth, room)
        }
        var left = metrics.pad + metrics.launcher + metrics.spacing * 2 + 1
        var right = metrics.pad + metrics.spacing + 1
        return Math.max(show + metrics.clockWidth, width - left - floor - right)
    }
    readonly property real measuredSystem: Math.min(
        tray.implicitWidth + showDesktopButton.width + 8 + debugWidth, systemCeiling)
    readonly property real measuredTasks: visibleTaskCount > 0 ? Math.max(48, bar.implicitWidth) : 48
    // Compact chrome must include both splits and the three region gaps so the
    // Tasks area can keep bar.implicitWidth without triggering overflow.
    readonly property real compactChrome: metrics.pad * 2 + metrics.launcher
        + metrics.spacing * 3 + 2 + measuredSystem
    readonly property real compactWidth: Math.min(width, Math.max(
        compactChrome + 48, compactChrome + measuredTasks))
    readonly property real compactX: Math.max(0, (width - compactWidth) / 2)
    readonly property real leftIslandWidth: metrics.pad * 2 + metrics.launcher
    readonly property real rightIslandWidth: metrics.pad * 2 + measuredSystem
    readonly property real centreIslandWidth: visibleTaskCount > 0
        ? Math.max(metrics.tasksMin + metrics.pad * 2, bar.implicitWidth + metrics.pad * 2) : 0
    readonly property var islandPlace: metricsEngine.placeIslands(width, leftIslandWidth, centreIslandWidth,
                                                                  rightIslandWidth, metrics.edge, metrics.islandGap)

    ShowDesktop {
        id: showDesktop
        onActiveChanged: {
            if (!showDesktop.active)
                return
            shell.dismissTransient("")
        }
    }

    function collapseStack() {
        if (bar.collapseStack)
            bar.collapseStack()
        else if (bar.expandedStack) {
            bar.expandedStack = ""
            bar.expandedRepresentative = ""
        }
    }

    function dismissTransient(keep) {
        if (keep !== "stack" && bar.expandedStack)
            shell.collapseStack()
        if (keep !== "menu" && bar.menuOpen)
            bar.closeMenus()
        if (keep !== "quick" && shell.quickOpen)
            shell.setQuickOpen(false)
        if (keep !== "config" && shell.configOpen)
            shell.setConfigOpen(false)
        if (keep !== "tray" && trayMenu.visible)
            shell.closeTrayMenu()
        if (keep !== "desktop-menu" && overlayMenu.visible)
            overlayMenu.visible = false
        if (keep !== "taskbar-menu" && shell.taskbarMenuOpen)
            shell.setTaskbarMenuOpen(false)
    }

    function focusDismiss() {
        keyCatcher.forceActiveFocus()
    }

    function saveOrganisation() {
        organisation.save(StandardPaths.writableLocation(StandardPaths.RuntimeLocation) + "/blackswan-taskbar.json")
    }

    function restoreOrganisation() {
        organisation.load(StandardPaths.writableLocation(StandardPaths.RuntimeLocation) + "/blackswan-taskbar.json")
        bar.syncOrganisation()
    }

    readonly property var stackMemberRow: stackFlyout.memberRow
    property real stackFlyoutAnchor: chrome.x + chrome.width / 2

    function syncStackFlyout() {
        stackFlyout.rebuild()
    }

    // Grow only enough for the open overlay. The exclusion zone stays at the
    // closed height so maximised windows do not jump. Growing to the full output
    // would intercept every click while a menu is visible.
    readonly property real menuRoom: bar.menuOpen
        ? Math.min(Screen.height - closedHeight, Math.max(140, Math.ceil(Math.max(bar.menuHeight, 1)) + 16))
        : 0
    readonly property real overlayRoom: bar.menuOpen ? menuRoom
        : quickOpen ? Math.min(Screen.height - closedHeight, quick.implicitHeight + 8)
        : configOpen ? Math.min(Screen.height - closedHeight, taskbarConfig.implicitHeight + 8)
        : trayMenu.visible ? Math.min(Screen.height - closedHeight, trayMenu.height + 8)
        : bar.expandedStack !== "" ? Math.min(Screen.height - closedHeight, stackFlyout.height + 16)
        : taskbarMenuOpen ? Math.min(Screen.height - closedHeight, taskbarMenu.implicitHeight + 8)
        : 0
    readonly property real isoRoom: desktopConfig.taskbarLayout === "angled"
                                    && desktopConfig.taskbarAngledStyle !== "perspective"
                                    ? Math.max(0, bar.isometricOverflow || 0) : 0
    height: closedHeight + Math.max(overlayRoom, isoRoom)
    title: "BlackSwan Taskbar"

    LayerShell.Window.layer: LayerShell.Window.LayerTop
    LayerShell.Window.anchors: (fullWidth || islands)
                               ? (LayerShell.Window.AnchorBottom | LayerShell.Window.AnchorLeft | LayerShell.Window.AnchorRight)
                               : LayerShell.Window.AnchorBottom
    LayerShell.Window.exclusionZone: closedHeight
    LayerShell.Window.keyboardInteractivity: LayerShell.Window.KeyboardInteractivityOnDemand
    LayerShell.Window.scope: "dock"
    LayerShell.Window.activateOnShow: false

    ApplicationCatalogue {
        id: inventory
    }

    ApplicationCatalog {
        id: catalog
        catalogue: inventory
    }

    ApplicationLauncher {
        id: launcher
        catalog: catalog
        catalogue: inventory
    }

    SystemMonitor {
        id: monitor
    }

    RelationModel {
        id: relationModel
    }

    WallpaperLibrary {
        id: wallpapers
    }

    Look {
        id: look
    }

    Loader {
        id: platformAdapter
        active: shell.adapter === null
        source: Qt.resolvedUrl("../platform/kwin/qml/BlackSwan/KWinAdapter.qml")
    }

    readonly property var windowAdapter: adapter !== null ? adapter : platformAdapter.item

    readonly property var desktopConfig: DesktopConfig
    readonly property alias relations: relationModel

    function setServicesOpen(open) {
        if (open) {
            shell.dismissTransient("services")
            openManager("Overview")
        } else
            closeManager()
    }

    function launchApplication(id) {
        var ok = launcher.launch(id)
        closeManager()
        return ok
    }

    function openManager(section) {
        shell.dismissTransient("services")
        managerOpen = true
        servicesOpen = true
        manager.open(section || "Overview")
    }

    function setManagerPanel(name) {
        openManager("Settings")
        manager.panel = name || ""
    }

    function setManagerQuery(text) {
        openManager(manager.view || "Programs")
        manager.query = text || ""
    }

    function selectManager(id) {
        openManager("Details")
        var value = id || ""
        if (value.indexOf("{") === 0)
            manager.selectRelation("window", value)
        else if (String(parseInt(value, 10)) === value)
            manager.selectRelation("process", value)
        else
            manager.selectRelation("application", value)
    }

    function expandManager(id) {
        openManager(manager.view || "Overview")
        manager.expandGroup(id || "")
    }

    function closeManager() {
        manager.visible = false
        managerOpen = false
        servicesOpen = false
        monitor.sampling = false
    }

    function windowRows() {
        var rows = []
        for (var i = 0; i < bar.cells.length; i++) {
            var cell = bar.cells[i]
            if (!cell.handle.isWindow) continue
            var process = cell.handle.pid ? monitor.process(cell.handle.pid) : ({})
            rows.push({
                id: cell.handle.id,
                name: cell.handle.title || cell.handle.appName,
                icon: cell.handle.icon,
                application: cell.applicationId,
                appId: cell.handle.appId,
                pid: cell.handle.pid,
                start: process.start || 0,
                minimized: cell.handle.minimized,
                active: cell.handle.active,
                workspace: cell.handle.workspace,
                representation: cell.representation,
                hidden: cell.representation === "hidden"
            })
        }
        return rows
    }

    function launchOperation(kind, id, arg) {
        var ok = false
        if (kind === "application") ok = launcher.launchApplication(id)
        else if (kind === "terminal") ok = launcher.launchTerminal(id || "")
        else if (kind === "preferred") ok = launcher.launchPreferred(id, arg || "")
        else if (kind === "resource") ok = launcher.openResource(id)
        else if (kind === "new") ok = launcher.openNewWindow(id)
        else if (kind === "action") ok = launcher.invokeAction(id, arg)
        return {
            ok: ok,
            kind: kind,
            id: id,
            preferred: launcher.preferredApplication(id || kind),
            terminal: launcher.preferredApplication("terminal"),
            files: launcher.preferredApplication("filemanager")
        }
    }

    function desktopAction(id) {
        if (id === "wallpaper") { openManager("Settings"); manager.panel = "Wallpaper" }
        else if (id === "appearance") { openManager("Settings"); manager.panel = "Appearance" }
        else if (id === "display") session.openSettings("kcm_kscreen")
        else if (id === "taskbar") { openManager("Settings"); manager.panel = "Taskbar" }
        else if (id === "terminal") launcher.launchTerminal()
        else if (id === "files") launcher.launchPreferred("filemanager")
        else if (id === "services") openManager("Overview")
        else if (id === "showdesktop") showDesktop.toggle()
        overlayMenu.visible = false
    }

    function managerState() {
        var state = manager.state()
        state.ok = true
        if (manager.selectedDetails)
            state.details = manager.selectedDetails()
        return state
    }

    function wallpaperState() {
        return {
            ok: true,
            image: desktopConfig.wallpaperImage,
            resolved: desktop.desktopWallpaper.resolved,
            missing: desktop.desktopWallpaper.missing,
            mode: desktopConfig.wallpaperMode,
            color: desktopConfig.backgroundColor
        }
    }

    function hiddenWindows() {
        var rows = []
        for (var i = 0; i < bar.cells.length; i++) {
            var cell = bar.cells[i]
            if (!cell.handle.isWindow || cell.representation !== "hidden") continue
            rows.push({ id: cell.handle.id, name: cell.handle.title || cell.handle.appName,
                        icon: cell.handle.icon, application: cell.applicationId })
        }
        return rows
    }

    function activateWindow(id) {
        var cell = bar.find(id)
        if (!cell) return false
        cell.show()
        setServicesOpen(false)
        return true
    }

    function closeWindow(id) {
        var cell = bar.find(id)
        if (!cell) return false
        cell.handle.close()
        return true
    }

    function refreshRelations() {
        relationModel.windows = windowRows()
        relationModel.processes = monitor.processes
        relationModel.applications = inventory.programs
    }

    function showApplication(id) {
        var cell = bar.find(id)
        if (!cell || !cell.applicationId) return false
        desktopConfig.setPresentation(cell.applicationId, "preview")
        cell.show()
        setServicesOpen(false)
        return true
    }

    function setQuickOpen(open) {
        if (open) {
            shell.dismissTransient("quick")
            setServicesOpen(false)
            configOpen = false
        }
        quickOpen = open
        if (open) {
            shell.requestActivate()
            quick.forceActiveFocus()
        }
    }

    function setConfigOpen(open) {
        if (open) {
            shell.dismissTransient("config")
            setServicesOpen(false)
            quickOpen = false
        }
        configOpen = open
        if (open) {
            shell.requestActivate()
            taskbarConfig.forceActiveFocus()
        }
    }

    function setTaskbarMenuOpen(open) {
        if (open) {
            shell.dismissTransient("taskbar-menu")
            setServicesOpen(false)
        }
        taskbarMenuOpen = open
        taskbarMenu.visible = open
        if (open) {
            var host = popupHost()
            var placed = popupPlacement.contain(host.x + host.width - taskbarMenu.width, host.y - taskbarMenu.height - 8,
                                                taskbarMenu.width, taskbarMenu.height, shell.width, shell.height, 8)
            taskbarMenu.x = placed.x
            taskbarMenu.y = placed.y
            shell.requestActivate()
            taskbarMenu.forceActiveFocus()
        }
    }

    function refreshInputMask() {
        var overlays = overlayRoom > 0 || taskbarMenuOpen || managerOpen
        if (overlays) {
            metricsEngine.applyInputMask(shell, [])
            return
        }
        var rects = []
        if (islands) {
            rects.push([leftIsland.x, leftIsland.y, leftIsland.width, leftIsland.height])
            if (centreIsland.visible)
                rects.push([centreIsland.x, centreIsland.y - shell.isoRoom, centreIsland.width,
                            centreIsland.height + shell.isoRoom])
            rects.push([rightIsland.x, rightIsland.y, rightIsland.width, rightIsland.height])
        } else {
            rects.push([chrome.x, chrome.y - shell.isoRoom, chrome.width, chrome.height + shell.isoRoom])
        }
        metricsEngine.applyInputMask(shell, rects)
    }

    function configApplications() {
        var ids = []
        var seen = {}
        var known = desktopConfig.applications()
        for (var i = 0; i < known.length; i++) {
            seen[known[i]] = true
            ids.push(known[i])
        }
        for (var j = 0; j < bar.cells.length; j++) {
            var id = bar.cells[j].applicationId
            if (id && !seen[id]) {
                seen[id] = true
                ids.push(id)
            }
        }
        return ids
    }

    property string trayMenuId: ""
    property var trayMenuEntries: []

    function openTrayMenu(id) {
        shell.dismissTransient("tray")
        trayMenuId = id
        trayMenuEntries = []
        trayMenu.visible = false
        session.tray.requestMenu(id)
    }

    function showTrayMenu(id, entries) {
        if (trayMenuId !== id)
            return
        trayMenuEntries = entries
        trayMenu.visible = trayMenuEntries.length > 0
        if (trayMenu.visible) {
            shell.requestActivate()
            trayMenu.forceActiveFocus()
        }
    }

    function closeTrayMenu() {
        trayMenu.visible = false
        trayMenuId = ""
        trayMenuEntries = []
    }

    function trayState() {
        var state = tray.state()
        state.ok = true
        state.quick = quickOpen ? quick.state() : { open: false }
        state.config = configOpen ? taskbarConfig.state() : { open: false }
        state.snapshot = session.snapshot()
        state.height = shell.height
        state.fake = session.fake
        state.menu = trayMenu.visible ? trayMenuEntries : []
        return state
    }

    function servicesState() {
        var buttonAt = servicesButton.mapToItem(null, 0, 0)
        var rows = []
        var hidden = hiddenWindows()
        if (manager.visible) {
            for (var i = 0; i < catalog.applications.length; i++) {
                var app = catalog.applications[i]
                rows.push({ id: app.id, name: app.name, rect: [] })
            }
            for (var j = 0; j < hidden.length; j++)
                rows.push({ id: hidden[j].id, name: hidden[j].name, rect: [], hidden: true })
        }
        var managerAt = manager.visible ? [manager.x, manager.y, manager.width, manager.height] : []
        return {
            ok: true,
            open: manager.visible,
            applications: catalog.applications,
            hidden: hidden,
            button: [buttonAt.x, buttonAt.y, servicesButton.width, servicesButton.height],
            drawer: managerAt,
            rows: rows,
            height: shell.height
        }
    }

    function showDesktopRect() {
        var at = showDesktopButton.mapToItem(null, 0, 0)
        return [at.x, at.y, showDesktopButton.width, showDesktopButton.height]
    }

    function regionRect(item) {
        if (!item)
            return []
        var at = item.mapToItem(null, 0, 0)
        return [at.x, at.y, item.width, item.height]
    }

    function chromeRect() {
        if (islands)
            return regionRect(centreIsland.visible ? centreIsland : leftIsland)
        return [chrome.x, chrome.y, chrome.width, chrome.height]
    }

    function popupHost() {
        return islands ? systemRegion : chrome
    }

    function outputOrigin() {
        if (fullWidth || islands)
            return [0, Math.max(0, Screen.height - height)]
        return [Math.max(0, (Screen.width - width) / 2), Math.max(0, Screen.height - height)]
    }

    function flyoutRect() {
        if (!stackFlyout.visible)
            return []
        var origin = outputOrigin()
        return [origin[0] + stackFlyout.x, origin[1] + stackFlyout.y, stackFlyout.width, stackFlyout.height]
    }

    function layoutState() {
        return {
            ok: true,
            desktop: [desktop.width, desktop.height],
            desktop_color: Theme.rgb(desktop.color),
            wallpaper: desktop.desktopWallpaper.resolved,
            treatment: desktopConfig.treatment,
            taskbar: [shell.width, shell.closedHeight + shell.overlayRoom],
            origin: shell.outputOrigin(),
            chrome: shell.chromeRect(),
            chrome_color: Theme.rgb(look.chromeBase),
            composition: composition,
            layout: desktopConfig.taskbarLayout,
            angled_style: desktopConfig.taskbarAngledStyle,
            height_preset: metrics.preset,
            metrics: metrics,
            compact_width: compactWidth,
            island_place: islandPlace,
            services_region: shell.regionRect(servicesRegion),
            tasks_region: shell.regionRect(tasksRegion),
            system_region: shell.regionRect(systemRegion),
            tray: tray.state().rect,
            show_desktop: shell.showDesktopRect(),
            flyout: shell.flyoutRect(),
            expanded_stack: bar.expandedStack,
            stack_anchor: bar.stackAnchorRect ? bar.stackAnchorRect() : [],
            drag: bar.dragCell && bar.dragCell.handle ? bar.dragCell.handle.id : "",
            drag_index: bar.dragIndex,
            drag_grouping: bar.dragGrouping,
            drop_x: bar.dropX,
            controls: debugControls.active ? shell.regionRect(debugControls) : []
        }
    }

    onServicesOpenChanged: bar.servicesOpen = servicesOpen

    // Review panel for the M3.4.0 demonstration.
    Loader {
        active: Qt.application.arguments.indexOf("--theme-review") >= 0
        source: "../platform/kde/theme/ThemeReview.qml"
    }

    Component.onCompleted: {
        bar.presentation.start(Qt.resolvedUrl("../platform/kwin/geometry.js").toString().replace("file://", ""))
        session.setClockFormat(desktopConfig.clockFormat)
        restoreOrganisation()
        maskSync.restart()
    }

    Connections {
        target: session.tray
        function onMenuReady(id, entries) { shell.showTrayMenu(id, entries) }
    }

    Window {
        id: desktop
        readonly property var desktopMenu: shell.desktopMenu
        property alias desktopWallpaper: desktopWallpaper
        function placeDesktopMenu(px, py) { shell.placeDesktopMenu(px, py) }
        transientParent: null
        visible: true
        flags: Qt.FramelessWindowHint
        color: desktopConfig.backgroundColor ? desktopConfig.backgroundColor : Theme.desktop
        width: shell.Screen.width
        height: shell.Screen.height
        title: "BlackSwan Desktop"
        LayerShell.Window.layer: LayerShell.Window.LayerBackground
        LayerShell.Window.anchors: LayerShell.Window.AnchorTop | LayerShell.Window.AnchorBottom | LayerShell.Window.AnchorLeft | LayerShell.Window.AnchorRight
        LayerShell.Window.exclusionZone: -1
        LayerShell.Window.keyboardInteractivity: LayerShell.Window.KeyboardInteractivityNone
        LayerShell.Window.scope: "desktop"
        LayerShell.Window.activateOnShow: false

        WallpaperView {
            id: desktopWallpaper
            anchors.fill: parent
            library: wallpapers
        }

        MouseArea {
            anchors.fill: parent
            acceptedButtons: Qt.LeftButton | Qt.RightButton
            onClicked: function(mouse) {
                if (mouse.button === Qt.LeftButton) {
                    shell.dismissTransient("")
                    return
                }
                desktop.placeDesktopMenu(mouse.x, mouse.y)
            }
        }
    }

    readonly property var desktopMenu: overlayMenu

    function placeDesktopMenu(px, py) {
        shell.dismissTransient("desktop-menu")
        var menuWidth = Math.max(overlayMenu.width, 196)
        var menuHeight = Math.max(overlayMenu.height, overlayMenu.implicitHeight, 8)
        var hostHeight = Math.max(1, desktopPopup.height - shell.closedHeight)
        var placed = popupPlacement.place(px, py, menuWidth, menuHeight,
                                          desktopPopup.width, hostHeight, 8,
                                          py > hostHeight / 2,
                                          Qt.application.layoutDirection === Qt.RightToLeft)
        overlayMenu.x = placed.x
        overlayMenu.y = placed.y
        overlayMenu.visible = true
        desktopPopup.requestActivate()
        overlayMenu.forceActiveFocus()
        Qt.callLater(function() {
            if (!overlayMenu.visible)
                return
            var again = popupPlacement.place(px, py, Math.max(overlayMenu.width, 196),
                                             Math.max(overlayMenu.height, 8),
                                             desktopPopup.width, Math.max(1, desktopPopup.height - shell.closedHeight), 8,
                                             py > (desktopPopup.height - shell.closedHeight) / 2,
                                             Qt.application.layoutDirection === Qt.RightToLeft)
            overlayMenu.x = again.x
            overlayMenu.y = again.y
        })
    }

    Window {
        id: desktopPopup
        visible: overlayMenu.visible
        flags: Qt.FramelessWindowHint
        color: "transparent"
        width: shell.Screen.width
        height: shell.Screen.height
        title: "BlackSwan Desktop Menu"
        LayerShell.Window.layer: LayerShell.Window.LayerOverlay
        LayerShell.Window.anchors: LayerShell.Window.AnchorTop | LayerShell.Window.AnchorBottom | LayerShell.Window.AnchorLeft | LayerShell.Window.AnchorRight
        LayerShell.Window.exclusionZone: -1
        LayerShell.Window.keyboardInteractivity: overlayMenu.visible ? LayerShell.Window.KeyboardInteractivityOnDemand
                                                 : LayerShell.Window.KeyboardInteractivityNone
        LayerShell.Window.scope: "blackswan-popup"
        LayerShell.Window.activateOnShow: true

        Shortcut {
            sequence: "Escape"
            enabled: overlayMenu.visible
            onActivated: overlayMenu.visible = false
        }

        MouseArea {
            anchors.fill: parent
            focus: overlayMenu.visible
            Keys.onEscapePressed: overlayMenu.visible = false
            onClicked: overlayMenu.visible = false
        }

        DesktopMenu {
            id: overlayMenu
            focus: overlayMenu.visible
            look: look
            actions: [
                { id: "wallpaper", label: "Change wallpaper" },
                { id: "appearance", label: "Appearance settings" },
                { id: "display", label: "Display settings" },
                { id: "taskbar", label: "Taskbar settings" },
                { id: "terminal", label: "Open terminal" },
                { id: "files", label: "Open file manager" },
                { id: "services", label: "Open Services" },
                { id: "showdesktop", label: "Show desktop" }
            ]
            onChosen: function(id) { shell.desktopAction(id) }
            onDismissed: overlayMenu.visible = false
        }
    }

    ServicesWindow {
        id: manager
        catalog: catalog
        inventory: inventory
        launcher: launcher
        monitor: monitor
        library: wallpapers
        config: desktopConfig
        session: session
        look: look
        windows: shell.windowRows()
        hiddenWindows: shell.hiddenWindows()
        relations: relationModel
        stackExpanded: bar.expandedStack !== ""
        onCollapseStackRequested: shell.collapseStack()
        onActivateWindow: function(id) { shell.activateWindow(id) }
        onCloseWindow: function(id) { shell.closeWindow(id) }
        onShowApplication: function(id) { shell.showApplication(id) }
        onLaunchCatalog: function(id) { shell.launchApplication(id) }
        onClosedByUser: {
            shell.managerOpen = false
            shell.servicesOpen = false
        }
        onVisibleChanged: {
            shell.managerOpen = visible
            shell.servicesOpen = visible
            if (visible) {
                windows = shell.windowRows()
                hiddenWindows = shell.hiddenWindows()
                shell.refreshRelations()
            } else {
                shell.requestActivate()
            }
        }
    }

    Connections {
        target: desktopConfig
        function onChanged() {
            session.setClockFormat(desktopConfig.clockFormat)
            maskSync.restart()
        }
    }
    Connections {
        target: monitor
        function onUpdated() { if (manager.visible) shell.refreshRelations() }
    }
    Connections {
        target: bar
        function onCellsChanged() {
            if (!manager.visible) return
            manager.windows = shell.windowRows()
            manager.hiddenWindows = shell.hiddenWindows()
            shell.refreshRelations()
        }
    }

    MouseArea {
        anchors.fill: parent
        visible: shell.quickOpen || shell.configOpen || trayMenu.visible || bar.menuOpen
                 || bar.expandedStack !== "" || shell.taskbarMenuOpen
        onClicked: {
            if (bar.expandedStack) shell.collapseStack()
            if (bar.menuOpen) bar.closeMenus()
            if (shell.quickOpen) shell.setQuickOpen(false)
            if (shell.configOpen) shell.setConfigOpen(false)
            if (trayMenu.visible) shell.closeTrayMenu()
            if (shell.taskbarMenuOpen) shell.setTaskbarMenuOpen(false)
        }
    }

    Item {
        id: keyCatcher
        focus: shell.quickOpen || shell.configOpen || manager.visible || bar.dragCell || bar.expandedStack !== ""
               || overlayMenu.visible
        onFocusChanged: if (focus) keyCatcher.forceActiveFocus()
        Keys.onPressed: function(event) {
            if (event.key !== Qt.Key_Escape) return
            if (bar.cancelDrag && bar.dragCell) bar.cancelDrag()
            else if (overlayMenu.visible) overlayMenu.visible = false
            else if (bar.menuOpen) bar.closeMenus()
            else if (trayMenu.visible) shell.closeTrayMenu()
            else if (shell.quickOpen) shell.setQuickOpen(false)
            else if (shell.configOpen) shell.setConfigOpen(false)
            else if (shell.taskbarMenuOpen) shell.setTaskbarMenuOpen(false)
            else if (bar.expandedStack) shell.collapseStack()
            else if (manager.visible) shell.closeManager()
            event.accepted = true
        }
    }

    Connections {
        target: shell.windowAdapter
        function onCurrentDesktopChanged() { shell.dismissTransient("") }
    }

    QuickSettings {
        id: quick
        visible: shell.quickOpen
        session: shell.session
        look: look
        limit: shell.Screen.height - shell.closedHeight - 8
        x: popupPlacement.contain(popupHost().x + popupHost().width - width, popupHost().y - height - 8, width, height, shell.width, shell.height, 8).x
        y: popupPlacement.contain(popupHost().x + popupHost().width - width, popupHost().y - height - 8, width, height, shell.width, shell.height, 8).y
        z: 2
        onDismissed: shell.setQuickOpen(false)
        onConfigureRequested: shell.setConfigOpen(true)
    }

    Rectangle {
        id: trayMenu
        visible: false
        width: 180
        height: Math.max(8, trayMenuColumn.height + 8)
        radius: look.swan ? 0 : look.radius
        color: look.swan ? "transparent" : look.panel
        border.width: look.swan ? 0 : look.border
        border.color: look.line
        SwanSurface {
            anchors.fill: parent
            visible: look.swan
            silhouette: true
            fill: look.panel
            stroke: look.edge
            strokeWidth: look.border
            z: -1
        }
        x: popupPlacement.contain(popupHost().x + popupHost().width - width, popupHost().y - height - 8, width, height, shell.width, shell.height, 8).x
        y: popupPlacement.contain(popupHost().x + popupHost().width - width, popupHost().y - height - 8, width, height, shell.width, shell.height, 8).y
        z: 4
        focus: visible
        Keys.onEscapePressed: shell.closeTrayMenu()
        Column {
            id: trayMenuColumn
            x: 4
            y: 4
            width: parent.width - 8
            Repeater {
                model: shell.trayMenuEntries
                Rectangle {
                    required property var modelData
                    width: parent.width
                    height: 28
                    radius: 3
                    color: entryPointer.containsMouse ? Theme.rowHover : "transparent"
                    Text {
                        anchors.verticalCenter: parent.verticalCenter
                        x: 8
                        text: modelData.text
                        color: Theme.text
                        font: Theme.text11
                    }
                    MouseArea {
                        id: entryPointer
                        anchors.fill: parent
                        hoverEnabled: true
                        onClicked: {
                            shell.session.tray.triggerMenu(shell.trayMenuId, modelData.id)
                            shell.closeTrayMenu()
                        }
                    }
                }
            }
        }
    }

    TaskbarConfig {
        id: taskbarConfig
        visible: shell.configOpen
        config: shell.desktopConfig
        look: look
        applications: shell.configApplications()
        limit: shell.Screen.height - shell.closedHeight - 8
        x: popupPlacement.contain(popupHost().x + popupHost().width - width, popupHost().y - height - 8, width, height, shell.width, shell.height, 8).x
        y: popupPlacement.contain(popupHost().x + popupHost().width - width, popupHost().y - height - 8, width, height, shell.width, shell.height, 8).y
        z: 2
        onDismissed: shell.setConfigOpen(false)
    }

    readonly property real debugWidth: debugControls.active ? debugControls.width + 8 : 0

    TaskbarSurface {
        id: chrome
        look: look
        visible: bar.taskbarShown && !shell.islands
        x: shell.fullWidth ? 0 : shell.compactX
        y: shell.barY
        width: shell.fullWidth ? shell.width : shell.compactWidth
        height: chromeHeight
        z: 1
        Behavior on width {
            enabled: look.animations && !shell.islands
            NumberAnimation { duration: look.duration; easing.type: Easing.OutCubic }
        }
        MouseArea {
            anchors.fill: parent
            acceptedButtons: Qt.RightButton
            onClicked: shell.setTaskbarMenuOpen(true)
        }
    }

    TaskbarSurface {
        id: leftIsland
        look: look
        visible: bar.taskbarShown && shell.islands
        x: shell.metrics.edge
        y: shell.barY
        width: shell.leftIslandWidth
        height: chromeHeight
        z: 1
        MouseArea {
            anchors.fill: parent
            acceptedButtons: Qt.RightButton
            onClicked: shell.setTaskbarMenuOpen(true)
        }
    }

    TaskbarSurface {
        id: centreIsland
        look: look
        visible: bar.taskbarShown && shell.islands && shell.visibleTaskCount > 0
        x: shell.islandPlace.centreX || 0
        y: shell.barY
        width: shell.islandPlace.centreWidth || 0
        height: chromeHeight
        z: 1
        Behavior on width {
            enabled: look.animations
            NumberAnimation { duration: look.duration; easing.type: Easing.OutCubic }
        }
        Behavior on x {
            enabled: look.animations
            NumberAnimation { duration: look.duration; easing.type: Easing.OutCubic }
        }
        MouseArea {
            anchors.fill: parent
            acceptedButtons: Qt.RightButton
            onClicked: shell.setTaskbarMenuOpen(true)
        }
    }

    TaskbarSurface {
        id: rightIsland
        look: look
        visible: bar.taskbarShown && shell.islands
        x: shell.islandPlace.rightX !== undefined ? shell.islandPlace.rightX
           : Math.max(shell.metrics.edge, shell.width - shell.metrics.edge - shell.rightIslandWidth)
        y: shell.barY
        width: shell.rightIslandWidth
        height: chromeHeight
        z: 1
        MouseArea {
            anchors.fill: parent
            acceptedButtons: Qt.RightButton
            onClicked: shell.setTaskbarMenuOpen(true)
        }
    }

    Item {
        id: servicesRegion
        x: shell.islands ? leftIsland.x + shell.metrics.pad : chrome.x + shell.metrics.pad
        y: shell.islands ? leftIsland.y : chrome.y
        width: shell.metrics.launcher
        height: chromeHeight
        z: 2
        visible: bar.taskbarShown

        ServicesButton {
            id: servicesButton
            anchors.centerIn: parent
            width: shell.metrics.launcher
            height: shell.metrics.launcher
            iconSize: shell.metrics.launcherIcon
            showLabel: shell.metrics.launcherLabel
            open: manager.visible
            theme: Theme
            look: look
            onToggled: {
                if (!manager.visible)
                    shell.dismissTransient("services")
                shell.setServicesOpen(!manager.visible)
            }
        }
    }

    Rectangle {
        id: servicesSplit
        visible: bar.taskbarShown && !shell.islands
        x: servicesRegion.x + servicesRegion.width + shell.metrics.spacing
        width: 1
        height: shell.metrics.splitHeight
        y: chrome.y + (chrome.height - height) / 2
        color: look.line
        opacity: 0.9
        z: 2
    }

    Item {
        id: tasksRegion
        x: shell.islands ? centreIsland.x + shell.metrics.pad
                         : servicesSplit.x + servicesSplit.width + shell.metrics.spacing
        y: (shell.islands ? shell.barY : chrome.y) + 4
        width: shell.islands ? Math.max(0, centreIsland.width - shell.metrics.pad * 2)
                             : Math.max(0, systemRegion.x - x - shell.metrics.spacing)
        height: Math.max(32, chromeHeight - 8)
        z: 2
        visible: bar.taskbarShown && (!shell.islands || shell.visibleTaskCount > 0)

        PresentationBar {
            id: bar
            anchors.fill: parent
            preferredHeight: parent.height
            cellSpacing: desktopConfig.cellSpacing
            availableWidth: shell.islands
                            ? Math.max(64, shell.width - shell.leftIslandWidth - shell.rightIslandWidth
                                       - shell.metrics.islandGap * 2 - shell.metrics.edge * 2 - shell.metrics.pad * 2)
                            : Math.max(64, shell.width - shell.metrics.launcher - shell.measuredSystem
                                       - shell.metrics.pad * 4 - shell.metrics.spacing * 4)
            adapter: shell.windowAdapter
            config: shell.desktopConfig
            output: outputOf(Qt.rect(shell.Screen.virtualX, shell.Screen.virtualY, 0, 0))
            testHarness: shell.testHarness
            servicesHost: shell
            menuHost: menuLayer
            menuLimit: Math.max(32, shell.Screen.height - shell.closedHeight - 16)
            placement: popupPlacement
            organisation: organisation
        }
    }

    Rectangle {
        id: traySplit
        visible: bar.taskbarShown && !shell.islands
        x: systemRegion.x - shell.metrics.spacing - 1
        width: 1
        height: shell.metrics.splitHeight
        y: chrome.y + (chrome.height - height) / 2
        color: look.line
        opacity: 0.9
        z: 2
    }

    Item {
        id: systemRegion
        width: Math.min(shell.systemCeiling,
                        tray.implicitWidth + showDesktopButton.width + 8 + shell.debugWidth)
        height: chromeHeight
        x: shell.islands ? rightIsland.x + rightIsland.width - width - shell.metrics.pad
                         : chrome.x + chrome.width - width - shell.metrics.pad
        y: shell.islands ? rightIsland.y : chrome.y
        z: 2
        visible: bar.taskbarShown

        Rectangle {
            id: showDesktopButton
            width: shell.metrics.showDesktop
            anchors.right: parent.right
            anchors.rightMargin: shell.debugWidth
            anchors.verticalCenter: parent.verticalCenter
            height: Math.max(shell.metrics.showDesktop, chromeHeight - shell.metrics.pad * 2)
            radius: 3
            color: showDesktop.active ? Theme.accent : (showDesktopPointer.containsMouse || showDesktopButton.activeFocus ? Theme.controlHover : "transparent")
            border.width: showDesktopButton.activeFocus ? 1 : 0
            border.color: Theme.focusRing
            activeFocusOnTab: true
            Accessible.role: Accessible.Button
            Accessible.name: showDesktop.active ? "Restore windows" : "Show desktop"
            Accessible.onPressAction: showDesktop.toggle()
            ThemeIcon {
                anchors.centerIn: parent
                width: shell.metrics.trayIcon
                height: shell.metrics.trayIcon
                control: "dashboard-show"
            }
            MouseArea {
                id: showDesktopPointer
                anchors.fill: parent
                hoverEnabled: true
                onClicked: {
                    shell.dismissTransient("")
                    showDesktop.toggle()
                }
            }
            Keys.onPressed: function(event) {
                if (event.key === Qt.Key_Return || event.key === Qt.Key_Space) {
                    showDesktop.toggle()
                    event.accepted = true
                }
            }
        }

        Rectangle {
            visible: showDesktopPointer.containsMouse
            enabled: false
            z: 20
            width: showDesktopTip.implicitWidth + 12
            height: showDesktopTip.implicitHeight + 8
            x: Math.max(8, Math.min(systemRegion.width - width - 8, showDesktopButton.x + showDesktopButton.width - width))
            y: Math.max(4, showDesktopButton.y - height - 4)
            radius: 4
            color: Theme.surface
            border.width: 1
            border.color: Theme.separator
            Text {
                id: showDesktopTip
                anchors.centerIn: parent
                text: showDesktop.active ? "Restore windows" : "Show desktop"
                color: Theme.text
                font: Theme.text10
            }
        }

        SystemTray {
            id: tray
            session: shell.session
            look: look
            clockPx: shell.metrics.clockPx
            datePx: shell.metrics.datePx
            iconPx: shell.metrics.trayIcon
            hitPx: shell.metrics.trayHit
            clockMinWidth: shell.metrics.clockWidth
            twoRow: shell.metrics.twoRow
            maxWidth: Math.max(shell.metrics.clockWidth,
                               shell.systemCeiling - showDesktopButton.width - 8 - shell.debugWidth)
            anchors.right: showDesktopButton.left
            anchors.rightMargin: 6
            anchors.verticalCenter: parent.verticalCenter
            height: parent.height
            onQuickRequested: {
                if (!shell.quickOpen)
                    shell.dismissTransient("quick")
                shell.setQuickOpen(!shell.quickOpen)
            }
            onConfigRequested: {
                if (!shell.configOpen)
                    shell.dismissTransient("config")
                shell.setConfigOpen(!shell.configOpen)
            }
            onItemActivated: function(id) { shell.session.tray.activate(id) }
            onItemSecondary: function(id) { shell.session.tray.secondaryActivate(id) }
            onItemMenu: function(id) { shell.openTrayMenu(id) }
        }

        Loader {
            id: debugControls
            active: bar.presentation.debug
            anchors.right: tray.left
            anchors.rightMargin: 8
            anchors.verticalCenter: parent.verticalCenter
            sourceComponent: PresentationControls { controller: bar.presentation }
        }
    }

    TaskbarMenu {
        id: taskbarMenu
        look: look
        config: desktopConfig
        limit: shell.Screen.height - shell.closedHeight - 8
        z: 6
        onDismissed: shell.setTaskbarMenuOpen(false)
        onSettingsRequested: shell.setConfigOpen(true)
    }

    Timer {
        id: maskSync
        interval: 16
        onTriggered: shell.refreshInputMask()
    }
    onMetricsChanged: maskSync.restart()
    onOverlayRoomChanged: maskSync.restart()
    onTaskbarMenuOpenChanged: maskSync.restart()
    onCompactWidthChanged: maskSync.restart()
    onCompactXChanged: maskSync.restart()
    onIslandPlaceChanged: maskSync.restart()
    onLeftIslandWidthChanged: maskSync.restart()
    onRightIslandWidthChanged: maskSync.restart()
    onCentreIslandWidthChanged: maskSync.restart()
    onBarYChanged: maskSync.restart()
    onIsoRoomChanged: maskSync.restart()
    onCompositionChanged: {
        shell.dismissTransient("")
        maskSync.restart()
    }
    onClosedHeightChanged: {
        shell.dismissTransient("")
        maskSync.restart()
    }

    Item {
        id: menuLayer
        anchors.fill: parent
        z: 3
    }

    Rectangle {
        id: stackFlyout
        visible: bar.expandedStack !== ""
        z: 5
        property var members: []
        property alias memberRow: row
        readonly property bool overflowing: flick.contentWidth > flick.width + 1
        width: Math.min(shell.width - 24, Math.max(180, row.implicitWidth + 16))
        height: Math.max(96, chromeHeight)
        radius: look.swan ? 0 : look.radius
        color: look.swan ? "transparent" : look.panel
        border.width: look.swan ? 0 : look.border
        border.color: look.line
        x: popupPlacement.contain(shell.stackFlyoutAnchor - width / 2, (shell.islands ? centreIsland.y : chrome.y) - height - 8,
                                  width, height, shell.width, shell.height, 8).x
        y: popupPlacement.contain(shell.stackFlyoutAnchor - width / 2, (shell.islands ? centreIsland.y : chrome.y) - height - 8,
                                  width, height, shell.width, Math.max(1, shell.islands ? centreIsland.y : chrome.y), 8).y
        SwanSurface {
            anchors.fill: parent
            visible: look.swan
            silhouette: true
            fill: look.panel
            stroke: look.edge
            strokeWidth: 1
            z: -1
        }

        function rebuild() {
            var next = []
            representativeTile.cell = null
            if (bar.expandedStack !== "" && organisation) {
                var ids = organisation.members(bar.expandedStack)
                for (var i = 0; i < ids.length; i++) {
                    var cell = bar.find(ids[i])
                    if (!cell || cell.representation === "hidden")
                        continue
                    next.push(cell)
                    if (cell.stackAnchor) {
                        representativeTile.cell = cell
                        representativeTile.parent = row
                        representativeTile.captureSnapshot()
                    } else {
                        cell.parent = row
                    }
                }
            }
            members = next
        }

        Flickable {
            id: flick
            anchors.fill: parent
            anchors.margins: 8
            clip: true
            contentWidth: Math.max(width, row.implicitWidth)
            contentHeight: height
            flickableDirection: Flickable.HorizontalFlick
            boundsBehavior: Flickable.StopAtBounds
            Row {
                id: row
                property alias memberRow: row
                spacing: 8
                Rectangle {
                    id: representativeTile
                    property var cell: null
                    property url snapshot: ""
                    width: 140
                    height: 108
                    radius: 4
                    color: cell && cell.handle && cell.handle.active ? Theme.surface : Theme.surfaceRaised
                    border.width: cell && cell.handle && cell.handle.active ? 1 : 0
                    border.color: Theme.accent
                    visible: cell !== null
                    function captureSnapshot() {
                        snapshot = ""
                        if (!cell)
                            return
                        var target = cell.contentPreview || cell.view || cell
                        target.grabToImage(function(result) {
                            if (result && String(result.url) !== "")
                                representativeTile.snapshot = result.url
                        })
                    }
                    Image {
                        anchors.fill: parent
                        anchors.margins: 5
                        fillMode: Image.PreserveAspectFit
                        source: representativeTile.snapshot
                        visible: representativeTile.snapshot !== ""
                                 && representativeTile.cell
                                 && representativeTile.cell.representation === "preview"
                    }
                    ThemeIcon {
                        anchors.centerIn: parent
                        width: 36
                        height: 36
                        source: representativeTile.cell && representativeTile.cell.handle
                                ? (representativeTile.cell.handle.icon || "") : ""
                        visible: representativeTile.cell && representativeTile.cell.representation === "icon"
                    }
                    Text {
                        anchors.left: parent.left
                        anchors.right: parent.right
                        anchors.bottom: parent.bottom
                        anchors.margins: 4
                        height: 16
                        elide: Text.ElideRight
                        text: representativeTile.cell && representativeTile.cell.handle
                              ? (representativeTile.cell.handle.title || "")
                              : ""
                        color: Theme.text
                        font: Theme.text10
                    }
                    MouseArea {
                        anchors.fill: parent
                        acceptedButtons: Qt.LeftButton | Qt.RightButton
                        onClicked: function(mouse) {
                            if (!representativeTile.cell)
                                return
                            if (mouse.button === Qt.RightButton) {
                                representativeTile.cell.openMenu()
                                return
                            }
                            representativeTile.cell.show()
                            shell.collapseStack()
                        }
                    }
                }
            }
        }
        Rectangle {
            anchors.left: parent.left
            anchors.top: parent.top
            anchors.bottom: parent.bottom
            width: 16
            visible: stackFlyout.overflowing && flick.contentX > 1
            enabled: false
            gradient: Gradient {
                orientation: Gradient.Horizontal
                GradientStop { position: 0; color: look.panel }
                GradientStop { position: 1; color: "transparent" }
            }
        }
        Rectangle {
            anchors.right: parent.right
            anchors.top: parent.top
            anchors.bottom: parent.bottom
            width: 16
            visible: stackFlyout.overflowing && flick.contentX < flick.contentWidth - flick.width - 1
            enabled: false
            gradient: Gradient {
                orientation: Gradient.Horizontal
                GradientStop { position: 0; color: "transparent" }
                GradientStop { position: 1; color: look.panel }
            }
        }
        Keys.onEscapePressed: shell.collapseStack()
    }

    Window {
        id: stackDismiss
        visible: bar.expandedStack !== ""
        flags: Qt.FramelessWindowHint
        color: "transparent"
        width: shell.Screen.width
        height: Math.max(1, shell.Screen.height - shell.height)
        title: "BlackSwan Stack Dismiss"
        LayerShell.Window.layer: LayerShell.Window.LayerOverlay
        LayerShell.Window.anchors: LayerShell.Window.AnchorTop | LayerShell.Window.AnchorLeft | LayerShell.Window.AnchorRight
        LayerShell.Window.exclusionZone: -1
        LayerShell.Window.keyboardInteractivity: bar.expandedStack !== "" ? LayerShell.Window.KeyboardInteractivityOnDemand
                                                 : LayerShell.Window.KeyboardInteractivityNone
        LayerShell.Window.scope: "blackswan-popup"
        LayerShell.Window.activateOnShow: true

        onVisibleChanged: if (visible) stackDismiss.requestActivate()

        Shortcut {
            sequence: "Escape"
            enabled: stackDismiss.visible
            onActivated: shell.collapseStack()
        }

        MouseArea {
            anchors.fill: parent
            acceptedButtons: Qt.LeftButton | Qt.RightButton | Qt.MiddleButton
            focus: stackDismiss.visible
            Keys.onEscapePressed: shell.collapseStack()
            onClicked: shell.collapseStack()
        }
    }
}
