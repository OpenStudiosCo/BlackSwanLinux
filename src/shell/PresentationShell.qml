import QtQuick
import org.kde.layershell 1.0 as LayerShell
import BlackSwan 1.0
import BlackSwan.Services 1.0
import BlackSwan.Config 1.0
import "qml"
import "../platform/kde/theme"

// M3.3 experimental taskbar with responsive presentation.
Window {
    id: shell

    property string testHarness: ""
    readonly property int closedHeight: 136
    readonly property int chromeHeight: 124
    property bool servicesOpen: false

    visible: true
    flags: Qt.FramelessWindowHint
    color: "transparent"
    width: Screen.width - 24
    // A configure sent before an output scale change can leave the old width.
    property int widthRetries: 0
    onWidthChanged: if (width !== Screen.width - 24 && widthRetries < 3) {
        widthRetries++
        Qt.callLater(function() { shell.width = Qt.binding(function() { return shell.Screen.width - 24 }) })
    }
    Screen.onWidthChanged: widthRetries = 0
    // Room above the taskbar for the presentation menu, which grows with the font.
    readonly property real menuRoom: Math.min(Screen.height - closedHeight, Math.max(140, Math.ceil(bar.menuHeight) + 8))
    height: servicesOpen ? closedHeight + drawer.height + 8 : bar.menuOpen ? closedHeight + menuRoom : closedHeight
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

    ApplicationLauncher {
        id: launcher
        catalog: catalog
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
            taskbar: [shell.width, shell.height],
            chrome: [chrome.x, chrome.y, chrome.width, chrome.height],
            chrome_color: Theme.rgb(chrome.color),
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

    Component.onCompleted: bar.presentation.start(Qt.resolvedUrl("../platform/kwin/geometry.js").toString().replace("file://", ""))

    Window {
        id: desktop
        transientParent: null
        visible: true
        flags: Qt.FramelessWindowHint
        color: Theme.desktop
        width: shell.Screen.width
        height: shell.Screen.height
        title: "BlackSwan Desktop"
        LayerShell.Window.layer: LayerShell.Window.LayerBackground
        LayerShell.Window.anchors: LayerShell.Window.AnchorTop | LayerShell.Window.AnchorBottom | LayerShell.Window.AnchorLeft | LayerShell.Window.AnchorRight
        LayerShell.Window.exclusionZone: -1
        LayerShell.Window.keyboardInteractivity: LayerShell.Window.KeyboardInteractivityNone
        LayerShell.Window.scope: "desktop"
        LayerShell.Window.activateOnShow: false
    }

    MouseArea {
        anchors.fill: parent
        visible: shell.servicesOpen
        onClicked: shell.setServicesOpen(false)
    }

    Item {
        id: keyCatcher
        focus: shell.servicesOpen
        Keys.onPressed: function(event) {
            if (event.key === Qt.Key_Escape && shell.servicesOpen) {
                shell.setServicesOpen(false)
                event.accepted = true
            }
        }
    }

    ServicesDrawer {
        id: drawer
        visible: shell.servicesOpen
        applications: catalog.applications
        windows: shell.hiddenWindows()
        theme: Theme
        iconComponent: ThemeIcon {}
        limit: shell.Screen.height - shell.closedHeight - 8
        x: Math.max(0, Math.min(chrome.x, shell.width - width))
        y: chrome.y - height - 8
        z: 2
        onChosen: function(id) { shell.launchApplication(id) }
        onWindowChosen: function(id) { shell.activateWindow(id) }
        onWindowShown: function(id) { shell.showApplication(id) }
    }

    Rectangle {
        id: chrome
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.bottom: parent.bottom
        anchors.bottomMargin: 6
        readonly property real debugWidth: debugControls.active ? debugControls.width + 8 : 0
        width: Math.min(shell.width, Math.max(64, servicesButton.width + bar.implicitWidth + 20 + debugWidth))
        height: chromeHeight
        radius: 6
        color: Theme.surface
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
            width: Math.max(0, parent.width - x - 4 - chrome.debugWidth)
            availableWidth: shell.width - x - 4 - chrome.debugWidth
            adapter: KWinAdapter {}
            config: shell.desktopConfig
            output: outputOf(Qt.rect(shell.Screen.virtualX, shell.Screen.virtualY, 0, 0))
            testHarness: shell.testHarness
            servicesHost: shell
            menuHost: menuLayer
            menuLimit: shell.Screen.height - shell.closedHeight - 8
        }

        Loader {
            id: debugControls
            active: bar.presentation.debug
            anchors.right: parent.right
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
