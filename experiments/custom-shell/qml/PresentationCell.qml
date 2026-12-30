import QtQuick
import QtQuick.Controls
import BlackSwan.Capture 1.0
import BlackSwan.Presentation 1.0
import "../theme"

// Taskbar cell with presentation modes and transition handoff.
Rectangle {
    id: cell

    required property var handle
    required property var bar
    property string identityOverride: ""

    readonly property alias capture: capture
    readonly property alias presentation: presentation
    readonly property alias view: preview
    readonly property alias elsewhere: elsewhereMark.visible
    readonly property size source: view.sourceSize.width > 0 ? view.sourceSize
                                   : Qt.size(handle.geometry.width || 4, handle.geometry.height || 3)
    readonly property real innerHeight: Math.max(1, height - 8)
    readonly property bool onScreen: x + width > bar.viewportX && x < bar.viewportX + bar.width

    width: Math.max(28, Math.min(bar.cellMax, Math.round(innerHeight * source.width / Math.max(1, source.height)))) + 8
    height: bar.height - 8
    y: 4
    radius: 3
    visible: handle.isWindow
    color: presentation.inFlight ? Theme.surfaceSunken : handle.active ? Theme.accent
           : handle.minimized ? Theme.surfaceSunken : Theme.surfaceRaised

    PreviewCapture {
        id: capture
        runtime: cell.bar.runtime
        excluded: !cell.handle.capturable
        windowId: cell.handle.isWindow ? (cell.identityOverride || cell.handle.id) : ""
        hovered: (cell.bar.pointerHover && pointer.containsMouse) || cell.bar.hoverOverride === cell.handle.id
        // A pending resize refreshes capture so the hidden client draws.
        refresh: presentation.wake
        onRefreshFrame: function(width, height) { presentation.frame(width, height) }
        focused: cell.handle.active
        minimized: cell.handle.minimized
        otherWorkspace: !cell.handle.onAllWorkspaces && cell.handle.workspace !== cell.bar.adapter.currentDesktop
        fullscreen: cell.handle.fullscreen
        output: cell.bar.outputOf(cell.handle.screenGeometry)
        previewVisible: cell.onScreen
    }

    PresentationWindow {
        id: presentation
        controller: cell.bar.presentation
        windowId: cell.handle.isWindow ? cell.handle.id : ""
        minimized: cell.handle.minimized
        eligible: capture.eligible
        // Only a running refresh keeps the hidden client drawing.
        streaming: capture.refreshReady
        hasContent: capture.content !== "none"
        captureScale: cell.bar.scaleOf(cell.handle.screenGeometry)
        available: cell.bar.taskbarShown && capture.mode !== "suspended" && cell.onScreen
        onRestoreReady: cell.handle.activate()
    }

    CaptureView {
        id: preview
        anchors.fill: parent
        anchors.margins: 4
        capture: cell.capture
        opacity: presentation.inFlight ? 0
                        : cell.capture.content === "cached" || cell.capture.content === "stale" ? 0.6 : 1
    }

    Text {
        id: placeholder
        anchors.centerIn: parent
        width: Math.min(implicitWidth, Math.max(0, cell.width - 8))
        height: Math.min(implicitHeight, Math.max(0, cell.height - 8))
        clip: implicitHeight > height
        verticalAlignment: Text.AlignVCenter
        elide: Text.ElideRight
        visible: cell.capture.content === "none" && !presentation.inFlight
        text: !cell.capture.eligible ? "hidden" : cell.capture.state === "failed" ? "failed"
              : cell.capture.mode === "suspended" ? "off" : "..."
        color: cell.handle.active ? Theme.accentText : Theme.text
        font: Theme.text13
    }

    Rectangle {
        id: tag
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        anchors.margins: 4
        width: Math.min(label.implicitWidth + 6, Math.max(0, cell.width - 8))
        height: Math.min(label.implicitHeight + 2, Math.max(0, cell.height - 8))
        clip: label.implicitHeight + 2 > height
        radius: 2
        color: Theme.overlay
        visible: label.text !== "" && cell.width > 50 && !presentation.inFlight
        Text {
            id: label
            anchors.centerIn: parent
            width: Math.min(implicitWidth, Math.max(0, tag.width - 6))
            elide: Text.ElideRight
            text: ({ intermittent: "periodic", cached: "cached", stale: "stale" })[cell.capture.content] || ""
            color: Theme.warning
            font: Theme.text10
        }
    }

    Loader {
        id: debugBadge
        active: cell.bar.presentation.debug
        anchors.left: parent.left
        anchors.bottom: parent.bottom
        anchors.margins: 4
        sourceComponent: Rectangle {
            width: badge.implicitWidth + 6
            height: badge.implicitHeight + 2
            radius: 2
            color: Theme.overlay
            Text {
                id: badge
                anchors.centerIn: parent
                text: presentation.fallback ? "fallback: " + presentation.reason
                      : presentation.mode + (presentation.reflowed ? " *" : "")
                color: presentation.fallback ? Theme.failure : presentation.mode === "reflow" ? Theme.success : Theme.overlayText
                font: Theme.text10
            }
        }
    }

    ThemeIcon {
        id: icon
        x: 4
        y: 4
        width: 20
        height: 20
        source: cell.handle.icon
        visible: !presentation.inFlight
    }

    Rectangle {
        id: elsewhereMark
        anchors.bottom: parent.bottom
        width: parent.width
        height: 3
        color: Theme.secondary
        visible: !cell.handle.onAllWorkspaces && cell.handle.workspace !== cell.bar.adapter.currentDesktop
    }

    function look() {
        return { color: Theme.rgb(color), opacity: preview.opacity,
                 placeholder: placeholder.visible ? placeholder.text : "",
                 label: tag.visible ? label.text : "", icon: icon.visible, badge: debugBadge.active,
                 label_rect: tag.visible ? [tag.x, tag.y, tag.width, tag.height] : [],
                 placeholder_rect: placeholder.visible ? [placeholder.x, placeholder.y, placeholder.width, placeholder.height] : [] }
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

    // The menu is created on first use.
    property Menu menu: null
    Component {
        id: menuComponent
        ThemeMenu {
            parent: cell.bar.menuHost || cell
            popupType: Popup.Item
            // Keep the menu inside the taskbar window horizontally. The host
            // has no height, so the vertical margins stay open.
            margins: -1000
            leftMargin: 0
            rightMargin: 0
            focus: true
            closePolicy: Popup.CloseOnEscape | Popup.CloseOnPressOutsideParent
            title: "Presentation"
            id: popup
            // The KDE style settles the menu height after opening.
            property real anchorY: 0
            readonly property bool scrollable: cell.bar.menuLimit > 0 && implicitHeight > cell.bar.menuLimit
            height: scrollable ? cell.bar.menuLimit : implicitHeight
            width: cell.bar.menuHost && cell.bar.menuHost.width > 0 ? Math.min(implicitWidth, cell.bar.menuHost.width) : implicitWidth
            onImplicitHeightChanged: if (visible) cell.bar.menuHeight = implicitHeight
            onHeightChanged: if (visible) y = anchorY - height
            onOpened: y = anchorY - height
            // The style's own ListView scrolls once the menu is shorter than its content.
            Binding {
                target: popup.contentItem
                property: "interactive"
                value: true
                when: popup.scrollable
                restoreMode: Binding.RestoreBindingOrValue
            }
            Binding {
                target: popup.contentItem
                property: "clip"
                value: true
                when: popup.scrollable
                restoreMode: Binding.RestoreBindingOrValue
            }
            onAboutToShow: cell.bar.menuOpen = true
            onClosed: cell.bar.menuOpen = false
            Choice { text: "Default"; choice: "default"; target: presentation }
            Choice { text: "Scale"; choice: "scale"; target: presentation }
            Choice { text: "Reflow"; choice: "reflow"; target: presentation }
        }
    }

    function ensureMenu() {
        if (!menu) menu = menuComponent.createObject(cell, {})
        return menu
    }

    function menuState() {
        var m = ensureMenu()
        var items = []
        for (var i = 0; i < m.count; i++) {
            var item = m.itemAt(i)
            items.push({ text: item.text, checked: item.checked })
        }
        return items
    }

    function menuLayout() {
        var m = ensureMenu()
        var w = cell.Window.window
        var at = m.contentItem.mapToItem(null, -m.leftPadding, -m.topPadding)
        var items = []
        for (var i = 0; i < m.count; i++) {
            var item = m.itemAt(i)
            var p = item.mapToItem(null, 0, 0)
            items.push([p.x, p.y, item.width, item.height])
        }
        return { open: m.visible, rect: [at.x, at.y, m.width, m.height], window: w ? [w.width, w.height] : [],
                 items: items, current: m.currentIndex, offset: m.contentItem.contentY,
                 scrollable: m.scrollable, interactive: m.contentItem.interactive, clipped: m.contentItem.clip,
                 content: m.contentItem.contentHeight }
    }

    function pickMenu(text) {
        var m = ensureMenu()
        for (var i = 0; i < m.count; i++) {
            var item = m.itemAt(i)
            if (item.text === text) {
                item.toggle()
                item.triggered()
                return true
            }
        }
        return false
    }

    function openMenu(x) {
        var m = ensureMenu()
        cell.bar.menuOpen = true
        var host = cell.bar.menuHost || cell
        var at = cell.mapToItem(host, x === undefined ? width / 2 : x, 0)
        m.anchorY = at.y - 4
        cell.bar.menuHeight = m.implicitHeight
        m.popup(host, at.x, m.anchorY - m.implicitHeight)
    }
    function closeMenu() { if (menu) menu.close() }

    // TasksModel publishes the delegate item's own bounds, so this item
    // covers exactly the drawn preview.
    Item {
        id: landing
        x: preview.x + preview.drawnRect.x
        y: preview.y + preview.drawnRect.y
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
        handle.publishPreviewGeometry(r, landing)
    }

    onXChanged: if (bar) bar.publishLater()
    onWidthChanged: if (bar) bar.publishLater()
    Connections {
        target: preview
        function onDrawnRectChanged() { cell.bar.publishLater() }
    }
    Connections {
        target: presentation
        function onPublishesChanged() { cell.bar.publishLater() }
    }

    Component.onCompleted: {
        presentation.observe()
        bar.publishLater()
    }
    Component.onDestruction: {
        if (menu && menu.visible) bar.menuOpen = false
        capture.close()
    }
}
