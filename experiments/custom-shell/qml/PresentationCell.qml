import QtQuick
import QtQuick.Controls.Basic
import org.kde.kirigami as Kirigami
import BlackSwan.Capture 1.0
import BlackSwan.Presentation 1.0

// Taskbar cell with presentation modes and transition handoff.
Rectangle {
    id: cell

    required property var handle
    required property var bar
    property string identityOverride: ""

    readonly property alias capture: capture
    readonly property alias presentation: presentation
    readonly property alias view: surface.view
    readonly property size source: view.sourceSize.width > 0 ? view.sourceSize
                                   : Qt.size(handle.geometry.width || 4, handle.geometry.height || 3)
    readonly property real innerHeight: Math.max(1, height - 8)

    width: Math.max(28, Math.min(bar.cellMax, Math.round(innerHeight * source.width / Math.max(1, source.height)))) + 8
    height: bar.height - 8
    y: 4
    radius: 3
    visible: handle.isWindow
    color: handle.active ? "#466eaa" : handle.minimized ? "#19191c" : "#34343a"

    PreviewCapture {
        id: capture
        runtime: cell.bar.runtime
        excluded: !cell.handle.capturable
        windowId: cell.handle.isWindow ? (cell.identityOverride || cell.handle.id) : ""
        // A pending resize borrows hover priority so the hidden client draws.
        hovered: (cell.bar.pointerHover && pointer.containsMouse) || cell.bar.hoverOverride === cell.handle.id
                 || presentation.wake
        focused: cell.handle.active
        minimized: cell.handle.minimized
        otherWorkspace: !cell.handle.onAllWorkspaces && cell.handle.workspace !== cell.bar.adapter.currentDesktop
        fullscreen: !!cell.handle.model.IsFullScreen
        output: cell.bar.outputOf(cell.handle.model.ScreenGeometry)
        previewVisible: cell.x + cell.width > cell.bar.viewportX && cell.x < cell.bar.viewportX + cell.bar.width
    }

    PresentationWindow {
        id: presentation
        controller: cell.bar.presentation
        windowId: cell.handle.isWindow ? cell.handle.id : ""
        minimized: cell.handle.minimized
        eligible: capture.eligible
        streaming: capture.state === "streaming" && capture.streamActive
        available: cell.bar.taskbarShown && capture.mode !== "suspended"
                   && cell.x + cell.width > cell.bar.viewportX && cell.x < cell.bar.viewportX + cell.bar.width
        onRestoreReady: cell.handle.activate()
    }

    PresentationSurface {
        id: surface
        anchors.fill: parent
        anchors.margins: 4
        capture: cell.capture
        contentOpacity: presentation.inFlight ? 0
                        : cell.capture.content === "cached" || cell.capture.content === "stale" ? 0.6 : 1
    }

    Text {
        anchors.centerIn: parent
        visible: cell.capture.content === "none" && !presentation.inFlight
        text: !cell.capture.eligible ? "hidden" : cell.capture.state === "failed" ? "failed"
              : cell.capture.mode === "suspended" ? "off" : "..."
        color: "#dddddd"
        font.pixelSize: 13
    }

    Rectangle {
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        anchors.margins: 4
        width: label.implicitWidth + 6
        height: label.implicitHeight + 2
        radius: 2
        color: "#c0000000"
        visible: label.text !== "" && cell.width > 50 && !presentation.inFlight
        Text {
            id: label
            anchors.centerIn: parent
            text: ({ intermittent: "periodic", cached: "cached", stale: "stale" })[cell.capture.content] || ""
            color: "#f0d080"
            font.pixelSize: 10
        }
    }

    Loader {
        active: cell.bar.presentation.debug
        anchors.left: parent.left
        anchors.bottom: parent.bottom
        anchors.margins: 4
        sourceComponent: Rectangle {
            width: badge.implicitWidth + 6
            height: badge.implicitHeight + 2
            radius: 2
            color: "#c0000000"
            Text {
                id: badge
                anchors.centerIn: parent
                text: presentation.fallback ? "fallback: " + presentation.reason
                      : presentation.mode + (presentation.reflowed ? " *" : "")
                color: presentation.fallback ? "#ff9a7a" : presentation.mode === "reflow" ? "#8ee0a0" : "#c8d4e8"
                font.pixelSize: 10
            }
        }
    }

    Kirigami.Icon {
        x: 4
        y: 4
        width: 20
        height: 20
        source: cell.handle.icon
        visible: !presentation.inFlight
    }

    Rectangle {
        anchors.bottom: parent.bottom
        width: parent.width
        height: 3
        color: "#5aa0ff"
        visible: !cell.handle.onAllWorkspaces && cell.handle.workspace !== cell.bar.adapter.currentDesktop
    }

    function show() {
        if (presentation.requestShow()) handle.activate()
    }

    function hide() {
        presentation.cancelShow()
        handle.minimize()
    }

    MouseArea {
        id: pointer
        anchors.fill: parent
        hoverEnabled: true
        acceptedButtons: Qt.LeftButton | Qt.MiddleButton | Qt.RightButton
        onClicked: function(mouse) {
            if (mouse.button === Qt.MiddleButton) cell.handle.close()
            else if (mouse.button === Qt.RightButton) cell.openMenu(mouse.x)
            else if (cell.handle.active && !cell.handle.minimized) cell.hide()
            else cell.show()
        }
    }

    component Choice: MenuItem {
        required property string choice
        required property var target
        checkable: true
        checked: target.choice === choice
        onTriggered: {
            target.choice = choice
            checked = Qt.binding(function() { return target.choice === choice })
        }
    }

    Menu {
        id: menu
        parent: cell.bar.menuHost || cell
        popupType: Popup.Item
        margins: -1000
        focus: true
        closePolicy: Popup.CloseOnEscape | Popup.CloseOnPressOutsideParent
        title: "Presentation"
        onAboutToShow: cell.bar.menuOpen = true
        onClosed: cell.bar.menuOpen = false
        Choice { text: "Default"; choice: "default"; target: presentation }
        Choice { text: "Scale"; choice: "scale"; target: presentation }
        Choice { text: "Reflow"; choice: "reflow"; target: presentation }
    }

    function menuState() {
        var items = []
        for (var i = 0; i < menu.count; i++) {
            var item = menu.itemAt(i)
            items.push({ text: item.text, checked: item.checked })
        }
        return items
    }

    function pickMenu(text) {
        for (var i = 0; i < menu.count; i++) {
            var item = menu.itemAt(i)
            if (item.text === text) {
                item.toggle()
                item.triggered()
                return true
            }
        }
        return false
    }

    function openMenu(x) {
        cell.bar.menuOpen = true
        var host = cell.bar.menuHost || cell
        var at = cell.mapToItem(host, x === undefined ? width / 2 : x, 0)
        menu.popup(host, at.x, at.y - menu.implicitHeight - 4)
    }
    function closeMenu() { menu.close() }

    // TasksModel publishes the delegate item's own bounds, so this item
    // covers exactly the drawn preview.
    Item {
        id: landing
        x: surface.x + cell.view.drawnRect.x
        y: surface.y + cell.view.drawnRect.y
        width: presentation.publishesGeometry ? cell.view.drawnRect.width : 0
        height: presentation.publishesGeometry ? cell.view.drawnRect.height : 0
    }

    // Tell KWin where this preview sits so the flight effect can land on it.
    property string published: ""
    function publish() {
        var w = cell.Window.window
        if (!w || !handle.isWindow) return
        var d = view.drawnRect
        var r = Qt.rect(0, 0, 0, 0)
        if (presentation.publishesGeometry && d.width > 0 && d.height > 0) {
            var at = view.mapToItem(null, d.x, d.y)
            r = Qt.rect(Math.round(w.x + at.x), Math.round(w.y + at.y), Math.round(d.width), Math.round(d.height))
        }
        var key = [r.x, r.y, r.width, r.height].join(",")
        if (key === published) return
        published = key
        bar.adapter.tasks.requestPublishDelegateGeometry(handle.row(), r, landing)
    }

    onXChanged: publisher.restart()
    onWidthChanged: publisher.restart()
    Connections {
        target: cell.view
        function onDrawnRectChanged() { publisher.restart() }
    }
    Connections {
        target: presentation
        function onChanged() { publisher.restart() }
    }
    Connections {
        target: cell.bar
        function onViewportXChanged() { publisher.restart() }
        function onWidthChanged() { publisher.restart() }
        function onCellsChanged() { publisher.restart() }
    }
    Connections {
        target: cell.Window.window
        function onXChanged() { publisher.restart() }
        function onYChanged() { publisher.restart() }
        function onHeightChanged() { publisher.restart() }
    }
    Timer {
        id: publisher
        interval: 16
        onTriggered: cell.publish()
    }

    Component.onCompleted: {
        presentation.observe()
        publisher.restart()
    }
    Component.onDestruction: {
        if (menu.visible) bar.menuOpen = false
        capture.close()
    }
}
