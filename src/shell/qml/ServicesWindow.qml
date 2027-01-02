import QtQuick
import QtQuick.Controls
import QtQuick.Dialogs
import QtQuick.Layouts
import BlackSwan.Theme 1.0
import BlackSwan.Presentation 1.0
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
    property var relations: null
    property int relationStamp: 0
    property bool stackExpanded: false
    signal collapseStackRequested()

    property string view: "Overview"
    property string query: ""
    property string kind: "All"
    property string panel: ""
    property string selected: ""
    property string selectedKind: ""
    property var expanded: ({ "Applications": true, "Background": true, "System": true })
    property bool grouped: true
    property string sortKey: "cpu"
    property bool sortDesc: true
    property int frames: 0
    property var history: []
    property var menuActions: []

    signal activateWindow(string id)
    signal closeWindow(string id)
    signal showApplication(string id)
    signal launchCatalog(string id)
    signal closedByUser()

    PopupPlacement {
        id: popupPlacement
    }

    function placeContextMenu(item, mouse) {
        var at = item.mapToItem(manager.contentItem, mouse.x, mouse.y)
        var placed = popupPlacement.place(at.x, at.y, desktopMenu.width, desktopMenu.height,
                                          manager.width, manager.height, 8, false,
                                          Qt.application.layoutDirection === Qt.RightToLeft)
        desktopMenu.x = placed.x
        desktopMenu.y = placed.y
        desktopMenu.visible = true
        Qt.callLater(function() {
            if (!desktopMenu.visible)
                return
            var again = popupPlacement.place(at.x, at.y, desktopMenu.width, desktopMenu.height,
                                              manager.width, manager.height, 8, at.y > manager.height / 2,
                                              Qt.application.layoutDirection === Qt.RightToLeft)
            desktopMenu.x = again.x
            desktopMenu.y = again.y
        })
    }
    Connections {
        target: manager.relations
        function onChanged() { manager.relationStamp++ }
    }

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
    height: Math.min(580, Screen.height - Math.max(120, (config ? config.taskbarHeight : 136) + 32))
    minimumWidth: 640
    minimumHeight: 420
    title: "Services"
    color: look.panel
    visible: false

    onVisibleChanged: updateSampling()
    onActiveChanged: if (active && visible) focusSearch()
    onViewChanged: {
        updateSampling()
        if (view === "System units" || view === "Startup")
            monitor.refresh()
    }
    onLiveViewChanged: updateSampling()

    function updateSampling() {
        monitor.sampling = liveView
    }

    function focusSearch() {
        searchField.forceActiveFocus()
    }

    function open(section) {
        if (section) view = section
        visible = true
        raise()
        requestActivate()
        focusSearch()
        Qt.callLater(focusSearch)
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
            selectedKind: selectedKind,
            programs: inventory.programs.length,
            processes: monitor.processes.length,
            systemd: monitor.systemdAvailable,
            sampling: monitor.sampling,
            searchFocused: searchField.activeFocus,
            frames: frames
        }
    }

    onFrameSwapped: frames += 1

    function matches(text) {
        return !query || String(text).toLowerCase().indexOf(query.toLowerCase()) >= 0
    }

    function formatMemory(kb) {
        var value = Number(kb) || 0
        if (value >= 1024 * 1024)
            return (value / (1024 * 1024)).toFixed(1) + " GiB"
        if (value >= 1024)
            return (value / 1024).toFixed(1) + " MiB"
        return Math.round(value) + " KiB"
    }

    function formatRate(bytes, seconds) {
        var value = Number(bytes) || 0
        var per = seconds > 0 ? value / seconds : value
        if (per >= 1024 * 1024)
            return (per / (1024 * 1024)).toFixed(1) + " MiB/s"
        if (per >= 1024)
            return (per / 1024).toFixed(1) + " KiB/s"
        return Math.round(per) + " B/s"
    }

    function formatCount(value, unit) {
        return String(value) + " " + unit
    }

    readonly property real sampleSeconds: 1.5

    function launchSearch() {
        var rows = inventory.search(query)
        if (!rows.length)
            return
        launcher.launchApplication(rows[0].id)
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
        var r = relationStamp
        return overviewRows()
    }

    readonly property var detailModel: {
        var stamp = relationStamp
        var q = query
        var w = windows
        var p = monitor.processes
        return detailRows()
    }

    function selectRelation(kind, id) {
        selectedKind = kind || ""
        selected = id ? String(id) : ""
    }

    function expandGroup(id) {
        if (!id)
            return
        var next = Object.assign({}, expanded)
        next[id] = true
        expanded = next
    }

    function selectedDetails() {
        if (!relations || !selected)
            return ({})
        var kind = selectedKind
        var id = selected
        if (!kind) {
            if (id.indexOf("{") === 0)
                kind = "window"
            else if (String(parseInt(id, 10)) === id)
                kind = "process"
            else
                kind = "application"
        }
        if (id.indexOf("app:") === 0)
            id = id.substring(4)
        return relations.details(kind, id)
    }

    function detailsText() {
        relationStamp
        if (!relations)
            return ""
        var item = selectedDetails()
        var lines = []
        if (item.name) lines.push(item.name)
        if (item.title && item.title !== item.name) lines.push(item.title)
        if (item.application_name) lines.push("Application: " + item.application_name)
        if (item.application) lines.push("Identity: " + item.application)
        else if (item.kind === "application" && item.id) lines.push("Identity: " + item.id)
        if (item.confidence) lines.push("Relationship: " + item.confidence)
        if (item.process_confidence) lines.push("Process: " + item.process_confidence)
        if (item.pid) lines.push("PID " + item.pid + (item.start ? "  start " + item.start : ""))
        if (item.exe) lines.push(item.exe)
        if (item.command) lines.push(item.command)
        if (item.cpu !== undefined) lines.push(Number(item.cpu).toFixed(1) + "%  " + manager.formatMemory(item.rss || 0))
        if (item.measurement) lines.push(item.measurement)
        if (item.representation) lines.push("Taskbar: " + item.representation)
        if (item.workspace !== undefined && item.kind === "window") lines.push("Workspace " + item.workspace)
        if (item.active) lines.push("Active window")
        if (item.minimized) lines.push("Minimised")
        var wins = item.windows || []
        for (var i = 0; i < wins.length; i++)
            lines.push((wins[i].minimized ? "Minimised: " : "Window: ") + wins[i].title
                       + "  " + (wins[i].representation || "preview")
                       + (wins[i].active ? "  active" : ""))
        var procs = item.processes || []
        for (var p = 0; p < procs.length; p++)
            lines.push("Process: " + procs[p].name + "  PID " + procs[p].pid
                       + "  " + (procs[p].confidence || ""))
        if (!lines.length)
            return "No confirmed relationship is available for this entry."
        return lines.join("\n")
    }

    function activateSelected() {
        var item = selectedDetails()
        if (selectedKind === "window" || selected.indexOf("{") === 0)
            manager.activateWindow(item.id || selected)
        else if (item.windows && item.windows.length)
            manager.activateWindow(item.windows[0].id)
    }

    function detailRows() {
        if (!relations)
            return monitor.processes
        var rows = []
        var groups = relations.overview()
        for (var g = 0; g < groups.length; g++) {
            var group = groups[g]
            if (group.kind === "application") {
                rows.push({ kind: "application", id: group.id, name: group.name,
                            confidence: group.confidence, pid: group.window_count })
            }
            var wins = group.windows || []
            for (var w = 0; w < wins.length; w++) {
                rows.push({ kind: "window", id: wins[w].id, name: wins[w].title,
                            title: wins[w].title, confidence: wins[w].confidence, pid: wins[w].pid })
            }
            var procs = group.processes || []
            for (var p = 0; p < procs.length; p++) {
                rows.push({ kind: "process", id: String(procs[p].pid), name: procs[p].name,
                            confidence: procs[p].confidence, pid: procs[p].pid })
            }
        }
        return rows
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
        if (grouped && relations) {
            var groupedRows = []
            var groups = relations.overview()
            for (var g = 0; g < groups.length; g++) {
                var group = groups[g]
                var key = group.id || group.name
                var open = expanded[key] !== false
                groupedRows.push({ header: true, name: group.name + "  " + (group.window_count || group.process_count || 0),
                                   key: key, open: open,
                                   kind: group.kind, count: group.window_count || group.process_count || 0 })
                if (!open)
                    continue
                if (group.kind === "application" || group.kind === "unresolved") {
                    if (group.kind === "application") {
                        groupedRows.push({
                            header: false, application: true, id: group.id, name: group.name,
                            pid: group.window_count, user: group.confidence, cpu: group.cpu, rss: group.rss,
                            owned: false, windowId: group.windows && group.windows.length ? group.windows[0].id : "",
                            icon: group.icon, windows: group.window_count, processes: group.process_count,
                            measurement: group.measurement
                        })
                    }
                    var wins = group.windows || []
                    for (var w = 0; w < wins.length; w++) {
                        var win = wins[w]
                        if (!(matches(win.title) || matches(win.application) || matches(win.pid)))
                            continue
                        groupedRows.push({
                            header: false, name: win.title, pid: win.pid, user: win.representation,
                            cpu: 0, rss: 0, owned: false, windowId: win.id, icon: "",
                            minimized: win.minimized, confidence: win.confidence, window: true
                        })
                    }
                    var procs = group.processes || []
                    for (var p = 0; p < procs.length; p++) {
                        var proc = procs[p]
                        groupedRows.push({
                            header: false, name: proc.name, pid: proc.pid, user: proc.user,
                            cpu: proc.cpu, rss: proc.rss, owned: proc.owned, windowId: "",
                            confidence: proc.confidence
                        })
                    }
                } else {
                    var list = group.processes || []
                    for (var i = 0; i < list.length; i++) {
                        var item = list[i]
                        if (!(matches(item.name) || matches(item.pid) || matches(item.user)))
                            continue
                        groupedRows.push({
                            header: false, name: item.name, pid: item.pid, user: item.user,
                            cpu: item.cpu, rss: item.rss, owned: item.owned, windowId: "",
                            confidence: item.confidence
                        })
                    }
                }
            }
            return groupedRows
        }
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
        height: Math.max(8, Math.min(menuColumn.height + 8, parent ? Math.max(32, parent.height - 16) : menuColumn.height + 8))
        clip: menuColumn.height + 8 > height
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
                TextField {
                    id: searchField
                    width: Math.min(420, Math.max(180, manager.width - 180))
                    height: 28
                    anchors.verticalCenter: parent.verticalCenter
                    placeholderText: view === "Programs" ? "Search installed programs"
                                     : view === "Settings" ? "Search settings"
                                     : "Find a program, process, PID or user"
                    text: manager.query
                    cursorDelegate: SearchCursor { target: searchField }
                    onTextEdited: manager.query = text
                    Keys.onReturnPressed: manager.launchSearch()
                    Accessible.name: placeholderText
                }
                Item { width: Math.max(0, parent.width - searchField.width - 120); height: 1 }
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
                            ThemeIcon {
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
                            activeFocusOnTab: true
                            Keys.onPressed: function(event) {
                                if (event.key === Qt.Key_Return || event.key === Qt.Key_Space) {
                                    manager.view = modelData
                                    manager.panel = ""
                                    manager.selected = ""
                                    event.accepted = true
                                }
                            }
                            Rectangle {
                                anchors.fill: parent
                                color: "transparent"
                                border.width: parent.activeFocus ? 2 : 0
                                border.color: Theme.focusRing
                                radius: parent.radius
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
                        ScrollBar.vertical: ScrollBar {
                            // Breeze AlwaysOn binds Separator.thickness to its own size and loops.
                            policy: body.contentHeight > body.height + 1 ? ScrollBar.AsNeeded : ScrollBar.AlwaysOff
                            minimumSize: 0.18
                        }

                        Column {
                            id: content
                            width: Math.max(0, body.width - 10)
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
                                id: overviewColumn
                                visible: view === "Overview"
                                width: parent.width
                                spacing: 2
                                readonly property real pidWidth: 58
                                readonly property real cpuWidth: 78
                                readonly property real memWidth: 92
                                readonly property real userWidth: 84
                                readonly property real nameWidth: Math.max(140, width - pidWidth - cpuWidth - memWidth - userWidth - 34)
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
                                Rectangle {
                                    width: parent.width
                                    height: 1
                                    color: look.line
                                }
                                Row {
                                    width: parent.width
                                    spacing: 8
                                    Repeater {
                                        model: [
                                            { key: "name", label: "Name", width: overviewColumn.nameWidth, align: Text.AlignLeft },
                                            { key: "pid", label: "PID", width: overviewColumn.pidWidth, align: Text.AlignRight },
                                            { key: "cpu", label: "CPU", width: overviewColumn.cpuWidth, align: Text.AlignRight },
                                            { key: "rss", label: "Memory", width: overviewColumn.memWidth, align: Text.AlignRight },
                                            { key: "user", label: "User", width: overviewColumn.userWidth, align: Text.AlignLeft }
                                        ]
                                        Text {
                                            required property var modelData
                                            width: modelData.width
                                            text: modelData.label + (sortKey === modelData.key ? (sortDesc ? "  ↓" : "  ↑") : "")
                                            color: sortKey === modelData.key ? Theme.text : Theme.textMuted
                                            font: Theme.text10
                                            horizontalAlignment: modelData.align
                                            MouseArea {
                                                anchors.fill: parent
                                                cursorShape: Qt.PointingHandCursor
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
                                        height: modelData.header ? 24 : 30
                                        color: modelData.header ? Theme.surfaceRaised
                                               : selected === String(modelData.windowId || modelData.id || modelData.pid) ? Theme.rowHover : "transparent"
                                        Text {
                                            visible: modelData.header
                                            anchors.verticalCenter: parent.verticalCenter
                                            x: 6
                                            text: (modelData.open ? "▾  " : "▸  ") + modelData.name
                                            color: Theme.text
                                            font: Theme.text10
                                        }
                                        Row {
                                            visible: !modelData.header
                                            anchors.fill: parent
                                            anchors.leftMargin: 4
                                            anchors.rightMargin: 4
                                            spacing: 8
                                            Loader {
                                                width: 18
                                                height: 18
                                                anchors.verticalCenter: parent.verticalCenter
                                                active: !!modelData.icon
                                                sourceComponent: ThemeIcon {}
                                                onLoaded: item.source = modelData.icon
                                            }
                                            Item {
                                                width: overviewColumn.nameWidth - 26
                                                height: parent.height
                                                Column {
                                                    anchors.verticalCenter: parent.verticalCenter
                                                    width: parent.width
                                                    Text {
                                                        width: parent.width
                                                        text: modelData.name
                                                        color: Theme.text
                                                        font: Theme.text11
                                                        elide: Text.ElideRight
                                                    }
                                                }
                                            }
                                            Text {
                                                width: overviewColumn.pidWidth
                                                anchors.verticalCenter: parent.verticalCenter
                                                horizontalAlignment: Text.AlignRight
                                                text: modelData.header ? "" : String(modelData.pid)
                                                color: Theme.textMuted
                                                font: look.swan ? Theme.monoSmall : Theme.text10
                                            }
                                            Item {
                                                width: overviewColumn.cpuWidth
                                                height: parent.height
                                                Rectangle {
                                                    anchors.right: parent.right
                                                    anchors.verticalCenter: parent.verticalCenter
                                                    width: parent.width
                                                    height: 3
                                                    radius: 1
                                                    color: Theme.mix(Theme.surface, Theme.text, 0.08)
                                                    Rectangle {
                                                        anchors.right: parent.right
                                                        height: parent.height
                                                        width: parent.width * Math.min(1, Number(modelData.cpu) / 100)
                                                        radius: 1
                                                        color: Number(modelData.cpu) >= 25 ? Theme.warning : Theme.accent
                                                        opacity: 0.55
                                                    }
                                                }
                                                Text {
                                                    anchors.right: parent.right
                                                    anchors.verticalCenter: parent.verticalCenter
                                                    anchors.verticalCenterOffset: -5
                                                    text: modelData.header || modelData.window ? "" : Number(modelData.cpu).toFixed(1) + "%"
                                                    color: Theme.text
                                                    font: look.swan ? Theme.monoSmall : Theme.text10
                                                }
                                            }
                                            Text {
                                                width: overviewColumn.memWidth
                                                anchors.verticalCenter: parent.verticalCenter
                                                horizontalAlignment: Text.AlignRight
                                                text: modelData.header || modelData.window ? "" : manager.formatMemory(modelData.rss)
                                                color: Theme.text
                                                font: look.swan ? Theme.monoSmall : Theme.text10
                                            }
                                            Text {
                                                width: overviewColumn.userWidth
                                                anchors.verticalCenter: parent.verticalCenter
                                                text: modelData.user || ""
                                                color: Theme.textMuted
                                                font: Theme.text10
                                                elide: Text.ElideRight
                                            }
                                        }
                                        MouseArea {
                                            anchors.fill: parent
                                            acceptedButtons: Qt.LeftButton | Qt.RightButton
                                            onClicked: function(mouse) {
                                                if (modelData.header) {
                                                    var next = Object.assign({}, manager.expanded)
                                                    var key = modelData.key || modelData.name
                                                    next[key] = manager.expanded[key] === false
                                                    manager.expanded = next
                                                    return
                                                }
                                                if (modelData.application)
                                                    manager.selectRelation("application", modelData.id)
                                                else if (modelData.window)
                                                    manager.selectRelation("window", modelData.windowId)
                                                else
                                                    manager.selectRelation("process", String(modelData.pid))
                                                if (mouse.button === Qt.RightButton) {
                                                    manager.menuActions = []
                                                    if (modelData.windowId)
                                                        manager.menuActions.push({ label: "Activate window", run: function() { manager.activateWindow(modelData.windowId) } })
                                                    manager.menuActions.push({ label: "Details", run: function() { manager.view = "Details" } })
                                                    if (modelData.owned)
                                                        manager.menuActions.push({ label: "End task", run: function() { monitor.endProcess(modelData.pid) } })
                                                    manager.placeContextMenu(this, mouse)
                                                } else if (modelData.application) {
                                                    manager.view = "Details"
                                                } else if (modelData.windowId) {
                                                    manager.activateWindow(modelData.windowId)
                                                } else {
                                                    manager.view = "Details"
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

                                Flow {
                                    id: settingsGrid
                                    visible: panel === ""
                                    width: parent.width
                                    spacing: 0
                                    readonly property int columns: width > 560 && !manager.query ? 2 : 1
                                    Repeater {
                                        model: [
                                            { id: "Appearance", description: "Wallpaper, colour and type", icon: "preferences-desktop-theme" },
                                            { id: "Wallpaper", description: "Background image and colour", icon: "preferences-desktop-wallpaper" },
                                            { id: "Taskbar", description: "Size, surface and clock", icon: "configure" },
                                            { id: "Window behaviour", description: "KWin window options", module: "kcm_kwinoptions", icon: "preferences-system-windows" },
                                            { id: "Sound", description: "Volume and devices", module: "kcm_pulseaudio", icon: "audio-volume-high" },
                                            { id: "Network", description: "Connections", module: "kcm_networkmanagement", icon: "network-wired" },
                                            { id: "Displays", description: "Resolution and arrangement", module: "kcm_kscreen", icon: "video-display" },
                                            { id: "Devices", description: "Bluetooth and printers", module: "kcm_bluetooth", icon: "preferences-devices-tree" },
                                            { id: "Power", description: "Energy behaviour", module: "kcm_powerdevilprofilesconfig", icon: "battery" },
                                            { id: "Startup", description: "Session startup", view: "Startup", icon: "system-run" },
                                            { id: "System services", description: "systemd units", view: "System units", icon: "preferences-system-services" }
                                        ]
                                        Rectangle {
                                            id: settingsRow
                                            required property var modelData
                                            width: visible ? settingsGrid.width / settingsGrid.columns : 0
                                            height: visible ? 48 : 0
                                            visible: manager.matches(modelData.id + " " + modelData.description)
                                                     && (!modelData.module || manager.moduleAvailable(modelData.module))
                                            color: settingsPointer.containsMouse || settingsRow.activeFocus ? Theme.rowHover : "transparent"
                                            activeFocusOnTab: visible
                                            Accessible.role: Accessible.Button
                                            Accessible.name: modelData.id + ". " + modelData.description
                                            function activate() {
                                                if (modelData.view) manager.view = modelData.view
                                                else if (modelData.module) session.openSettings(modelData.module)
                                                else manager.panel = modelData.id
                                            }
                                            ThemeIcon {
                                                anchors.verticalCenter: parent.verticalCenter
                                                x: 4
                                                width: 22
                                                height: 22
                                                control: settingsRow.modelData.icon
                                            }
                                            Column {
                                                anchors.verticalCenter: parent.verticalCenter
                                                x: 36
                                                width: parent.width - 48
                                                Text { text: settingsRow.modelData.id; color: Theme.text; font: Theme.text13 }
                                                Text { text: settingsRow.modelData.description; color: Theme.textMuted; font: Theme.text10 }
                                            }
                                            Rectangle {
                                                anchors.left: parent.left
                                                anchors.right: parent.right
                                                anchors.bottom: parent.bottom
                                                height: 1
                                                color: look.line
                                            }
                                            Rectangle {
                                                anchors.fill: parent
                                                color: "transparent"
                                                border.width: settingsRow.activeFocus ? 2 : 0
                                                border.color: Theme.focusRing
                                            }
                                            MouseArea {
                                                id: settingsPointer
                                                anchors.fill: parent
                                                hoverEnabled: true
                                                onClicked: settingsRow.activate()
                                            }
                                            Keys.onPressed: function(event) {
                                                if (event.key === Qt.Key_Return || event.key === Qt.Key_Space) {
                                                    settingsRow.activate()
                                                    event.accepted = true
                                                }
                                            }
                                        }
                                    }
                                }

                                Column {
                                    visible: panel === "Appearance"
                                    width: parent.width
                                    spacing: 8
                                    Button { text: "Settings"; onClicked: panel = "" }
                                    Text { text: "Appearance"; color: Theme.textMuted; font: Theme.text10 }
                                    ThemeComboBox {
                                        width: 220
                                        model: ["Dark", "Light", "Neon"]
                                        currentIndex: config.appearanceMode === "light" ? 1 : config.appearanceMode === "neon" ? 2 : 0
                                        onActivated: {
                                            config.appearanceMode = currentText.toLowerCase()
                                            Theme.session.applyColorScheme(currentIndex === 1 ? "BlackSwanLight"
                                                                           : currentIndex === 2 ? "BlackSwanNeon"
                                                                           : "BlackSwanDark")
                                        }
                                    }
                                    Text { text: "Colour scheme"; color: Theme.textMuted; font: Theme.text10 }
                                    ThemeComboBox {
                                        id: schemeBox
                                        width: 220
                                        model: Theme.session.colorSchemes
                                        textRole: "name"
                                        currentIndex: {
                                            var list = Theme.session.colorSchemes
                                            for (var i = 0; i < list.length; i++)
                                                if (list[i].id === Theme.session.colorScheme) return i
                                            return 0
                                        }
                                        onActivated: Theme.session.applyColorScheme(model[currentIndex].id)
                                    }
                                    Text { text: "Visual effects"; color: Theme.textMuted; font: Theme.text10 }
                                    ThemeComboBox {
                                        width: 220
                                        model: ["Off", "Subtle", "Cinematic"]
                                        currentIndex: config.effectsLevel === "off" ? 0 : config.effectsLevel === "cinematic" ? 2 : 1
                                        onActivated: config.effectsLevel = currentText.toLowerCase()
                                    }
                                    Text { text: "Accent colour"; color: Theme.textMuted; font: Theme.text10 }
                                    Row {
                                        spacing: 8
                                        Repeater {
                                            model: ["#ff7967", "#b32719", "#3d7eff", "#72dfbf", "#d93419"]
                                            Rectangle {
                                                id: swatch
                                                required property string modelData
                                                width: 22
                                                height: 22
                                                radius: look.radius ? 11 : 0
                                                color: modelData
                                                border.width: Qt.colorEqual(Theme.accent, modelData) ? 2 : 1
                                                border.color: swatch.activeFocus ? Theme.focusRing : Theme.text
                                                activeFocusOnTab: true
                                                Accessible.role: Accessible.Button
                                                Accessible.name: "Accent " + modelData
                                                MouseArea { anchors.fill: parent; onClicked: Theme.session.applyAccentColor(modelData) }
                                                Keys.onPressed: function(event) {
                                                    if (event.key === Qt.Key_Return || event.key === Qt.Key_Space) {
                                                        Theme.session.applyAccentColor(modelData)
                                                        event.accepted = true
                                                    }
                                                }
                                            }
                                        }
                                    }
                                    Text { text: "Icon theme"; color: Theme.textMuted; font: Theme.text10 }
                                    ThemeComboBox {
                                        width: 220
                                        model: Theme.session.iconThemes
                                        textRole: "name"
                                        currentIndex: {
                                            var list = Theme.session.iconThemes
                                            for (var i = 0; i < list.length; i++)
                                                if (list[i].id === Theme.session.iconTheme) return i
                                            return 0
                                        }
                                        onActivated: Theme.session.applyIconTheme(model[currentIndex].id)
                                    }
                                    Text { text: "Font"; color: Theme.textMuted; font: Theme.text10 }
                                    ThemeComboBox {
                                        id: fontBox
                                        width: 220
                                        model: Theme.session.fonts
                                        currentIndex: Math.max(0, model.indexOf(Theme.font.family))
                                        onActivated: Theme.session.applyFont(currentText, Theme.font.pointSize > 0 ? Theme.font.pointSize : 10)
                                    }
                                    Text { text: "Fixed-width font"; color: Theme.textMuted; font: Theme.text10 }
                                    ThemeComboBox {
                                        id: fixedFontBox
                                        width: 220
                                        model: Theme.session.fixedFonts
                                        currentIndex: Math.max(0, model.indexOf(Theme.fixedFont.family))
                                        onActivated: Theme.session.applyFixedFont(currentText, Theme.fixedFont.pointSize > 0 ? Theme.fixedFont.pointSize : 10)
                                    }
                                    CheckBox {
                                        text: "Animations"
                                        checked: config.animations
                                        onToggled: config.animations = checked
                                    }
                                    Text { text: "Visual treatment"; color: Theme.textMuted; font: Theme.text10 }
                                    ThemeComboBox {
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
                                    visible: panel === "Wallpaper" || panel === "Appearance"
                                    width: parent.width
                                    spacing: 8
                                    Button { visible: panel === "Wallpaper"; text: "Settings"; onClicked: panel = "" }
                                    Text { text: "Wallpaper"; color: Theme.textMuted; font: Theme.text10 }
                                    Flow {
                                        width: parent.width
                                        spacing: 6
                                        Repeater {
                                            model: library.collection()
                                            Rectangle {
                                                required property var modelData
                                                readonly property bool chosen: config.wallpaperImage === modelData.path || (!config.wallpaperImage && modelData.path === library.defaultImage())
                                                width: 88
                                                height: 52
                                                radius: Math.max(0, look.radius - 4)
                                                border.width: chosen ? 2 : 1
                                                border.color: chosen ? Theme.accent : look.line
                                                clip: true
                                                activeFocusOnTab: true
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
                                    ThemeComboBox {
                                        width: 160
                                        model: ["fill", "fit", "stretch", "center", "tile"]
                                        currentIndex: Math.max(0, model.indexOf(config.wallpaperMode))
                                        onActivated: config.wallpaperMode = currentText
                                    }
                                    TextField {
                                        width: 160
                                        placeholderText: "Background colour"
                                        text: config.backgroundColor
                                        cursorDelegate: SearchCursor { target: parent }
                                        onEditingFinished: config.backgroundColor = text
                                    }
                                }

                                Column {
                                    visible: panel === "Taskbar"
                                    width: parent.width
                                    spacing: 8
                                    Button { text: "Settings"; onClicked: panel = "" }
                                    Text { text: "Placement"; color: Theme.textMuted; font: Theme.text10 }
                                    ThemeComboBox {
                                        width: 220
                                        model: ["Bottom", "Top", "Left", "Right"]
                                        currentIndex: config.taskbarEdge === "top" ? 1 : config.taskbarEdge === "left" ? 2 : config.taskbarEdge === "right" ? 3 : 0
                                        onActivated: config.taskbarEdge = currentText.toLowerCase()
                                    }
                                    Text { text: "Arrangement"; color: Theme.textMuted; font: Theme.text10 }
                                    ThemeComboBox {
                                        width: 220
                                        model: ["Compact", config.taskbarEdge === "left" || config.taskbarEdge === "right" ? "Full Height" : "Full Width", "Floating Islands"]
                                        currentIndex: config.taskbarComposition === "full-width" ? 1 : config.taskbarComposition === "floating-islands" ? 2 : 0
                                        onActivated: config.taskbarComposition = currentIndex === 1 ? "full-width" : currentIndex === 2 ? "floating-islands" : "compact"
                                    }
                                    Text { text: "Thickness"; color: Theme.textMuted; font: Theme.text10 }
                                    ThemeComboBox {
                                        width: 220
                                        model: ["Small (80 px)", "Medium (104 px)", "Large (136 px)", "Spacious (168 px)", "Adaptive"]
                                        currentIndex: config.taskbarSizing === "adaptive" ? 4
                                                      : config.taskbarHeight <= 92 ? 0 : config.taskbarHeight <= 120 ? 1 : config.taskbarHeight <= 152 ? 2 : 3
                                        onActivated: {
                                            if (currentIndex === 4) config.taskbarSizing = "adaptive"
                                            else {
                                                config.taskbarSizing = "manual"
                                                config.taskbarHeight = currentIndex === 0 ? 80 : currentIndex === 1 ? 104 : currentIndex === 3 ? 168 : 136
                                            }
                                        }
                                    }
                                    Text { text: "Corner radius"; color: Theme.textMuted; font: Theme.text10 }
                                    Slider { width: 240; from: 0; to: 24; stepSize: 1; value: config.taskbarRadius; onMoved: config.taskbarRadius = value }
                                    Text { text: "Surface opacity"; color: Theme.textMuted; font: Theme.text10 }
                                    Slider { width: 240; from: 0.45; to: 1; stepSize: 0.05; value: config.taskbarOpacity; onMoved: config.taskbarOpacity = value }
                                    Text { text: "Screen-edge margin"; color: Theme.textMuted; font: Theme.text10 }
                                    Slider { width: 240; from: 0; to: 24; stepSize: 1; value: config.taskbarMargin; onMoved: config.taskbarMargin = value }
                                    CheckBox { text: "Overlay window controls"; checked: config.overlayControls; onToggled: config.overlayControls = checked }
                                    Text { text: "Taskbar visibility"; color: Theme.textMuted; font: Theme.text10 }
                                    ThemeComboBox {
                                        width: 160
                                        model: ["Screen edge", "Taskbar boundary", "Always visible"]
                                        currentIndex: config.taskbarVisibility === "always" ? 2
                                                      : config.taskbarVisibility === "taskbar_boundary" ? 1 : 0
                                        onActivated: config.taskbarVisibility = currentIndex === 2 ? "always"
                                                                     : currentIndex === 1 ? "taskbar_boundary" : "screen_edge"
                                    }
                                    CheckBox {
                                        text: "Blade backplate"
                                        checked: config.bladeBackplate
                                        onToggled: config.bladeBackplate = checked
                                    }
                                    Text { text: "Retracted exposure"; color: Theme.textMuted; font: Theme.text10 }
                                    ThemeComboBox {
                                        id: servicesExposureBox
                                        width: 160
                                        property bool custom: config.retractedExposure !== 32 && config.retractedExposure !== 48
                                                              && config.retractedExposure !== 64 && config.retractedExposure !== 80
                                        model: ["Compact (32 px)", "Standard (48 px)", "Open tips (64 px)", "Tall tips (80 px)", "Custom"]
                                        currentIndex: custom ? 4
                                                      : config.retractedExposure === 32 ? 0
                                                      : config.retractedExposure === 48 ? 1
                                                      : config.retractedExposure === 80 ? 3 : 2
                                        onActivated: {
                                            custom = currentIndex === 4
                                            if (currentIndex === 0) config.retractedExposure = 32
                                            else if (currentIndex === 1) config.retractedExposure = 48
                                            else if (currentIndex === 2) config.retractedExposure = 64
                                            else if (currentIndex === 3) config.retractedExposure = 80
                                        }
                                    }
                                    SpinBox {
                                        width: 160
                                        visible: servicesExposureBox.currentIndex === 4
                                        from: 16
                                        to: 96
                                        value: config.retractedExposure
                                        onValueModified: config.retractedExposure = value
                                    }
                                    Text { text: "Reveal delay"; color: Theme.textMuted; font: Theme.text10 }
                                    Slider {
                                        width: 240
                                        from: 0
                                        to: 2000
                                        stepSize: 50
                                        value: config.revealDelayMs
                                        onMoved: config.revealDelayMs = value
                                    }
                                    Text { text: "Retraction delay"; color: Theme.textMuted; font: Theme.text10 }
                                    Slider {
                                        width: 240
                                        from: 0
                                        to: 2000
                                        stepSize: 50
                                        value: config.retractDelayMs
                                        onMoved: config.retractDelayMs = value
                                    }
                                    Text { text: "Blade titles"; color: Theme.textMuted; font: Theme.text10 }
                                    ThemeComboBox {
                                        width: 160
                                        model: ["On interaction", "Always", "Never"]
                                        currentIndex: config.bladeTitles === "always" ? 1 : config.bladeTitles === "never" ? 2 : 0
                                        onActivated: config.bladeTitles = currentIndex === 1 ? "always" : currentIndex === 2 ? "never" : "interaction"
                                    }
                                    CheckBox {
                                        text: "Sharp blade titles"
                                        checked: config.bladeTitleSharpness
                                        onToggled: config.bladeTitleSharpness = checked
                                    }
                                    Text { text: "Presentation"; color: Theme.textMuted; font: Theme.text10 }
                                    ThemeComboBox {
                                        width: 160
                                        model: ["Flat", "Stacked", "Angled"]
                                        currentIndex: config.taskbarLayout === "stacked" ? 1 : config.taskbarLayout === "angled" ? 2 : 0
                                        onActivated: config.taskbarLayout = currentText.toLowerCase()
                                    }
                                    Text { text: "Clock format"; color: Theme.textMuted; font: Theme.text10 }
                                    ThemeComboBox {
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
                                    ThemeComboBox {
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
                                spacing: 10
                                Grid {
                                    width: parent.width
                                    columns: width > 620 ? 4 : 2
                                    columnSpacing: 18
                                    rowSpacing: 8
                                    Repeater {
                                        model: [
                                            { label: "CPU", value: Number(monitor.resources.cpu || 0).toFixed(1) + "%" },
                                            { label: "Memory", value: manager.formatMemory(monitor.resources.memoryUsed || 0) + " / " + manager.formatMemory(monitor.resources.memoryTotal || 0) },
                                            { label: "Swap", value: manager.formatMemory(monitor.resources.swapUsed || 0) + " / " + manager.formatMemory(monitor.resources.swapTotal || 0) },
                                            { label: "GPU", value: monitor.resources.gpu && monitor.resources.gpu.available ? Number(monitor.resources.gpu.percent).toFixed(0) + "%" : "Unavailable" }
                                        ]
                                        Column {
                                            required property var modelData
                                            width: Math.max(120, (parent.width - 54) / parent.columns)
                                            spacing: 2
                                            Text { text: modelData.label; color: Theme.textMuted; font: Theme.text10 }
                                            Text {
                                                width: parent.width
                                                elide: Text.ElideRight
                                                text: modelData.value
                                                color: modelData.value === "Unavailable" ? Theme.textMuted : Theme.text
                                                font: look.swan ? Theme.monoFont : Theme.text13
                                            }
                                        }
                                    }
                                }
                                Item {
                                    width: parent.width
                                    height: 118
                                    Text {
                                        id: cpuScaleTop
                                        text: "100%"
                                        color: Theme.textMuted
                                        font: look.swan ? Theme.monoSmall : Theme.text10
                                    }
                                    Text {
                                        anchors.bottom: parent.bottom
                                        text: "0%"
                                        color: Theme.textMuted
                                        font: look.swan ? Theme.monoSmall : Theme.text10
                                    }
                                    Canvas {
                                        id: cpuChart
                                        anchors.left: parent.left
                                        anchors.leftMargin: 36
                                        anchors.right: parent.right
                                        anchors.top: parent.top
                                        anchors.bottom: parent.bottom
                                        onPaint: {
                                            var ctx = getContext("2d")
                                            ctx.reset()
                                            ctx.strokeStyle = Theme.separator
                                            ctx.lineWidth = 1
                                            ctx.beginPath()
                                            ctx.moveTo(0, 0.5)
                                            ctx.lineTo(width, 0.5)
                                            ctx.moveTo(0, height / 2)
                                            ctx.lineTo(width, height / 2)
                                            ctx.moveTo(0, height - 0.5)
                                            ctx.lineTo(width, height - 0.5)
                                            ctx.stroke()
                                            if (!history.length)
                                                return
                                            ctx.strokeStyle = Theme.accent
                                            ctx.lineWidth = 1.5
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
                                        Connections {
                                            target: Theme
                                            function onAccentChanged() { cpuChart.requestPaint() }
                                        }
                                    }
                                }
                                Text {
                                    text: history.length ? "CPU history from live samples while this view is open."
                                                         : "Waiting for the first CPU sample."
                                    color: Theme.textMuted
                                    font: Theme.text10
                                }
                                Text {
                                    text: "Disk  " + manager.formatRate((monitor.resources.diskSectors || 0) * 512, manager.sampleSeconds)
                                          + "   ·   " + (monitor.resources.diskSectors || 0) + " sectors since the last sample"
                                    color: Theme.text
                                    font: look.swan ? Theme.monoSmall : Theme.text11
                                }
                                Text {
                                    text: "Network  " + manager.formatRate(monitor.resources.networkBytes || 0, manager.sampleSeconds)
                                          + "   ·   " + (monitor.resources.networkBytes || 0) + " bytes since the last sample"
                                    color: Theme.text
                                    font: look.swan ? Theme.monoSmall : Theme.text11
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
                                                  + manager.formatMemory(modelData.rss) + "  ·  " + modelData.session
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
                                Text {
                                    visible: selected === ""
                                    width: parent.width
                                    wrapMode: Text.Wrap
                                    text: "Select an application, window or process to inspect its relationships."
                                    color: Theme.textMuted
                                    font: Theme.text11
                                }
                                Text {
                                    visible: selected !== ""
                                    width: parent.width
                                    wrapMode: Text.Wrap
                                    text: manager.detailsText()
                                    color: Theme.text
                                    font: Theme.text11
                                }
                                Flow {
                                    spacing: 6
                                    visible: selected !== ""
                                    width: parent.width
                                    Button {
                                        text: "Activate"
                                        onClicked: manager.activateSelected()
                                    }
                                    Button {
                                        text: "Restore"
                                        visible: {
                                            var item = manager.selectedDetails()
                                            var wins = item.windows || []
                                            return item.minimized || (wins.length && wins[0].minimized)
                                        }
                                        onClicked: manager.activateSelected()
                                    }
                                    Button {
                                        text: "Close window"
                                        visible: selectedKind === "window" || selected.indexOf("{") === 0
                                        onClicked: manager.closeWindow(selected)
                                    }
                                    Button {
                                        text: "New window"
                                        visible: {
                                            var item = manager.selectedDetails()
                                            return !!(item.application || (selectedKind === "application" && item.id))
                                        }
                                        onClicked: {
                                            var item = manager.selectedDetails()
                                            var id = item.application || item.id
                                            if (id) launcher.openNewWindow(id)
                                        }
                                    }
                                    Button {
                                        text: "Show on taskbar"
                                        visible: {
                                            var item = manager.selectedDetails()
                                            return !!(item.hidden || item.representation === "hidden")
                                        }
                                        onClicked: {
                                            var item = manager.selectedDetails()
                                            if (item.id) manager.showApplication(item.id)
                                        }
                                    }
                                    Button {
                                        text: "Presentation"
                                        onClicked: {
                                            manager.view = "Settings"
                                            manager.panel = "Taskbar"
                                        }
                                    }
                                }
                                Repeater {
                                    model: manager.detailModel
                                    Rectangle {
                                        required property var modelData
                                        width: content.width
                                        height: visible ? 26 : 0
                                        visible: manager.matches(modelData.name) || manager.matches(modelData.pid)
                                                 || manager.matches(modelData.id) || manager.matches(modelData.title)
                                        color: selected === String(modelData.id) ? Theme.rowHover : "transparent"
                                        Text {
                                            anchors.verticalCenter: parent.verticalCenter
                                            leftPadding: 4
                                            text: (modelData.kind || "") + "  " + (modelData.name || modelData.title || "")
                                                  + (modelData.confidence ? "  ·  " + modelData.confidence : "")
                                            color: Theme.text
                                            font: Theme.text10
                                            elide: Text.ElideRight
                                            width: parent.width
                                        }
                                        MouseArea {
                                            anchors.fill: parent
                                            onClicked: manager.selectRelation(modelData.kind, modelData.id)
                                        }
                                    }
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
                            focus: true
                            keyNavigationEnabled: true
                            ScrollBar.vertical: ScrollBar {
                                policy: programsList.contentHeight > programsList.height + 1 ? ScrollBar.AsNeeded : ScrollBar.AlwaysOff
                                minimumSize: 0.18
                            }
                            Keys.onReturnPressed: {
                                if (currentIndex < 0 || currentIndex >= manager.programRows.length)
                                    return
                                var row = manager.programRows[currentIndex]
                                var open = manager.windowsForApp(row.id)
                                if (open.length) manager.activateWindow(open[0].id)
                                else launcher.launchApplication(row.id)
                            }
                            delegate: Rectangle {
                                required property var modelData
                                required property int index
                                width: programsList.width
                                height: 46
                                color: selected === modelData.id || programsList.currentIndex === index ? Theme.rowHover : "transparent"
                                RowLayout {
                                    anchors.fill: parent
                                    anchors.rightMargin: 14
                                    spacing: 8
                                    Loader {
                                        Layout.preferredWidth: 24
                                        Layout.preferredHeight: 24
                                        Layout.alignment: Qt.AlignVCenter
                                        sourceComponent: ThemeIcon {}
                                        onLoaded: item.source = modelData.icon
                                    }
                                    Column {
                                        Layout.fillWidth: true
                                        Layout.minimumWidth: 120
                                        Layout.alignment: Qt.AlignVCenter
                                        Text { text: modelData.name; color: Theme.text; font: Theme.text13; elide: Text.ElideRight; width: parent.width }
                                        Text { text: modelData.comment || modelData.id; color: Theme.textMuted; font: Theme.text10; elide: Text.ElideRight; width: parent.width }
                                    }
                                    Text {
                                        visible: programsList.width > 520
                                        Layout.preferredWidth: 64
                                        Layout.alignment: Qt.AlignVCenter
                                        text: manager.runningProgram(modelData) ? "Running" : modelData.kind
                                        color: manager.runningProgram(modelData) ? Theme.text : Theme.textMuted
                                        font: Theme.text10
                                    }
                                    ThemeComboBox {
                                        Layout.preferredWidth: 96
                                        Layout.alignment: Qt.AlignVCenter
                                        model: ["preview", "icon", "hidden"]
                                        currentIndex: Math.max(0, model.indexOf(config.presentation(modelData.id)))
                                        onActivated: config.setPresentation(modelData.id, currentText)
                                    }
                                    Button {
                                        Layout.preferredWidth: 64
                                        Layout.alignment: Qt.AlignVCenter
                                        text: manager.runningProgram(modelData) ? "Show" : "Open"
                                        highlighted: true
                                        onClicked: {
                                            var open = manager.windowsForApp(modelData.id)
                                            if (open.length) manager.activateWindow(open[0].id)
                                            else launcher.launchApplication(modelData.id)
                                        }
                                    }
                                }
                                MouseArea {
                                    anchors.fill: parent
                                    acceptedButtons: Qt.LeftButton
                                    z: -1
                                    onClicked: {
                                        manager.selected = modelData.id
                                        programsList.currentIndex = index
                                    }
                                    onDoubleClicked: {
                                        var open = manager.windowsForApp(modelData.id)
                                        if (open.length) manager.activateWindow(open[0].id)
                                        else launcher.launchApplication(modelData.id)
                                    }
                                }
                                MouseArea {
                                    anchors.fill: parent
                                    acceptedButtons: Qt.RightButton
                                    onClicked: function(mouse) {
                                        manager.selected = modelData.id
                                        manager.menuActions = [
                                            { label: "Open", run: function() { launcher.launchApplication(modelData.id) } },
                                            { label: "Preview", run: function() { config.setPresentation(modelData.id, "preview") } },
                                            { label: "Icon", run: function() { config.setPresentation(modelData.id, "icon") } },
                                            { label: "Hidden", run: function() { config.setPresentation(modelData.id, "hidden") } }
                                        ]
                                        manager.placeContextMenu(this, mouse)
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
            else if (manager.stackExpanded)
                manager.collapseStackRequested()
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
