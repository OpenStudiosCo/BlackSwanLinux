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
    readonly property string screenEdge: desktopConfig.taskbarEdge || "bottom"
    property string appliedEdge: "bottom"
    property string appliedComposition: "compact"
    readonly property bool vertical: screenEdge === "left" || screenEdge === "right"
    readonly property string composition: desktopConfig.taskbarComposition || "compact"
    readonly property bool islands: composition === "floating-islands"
    readonly property bool bladeBackplate: desktopConfig.bladeBackplate !== false
    readonly property bool fullWidth: composition === "full-width"
    readonly property bool floatingBar: !fullWidth
    readonly property int closedHeight: metrics.thickness || desktopConfig.taskbarHeight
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
    readonly property real expectedPrimary: fullWidth || islands
                                            ? (vertical ? Screen.height : Screen.width)
                                            : Math.max(64, (vertical ? Screen.height : Screen.width) - 24)
    readonly property int expectedWidth: vertical
                                         ? closedHeight + Math.round(Math.max(overlayRoom, previewRoom))
                                         : Math.round(expectedPrimary)
    readonly property int expectedHeight: vertical
                                          ? Math.round(expectedPrimary)
                                          : closedHeight + Math.round(Math.max(overlayRoom, previewRoom))
    width: expectedWidth
    // A configure sent before an output scale change can leave the old width.
    property int widthRetries: 0
    onWidthChanged: if (width !== expectedWidth && widthRetries < 3) {
        widthRetries++
        Qt.callLater(function() { shell.width = Qt.binding(function() { return shell.expectedWidth }) })
    }
    onHeightChanged: if (height !== expectedHeight && widthRetries < 3) {
        widthRetries++
        Qt.callLater(function() { shell.height = Qt.binding(function() { return shell.expectedHeight }) })
    }
    Screen.onWidthChanged: widthRetries = 0
    Screen.onHeightChanged: widthRetries = 0
    PopupPlacement {
        id: popupPlacement
    }

    TaskbarOrganisation {
        id: organisation
    }

    TaskbarMetrics {
        id: metricsEngine
    }

    TaskbarVisibility {
        id: housing
        shell: shell
        mode: desktopConfig.taskbarVisibility || "screen_edge"
    }
    readonly property alias housing: housing

    Binding {
        target: bar
        property: "taskbarShown"
        value: shell.interfaceShown
    }
    readonly property bool interfaceShown: !housing.retractable || !housing.fullscreenCovered()
    readonly property real exposedExtent: housing.exposure
    readonly property real restBarY: screenEdge === "top" ? metrics.chromeY
                                     : vertical ? 0
                                     : height - closedHeight + metrics.chromeY
    readonly property real restBarX: screenEdge === "right" ? width - closedHeight + metrics.chromeY
                                     : metrics.chromeY
    readonly property real screenHideDistance: {
        var e = exposedExtent
        if (!housing.screenEdge)
            return 0
        // Withdraw the whole assembly, including raised or hanging blades,
        // and leave the configured exposure strip with live identity.
        var rise = Math.max(0, previewRoom)
        if (screenEdge === "bottom")
            return Math.max(0, height - e - (restBarY - rise))
        if (screenEdge === "top")
            return Math.max(0, restBarY + chromeHeight + rise - e)
        if (screenEdge === "left")
            return Math.max(0, restBarX + chromeHeight + rise - e)
        return Math.max(0, width - e - (restBarX - rise))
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
        height: desktopConfig.taskbarHeight,
        screenWidth: Screen.width,
        screenHeight: Screen.height,
        margin: desktopConfig.taskbarMargin,
        edge: screenEdge,
        sizing: desktopConfig.taskbarSizing || "manual"
    })
    readonly property int chromeHeight: metrics.chromeHeight
    readonly property real screenPrimary: vertical ? Screen.height : Screen.width
    readonly property real primarySize: vertical
                                        ? ((fullWidth || islands) ? Screen.height : height)
                                        : ((fullWidth || islands) ? Screen.width : width)
    // Keep the bar on the selected edge when the layer surface grows for menus.
    readonly property real housingShift: housing.screenEdge ? (1 - housing.progress) * screenHideDistance : 0
    readonly property real barY: (screenEdge === "top" ? metrics.chromeY
                                 : vertical ? 0
                                 : height - closedHeight + metrics.chromeY)
                                 + (!vertical && housing.retractable
                                    ? (screenEdge === "top" ? -housingShift : housingShift) : 0)
    readonly property real barX: (screenEdge === "right" ? width - closedHeight + metrics.chromeY
                                 : metrics.chromeY)
                                 + (vertical && housing.retractable
                                    ? (screenEdge === "left" ? -housingShift : housingShift) : 0)
    readonly property real tasksFloor: visibleTaskCount > 0 ? Math.max(48, metrics.tasksMin || 48) : 0
    // Keep a reachable Tasks strip when the user's font enlarges the clock.
    readonly property real systemCeiling: {
        var floor = Math.max(48, tasksFloor)
        var show = metrics.showDesktop + 8 + debugWidth
        if (islands) {
            var centre = visibleTaskCount > 0 ? floor + metrics.pad * 2 : 0
            var gaps = metrics.islandGap * (visibleTaskCount > 0 ? 2 : 1)
            var room = primarySize - metrics.edge * 2 - leftIslandWidth - centre - gaps - metrics.pad * 2
            return Math.max(show + (vertical ? metrics.clockPx + metrics.datePx + 16 : metrics.clockWidth), room)
        }
        var left = metrics.pad + metrics.launcher + metrics.spacing * 2 + 1
        var right = metrics.pad + metrics.spacing + 1
        return Math.max(show + (vertical ? metrics.clockPx + 24 : metrics.clockWidth),
                        primarySize - left - floor - right)
    }
    readonly property real measuredSystem: Math.min(
        (vertical ? tray.implicitHeight + showDesktopButton.height + 8
                  : tray.implicitWidth + showDesktopButton.width + 8) + debugWidth, systemCeiling)
    readonly property real measuredTasks: visibleTaskCount > 0
                                          ? Math.max(48, vertical ? bar.implicitHeight : bar.implicitWidth) : 48
    // Compact chrome must include both splits and the three region gaps so the
    // Tasks area can keep bar.implicitWidth without triggering overflow.
    readonly property real compactChrome: metrics.pad * 2 + metrics.launcher
        + metrics.spacing * 3 + 2 + measuredSystem
    readonly property real compactWidth: Math.min(primarySize, Math.max(
        compactChrome + 48, compactChrome + measuredTasks))
    readonly property real compactX: Math.max(0, (primarySize - compactWidth) / 2)
    readonly property real leftIslandWidth: metrics.pad * 2 + metrics.launcher
    readonly property real rightIslandWidth: metrics.pad * 2 + measuredSystem
    readonly property real centreIslandWidth: visibleTaskCount > 0
        ? Math.max(metrics.tasksMin + metrics.pad * 2,
                   (vertical ? bar.implicitHeight : bar.implicitWidth) + metrics.pad * 2) : 0
    readonly property var islandPlace: metricsEngine.placeIslands(primarySize, leftIslandWidth, centreIslandWidth,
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
    readonly property real overlayLimit: Math.max(48, (vertical ? Screen.width : Screen.height) - closedHeight)
    readonly property real menuRoom: bar.menuOpen
        ? Math.min(overlayLimit, Math.max(140, Math.ceil(Math.max(bar.menuHeight, 1)) + 16))
        : 0
    readonly property real overlayRoom: bar.menuOpen ? menuRoom
        : quickOpen ? Math.min(overlayLimit, quick.implicitHeight + quick.implicitWidth + 8)
        : configOpen ? Math.min(overlayLimit, taskbarConfig.implicitHeight + taskbarConfig.implicitWidth + 8)
        : trayMenu.visible ? Math.min(overlayLimit, trayMenu.height + trayMenu.width + 8)
        : bar.expandedStack !== "" ? Math.min(overlayLimit, Math.max(stackFlyout.height, stackFlyout.width) + 16)
        : taskbarMenuOpen ? Math.min(overlayLimit, taskbarMenu.implicitHeight + 8)
        : 0
    readonly property real titleRoom: (bar.bezelBand || 20) + 4
    readonly property real isoRoom: desktopConfig.taskbarLayout === "angled"
                                    && desktopConfig.taskbarAngledStyle !== "perspective"
                                    ? Math.max(0, bar.isometricOverflow || 0) : 0
    readonly property real previewRoom: Math.max(isoRoom, titleRoom)
    height: expectedHeight
    title: "BlackSwan Taskbar"

    LayerShell.Window.layer: LayerShell.Window.LayerTop
    LayerShell.Window.anchors: {
        var along = vertical
                    ? (LayerShell.Window.AnchorTop | LayerShell.Window.AnchorBottom)
                    : (LayerShell.Window.AnchorLeft | LayerShell.Window.AnchorRight)
        var edge = screenEdge === "top" ? LayerShell.Window.AnchorTop
                   : screenEdge === "left" ? LayerShell.Window.AnchorLeft
                   : screenEdge === "right" ? LayerShell.Window.AnchorRight
                   : LayerShell.Window.AnchorBottom
        return (fullWidth || islands) ? (edge | along) : edge
    }
    LayerShell.Window.exclusionZone: housing.screenEdge ? 0 : closedHeight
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
            housing.deploy(true)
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
        housing.releaseHold()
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
            var placed = shell.placePopup(host, taskbarMenu.width, taskbarMenu.height)
            taskbarMenu.x = placed.x
            taskbarMenu.y = placed.y
            shell.requestActivate()
            taskbarMenu.forceActiveFocus()
        }
    }

    function maskSyncRestart() {
        shell.refreshInputMask()
    }

    property bool housingChromeHovered: false
    property bool housingLeftHovered: false
    property bool housingCentreHovered: false
    property bool housingRightHovered: false
    property bool housingCornerHovered: false
    property real housingPointerX: -1
    property real housingPointerY: -1
    property bool housingPointerKnown: false

    function rectContains(rect, x, y) {
        return rect && rect.length === 4 && x >= rect[0] && y >= rect[1]
               && x < rect[0] + rect[2] && y < rect[1] + rect[3]
    }

    function pointInPolygon(polygon, x, y) {
        var inside = false
        if (!polygon || polygon.length < 3)
            return false
        var j = polygon.length - 1
        for (var i = 0; i < polygon.length; i++) {
            var pi = polygon[i]
            var pj = polygon[j]
            var yi = pi.y !== undefined ? pi.y : pi[1]
            var yj = pj.y !== undefined ? pj.y : pj[1]
            var xi = pi.x !== undefined ? pi.x : pi[0]
            var xj = pj.x !== undefined ? pj.x : pj[0]
            if ((yi > y) !== (yj > y)
                    && x < (xj - xi) * (y - yi) / ((yj - yi) || 1e-9) + xi)
                inside = !inside
            j = i
        }
        return inside
    }

    function clipToWindow(rect) {
        if (!rect || rect.length < 4)
            return []
        var x1 = Math.max(0, rect[0])
        var y1 = Math.max(0, rect[1])
        var x2 = Math.min(width, rect[0] + rect[2])
        var y2 = Math.min(height, rect[1] + rect[3])
        if (x2 - x1 < 1 || y2 - y1 < 1)
            return []
        return [x1, y1, x2 - x1, y2 - y1]
    }

    function exposedStrip() {
        // Remaining interactive housing, clipped to the layer surface.
        if (islands) {
            var parts = []
            if (leftIsland.visible)
                parts.push(clipToWindow(regionRect(leftIsland)))
            if (centreIsland.visible)
                parts.push(clipToWindow(regionRect(centreIsland)))
            if (rightIsland.visible)
                parts.push(clipToWindow(regionRect(rightIsland)))
            return parts.length ? parts[0] : []
        }
        return clipToWindow(regionRect(chrome))
    }

    function exposedRects() {
        var rects = []
        if (islands) {
            if (leftIsland.visible) {
                var left = clipToWindow(regionRect(leftIsland))
                if (left.length === 4)
                    rects.push(left)
            }
            if (centreIsland.visible) {
                var centre = clipToWindow(regionRect(centreIsland))
                if (centre.length === 4)
                    rects.push(centre)
            } else if (visibleTaskCount > 0) {
                var logical = clipToWindow([islandPlace.centreX || 0, barY,
                                            islandPlace.centreWidth || 0, chromeHeight])
                if (logical.length === 4)
                    rects.push(logical)
            }
            if (rightIsland.visible) {
                var right = clipToWindow(regionRect(rightIsland))
                if (right.length === 4)
                    rects.push(right)
            }
        } else if (chrome.visible) {
            var chromeRectClipped = clipToWindow(regionRect(chrome))
            if (chromeRectClipped.length === 4)
                rects.push(chromeRectClipped)
        } else {
            var services = clipToWindow(regionRect(servicesRegion))
            var system = clipToWindow(regionRect(systemRegion))
            if (services.length === 4)
                rects.push(services)
            if (system.length === 4)
                rects.push(system)
        }
        // Screen-edge retraction can move the chrome off the layer surface.
        // Keep the remaining display-edge exposure reachable for hover reveal.
        if (rects.length === 0 && housing.screenEdge && housing.retractable
                && housing.progress < 0.98) {
            var e = exposedExtent
            if (screenEdge === "bottom")
                rects.push(clipToWindow([0, height - e, width, e]))
            else if (screenEdge === "top")
                rects.push(clipToWindow([0, 0, width, e]))
            else if (screenEdge === "left")
                rects.push(clipToWindow([0, 0, e, height]))
            else
                rects.push(clipToWindow([width - e, 0, e, height]))
            if (rects.length && rects[rects.length - 1].length !== 4)
                rects.pop()
        }
        return rects
    }

    function exposedStripContains(x, y) {
        var rects = exposedRects()
        for (var i = 0; i < rects.length; i++) {
            if (rectContains(rects[i], x, y))
                return true
        }
        if (!bar || !bar.cells)
            return false
        for (var c = 0; c < bar.cells.length; c++) {
            var cell = bar.cells[c]
            if (!cell || !cell.visible || cell.flyoutMember)
                continue
            if (cell.renderedFaceWindowPolygon
                    && pointInPolygon(cell.renderedFaceWindowPolygon(), x, y))
                return true
        }
        return false
    }

    function housingContainsPointer(x, y) {
        if (housing.retracted && !housing.holds() && !exposedStripContains(x, y))
            return false
        if (islands) {
            if (leftIsland.visible && rectContains(regionRect(leftIsland), x, y))
                return true
            if (centreIsland.visible && rectContains(regionRect(centreIsland), x, y))
                return true
            if (!centreIsland.visible && visibleTaskCount > 0
                    && rectContains([islandPlace.centreX || 0, barY,
                                     islandPlace.centreWidth || 0, chromeHeight], x, y))
                return true
            if (rightIsland.visible && rectContains(regionRect(rightIsland), x, y))
                return true
        } else if (chrome.visible && rectContains(regionRect(chrome), x, y)) {
            return true
        }
        if (!bar || !bar.cells)
            return false
        for (var i = 0; i < bar.cells.length; i++) {
            var cell = bar.cells[i]
            if (!cell || !cell.visible || cell.flyoutMember)
                continue
            if (cell.renderedFaceWindowPolygon
                    && pointInPolygon(cell.renderedFaceWindowPolygon(), x, y))
                return true
            if (cell.titleWindowPolygon
                    && pointInPolygon(cell.titleWindowPolygon(), x, y))
                return true
        }
        return false
    }

    function noteHousingPointerPosition(x, y, known) {
        housingPointerX = x
        housingPointerY = y
        housingPointerKnown = known
        syncHousingPointer()
    }

    function anyCellPointerHeld() {
        if (!bar || !bar.cells)
            return false
        for (var i = 0; i < bar.cells.length; i++) {
            if (bar.cells[i] && bar.cells[i].pointerHeld)
                return true
        }
        return false
    }

    function housingPointerInside() {
        if (housingChromeHovered || housingLeftHovered || housingCentreHovered
                || housingRightHovered || housingCornerHovered
                || !!(bar && (bar.hoverCell || bar.focusCell))
                || anyCellPointerHeld())
            return true
        return housingPointerKnown && housingContainsPointer(housingPointerX, housingPointerY)
    }

    function noteHousingPointer(inside) {
        housing.notePointer(inside)
        bar.titlesInteractive = inside || housing.holds() || !!bar.focusCell || bar.expandedStack !== ""
    }

    function syncHousingPointer() {
        var inside = housingPointerInside()
        noteHousingPointer(inside)
        if (bar && bar.peekFromPointer)
            bar.peekFromPointer(housingPointerX, housingPointerY, inside)
    }

    function noteHousingSurfaceHover(surface, hovered) {
        if (surface === "chrome")
            housingChromeHovered = hovered
        else if (surface === "left")
            housingLeftHovered = hovered
        else if (surface === "centre")
            housingCentreHovered = hovered
        else if (surface === "right")
            housingRightHovered = hovered
        else if (surface === "corner")
            housingCornerHovered = hovered
        syncHousingPointer()
    }

    function refreshInputMask() {
        var overlays = overlayRoom > 0 || taskbarMenuOpen || managerOpen
        if (overlays) {
            metricsEngine.applyInputMask(shell, [])
            return
        }
        if (housing.retractable && housing.fullscreenCovered()) {
            metricsEngine.applyInputMask(shell, [[-8, -8, 1, 1]])
            return
        }
        var rects = []
        if (housing.retracted && !housing.holds()) {
            rects = exposedRects()
        } else if (islands) {
            rects.push([leftIsland.x, leftIsland.y, leftIsland.width, leftIsland.height])
            if (centreIsland.visible)
                rects.push(shell.chromeMask(centreIsland))
            rects.push([rightIsland.x, rightIsland.y, rightIsland.width, rightIsland.height])
        } else if (chrome.visible) {
            rects.push(shell.chromeMask(chrome))
        } else {
            rects.push(shell.chromeMask(servicesRegion))
            rects.push(shell.chromeMask(systemRegion))
        }
        if (bar.cells) {
            for (var i = 0; i < bar.cells.length; i++) {
                var cell = bar.cells[i]
                if (!cell || !cell.visible || cell.flyoutMember)
                    continue
                var mapped = cell.renderedMaskPolygons ? cell.renderedMaskPolygons() : []
                for (var m = 0; m < mapped.length; m++) {
                    var clipped = clipMaskPolygon(mapped[m])
                    if (clipped)
                        rects.push(clipped)
                }
            }
        }
        metricsEngine.applyInputMask(shell, rects)
    }

    function visibleClipRect() {
        if (housing.taskbarBoundary && housing.progress < 0.98
                && !(bar && (bar.peekCell || bar.expandedStack !== ""))) {
            if (screenEdge === "bottom")
                return [0, 0, width, barY + chromeHeight + 1]
            if (screenEdge === "top")
                return [0, barY, width, Math.max(0, height - barY)]
            if (screenEdge === "left")
                return [barX, 0, Math.max(0, width - barX), height]
            return [0, 0, barX + chromeHeight + 1, height]
        }
        return [0, 0, width, height]
    }

    function clipMaskPolygon(entry) {
        if (!entry || entry.length < 4)
            return null
        var clip = visibleClipRect()
        var points = []
        var tagged = entry[entry.length - 1] === "polygon"
        var count = tagged ? entry.length - 1 : entry.length
        for (var i = 0; i < count; i++) {
            var pair = entry[i]
            if (!pair || pair.length < 2)
                continue
            points.push([pair[0], pair[1]])
        }
        if (points.length < 3)
            return null
        var clipped = clipPolygonRect(points, clip[0], clip[1], clip[0] + clip[2], clip[1] + clip[3])
        if (clipped.length < 3)
            return null
        clipped.push("polygon")
        return clipped
    }

    function clipPolygonRect(points, left, top, right, bottom) {
        function clipEdge(poly, inside, intersect) {
            var out = []
            if (!poly.length)
                return out
            var prev = poly[poly.length - 1]
            var prevIn = inside(prev)
            for (var i = 0; i < poly.length; i++) {
                var cur = poly[i]
                var curIn = inside(cur)
                if (curIn) {
                    if (!prevIn)
                        out.push(intersect(prev, cur))
                    out.push(cur)
                } else if (prevIn) {
                    out.push(intersect(prev, cur))
                }
                prev = cur
                prevIn = curIn
            }
            return out
        }
        var poly = points
        poly = clipEdge(poly, function(p) { return p[0] >= left },
                        function(a, b) {
                            var t = (left - a[0]) / ((b[0] - a[0]) || 1e-9)
                            return [left, a[1] + t * (b[1] - a[1])]
                        })
        poly = clipEdge(poly, function(p) { return p[0] <= right },
                        function(a, b) {
                            var t = (right - a[0]) / ((b[0] - a[0]) || 1e-9)
                            return [right, a[1] + t * (b[1] - a[1])]
                        })
        poly = clipEdge(poly, function(p) { return p[1] >= top },
                        function(a, b) {
                            var t = (top - a[1]) / ((b[1] - a[1]) || 1e-9)
                            return [a[0] + t * (b[0] - a[0]), top]
                        })
        poly = clipEdge(poly, function(p) { return p[1] <= bottom },
                        function(a, b) {
                            var t = (bottom - a[1]) / ((b[1] - a[1]) || 1e-9)
                            return [a[0] + t * (b[0] - a[0]), bottom]
                        })
        return poly
    }

    function chromeMask(item) {
        if (!item)
            return [0, 0, 0, 0]
        // Keep the chrome itself interactive. Rendered card faces and titles add
        // their own polygons so transparent overflow around the cards stays click-through.
        return [item.x, item.y, item.width, item.height]
    }

    function placePopup(host, popupWidth, popupHeight) {
        var x = host.x
        var y = host.y
        if (screenEdge === "bottom") {
            x = host.x + host.width - popupWidth
            y = host.y - popupHeight - 8
        } else if (screenEdge === "top") {
            x = host.x + host.width - popupWidth
            y = host.y + host.height + 8
        } else if (screenEdge === "left") {
            x = host.x + host.width + 8
            y = host.y
        } else {
            x = host.x - popupWidth - 8
            y = host.y
        }
        return popupPlacement.contain(x, y, popupWidth, popupHeight, shell.width, shell.height, 8)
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
        if (screenEdge === "top")
            return fullWidth || islands ? [0, 0] : [Math.max(0, (Screen.width - width) / 2), 0]
        if (screenEdge === "left")
            return fullWidth || islands ? [0, 0] : [0, Math.max(0, (Screen.height - height) / 2)]
        if (screenEdge === "right")
            return fullWidth || islands ? [Math.max(0, Screen.width - width), 0]
                                        : [Math.max(0, Screen.width - width), Math.max(0, (Screen.height - height) / 2)]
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
            taskbar: vertical ? [shell.closedHeight + shell.overlayRoom, shell.height]
                              : [shell.width, shell.closedHeight + shell.overlayRoom],
            edge: screenEdge,
            orientation: vertical ? "vertical" : "horizontal",
            thickness: closedHeight,
            origin: shell.outputOrigin(),
            chrome: shell.chromeRect(),
            chrome_color: Theme.rgb(look.chromeBase),
            composition: composition,
            layout: desktopConfig.taskbarLayout,
            angled_style: desktopConfig.taskbarAngledStyle,
            show_window_titles: desktopConfig.showWindowTitles,
            blade_titles: desktopConfig.bladeTitles,
            blade_title_sharpness: desktopConfig.bladeTitleSharpness,
            taskbar_visibility: desktopConfig.taskbarVisibility,
            blade_backplate: desktopConfig.bladeBackplate,
            retracted_exposure: desktopConfig.retractedExposure,
            reveal_delay_ms: desktopConfig.revealDelayMs,
            retract_delay_ms: desktopConfig.retractDelayMs,
            housing_state: housing.state,
            housing_progress: housing.progress,
            housing_pointer_hold: housing.pointerHold,
            housing_holds: housing.holds(),
            housing_hover_cell: !!(bar && bar.hoverCell),
            housing_peek_cell: !!(bar && bar.peekCell),
            housing_focus_cell: !!(bar && bar.focusCell),
            housing_exposure: exposedExtent,
            housing_hide_distance: screenHideDistance,
            exclusive_zone: housing.screenEdge ? 0 : closedHeight,
            exposed_strip: shell.exposedStrip(),
            exposed_rects: shell.exposedRects(),
            deploy_corner: deployCorner.visible
                           ? [deployCorner.x, deployCorner.y, deployCorner.width, deployCorner.height] : [],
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

    function appearanceScheme() {
        var mode = desktopConfig.appearanceMode || "dark"
        if (mode === "light")
            return "BlackSwanLight"
        if (mode === "neon")
            return "BlackSwanNeon"
        return "BlackSwanDark"
    }

    function applyAppearance() {
        var scheme = appearanceScheme()
        if (Theme.session.colorScheme !== scheme)
            Theme.session.applyColorScheme(scheme)
    }

    Component.onCompleted: {
        bar.presentation.start(Qt.resolvedUrl("../platform/kwin/geometry.js").toString().replace("file://", ""))
        session.setClockFormat(desktopConfig.clockFormat)
        applyAppearance()
        restoreOrganisation()
        shell.appliedEdge = screenEdge
        shell.appliedComposition = composition
        housing.mode = desktopConfig.taskbarVisibility || "screen_edge"
        housing.applyMode()
        if (housing.retractable) {
            housing.state = "retracted"
            housing.progress = 0
        }
        maskSync.restart()
    }

    Connections {
        target: desktopConfig
        function onChanged() {
            var nextMode = desktopConfig.taskbarVisibility || "screen_edge"
            housing.mode = nextMode
            housing.applyMode()
            // applyMode() stops the retract timer. Edge, exposure and other
            // preference changes must reschedule retraction while the housing
            // is still deployed and the pointer is elsewhere.
            if (housing.retractable && housing.progress > 0.98
                    && !housing.holds() && !housing.pointerHold)
                housing.releaseHold()
            bar.titlesInteractive = housing.pointerHold || housing.holds() || !!bar.focusCell
        }
    }

    Timer {
        id: fullscreenWatch
        interval: 220
        running: housing.retractable
        repeat: true
        onTriggered: {
            if (housing.fullscreenCovered()) {
                housing.progress = 0
                housing.state = "retracted"
            }
        }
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
        var hostHeight = Math.max(1, desktopPopup.height - (shell.vertical ? 0 : shell.closedHeight))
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
                                             desktopPopup.width, Math.max(1, desktopPopup.height - (shell.vertical ? 0 : shell.closedHeight)), 8,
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
            shell.housing.releaseHold()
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
                shell.housing.releaseHold()
            }
        }
    }

    Connections {
        target: desktopConfig
        function onChanged() {
            session.setClockFormat(desktopConfig.clockFormat)
            shell.applyAppearance()
            if (shell.appliedEdge !== shell.screenEdge || shell.appliedComposition !== shell.composition)
                shell.dismissTransient("")
            shell.appliedEdge = shell.screenEdge
            shell.appliedComposition = shell.composition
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
        x: shell.placePopup(popupHost(), width, height).x
        y: shell.placePopup(popupHost(), width, height).y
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
        x: shell.placePopup(popupHost(), width, height).x
        y: shell.placePopup(popupHost(), width, height).y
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
        x: shell.placePopup(popupHost(), width, height).x
        y: shell.placePopup(popupHost(), width, height).y
        z: 2
        onDismissed: shell.setConfigOpen(false)
    }

    readonly property real debugWidth: debugControls.active ? debugControls.width + 8 : 0

    HoverHandler {
        id: housingSurfacePointer
        onHoveredChanged: shell.noteHousingPointerPosition(point.position.x, point.position.y, hovered)
        onPointChanged: if (hovered)
            shell.noteHousingPointerPosition(point.position.x, point.position.y, true)
    }

    Item {
        id: deployCorner
        z: 8
        visible: false
        width: 44
        height: 44
        x: shell.screenEdge === "right" ? shell.width - width - 4 : 4
        y: shell.screenEdge === "bottom" ? shell.height - height - 4
           : shell.screenEdge === "top" ? 4
           : 4
        opacity: housing.retractable ? Math.max(0.35, 1 - housing.progress) : 0

        Rectangle {
            anchors.fill: parent
            anchors.margins: 8
            radius: look.swan ? 0 : 4
            color: look.rail
            border.width: 1
            border.color: Theme.neon ? Theme.illumination : Theme.accent
            opacity: 0.92
        }
        Column {
            anchors.centerIn: parent
            spacing: 3
            Repeater {
                model: 3
                Rectangle {
                    width: 14
                    height: 2
                    radius: 1
                    color: Theme.neon ? Theme.illumination : Theme.controlText
                }
            }
        }
        HoverHandler {
            onHoveredChanged: {
                if (hovered)
                    shell.noteHousingPointerPosition(point.position.x + deployCorner.x,
                                                     point.position.y + deployCorner.y, true)
                shell.noteHousingSurfaceHover("corner", hovered)
            }
            onPointChanged: if (hovered)
                shell.noteHousingPointerPosition(point.position.x + deployCorner.x,
                                                 point.position.y + deployCorner.y, true)
        }
        MouseArea {
            anchors.fill: parent
            onClicked: {
                housing.noteClick()
                shell.setServicesOpen(true)
            }
        }
        Accessible.role: Accessible.Button
        Accessible.name: "Services"
        Accessible.onPressAction: {
            housing.noteClick()
            shell.setServicesOpen(true)
        }
    }


    TaskbarSurface {
        id: chrome
        look: look
        visible: shell.interfaceShown && !shell.islands && shell.bladeBackplate
        opacity: 1
        x: shell.vertical ? shell.barX : (shell.fullWidth ? 0 : shell.compactX)
        y: shell.vertical ? (shell.fullWidth ? 0 : shell.compactX) : shell.barY
        width: shell.vertical ? chromeHeight : (shell.fullWidth ? shell.width : shell.compactWidth)
        height: shell.vertical ? (shell.fullWidth ? shell.height : shell.compactWidth) : chromeHeight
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
        HoverHandler {
            onHoveredChanged: shell.noteHousingSurfaceHover("chrome", hovered)
        }
    }

    TaskbarSurface {
        id: leftIsland
        look: look
        visible: shell.interfaceShown && shell.islands
        opacity: 1
        x: shell.vertical ? shell.barX : shell.metrics.edge
        y: shell.vertical ? shell.metrics.edge : shell.barY
        width: shell.vertical ? chromeHeight : shell.leftIslandWidth
        height: shell.vertical ? shell.leftIslandWidth : chromeHeight
        z: 1
        MouseArea {
            anchors.fill: parent
            acceptedButtons: Qt.RightButton
            onClicked: shell.setTaskbarMenuOpen(true)
        }
        HoverHandler {
            onHoveredChanged: shell.noteHousingSurfaceHover("left", hovered)
        }
    }

    TaskbarSurface {
        id: centreIsland
        look: look
        visible: shell.interfaceShown && shell.islands && shell.visibleTaskCount > 0 && shell.bladeBackplate
        opacity: 1
        x: shell.vertical ? shell.barX : (shell.islandPlace.centreX || 0)
        y: shell.vertical ? (shell.islandPlace.centreX || 0) : shell.barY
        width: shell.vertical ? chromeHeight : (shell.islandPlace.centreWidth || 0)
        height: shell.vertical ? (shell.islandPlace.centreWidth || 0) : chromeHeight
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
        HoverHandler {
            onHoveredChanged: shell.noteHousingSurfaceHover("centre", hovered)
        }
    }

    TaskbarSurface {
        id: rightIsland
        look: look
        visible: shell.interfaceShown && shell.islands
        opacity: 1
        x: shell.vertical ? shell.barX
           : (shell.islandPlace.rightX !== undefined ? shell.islandPlace.rightX
              : Math.max(shell.metrics.edge, shell.width - shell.metrics.edge - shell.rightIslandWidth))
        y: shell.vertical
           ? (shell.islandPlace.rightX !== undefined ? shell.islandPlace.rightX
              : Math.max(shell.metrics.edge, shell.height - shell.metrics.edge - shell.rightIslandWidth))
           : shell.barY
        width: shell.vertical ? chromeHeight : shell.rightIslandWidth
        height: shell.vertical ? shell.rightIslandWidth : chromeHeight
        z: 1
        MouseArea {
            anchors.fill: parent
            acceptedButtons: Qt.RightButton
            onClicked: shell.setTaskbarMenuOpen(true)
        }
        HoverHandler {
            onHoveredChanged: shell.noteHousingSurfaceHover("right", hovered)
        }
    }

    Item {
        id: servicesRegion
        x: shell.vertical
           ? (shell.islands ? leftIsland.x : chrome.x) + Math.max(0, (chromeHeight - shell.metrics.launcher) / 2)
           : (shell.islands ? leftIsland.x + shell.metrics.pad : chrome.x + shell.metrics.pad)
        y: shell.vertical
           ? (shell.islands ? leftIsland.y + shell.metrics.pad : chrome.y + shell.metrics.pad)
           : (shell.islands ? leftIsland.y : chrome.y)
        width: shell.vertical ? chromeHeight : shell.metrics.launcher
        height: shell.vertical ? shell.metrics.launcher : chromeHeight
        z: 2
        visible: shell.interfaceShown
        opacity: 1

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
                housing.noteClick()
                if (!manager.visible)
                    shell.dismissTransient("services")
                shell.setServicesOpen(!manager.visible)
            }
        }
    }

    Rectangle {
        id: servicesSplit
        visible: shell.interfaceShown && !shell.islands && shell.bladeBackplate
        x: shell.vertical ? chrome.x + (chrome.width - width) / 2
                          : servicesRegion.x + servicesRegion.width + shell.metrics.spacing
        width: shell.vertical ? shell.metrics.splitHeight : 1
        height: shell.vertical ? 1 : shell.metrics.splitHeight
        y: shell.vertical ? servicesRegion.y + servicesRegion.height + shell.metrics.spacing
                          : chrome.y + (chrome.height - height) / 2
        color: look.line
        opacity: 0.9
        z: 2
    }

    Item {
        id: bladeHost
        readonly property real tasksX: shell.vertical ? (shell.islands ? centreIsland.x : chrome.x) + 4
                                       : (shell.islands ? centreIsland.x + shell.metrics.pad
                                          : servicesSplit.x + servicesSplit.width + shell.metrics.spacing)
        readonly property real tasksY: shell.vertical
                                       ? (shell.islands ? centreIsland.y + shell.metrics.pad
                                          : servicesSplit.y + servicesSplit.height + shell.metrics.spacing)
                                       : (shell.islands ? shell.barY : chrome.y) + 4
        readonly property real tasksW: shell.vertical ? Math.max(32, chromeHeight - 8)
                                       : (shell.islands ? Math.max(0, centreIsland.width - shell.metrics.pad * 2)
                                          : Math.max(0, systemRegion.x - tasksX - shell.metrics.spacing))
        readonly property real tasksH: shell.vertical
                                       ? (shell.islands ? Math.max(0, centreIsland.height - shell.metrics.pad * 2)
                                          : Math.max(0, systemRegion.y - tasksY - shell.metrics.spacing))
                                       : Math.max(32, chromeHeight - 8)
        x: shell.screenEdge === "left" ? shell.barX
           : shell.screenEdge === "right" ? 0
           : 0
        y: shell.screenEdge === "top" ? shell.barY
           : shell.screenEdge === "bottom" ? 0
           : 0
        width: shell.screenEdge === "left" ? Math.max(0, shell.width - shell.barX)
               : shell.screenEdge === "right" ? (housing.taskbarBoundary ? shell.barX + chromeHeight + 1
                                                : shell.barX + chromeHeight)
               : shell.width
        height: shell.screenEdge === "top"
                ? ((housing.taskbarBoundary && housing.progress < 0.98
                    && !(bar && (bar.peekCell || bar.expandedStack !== "")))
                   ? chromeHeight + 1
                   : Math.max(0, shell.height - shell.barY))
                : shell.screenEdge === "bottom" ? (housing.taskbarBoundary ? shell.barY + chromeHeight + 1 : shell.height)
                : shell.height
        z: 2
        visible: shell.interfaceShown && (!shell.islands || shell.visibleTaskCount > 0)
        clip: housing.taskbarBoundary

        Item {
        id: tasksRegion
        x: bladeHost.tasksX - bladeHost.x
        y: bladeHost.tasksY - bladeHost.y
        width: bladeHost.tasksW
        height: bladeHost.tasksH
        visible: true
        opacity: 1
        clip: false

        PresentationBar {
            id: bar
            anchors.fill: parent
            clip: false
            preferredHeight: parent.height
            vertical: shell.vertical
            screenEdge: shell.screenEdge
            chromeCross: shell.closedHeight
            cellSpacing: desktopConfig.cellSpacing
            availableWidth: shell.islands
                            ? Math.max(64, shell.screenPrimary - shell.leftIslandWidth - shell.rightIslandWidth
                                       - shell.metrics.islandGap * 2 - shell.metrics.edge * 2 - shell.metrics.pad * 2)
                            : Math.max(64, shell.screenPrimary - shell.metrics.launcher - shell.measuredSystem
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
    }

    Rectangle {
        id: traySplit
        visible: shell.interfaceShown && !shell.islands && shell.bladeBackplate
        x: shell.vertical ? chrome.x + (chrome.width - width) / 2
                          : systemRegion.x - shell.metrics.spacing - 1
        width: shell.vertical ? shell.metrics.splitHeight : 1
        height: shell.vertical ? 1 : shell.metrics.splitHeight
        y: shell.vertical ? systemRegion.y - shell.metrics.spacing - 1
                          : chrome.y + (chrome.height - height) / 2
        color: look.line
        opacity: 0.9
        z: 2
    }

    Item {
        id: systemRegion
        width: shell.vertical ? chromeHeight
                              : Math.min(shell.systemCeiling,
                                         tray.implicitWidth + showDesktopButton.width + 8 + shell.debugWidth)
        height: shell.vertical
                ? Math.min(shell.systemCeiling,
                           tray.implicitHeight + showDesktopButton.height + 8 + shell.debugWidth)
                : chromeHeight
        x: shell.vertical ? (shell.islands ? rightIsland.x : chrome.x)
                          : (shell.islands ? rightIsland.x + rightIsland.width - width - shell.metrics.pad
                             : chrome.x + chrome.width - width - shell.metrics.pad)
        y: shell.vertical
           ? (shell.islands ? rightIsland.y + rightIsland.height - height - shell.metrics.pad
              : chrome.y + chrome.height - height - shell.metrics.pad)
           : (shell.islands ? rightIsland.y : chrome.y)
        z: 2
        visible: shell.interfaceShown
        opacity: 1

        Rectangle {
            id: showDesktopButton
            width: shell.vertical ? Math.max(shell.metrics.showDesktop, chromeHeight - shell.metrics.pad * 2)
                                  : shell.metrics.showDesktop
            height: shell.vertical ? shell.metrics.showDesktop
                                   : Math.max(shell.metrics.showDesktop, chromeHeight - shell.metrics.pad * 2)
            x: shell.vertical ? Math.max(0, (parent.width - width) / 2)
                              : parent.width - width - shell.debugWidth
            y: shell.vertical ? parent.height - height - shell.debugWidth
                              : (parent.height - height) / 2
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
            twoRow: shell.metrics.twoRow || shell.vertical
            vertical: shell.vertical
            maxWidth: Math.max(shell.metrics.clockWidth,
                               shell.systemCeiling - (shell.vertical ? 0 : showDesktopButton.width) - 8 - shell.debugWidth)
            width: shell.vertical ? parent.width : implicitWidth
            height: shell.vertical ? implicitHeight : parent.height
            x: shell.vertical ? 0 : Math.max(0, showDesktopButton.x - width - 6)
            y: shell.vertical ? Math.max(0, showDesktopButton.y - height - 6)
                              : (parent.height - height) / 2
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
    onPreviewRoomChanged: maskSync.restart()
    onTitleRoomChanged: maskSync.restart()
    onCompositionChanged: {
        shell.dismissTransient("")
        maskSync.restart()
    }
    onClosedHeightChanged: {
        shell.dismissTransient("")
        maskSync.restart()
    }
    onScreenEdgeChanged: {
        shell.dismissTransient("")
        housingChromeHovered = false
        housingLeftHovered = false
        housingCentreHovered = false
        housingRightHovered = false
        housingCornerHovered = false
        housingPointerKnown = false
        if (housing.retractable && !housing.holds())
            housing.releaseHold()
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
        height: Math.max(96, chromeHeight) + (shell.titleRoom > 0 ? shell.titleRoom : 0)
        radius: look.swan ? 0 : look.radius
        color: look.swan ? "transparent" : look.panel
        border.width: look.swan ? 0 : look.border
        border.color: look.line
        x: {
            var host = shell.islands ? centreIsland : chrome
            if (shell.screenEdge === "left")
                return popupPlacement.contain(host.x + host.width + 8, shell.stackFlyoutAnchor - height / 2,
                                              width, height, shell.width, shell.height, 8).x
            if (shell.screenEdge === "right")
                return popupPlacement.contain(host.x - width - 8, shell.stackFlyoutAnchor - height / 2,
                                              width, height, shell.width, shell.height, 8).x
            return popupPlacement.contain(shell.stackFlyoutAnchor - width / 2, 0, width, height, shell.width, shell.height, 8).x
        }
        y: {
            var host = shell.islands ? centreIsland : chrome
            if (shell.screenEdge === "top")
                return popupPlacement.contain(0, host.y + host.height + 8, width, height, shell.width, shell.height, 8).y
            if (shell.vertical)
                return popupPlacement.contain(0, shell.stackFlyoutAnchor - height / 2, width, height, shell.width, shell.height, 8).y
            return popupPlacement.contain(0, host.y - height - 8, width, height, shell.width, Math.max(1, host.y), 8).y
        }
        SwanSurface {
            anchors.fill: parent
            visible: look.swan
            silhouette: true
            fill: look.panel
            stroke: look.edge
            strokeWidth: 1
            z: -1
        }

        property real emerge: 1
        function playEmerge() {
            if (!look.spatialStacks) {
                emerge = 1
                return
            }
            emerge = 0
            emergeAnim.restart()
        }
        NumberAnimation {
            id: emergeAnim
            target: stackFlyout
            property: "emerge"
            from: 0
            to: 1
            duration: look.durationSlow
            easing.type: Easing.OutCubic
        }
        opacity: 0.35 + 0.65 * emerge
        scale: 0.92 + 0.08 * emerge
        transformOrigin: shell.screenEdge === "left" ? Item.Left
                         : shell.screenEdge === "right" ? Item.Right
                         : shell.screenEdge === "top" ? Item.Top
                         : Item.Bottom

        function rebuild() {
            var next = []
            representativeTile.cell = null
            playEmerge()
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
            transform: Translate {
                x: shell.screenEdge === "left" ? (1 - stackFlyout.emerge) * -36
                   : shell.screenEdge === "right" ? (1 - stackFlyout.emerge) * 36 : 0
                y: shell.screenEdge === "top" ? (1 - stackFlyout.emerge) * -36
                   : shell.screenEdge === "bottom" ? (1 - stackFlyout.emerge) * 36 : 0
            }
            Row {
                id: row
                property alias memberRow: row
                spacing: 8
                Rectangle {
                    id: representativeTile
                    property var cell: null
                    property url snapshot: ""
                    width: 140
                    height: 108 + (shell.titleRoom > 0 ? bar.titleBand : 0)
                    radius: 4
                    clip: true
                    color: cell && cell.handle && cell.handle.active ? Theme.surface : Theme.surfaceRaised
                    border.width: cell && cell.handle && cell.handle.active ? 1 : 0
                    border.color: Theme.accent
                    visible: cell !== null
                    readonly property bool titled: shell.desktopConfig.bladeTitles !== "never"
                                                   && (shell.desktopConfig.bladeTitles === "always"
                                                       || bar.titlesInteractive || bar.expandedStack !== "")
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
                    Text {
                        visible: representativeTile.titled
                        anchors.left: parent.left
                        anchors.right: parent.right
                        anchors.top: parent.top
                        anchors.margins: 4
                        height: bar.titleBand
                        elide: Text.ElideMiddle
                        textFormat: Text.PlainText
                        text: representativeTile.cell && representativeTile.cell.handle
                              ? (representativeTile.cell.handle.title || representativeTile.cell.handle.appName || "")
                              : ""
                        color: Theme.text
                        font: Theme.text11
                    }
                    Image {
                        anchors.fill: parent
                        anchors.topMargin: representativeTile.titled ? bar.titleBand : 0
                        fillMode: Image.PreserveAspectCrop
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
                        visible: false
                        anchors.left: parent.left
                        anchors.right: parent.right
                        anchors.bottom: parent.bottom
                        anchors.margins: 4
                        height: 16
                        elide: Text.ElideRight
                        textFormat: Text.PlainText
                        text: representativeTile.cell && representativeTile.cell.handle
                              ? (representativeTile.cell.handle.title || representativeTile.cell.handle.appName || "")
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
        width: shell.vertical ? Math.max(1, shell.Screen.width - shell.width) : shell.Screen.width
        height: shell.vertical ? shell.Screen.height : Math.max(1, shell.Screen.height - shell.height)
        title: "BlackSwan Stack Dismiss"
        LayerShell.Window.layer: LayerShell.Window.LayerOverlay
        LayerShell.Window.anchors: {
            if (shell.screenEdge === "top")
                return LayerShell.Window.AnchorBottom | LayerShell.Window.AnchorLeft | LayerShell.Window.AnchorRight
            if (shell.screenEdge === "left")
                return LayerShell.Window.AnchorTop | LayerShell.Window.AnchorBottom | LayerShell.Window.AnchorRight
            if (shell.screenEdge === "right")
                return LayerShell.Window.AnchorTop | LayerShell.Window.AnchorBottom | LayerShell.Window.AnchorLeft
            return LayerShell.Window.AnchorTop | LayerShell.Window.AnchorLeft | LayerShell.Window.AnchorRight
        }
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
