import QtQuick
import QtQuick.Controls
import QtQuick.Dialogs
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import BlackSwan.Theme 1.0
import "../../platform/kde/theme"

// Conventional Services manager. Application launching stays immediate;
// process sampling starts only while a live view is visible.
Window {
    id: manager

    required property var catalog
    required property var inventory
    required property var launcher
    required property var monitor
    required property var library
    required property var config
    required property var session
    required property var look
    property var windows: []
    property var hiddenWindows: []

    property string view: "Overview"
    property string query: ""
    property string kind: "All"
    property string panel: ""
    property string selected: ""
    property var expanded: ({ "Applications": true, "Background": true, "System": true })
    property bool grouped: true
    property string sortKey: "cpu"
    property bool sortDesc: true
    property var history: []
    property var menuActions: []

    signal activateWindow(string id)
    signal showApplication(string id)
    signal launchCatalog(string id)
    signal closedByUser()

    readonly property var views: ["Overview", "Programs", "Settings", "System units", "Startup",
                                  "Performance", "Users", "Details"]

    function navIcon(name) {
        var files = {
            "Overview": "layout-dashboard.svg",
            "Programs": "blocks.svg",
            "Settings": "settings-2.svg",
            "System units": "list-tree.svg",
            "Startup": "power.svg",
            "Performance": "activity.svg",
            "Users": "users-round.svg",
            "Details": "cpu.svg"
        }
        return Qt.resolvedUrl("../icons/" + (files[name] || "blocks.svg"))
    }
    readonly property bool liveView: visible && (view === "Overview" || view === "Performance"
                                                 || view === "Users" || view === "Details")

    width: Math.min(920, Screen.width - 48)
    height: Math.min(580, Screen.height - 168)
    minimumWidth: 640
    minimumHeight: 420
    title: "Services"
    color: look.panel
    visible: false

    onVisibleChanged: updateSampling()
    onViewChanged: {
        updateSampling()
        if (view === "System units" || view === "Startup")
            monitor.refresh()
    }
    onLiveViewChanged: updateSampling()

    function updateSampling() {
        monitor.sampling = liveView
    }

    function open(section) {
        if (section) view = section
        visible = true
        raise()
        requestActivate()
        searchField.forceActiveFocus()
        inventory.refresh()
        catalog.refresh()
    }

    function state() {
        return {
            open: visible,
            view: view,
            query: query,
            panel: panel,
            selected: selected,
            programs: inventory.programs.length,
            processes: monitor.processes.length,
            systemd: monitor.systemdAvailable,
            sampling: monitor.sampling,
            searchFocused: searchField.activeFocus
        }
    }

    function matches(text) {
        return !query || String(text).toLowerCase().indexOf(query.toLowerCase()) >= 0
    }

    function launchSearch() {
        var rows = inventory.search(query)
        if (!rows.length)
            return
        launcher.launchFile(rows[0].path)
        manager.dismiss()
    }

    readonly property var programRows: {
        inventory.programs
        query
        kind
        var rows = inventory.search(query)
        if (kind === "All")
            return rows
        var matched = []
        for (var i = 0; i < rows.length; i++)
            if (rows[i].kind === kind) matched.push(rows[i])
        return matched
    }

    function windowForPid(pid) {
        for (var i = 0; i < windows.length; i++)
            if (windows[i].pid === pid) return windows[i]
        return null
    }

    function windowsForApp(id) {
        var rows = []
        for (var i = 0; i < windows.length; i++)
            if (windows[i].application === id || windows[i].appId === id) rows.push(windows[i])
        return rows
    }

    function moduleAvailable(module) {
        var list = monitor.settingsModules()
        for (var i = 0; i < list.length; i++)
            if (list[i].module === module) return true
        return false
    }

    readonly property var overviewModel: {
        var stamp = monitor.processes
        var q = query
        var g = grouped
        var w = windows
        var e = expanded
        var k = sortKey
        var d = sortDesc
        return overviewRows()
    }

    function sortRows(rows) {
        var key = sortKey
        var desc = sortDesc
        rows.sort(function(a, b) {
            var av = key === "name" ? String(a.name).toLowerCase()
                     : key === "pid" ? a.pid
                     : key === "rss" ? a.rss
                     : key === "user" ? String(a.user)
                     : a.cpu
            var bv = key === "name" ? String(b.name).toLowerCase()
                     : key === "pid" ? b.pid
                     : key === "rss" ? b.rss
                     : key === "user" ? String(b.user)
                     : b.cpu
            if (av < bv) return desc ? 1 : -1
            if (av > bv) return desc ? -1 : 1
            return 0
        })
        return rows
    }

    function overviewRows() {
        var rows = []
        var groups = grouped ? ["Applications", "Background", "System"] : ["All"]
        for (var g = 0; g < groups.length; g++) {
            var groupName = groups[g]
            var open = !grouped || expanded[groupName] !== false
            if (grouped)
                rows.push({ header: true, name: groupName, open: open })
            if (!open)
                continue
            var bucket = []
            for (var i = 0; i < monitor.processes.length; i++) {
                var process = monitor.processes[i]
                var win = windowForPid(process.pid)
                var ok = !grouped ? true
                         : groupName === "Applications" ? !!win
                         : groupName === "System" ? process.uid === 0
                         : !win && process.uid !== 0
                if (!ok) continue
                if (!(matches(process.name) || matches(process.pid) || matches(process.user)
                      || (win && matches(win.name))))
                    continue
                bucket.push({
                    header: false,
                    pid: process.pid,
                    name: win ? win.name : process.name,
                    user: process.user,
                    cpu: process.cpu,
                    rss: process.rss,
                    owned: process.owned,
                    windowId: win ? win.id : "",
                    icon: win ? win.icon : ""
                })
            }
            rows = rows.concat(sortRows(bucket))
        }
        return rows
    }

    function cycleView(step) {
        var at = views.indexOf(view)
        view = views[(at + step + views.length) % views.length]
        panel = ""
    }

    function runningProgram(item) {
        return windowsForApp(item.id).length > 0
    }

    Connections {
        target: monitor
        function onUpdated() {
            if (!manager.liveView) return
            var next = history.slice()
            next.push(monitor.resources.cpu || 0)
            if (next.length > 40) next.shift()
            history = next
        }
    }

    FileDialog {
        id: picker
        title: "Choose a wallpaper"
        nameFilters: ["Images (*.jpg *.jpeg *.png *.JPG *.JPEG *.PNG)"]
        onAccepted: {
            config.wallpaperImage = selectedFile.toString().replace("file://", "")
        }
    }

    Rectangle {
        id: desktopMenu
        visible: false
        width: 180
        height: menuColumn.height + 8
        radius: look.radius
        color: look.panel
        border.width: look.border
        border.color: look.line
        z: 20
        Column {
            id: menuColumn
            x: 4
            y: 4
            width: parent.width - 8
            Repeater {
                model: manager.menuActions
                Rectangle {
                    required property var modelData
                    width: parent.width
                    height: 26
                    color: menuPointer.containsMouse ? Theme.rowHover : "transparent"
                    Text {
                        anchors.verticalCenter: parent.verticalCenter
                        x: 8
                        text: modelData.label
                        color: Theme.text
                        font: Theme.text11
                    }
                    MouseArea {
                        id: menuPointer
                        anchors.fill: parent
                        hoverEnabled: true
                        onClicked: {
                            modelData.run()
                            desktopMenu.visible = false
                        }
                    }
                }
            }
        }
    }

    Column {
        anchors.fill: parent

        Rectangle {
            width: parent.width
            height: look.swan ? 52 : 44
            color: look.panel
            border.width: 0
            Row {
                anchors.fill: parent
                anchors.margins: 8
                spacing: 10
                Text {
                    id: managerTitle
                    anchors.verticalCenter: parent.verticalCenter
                    text: "Services"
                    color: Theme.text
                    font: look.swan ? Qt.font({ family: Theme.displayFamily, italic: Theme.swanFonts, pixelSize: Theme.size(22) }) : Theme.text13
                }
                TextField {
                    id: searchField
                    width: Math.min(280, Math.max(140, manager.width - managerTitle.width - 180))
                    height: 28
                    anchors.verticalCenter: parent.verticalCenter
                    placeholderText: view === "Programs" ? "Search installed programs"
                                     : view === "Settings" ? "Search settings"
                                     : "Find a program, process, PID or user"
                    text: manager.query
                    onTextChanged: manager.query = text
                    Keys.onReturnPressed: manager.launchSearch()
                }
                Item { width: Math.max(0, parent.width - managerTitle.width - searchField.width - 160); height: 1 }
                Button {
                    anchors.verticalCenter: parent.verticalCenter
                    text: "Refresh"
                    onClicked: {
                        inventory.refresh()
                        monitor.refresh()
                    }
                }
            }
            Rectangle {
                anchors.bottom: parent.bottom
                width: parent.width
                height: look.border
                color: look.line
            }
        }

        Row {
            width: parent.width
            height: parent.height - (look.swan ? 52 : 44)

            Rectangle {
                width: manager.width < 760 ? parent.width : look.navWidth
                height: manager.width < 760 ? 36 : parent.height
                color: look.swan ? look.rail : Theme.surfaceRaised
                visible: manager.width >= 760
                Column {
                    anchors.fill: parent
                    anchors.margins: 8
                    spacing: 2
                    Repeater {
                        model: manager.views
                        Rectangle {
                            required property string modelData
                            width: parent.width
                            height: look.swan ? 32 : 28
                            radius: look.swan ? 3 : Math.max(0, look.radius - 4)
                            color: manager.view === modelData ? Theme.rowHover : (navPointer.containsMouse ? Theme.rowHover : "transparent")
                            Rectangle {
                                visible: look.swan && manager.view === modelData
                                width: 3
                                height: parent.height
                                color: Theme.accent
                            }
                            Kirigami.Icon {
                                visible: look.swan
                                anchors.verticalCenter: parent.verticalCenter
                                x: 10
                                width: look.icon
                                height: look.icon
                                source: manager.navIcon(modelData)
                                isMask: true
                                color: manager.view === modelData ? Theme.accent : Theme.textMuted
                            }
                            Text {
                                anchors.verticalCenter: parent.verticalCenter
                                x: look.swan ? 36 : 8
                                text: modelData
                                color: Theme.text
                                font: Theme.text11
                            }
                            MouseArea {
                                id: navPointer
                                anchors.fill: parent
                                hoverEnabled: true
                                onClicked: {
                                    manager.view = modelData
                                    manager.panel = ""
                                    manager.selected = ""
                                }
                            }
                        }
                    }
                }
            }

            Column {
                width: parent.width - (manager.width < 760 ? 0 : look.navWidth)
                height: parent.height

                Flickable {
                    visible: manager.width < 760
                    width: parent.width
                    height: 36
                    contentWidth: compactNav.width
                    clip: true
                    Row {
                        id: compactNav
                        spacing: 4
                        Repeater {
                            model: manager.views
                            Rectangle {
                                required property string modelData
                                width: label.implicitWidth + 16
                                height: 28
                                color: manager.view === modelData ? Theme.control : "transparent"
                                Text {
                                    id: label
                                    anchors.centerIn: parent
                                    text: modelData
                                    color: Theme.text
                                    font: Theme.text10
                                }
                                MouseArea {
                                    anchors.fill: parent
                                    onClicked: manager.view = modelData
                                }
                            }
                        }
                    }
                }

                Rectangle {
                    width: parent.width
                    height: parent.height - (manager.width < 760 ? 36 : 0) - 28
                    color: look.panel

                    Flickable {
                        id: body
                        visible: view !== "Programs"
                        anchors.fill: parent
                        anchors.margins: 10
                        contentWidth: width
                        contentHeight: content.implicitHeight
                        clip: true
                        boundsBehavior: Flickable.StopAtBounds

                        Column {
                            id: content
                            width: body.width
                            spacing: 6

                            Text {
                                text: view === "Settings" && panel ? panel
                                      : view === "Overview" ? "Running software"
                                      : view === "Programs" ? "Installed programs"
                                      : view
                                color: Theme.text
                                font: look.swan ? Qt.font({ family: Theme.displayFamily, italic: Theme.swanFonts, pixelSize: Theme.size(22) }) : Theme.text13
                            }

                            // Overview
                            Column {
                                visible: view === "Overview"
                                width: parent.width
                                spacing: 4
                                Row {
                                    spacing: 8
                                    Button { text: grouped ? "Grouped" : "Ungrouped"; onClicked: grouped = !grouped }
                                    Text {
                                        anchors.verticalCenter: parent.verticalCenter
                                        text: monitor.processes.length + " processes"
                                        color: Theme.textMuted
                                        font: Theme.text11
                                    }
                                }
                                Row {
                                    spacing: 8
                                    Repeater {
                                        model: [
                                            { key: "name", label: "Name", width: 206 },
                                            { key: "pid", label: "PID", width: 56 },
                                            { key: "cpu", label: "CPU", width: 64 },
                                            { key: "rss", label: "Memory", width: 72 },
                                            { key: "user", label: "User", width: 80 }
                                        ]
                                        Text {
                                            required property var modelData
                                            width: modelData.width
                                            text: modelData.label + (sortKey === modelData.key ? (sortDesc ? " ↓" : " ↑") : "")
                                            color: Theme.textMuted
                                            font: Theme.text10
                                            MouseArea {
                                                anchors.fill: parent
                                                onClicked: {
                                                    if (sortKey === modelData.key) sortDesc = !sortDesc
                                                    else {
                                                        sortKey = modelData.key
                                                        sortDesc = modelData.key !== "name" && modelData.key !== "user"
                                                    }
                                                }
                                            }
                                        }
                                    }
                                }
                                Repeater {
                                    model: manager.overviewModel
                                    Rectangle {
                                        required property var modelData
                                        width: content.width
                                        height: modelData.header ? 22 : 28
                                        color: modelData.header ? Theme.surfaceRaised
                                               : selected === String(modelData.pid) ? Theme.rowHover : "transparent"
                                        Text {
                                            visible: modelData.header
                                            anchors.verticalCenter: parent.verticalCenter
                                            x: 4
                                            text: (modelData.open ? "▾ " : "▸ ") + modelData.name
                                            color: Theme.textMuted
                                            font: Theme.text10
                                        }
                                        Row {
                                            visible: !modelData.header
                                            anchors.fill: parent
                                            anchors.leftMargin: 4
                                            spacing: 8
                                            Loader {
                                                width: 18
                                                height: 18
                                                anchors.verticalCenter: parent.verticalCenter
                                                active: !!modelData.icon
                                                sourceComponent: ThemeIcon {}
                                                onLoaded: item.source = modelData.icon
                                            }
                                            Text {
                                                width: 180
                                                anchors.verticalCenter: parent.verticalCenter
                                                text: modelData.name
                                                color: Theme.text
                                                font: Theme.text11
                                                elide: Text.ElideRight
                                            }
                                            Text {
                                                width: 56
                                                anchors.verticalCenter: parent.verticalCenter
                                                text: modelData.header ? "" : String(modelData.pid)
                                                color: Theme.textMuted
                                                font: look.swan ? Theme.monoSmall : Theme.text10
                                            }
                                            Text {
                                                width: 64
                                                anchors.verticalCenter: parent.verticalCenter
                                                text: modelData.header ? "" : Number(modelData.cpu).toFixed(1) + "%"
                                                color: Theme.text
                                                font: look.swan ? Theme.monoSmall : Theme.text10
                                            }
                                            Text {
                                                width: 72
                                                anchors.verticalCenter: parent.verticalCenter
                                                text: modelData.header ? "" : modelData.rss + " kB"
                                                color: Theme.text
                                                font: look.swan ? Theme.monoSmall : Theme.text10
                                            }
                                            Text {
                                                anchors.verticalCenter: parent.verticalCenter
                                                text: modelData.user || ""
                                                color: Theme.textMuted
                                                font: Theme.text10
                                            }
                                        }
                                        MouseArea {
                                            anchors.fill: parent
                                            acceptedButtons: Qt.LeftButton | Qt.RightButton
                                            onClicked: function(mouse) {
                                                if (modelData.header) {
                                                    var next = Object.assign({}, manager.expanded)
                                                    next[modelData.name] = manager.expanded[modelData.name] === false
                                                    manager.expanded = next
                                                    return
                                                }
                                                manager.selected = String(modelData.pid)
                                                if (mouse.button === Qt.RightButton) {
                                                    manager.menuActions = []
                                                    if (modelData.windowId)
                                                        manager.menuActions.push({ label: "Activate window", run: function() { manager.activateWindow(modelData.windowId) } })
                                                    manager.menuActions.push({ label: "Details", run: function() { manager.view = "Details" } })
                                                    if (modelData.owned)
                                                        manager.menuActions.push({ label: "End task", run: function() { monitor.endProcess(modelData.pid) } })
                                                    desktopMenu.x = 24
                                                    desktopMenu.y = 80
                                                    desktopMenu.visible = true
                                                } else if (modelData.windowId) {
                                                    manager.activateWindow(modelData.windowId)
                                                }
                                            }
                                        }
                                    }
                                }
                            }

                            // Settings
                            Column {
                                visible: view === "Settings"
                                width: parent.width
                                spacing: 8

                                Grid {
                                    visible: panel === ""
                                    width: parent.width
                                    columns: width > 520 ? 2 : 1
                                    spacing: 8
                                    Repeater {
                                        model: [
                                            { id: "Appearance", description: "Wallpaper, colour and type" },
                                            { id: "Wallpaper", description: "Background image and colour" },
                                            { id: "Taskbar", description: "Size, surface and clock" },
                                            { id: "Window behaviour", description: "KWin window options", module: "kcm_kwinoptions" },
                                            { id: "Sound", description: "Volume and devices", module: "kcm_pulseaudio" },
                                            { id: "Network", description: "Connections", module: "kcm_networkmanagement" },
                                            { id: "Displays", description: "Resolution and arrangement", module: "kcm_kscreen" },
                                            { id: "Devices", description: "Bluetooth and printers", module: "kcm_bluetooth" },
                                            { id: "Power", description: "Energy behaviour", module: "kcm_powerdevilprofilesconfig" },
                                            { id: "Startup", description: "Session startup", view: "Startup" },
                                            { id: "System services", description: "systemd units", view: "System units" }
                                        ]
                                        Rectangle {
                                            required property var modelData
                                            width: Math.max(180, (parent.width - 8) / parent.columns - 4)
                                            height: visible ? 56 : 0
                                            visible: manager.matches(modelData.id + " " + modelData.description)
                                                     && (!modelData.module || manager.moduleAvailable(modelData.module))
                                            radius: look.swan ? look.chromeRadius : look.radius
                                            color: Theme.surfaceRaised
                                            border.width: look.border
                                            border.color: look.line
                                            Column {
                                                anchors.verticalCenter: parent.verticalCenter
                                                x: 10
                                                Text { text: modelData.id; color: Theme.text; font: Theme.text11 }
                                                Text { text: modelData.description; color: Theme.textMuted; font: Theme.text10 }
                                            }
                                            MouseArea {
                                                anchors.fill: parent
                                                onClicked: {
                                                    if (modelData.view) manager.view = modelData.view
                                                    else if (modelData.module) session.openSettings(modelData.module)
                                                    else manager.panel = modelData.id
                                                }
                                            }
                                        }
                                    }
                                }

                                Column {
                                    visible: panel === "Appearance" || panel === "Wallpaper"
                                    width: parent.width
                                    spacing: 8
                                    Button { text: "Settings"; onClicked: panel = "" }
                                    Text { text: "Wallpaper"; color: Theme.textMuted; font: Theme.text10 }
                                    Flow {
                                        width: parent.width
                                        spacing: 6
                                        Repeater {
                                            model: library.collection()
                                            Rectangle {
                                                required property var modelData
                                                width: 96
                                                height: 58
                                                radius: Math.max(0, look.radius - 4)
                                                border.width: config.wallpaperImage === modelData.path || (!config.wallpaperImage && modelData.path === library.defaultImage()) ? 2 : 1
                                                border.color: Theme.accent
                                                clip: true
                                                Image {
                                                    anchors.fill: parent
                                                    source: modelData.url
                                                    fillMode: Image.PreserveAspectCrop
                                                    asynchronous: true
                                                    sourceSize.width: 192
                                                    sourceSize.height: 116
                                                }
                                                MouseArea {
                                                    anchors.fill: parent
                                                    onClicked: config.wallpaperImage = modelData.path
                                                }
                                            }
                                        }
                                    }
                                    Row {
                                        spacing: 6
                                        Button { text: "Choose file"; onClicked: picker.open() }
                                        Button { text: "Solid colour"; onClicked: config.wallpaperImage = "none" }
                                        Button { text: "Restore defaults"; onClicked: config.restoreAppearance() }
                                    }
                                    ComboBox {
                                        width: 160
                                        model: ["fill", "fit", "stretch", "center", "tile"]
                                        currentIndex: Math.max(0, model.indexOf(config.wallpaperMode))
                                        onActivated: config.wallpaperMode = currentText
                                    }
                                    TextField {
                                        width: 160
                                        placeholderText: "Background colour"
                                        text: config.backgroundColor
                                        onEditingFinished: config.backgroundColor = text
                                    }
                                }

                                Column {
                                    visible: panel === "Appearance"
                                    width: parent.width
                                    spacing: 8
                                    Text { text: "Colour scheme"; color: Theme.textMuted; font: Theme.text10 }
                                    ComboBox {
                                        width: 220
                                        model: Theme.session.colorSchemes
                                        textRole: "name"
                                        onActivated: Theme.session.applyColorScheme(model[currentIndex].id)
                                    }
                                    Text { text: "Accent colour"; color: Theme.textMuted; font: Theme.text10 }
                                    Row {
                                        spacing: 6
                                        Repeater {
                                            model: ["#ff7967", "#b32719", "#3d7eff", "#72dfbf", "#d93419"]
                                            Rectangle {
                                                required property string modelData
                                                width: 22
                                                height: 22
                                                radius: look.radius ? 11 : 0
                                                color: modelData
                                                MouseArea { anchors.fill: parent; onClicked: Theme.session.applyAccentColor(modelData) }
                                            }
                                        }
                                    }
                                    Text { text: "Icon theme"; color: Theme.textMuted; font: Theme.text10 }
                                    ComboBox {
                                        width: 220
                                        model: Theme.session.iconThemes
                                        textRole: "name"
                                        onActivated: Theme.session.applyIconTheme(model[currentIndex].id)
                                    }
                                    Text { text: "Font"; color: Theme.textMuted; font: Theme.text10 }
                                    ComboBox {
                                        id: fontBox
                                        width: 220
                                        model: Theme.session.fonts
                                        onActivated: Theme.session.applyFont(currentText, 10)
                                    }
                                    CheckBox {
                                        text: "Animations"
                                        checked: config.animations
                                        onToggled: config.animations = checked
                                    }
                                    Text { text: "Visual treatment"; color: Theme.textMuted; font: Theme.text10 }
                                    ComboBox {
                                        width: 180
                                        model: ["swan", "baseline", "cygnet", "glass", "classic"]
                                        currentIndex: Math.max(0, model.indexOf(config.treatment))
                                        onActivated: config.treatment = currentText
                                    }
                                    Row {
                                        spacing: 6
                                        Button { text: "More colour settings"; onClicked: session.openSettings("kcm_colors") }
                                        Button { text: "More icon settings"; onClicked: session.openSettings("kcm_icons") }
                                        Button { text: "More font settings"; onClicked: session.openSettings("kcm_fonts") }
                                    }
                                }

                                Column {
                                    visible: panel === "Taskbar"
                                    width: parent.width
                                    spacing: 8
                                    Button { text: "Settings"; onClicked: panel = "" }
                                    Text { text: "Height"; color: Theme.textMuted; font: Theme.text10 }
                                    Slider { width: 240; from: 96; to: 180; stepSize: 2; value: config.taskbarHeight; onMoved: config.taskbarHeight = value }
                                    Text { text: "Corner radius"; color: Theme.textMuted; font: Theme.text10 }
                                    Slider { width: 240; from: 0; to: 24; stepSize: 1; value: config.taskbarRadius; onMoved: config.taskbarRadius = value }
                                    Text { text: "Surface opacity"; color: Theme.textMuted; font: Theme.text10 }
                                    Slider { width: 240; from: 0.45; to: 1; stepSize: 0.05; value: config.taskbarOpacity; onMoved: config.taskbarOpacity = value }
                                    Text { text: "Screen-edge margin"; color: Theme.textMuted; font: Theme.text10 }
                                    Slider { width: 240; from: 0; to: 24; stepSize: 1; value: config.taskbarMargin; onMoved: config.taskbarMargin = value }
                                    CheckBox { text: "Floating taskbar"; checked: config.taskbarFloating; onToggled: config.taskbarFloating = checked }
                                    CheckBox { text: "Overlay window controls"; checked: config.overlayControls; onToggled: config.overlayControls = checked }
                                    ComboBox {
                                        id: clockFormatBox
                                        width: 160
                                        textRole: "label"
                                        model: [
                                            { id: "", label: "Default" },
                                            { id: "HH:mm", label: "24-hour" },
                                            { id: "h:mm ap", label: "12-hour" }
                                        ]
                                        currentIndex: {
                                            for (var i = 0; i < model.length; i++)
                                                if (model[i].id === config.clockFormat) return i
                                            return 0
                                        }
                                        onActivated: config.clockFormat = model[currentIndex].id
                                    }
                                    Text { text: "Default presentation"; color: Theme.textMuted; font: Theme.text10 }
                                    ComboBox {
                                        width: 160
                                        model: ["preview", "icon", "hidden"]
                                        currentIndex: Math.max(0, model.indexOf(config.defaultPresentation))
                                        onActivated: config.defaultPresentation = currentText
                                    }
                                    Button { text: "Restore defaults"; onClicked: config.restoreDefaults() }
                                }
                            }

                            // System units
                            Column {
                                visible: view === "System units"
                                width: parent.width
                                spacing: 3
                                Text {
                                    visible: !monitor.systemdAvailable
                                    text: "System services are unavailable in this session."
                                    color: Theme.textMuted
                                    font: Theme.text11
                                }
                                Text {
                                    visible: monitor.systemdAvailable && !monitor.systemdMutable
                                    text: "This nested session can inspect services and will not change them."
                                    color: Theme.textMuted
                                    font: Theme.text11
                                }
                                Repeater {
                                    model: monitor.units
                                    Rectangle {
                                        required property var modelData
                                        width: content.width
                                        height: visible ? 26 : 0
                                        visible: manager.matches(modelData.name) || manager.matches(modelData.description)
                                        color: "transparent"
                                        Row {
                                            anchors.fill: parent
                                            spacing: 8
                                            Text { width: 220; text: modelData.name; color: Theme.text; font: Theme.text10; elide: Text.ElideRight; anchors.verticalCenter: parent.verticalCenter }
                                            Text { width: 80; text: modelData.active; color: Theme.textMuted; font: Theme.text10; anchors.verticalCenter: parent.verticalCenter }
                                            Text { width: 220; text: modelData.description; color: Theme.textMuted; font: Theme.text10; elide: Text.ElideRight; anchors.verticalCenter: parent.verticalCenter }
                                            Button {
                                                visible: monitor.systemdMutable
                                                text: modelData.active === "active" ? "Stop" : "Start"
                                                onClicked: monitor.unitAction(modelData.name, modelData.active === "active" ? "stop" : "start")
                                            }
                                        }
                                    }
                                }
                            }

                            // Startup
                            Column {
                                visible: view === "Startup"
                                width: parent.width
                                spacing: 3
                                Repeater {
                                    model: monitor.startup
                                    Rectangle {
                                        required property var modelData
                                        width: content.width
                                        height: visible ? 28 : 0
                                        visible: manager.matches(modelData.name)
                                        color: "transparent"
                                        Row {
                                            anchors.fill: parent
                                            spacing: 8
                                            Text { width: 220; text: modelData.name; color: Theme.text; font: Theme.text11; anchors.verticalCenter: parent.verticalCenter }
                                            Text { width: 100; text: modelData.source; color: Theme.textMuted; font: Theme.text10; anchors.verticalCenter: parent.verticalCenter }
                                            Text { width: 70; text: modelData.enabled ? "Enabled" : "Disabled"; color: Theme.text; font: Theme.text10; anchors.verticalCenter: parent.verticalCenter }
                                            Button {
                                                visible: modelData.kind === "autostart"
                                                text: modelData.enabled ? "Disable" : "Enable"
                                                onClicked: monitor.setStartupEnabled(modelData.id, !modelData.enabled)
                                            }
                                        }
                                    }
                                }
                            }

                            // Performance
                            Column {
                                visible: view === "Performance"
                                width: parent.width
                                spacing: 8
                                Text { text: "CPU  " + Number(monitor.resources.cpu || 0).toFixed(1) + "%"; color: Theme.text; font: Theme.text13 }
                                Canvas {
                                    id: cpuChart
                                    width: parent.width
                                    height: 72
                                    onPaint: {
                                        var ctx = getContext("2d")
                                        ctx.reset()
                                        ctx.strokeStyle = Theme.accent
                                        ctx.beginPath()
                                        for (var i = 0; i < history.length; i++) {
                                            var x = history.length < 2 ? 0 : i * width / (history.length - 1)
                                            var y = height - height * Math.min(1, history[i] / 100)
                                            if (i === 0) ctx.moveTo(x, y)
                                            else ctx.lineTo(x, y)
                                        }
                                        ctx.stroke()
                                    }
                                    Connections {
                                        target: manager
                                        function onHistoryChanged() { cpuChart.requestPaint() }
                                    }
                                }
                                Text {
                                    text: "Memory  " + Math.round((monitor.resources.memoryUsed || 0) / 1024) + " / "
                                          + Math.round((monitor.resources.memoryTotal || 0) / 1024) + " MiB"
                                    color: Theme.text
                                    font: Theme.text11
                                }
                                Text {
                                    text: "Swap  " + Math.round((monitor.resources.swapUsed || 0) / 1024) + " / "
                                          + Math.round((monitor.resources.swapTotal || 0) / 1024) + " MiB"
                                    color: Theme.text
                                    font: Theme.text11
                                }
                                Text {
                                    text: "Disk activity  " + (monitor.resources.diskSectors || 0) + " sectors since the last sample"
                                    color: Theme.text
                                    font: Theme.text11
                                }
                                Text {
                                    text: "Network activity  " + (monitor.resources.networkBytes || 0) + " bytes since the last sample"
                                    color: Theme.text
                                    font: Theme.text11
                                }
                                Text {
                                    visible: !!(monitor.resources.gpu && monitor.resources.gpu.available)
                                    text: "GPU  " + Number(monitor.resources.gpu ? monitor.resources.gpu.percent : 0).toFixed(0) + "%"
                                    color: Theme.text
                                    font: Theme.text11
                                }
                                Text {
                                    visible: !(monitor.resources.gpu && monitor.resources.gpu.available)
                                    text: "GPU activity is unavailable on this system."
                                    color: Theme.textMuted
                                    font: Theme.text11
                                }
                            }

                            // Users
                            Column {
                                visible: view === "Users"
                                width: parent.width
                                spacing: 3
                                Repeater {
                                    model: monitor.users
                                    Rectangle {
                                        required property var modelData
                                        width: content.width
                                        height: visible ? 26 : 0
                                        visible: manager.matches(modelData.name)
                                        color: "transparent"
                                        Text {
                                            anchors.verticalCenter: parent.verticalCenter
                                            text: modelData.name + "  ·  " + modelData.processes + " processes  ·  "
                                                  + modelData.rss + " kB  ·  " + modelData.session
                                            color: Theme.text
                                            font: Theme.text11
                                        }
                                    }
                                }
                            }

                            // Details
                            Column {
                                visible: view === "Details"
                                width: parent.width
                                spacing: 3
                                Repeater {
                                    model: monitor.processes
                                    Rectangle {
                                        required property var modelData
                                        width: content.width
                                        height: visible ? 26 : 0
                                        visible: manager.matches(modelData.name) || manager.matches(modelData.pid)
                                                 || manager.matches(modelData.command)
                                        color: selected === String(modelData.pid) ? Theme.rowHover : "transparent"
                                        Text {
                                            anchors.verticalCenter: parent.verticalCenter
                                            text: modelData.pid + "  " + modelData.user + "  " + modelData.name
                                                  + "  " + Number(modelData.cpu).toFixed(1) + "%  " + modelData.rss + " kB"
                                            color: Theme.text
                                            font: Theme.text10
                                            elide: Text.ElideRight
                                            width: parent.width
                                        }
                                        MouseArea {
                                            anchors.fill: parent
                                            onClicked: manager.selected = String(modelData.pid)
                                        }
                                    }
                                }
                                Text {
                                    visible: selected !== "" && !!monitor.process(parseInt(selected)).pid
                                    width: parent.width
                                    wrapMode: Text.Wrap
                                    text: {
                                        var item = monitor.process(parseInt(selected))
                                        return item.pid ? ("PID " + item.pid + "\n" + item.command + "\n" + item.user) : ""
                                    }
                                    color: Theme.textMuted
                                    font: Theme.text11
                                }
                            }
                        }
                    }

                    Item {
                        id: programsPane
                        visible: view === "Programs"
                        anchors.fill: parent
                        anchors.margins: 10

                        Text {
                            id: programsTitle
                            text: "Installed programs"
                            color: Theme.text
                            font: look.swan ? Qt.font({ family: Theme.displayFamily, italic: Theme.swanFonts, pixelSize: Theme.size(22) }) : Theme.text13
                        }
                        Row {
                            id: programsFilters
                            anchors.top: programsTitle.bottom
                            anchors.topMargin: 10
                            spacing: 6
                            Repeater {
                                model: ["All", "graphical", "terminal"]
                                Button {
                                    required property string modelData
                                    text: modelData === "All" ? "All" : modelData === "graphical" ? "Graphical" : "Terminal"
                                    highlighted: kind === modelData
                                    onClicked: kind = modelData
                                }
                            }
                        }
                        ListView {
                            id: programsList
                            anchors.top: programsFilters.bottom
                            anchors.topMargin: 6
                            anchors.left: parent.left
                            anchors.right: parent.right
                            anchors.bottom: parent.bottom
                            clip: true
                            model: manager.programRows
                            boundsBehavior: Flickable.StopAtBounds
                            delegate: Rectangle {
                                required property var modelData
                                width: programsList.width
                                height: 40
                                color: selected === modelData.id ? Theme.rowHover : "transparent"
                                Row {
                                    anchors.fill: parent
                                    spacing: 8
                                    Loader {
                                        width: 22
                                        height: 22
                                        anchors.verticalCenter: parent.verticalCenter
                                        sourceComponent: ThemeIcon {}
                                        onLoaded: item.source = modelData.icon
                                    }
                                    Column {
                                        anchors.verticalCenter: parent.verticalCenter
                                        width: 220
                                        Text { text: modelData.name; color: Theme.text; font: Theme.text11; elide: Text.ElideRight; width: parent.width }
                                        Text { text: modelData.comment || modelData.source; color: Theme.textMuted; font: Theme.text10; elide: Text.ElideRight; width: parent.width }
                                    }
                                    Text {
                                        anchors.verticalCenter: parent.verticalCenter
                                        width: 70
                                        text: manager.runningProgram(modelData) ? "Running" : modelData.kind
                                        color: Theme.textMuted
                                        font: Theme.text10
                                    }
                                    ComboBox {
                                        width: 100
                                        anchors.verticalCenter: parent.verticalCenter
                                        model: ["preview", "icon", "hidden"]
                                        currentIndex: Math.max(0, model.indexOf(config.presentation(modelData.id)))
                                        onActivated: config.setPresentation(modelData.id, currentText)
                                    }
                                    Button {
                                        anchors.verticalCenter: parent.verticalCenter
                                        text: manager.runningProgram(modelData) ? "Show" : "Open"
                                        onClicked: {
                                            var open = manager.windowsForApp(modelData.id)
                                            if (open.length) manager.activateWindow(open[0].id)
                                            else launcher.launchFile(modelData.path)
                                        }
                                    }
                                }
                                MouseArea {
                                    anchors.fill: parent
                                    acceptedButtons: Qt.RightButton
                                    onClicked: function(mouse) {
                                        manager.selected = modelData.id
                                        manager.menuActions = [
                                            { label: "Open", run: function() { launcher.launchFile(modelData.path) } },
                                            { label: "Preview", run: function() { config.setPresentation(modelData.id, "preview") } },
                                            { label: "Icon", run: function() { config.setPresentation(modelData.id, "icon") } },
                                            { label: "Hidden", run: function() { config.setPresentation(modelData.id, "hidden") } }
                                        ]
                                        desktopMenu.x = 40
                                        desktopMenu.y = 80
                                        desktopMenu.visible = true
                                    }
                                }
                            }
                            footer: Column {
                                width: programsList.width
                                Repeater {
                                    model: hiddenWindows
                                    Rectangle {
                                        required property var modelData
                                        width: programsList.width
                                        height: manager.matches(modelData.name) ? 28 : 0
                                        visible: manager.matches(modelData.name)
                                        color: "transparent"
                                        Text {
                                            anchors.verticalCenter: parent.verticalCenter
                                            text: modelData.name + "  ·  hidden window"
                                            color: Theme.text
                                            font: Theme.text11
                                        }
                                        MouseArea {
                                            anchors.fill: parent
                                            onClicked: manager.activateWindow(modelData.id)
                                        }
                                    }
                                }
                            }
                        }
                    }
                }

                Rectangle {
                    width: parent.width
                    height: 28
                    color: look.panel
                    Text {
                        anchors.verticalCenter: parent.verticalCenter
                        x: 10
                        text: view === "Performance" || view === "Overview" || view === "Details" || view === "Users"
                              ? (monitor.sampling ? "Live measurements" : "Measurements paused")
                              : view === "Programs" ? inventory.programs.length + " programs"
                              : view
                        color: Theme.textMuted
                        font: Theme.text10
                    }
                }
            }
        }
    }

    onClosing: function(close) {
        close.accepted = false
        visible = false
        closedByUser()
    }

    Shortcut {
        sequence: "Escape"
        onActivated: {
            if (desktopMenu.visible)
                desktopMenu.visible = false
            else
                manager.dismiss()
        }
    }

    function dismiss() {
        visible = false
        closedByUser()
    }
    Shortcut {
        sequence: "Ctrl+F"
        onActivated: searchField.forceActiveFocus()
    }
    Shortcut {
        sequence: "Ctrl+Tab"
        onActivated: manager.cycleView(1)
    }
    Shortcut {
        sequence: "Ctrl+Shift+Tab"
        onActivated: manager.cycleView(-1)
    }
    Shortcut {
        sequence: "Return"
        enabled: view === "Programs"
        onActivated: manager.launchSearch()
    }
}
