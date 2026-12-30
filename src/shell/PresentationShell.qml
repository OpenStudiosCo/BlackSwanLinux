import QtQuick
import org.kde.layershell 1.0 as LayerShell
import BlackSwan 1.0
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
    readonly property int chromeHeight: Math.max(72, closedHeight - 12)
    property bool servicesOpen: false
    property bool quickOpen: false
    property bool configOpen: false
    property bool managerOpen: false
    readonly property var session: DesktopSession
    readonly property var desktopSurface: desktop

    visible: true
    flags: Qt.FramelessWindowHint
    color: "transparent"
    readonly property int expectedWidth: desktopConfig.taskbarFloating ? Screen.width - 24 : Screen.width
    width: expectedWidth
    // A configure sent before an output scale change can leave the old width.
    property int widthRetries: 0
    onWidthChanged: if (width !== expectedWidth && widthRetries < 3) {
        widthRetries++
        Qt.callLater(function() { shell.width = Qt.binding(function() { return shell.expectedWidth }) })
    }
    Screen.onWidthChanged: widthRetries = 0
    // Room above the taskbar for the presentation menu, which grows with the font.
    readonly property real menuRoom: Math.min(Screen.height - closedHeight, Math.max(140, Math.ceil(bar.menuHeight) + 8))
    height: servicesOpen ? closedHeight + drawer.height + 8
            : bar.menuOpen ? closedHeight + menuRoom
            : quickOpen ? closedHeight + quick.height + 8
            : configOpen ? closedHeight + taskbarConfig.height + 8
            : trayMenu.visible ? closedHeight + trayMenu.height + 8
            : closedHeight
    title: "BlackSwan Taskbar"

    LayerShell.Window.layer: LayerShell.Window.LayerTop
    LayerShell.Window.anchors: LayerShell.Window.AnchorBottom
    LayerShell.Window.exclusionZone: closedHeight
    LayerShell.Window.keyboardInteractivity: LayerShell.Window.KeyboardInteractivityOnDemand
    LayerShell.Window.scope: "dock"
    LayerShell.Window.activateOnShow: false

    ApplicationCatalog {
        id: catalog
    }

    ApplicationInventory {
        id: inventory
    }

    ApplicationLauncher {
        id: launcher
        catalog: catalog
    }

    SystemMonitor {
        id: monitor
    }

    WallpaperLibrary {
        id: wallpapers
    }

    Look {
        id: look
    }

    readonly property var desktopConfig: DesktopConfig

    function setServicesOpen(open) {
        servicesOpen = open
        if (open) {
            catalog.refresh()
            shell.requestActivate()
            keyCatcher.forceActiveFocus()
        }
    }

    function launchApplication(id) {
        var ok = launcher.launch(id)
        setServicesOpen(false)
        return ok
    }

    function openManager(section) {
        managerOpen = true
        manager.open(section || "Overview")
    }

    function setManagerPanel(name) {
        openManager("Settings")
        manager.panel = name || ""
    }

    function closeManager() {
        manager.visible = false
        managerOpen = false
        monitor.sampling = false
    }

    function windowRows() {
        var rows = []
        for (var i = 0; i < bar.cells.length; i++) {
            var cell = bar.cells[i]
            if (!cell.handle.isWindow) continue
            rows.push({
                id: cell.handle.id,
                name: cell.handle.title || cell.handle.appName,
                icon: cell.handle.icon,
                application: cell.applicationId,
                appId: cell.handle.appId,
                pid: cell.handle.pid,
                minimized: cell.handle.minimized
            })
        }
        return rows
    }

    function desktopAction(id) {
        if (id === "wallpaper") { openManager("Settings"); manager.panel = "Wallpaper" }
        else if (id === "appearance") { openManager("Settings"); manager.panel = "Appearance" }
        else if (id === "display") session.openSettings("kcm_kscreen")
        else if (id === "taskbar") { openManager("Settings"); manager.panel = "Taskbar" }
        else if (id === "terminal") launchApplication("konsole")
        else if (id === "files") launchApplication("dolphin")
        else if (id === "services") openManager("Overview")
        desktop.desktopMenu.visible = false
    }

    function managerState() {
        var state = manager.state()
        state.ok = true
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
            setServicesOpen(false)
            quickOpen = false
        }
        configOpen = open
        if (open) {
            shell.requestActivate()
            taskbarConfig.forceActiveFocus()
        }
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
        if (servicesOpen) {
            for (var i = 0; i < catalog.applications.length; i++) {
                var app = catalog.applications[i]
                rows.push({ id: app.id, name: app.name, rect: drawer.rowRect(app.id) })
            }
            for (var j = 0; j < hidden.length; j++)
                rows.push({ id: hidden[j].id, name: hidden[j].name, rect: drawer.rowRect(hidden[j].id), hidden: true })
        }
        return {
            ok: true,
            open: servicesOpen,
            applications: catalog.applications,
            hidden: hidden,
            button: [buttonAt.x, buttonAt.y, servicesButton.width, servicesButton.height],
            drawer: servicesOpen ? [drawer.x, drawer.y, drawer.width, drawer.height] : [],
            rows: rows,
            height: shell.height
        }
    }

    function layoutState() {
        return {
            ok: true,
            desktop: [desktop.width, desktop.height],
            desktop_color: Theme.rgb(desktop.color),
            wallpaper: desktop.desktopWallpaper.resolved,
            treatment: desktopConfig.treatment,
            taskbar: [shell.width, shell.height],
            chrome: [chrome.x, chrome.y, chrome.width, chrome.height],
            chrome_color: Theme.rgb(Theme.surface),
            tray: tray.state().rect,
            controls: debugControls.active ? [debugControls.x + chrome.x, debugControls.y + chrome.y,
                                              debugControls.width, debugControls.height] : []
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
    }

    Connections {
        target: session.tray
        function onMenuReady(id, entries) { shell.showTrayMenu(id, entries) }
    }

    Window {
        id: desktop
        property alias desktopMenu: desktopMenu
        property alias desktopWallpaper: desktopWallpaper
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
        LayerShell.Window.keyboardInteractivity: desktopMenu.visible ? LayerShell.Window.KeyboardInteractivityOnDemand
                                                 : LayerShell.Window.KeyboardInteractivityNone
        LayerShell.Window.scope: "desktop"
        LayerShell.Window.activateOnShow: false

        WallpaperView {
            id: desktopWallpaper
            anchors.fill: parent
            library: wallpapers
        }

        MouseArea {
            anchors.fill: parent
            acceptedButtons: Qt.RightButton
            onClicked: function(mouse) {
                desktopMenu.x = Math.min(mouse.x, desktop.width - desktopMenu.width - 8)
                desktopMenu.y = Math.min(mouse.y, desktop.height - desktopMenu.height - 8)
                desktopMenu.visible = true
                desktop.requestActivate()
                desktopMenu.forceActiveFocus()
            }
        }

        DesktopMenu {
            id: desktopMenu
            look: look
            actions: [
                { id: "wallpaper", label: "Change wallpaper" },
                { id: "appearance", label: "Appearance settings" },
                { id: "display", label: "Display settings" },
                { id: "taskbar", label: "Taskbar settings" },
                { id: "terminal", label: "Open terminal" },
                { id: "files", label: "Open file manager" },
                { id: "services", label: "Open Services" }
            ]
            onChosen: function(id) { shell.desktopAction(id) }
            onDismissed: desktopMenu.visible = false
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
        onActivateWindow: function(id) { shell.activateWindow(id) }
        onShowApplication: function(id) { shell.showApplication(id) }
        onLaunchCatalog: function(id) { shell.launchApplication(id) }
        onClosedByUser: shell.managerOpen = false
        onVisibleChanged: {
            shell.managerOpen = visible
            if (visible) {
                windows = shell.windowRows()
                hiddenWindows = shell.hiddenWindows()
            }
        }
    }

    Connections {
        target: desktopConfig
        function onChanged() { session.setClockFormat(desktopConfig.clockFormat) }
    }

    MouseArea {
        anchors.fill: parent
        visible: shell.servicesOpen || shell.quickOpen || shell.configOpen || trayMenu.visible
        onClicked: {
            if (shell.servicesOpen) shell.setServicesOpen(false)
            if (shell.quickOpen) shell.setQuickOpen(false)
            if (shell.configOpen) shell.setConfigOpen(false)
            if (trayMenu.visible) shell.closeTrayMenu()
        }
    }

    Item {
        id: keyCatcher
        focus: shell.servicesOpen || shell.quickOpen || shell.configOpen
        Keys.onPressed: function(event) {
            if (event.key !== Qt.Key_Escape) return
            if (shell.servicesOpen) shell.setServicesOpen(false)
            if (shell.quickOpen) shell.setQuickOpen(false)
            if (shell.configOpen) shell.setConfigOpen(false)
            if (trayMenu.visible) shell.closeTrayMenu()
            event.accepted = true
        }
    }

    ServicesDrawer {
        id: drawer
        visible: shell.servicesOpen
        applications: catalog.applications
        inventory: inventory
        windows: shell.hiddenWindows()
        theme: Theme
        look: look
        iconComponent: ThemeIcon {}
        limit: shell.Screen.height - shell.closedHeight - 8
        x: Math.max(0, Math.min(chrome.x, shell.width - width))
        y: chrome.y - height - 8
        z: 2
        onChosen: function(id) {
            if (catalog.application(id).id)
                shell.launchApplication(id)
            else {
                var program = inventory.program(id)
                if (program.path) {
                    launcher.launchFile(program.path)
                    shell.setServicesOpen(false)
                }
            }
        }
        onWindowChosen: function(id) { shell.activateWindow(id) }
        onWindowShown: function(id) { shell.showApplication(id) }
        onManageRequested: {
            shell.setServicesOpen(false)
            shell.openManager("Programs")
        }
    }

    QuickSettings {
        id: quick
        visible: shell.quickOpen
        session: shell.session
        look: look
        limit: shell.Screen.height - shell.closedHeight - 8
        x: Math.max(0, Math.min(chrome.x + chrome.width - width, shell.width - width))
        y: chrome.y - height - 8
        z: 2
        onDismissed: shell.setQuickOpen(false)
        onConfigureRequested: shell.setConfigOpen(true)
    }

    Rectangle {
        id: trayMenu
        visible: false
        width: 180
        height: Math.max(8, trayMenuColumn.height + 8)
        radius: look.radius
        color: look.panel
        border.width: look.border
        border.color: look.line
        x: Math.max(0, Math.min(chrome.x + chrome.width - width, shell.width - width))
        y: chrome.y - height - 8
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
        x: Math.max(0, Math.min(chrome.x + chrome.width - width, shell.width - width))
        y: chrome.y - height - 8
        z: 2
        onDismissed: shell.setConfigOpen(false)
    }

    Rectangle {
        id: chrome
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.bottom: parent.bottom
        anchors.bottomMargin: desktopConfig.taskbarFloating ? desktopConfig.taskbarMargin : 0
        readonly property real debugWidth: debugControls.active ? debugControls.width + 8 : 0
        readonly property real trayWidth: tray.implicitWidth
        width: Math.min(shell.width, Math.max(64, servicesButton.width + bar.implicitWidth + trayWidth + 28 + debugWidth))
        height: chromeHeight
        radius: look.chromeRadius
        color: look.chrome
        border.width: look.border
        border.color: look.line
        visible: bar.taskbarShown
        z: 1

        ServicesButton {
            id: servicesButton
            x: 8
            anchors.verticalCenter: parent.verticalCenter
            open: shell.servicesOpen
            theme: Theme
            onToggled: shell.setServicesOpen(!shell.servicesOpen)
        }

        PresentationBar {
            id: bar
            x: servicesButton.x + servicesButton.width + 8
            y: 4
            preferredHeight: Math.max(64, chrome.height - 8)
            cellSpacing: desktopConfig.cellSpacing
            width: Math.max(0, parent.width - x - tray.width - 12 - chrome.debugWidth)
            availableWidth: shell.width - x - tray.width - 12 - chrome.debugWidth
            adapter: KWinAdapter {}
            config: shell.desktopConfig
            output: outputOf(Qt.rect(shell.Screen.virtualX, shell.Screen.virtualY, 0, 0))
            testHarness: shell.testHarness
            servicesHost: shell
            menuHost: menuLayer
            menuLimit: shell.Screen.height - shell.closedHeight - 8
        }

        SystemTray {
            id: tray
            session: shell.session
            look: look
            anchors.right: parent.right
            anchors.rightMargin: 8 + chrome.debugWidth
            anchors.verticalCenter: parent.verticalCenter
            onQuickRequested: shell.setQuickOpen(!shell.quickOpen)
            onConfigRequested: shell.setConfigOpen(!shell.configOpen)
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

    Item {
        id: menuLayer
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        height: 0
        z: 3
    }
}
