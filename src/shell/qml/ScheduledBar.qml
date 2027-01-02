import QtQuick
import BlackSwan.Capture 1.0
import BlackSwan.Presentation 1.0
import "../../platform/kde/theme"

// Taskbar whose previews are driven by the capture runtime.
Item {
    id: bar

    required property var adapter
    property var cells: []
    property string testHarness: ""
    property string hoverOverride: ""
    // Benchmarks ignore the host pointer so that hover priority is deterministic.
    property bool pointerHover: true
    property real viewportX: 0
    property int output: 0
    property var servicesHost: null
    property bool servicesOpen: false
    property bool taskbarShown: true
    // Optional replacement for the preview cell and the width available to cells.
    property Component cellDelegate: null
    property real availableWidth: 0
    // Optional hooks for shells that extend this bar.
    property var describeCell: null
    property var extendCommand: null
    property var organisation: null
    property string expandedStack: ""
    property string expandedRepresentative: ""
    property bool applyingOrganisation: false
    property bool applyingLayout: false
    property int organisationTick: 0
    property int presentedTaskCount: 0
    property string organisationSignature: ""
    property bool frameDiag: false
    property var frameLog: []
    property int frameSeq: 0
    property var dragCell: null
    property int dragIndex: -1
    property bool dragGrouping: false
    property var dropTarget: null
    property real dropX: 0
    readonly property alias runtime: runtime
    readonly property alias stage: stage
    readonly property alias layoutTimer: layoutTimer
    property var config: null
    property string layoutMode: config && config.taskbarLayout ? config.taskbarLayout : "flat"
    property string angledStyle: config && config.taskbarAngledStyle ? config.taskbarAngledStyle : "isometric"
    property bool vertical: false
    property string screenEdge: "bottom"
    property real chromeCross: 136
    property var arrivedIds: ({})
    property var hoverCell: null
    property var peekCell: null
    property var peekCandidate: null
    property var focusCell: null
    readonly property real thickness: chromeCross > 0 ? chromeCross : (vertical ? width : height)

    TaskbarLayout {
        id: layoutEngine
        angledStyle: bar.angledStyle
        isometricYaw: 0
        isometricPitch: bar.config && bar.config.taskbarIsometricFace > 0 ? bar.config.taskbarIsometricFace : 30
        isometricFace: bar.config && bar.config.taskbarIsometricFace > 0 ? bar.config.taskbarIsometricFace : 30
        isometricThickness: bar.config && bar.config.taskbarIsometricThickness > 0 ? bar.config.taskbarIsometricThickness
                            : (bar.chromeCross >= 160 ? 4.5 : bar.chromeCross >= 128 ? 3.5 : bar.chromeCross >= 96 ? 2.5 : 1.5)
        orientation: bar.vertical ? "vertical" : "horizontal"
        mirror: bar.screenEdge === "right"
        isometricDepth: bar.config && bar.config.taskbarIsometricDepth > 0 ? bar.config.taskbarIsometricDepth
                        : (bar.config && bar.config.taskbarIsometricPreset === "reference" ? 22 : 18)
        isometricRise: bar.config && bar.config.taskbarIsometricRise > 0 ? bar.config.taskbarIsometricRise
                       : (bar.config && bar.config.taskbarIsometricPreset === "reference" ? 14 : 11)
        isometricOverlap: bar.config && bar.config.taskbarIsometricOverlap > 0 ? bar.config.taskbarIsometricOverlap
                          : (bar.config && bar.config.taskbarIsometricPreset === "reference" ? 0.42 : 0.34)
        isometricRiseCap: bar.config && bar.config.taskbarIsometricPreset === "reference" ? 8 : 3
        isometricPreset: bar.config && bar.config.taskbarIsometricPreset ? bar.config.taskbarIsometricPreset : "taskbar"
        perspectiveYaw: bar.config && bar.config.taskbarAngledYaw > 0 ? bar.config.taskbarAngledYaw : 42
        perspectivePitch: bar.config && bar.config.taskbarAngledPitch > 0 ? bar.config.taskbarAngledPitch : 10
        cameraDistance: bar.config && bar.config.taskbarAngledDepth > 0 ? bar.config.taskbarAngledDepth : 520
    }

    readonly property real bezelBand: Math.max(16, Math.round(18 * Theme.fontScale))
    readonly property real titleBand: bezelBand
    property bool titlesInteractive: false
    readonly property real isometricOverflow: layoutMode === "angled" && angledStyle !== "perspective"
        ? (vertical
           ? layoutEngine.projectedOverflow(Math.max(24, chromeCross * 0.62) + bezelBand, Math.max(48, chromeCross - 16))
           : layoutEngine.projectedOverflow(Math.max(24, chromeCross - 8) + bezelBand, Math.max(48, chromeCross * 1.6)))
          + 16
        : bezelBand + 8

    FrameAnimation {
        running: bar.frameDiag
        onTriggered: bar.recordFrame()
    }

    CaptureRuntime {
        id: runtime
        taskbarVisible: bar.taskbarShown
        taskbarOutput: bar.output
    }

    StreamGraveyard {
        id: graveyard
    }
    readonly property alias graveyard: graveyard

    Connections {
        target: bar.Window.window
        function onFrameSwapped() { runtime.swapped() }
    }

    Loader {
        active: bar.testHarness !== ""
        source: bar.testHarness
        onLoaded: item.bar = bar
    }

    // Size from the last membership count. cellMax must not read properties
    // that a width-driven relayout rewrites, or cell width bindings loop.
    property int sizingTaskCount: 1
    readonly property real cellMax: {
        var n = Math.max(1, sizingTaskCount)
        var cross = chromeCross > 0 ? chromeCross : 136
        var room = availableWidth > 0 ? availableWidth : 800
        if (vertical)
            return Math.max(40, cross - 16)
        if (layoutMode !== "flat")
            return Math.max(48, Math.min((cross - 16) * 2.2, Math.max(72, room * 0.72)))
        return Math.max(40, Math.min((cross - 16) * 2, (room - 8) / n - 12))
    }

    property int preferredHeight: 116
    property int cellSpacing: 4
    implicitWidth: vertical ? preferredHeight : stage.width + 8
    implicitHeight: vertical ? stage.height + 8 : preferredHeight
    height: vertical ? implicitHeight : preferredHeight
    // Titles sit above the closed chrome. Clipping would hide them on Flat
    // and Perspective, and would also break island alignment if the tasks
    // region were shifted upward to make room.
    clip: false

    readonly property bool overflowing: vertical ? stage.height + 8 > height + 0.5
                                                 : stage.width + 8 > width + 0.5
    readonly property real maxViewport: vertical ? Math.max(0, flick.contentHeight - flick.height)
                                                 : Math.max(0, flick.contentWidth - flick.width)
    readonly property bool canScrollLeft: overflowing && viewportX > 1
    readonly property bool canScrollRight: overflowing && viewportX < maxViewport - 1

    function clampViewport(x) {
        var next = overflowing ? Math.max(0, Math.min(maxViewport, x)) : 0
        if (vertical) {
            if (Math.abs(flick.contentY - next) > 0.5) flick.contentY = next
            viewportX = flick.contentY
        } else {
            if (Math.abs(flick.contentX - next) > 0.5) flick.contentX = next
            viewportX = flick.contentX
        }
    }

    function reveal(cell) {
        if (!cell) return
        if (!overflowing) {
            clampViewport(0)
            return
        }
        var at = cell.mapToItem(flick, 0, 0)
        if (vertical) {
            if (at.y < 4) clampViewport(viewportX + at.y - 4)
            else if (at.y + cell.height > flick.height - 4) clampViewport(viewportX + at.y + cell.height - flick.height + 4)
            return
        }
        if (at.x < 4) clampViewport(viewportX + at.x - 4)
        else if (at.x + cell.width > flick.width - 4) clampViewport(viewportX + at.x + cell.width - flick.width + 4)
    }

    function overflowState() {
        var origin = flick.mapToItem(null, 0, 0)
        return { active: overflowing, viewport: viewportX, max: maxViewport,
                 left: canScrollLeft, right: canScrollRight,
                 area: [origin.x, origin.y, flick.width, flick.height] }
    }

    Flickable {
        id: flick
        anchors.fill: parent
        clip: false
        contentWidth: bar.vertical ? width : Math.max(width, stage.width + 8)
        contentHeight: bar.vertical ? Math.max(height, stage.height + 8) : height
        flickableDirection: bar.vertical ? Flickable.VerticalFlick : Flickable.HorizontalFlick
        boundsBehavior: Flickable.StopAtBounds
        interactive: bar.overflowing
        onContentXChanged: if (!bar.vertical) bar.viewportX = contentX
        onContentYChanged: if (bar.vertical) bar.viewportX = contentY
        onWidthChanged: bar.clampViewport(bar.viewportX)
        onHeightChanged: bar.clampViewport(bar.viewportX)
        onContentWidthChanged: if (!bar.vertical) bar.clampViewport(contentX)
        onContentHeightChanged: if (bar.vertical) bar.clampViewport(contentY)

        WheelHandler {
            acceptedDevices: PointerDevice.Mouse | PointerDevice.TouchPad
            onWheel: function(event) {
                var delta = event.pixelDelta.x !== 0 ? event.pixelDelta.x
                            : event.pixelDelta.y !== 0 ? event.pixelDelta.y
                            : event.angleDelta.x !== 0 ? event.angleDelta.x / 2
                            : event.angleDelta.y / 2
                bar.clampViewport(bar.viewportX - delta)
            }
        }

        Item {
            id: stage
            x: bar.vertical ? 0 : (bar.overflowing ? 4 : Math.max(4, (flick.width - width) / 2))
            y: bar.vertical ? (bar.overflowing ? 4 : Math.max(4, (flick.height - height) / 2)) : 0
            height: bar.vertical ? 0 : flick.height
            width: bar.vertical ? flick.width : 0
            Rectangle {
                visible: bar.dragCell !== null && !bar.dragGrouping
                x: bar.vertical ? 6 : bar.dropX
                y: bar.vertical ? bar.dropX : 6
                width: bar.vertical ? Math.max(28, parent.width - 12) : 4
                height: bar.vertical ? 4 : Math.max(28, parent.height - 12)
                radius: 2
                color: Theme.accent
                z: 20
            }
        }
    }

    MouseArea {
        id: overflowScroll
        anchors.left: flick.left
        anchors.right: flick.right
        anchors.bottom: flick.bottom
        height: 12
        visible: bar.overflowing
        enabled: bar.overflowing && !bar.dragCell
        z: 30
        property real pressX: 0
        property real pressViewport: 0
        onPressed: function(mouse) {
            pressX = mouse.x
            pressViewport = bar.viewportX
        }
        onPositionChanged: function(mouse) {
            if (pressed)
                bar.clampViewport(pressViewport - (mouse.x - pressX))
        }
    }

    function liveWindowIds() {
        var ids = []
        for (var i = 0; i < cells.length; i++)
            if (cells[i].handle && cells[i].handle.isWindow && cells[i].handle.id)
                ids.push(cells[i].handle.id)
        return ids
    }

    function syncOrganisation() {
        if (!organisation) return
        organisation.sync(liveWindowIds())
        applyOrganisation()
        refreshPresentedTaskCount()
        refreshSizingTaskCount()
        if (bar.servicesHost && bar.servicesHost.saveOrganisation)
            bar.servicesHost.saveOrganisation()
    }

    function cellShownOnTaskbar(cell) {
        return !!(cell && cell.handle && cell.handle.isWindow && cell.representation !== "hidden")
    }

    // Presentation membership is independent of Qt effective visibility.
    // A hidden ancestor must not make a live task look absent from the inventory.
    function cellPresentedOnTaskbar(cell) {
        return cellShownOnTaskbar(cell) && !cell.organisationHidden && !cell.flyoutMember
    }

    function logicalTaskCount() {
        if (!organisation) {
            var loose = 0
            for (var i = 0; i < cells.length; i++)
                if (cellPresentedOnTaskbar(cells[i])) loose++
            return loose
        }
        var n = 0
        var rows = organisation.entries
        for (var r = 0; r < rows.length; r++) {
            var members = organisation.members(rows[r].id)
            for (var m = 0; m < members.length; m++) {
                if (cellShownOnTaskbar(find(members[m]))) {
                    n++
                    break
                }
            }
        }
        return n
    }

    function refreshPresentedTaskCount() {
        var n = logicalTaskCount()
        if (presentedTaskCount !== n)
            presentedTaskCount = n
        return n
    }

    function refreshSizingTaskCount() {
        var n = Math.max(1, logicalTaskCount())
        if (sizingTaskCount !== n)
            sizingTaskCount = n
        return n
    }

    function presentationSignature() {
        var parts = [expandedStack]
        for (var i = 0; i < cells.length; i++) {
            var cell = cells[i]
            if (!cell.handle || !cell.handle.isWindow)
                continue
            parts.push(cell.handle.id + ":" + (cell.organisationHidden ? "h" : "v")
                       + (cell.flyoutMember ? "f" : "") + (cell.stackAnchor ? "a" : "")
                       + ":" + (cell.stackId || "") + ":" + (cell.representation || ""))
        }
        return parts.join("|")
    }

    function representativeId(entryId) {
        if (!organisation) return entryId
        var members = organisation.members(entryId)
        if (!members.length) return entryId
        var shown = []
        var activeId = ""
        for (var i = 0; i < members.length; i++) {
            var cell = find(members[i])
            if (!cellShownOnTaskbar(cell))
                continue
            shown.push(members[i])
            if (cell.handle.active)
                activeId = members[i]
        }
        if (expandedStack === entryId && expandedRepresentative !== ""
                && (shown.indexOf(expandedRepresentative) >= 0 || members.indexOf(expandedRepresentative) >= 0)
                && cellShownOnTaskbar(find(expandedRepresentative)))
            return expandedRepresentative
        if (organisation.representative)
            return organisation.representative(entryId, shown, activeId)
        return activeId || shown[0] || members[0]
    }

    function applyOrganisation() {
        if (!organisation) return
        for (var i = 0; i < cells.length; i++) {
            var cell = cells[i]
            if (!cell.handle || !cell.handle.isWindow) continue
            var entry = organisation.entryForWindow(cell.handle.id)
            var stacked = organisation.isStack(entry)
            var expanded = expandedStack !== "" && entry === expandedStack
            var representative = representativeId(entry)
            cell.stackId = stacked ? entry : ""
            cell.stackCount = stacked ? organisation.members(entry).length : 0
            cell.stackAnchor = stacked && cell.handle.id === representative && cell.representation !== "hidden"
            var flyout = expanded && cell.handle.id !== representative && cell.representation !== "hidden"
            cell.flyoutMember = flyout
            cell.organisationHidden = stacked && !flyout && (cell.handle.id !== representative
                                                             || cell.representation === "hidden")
            if (flyout && bar.servicesHost && bar.servicesHost.stackMemberRow)
                cell.parent = bar.servicesHost.stackMemberRow
            else if (cell.parent !== stage)
                cell.parent = stage
        }
        if (!applyingOrganisation && expandedStack !== "" && (!organisation || !organisation.isStack(expandedStack)
                                                              || organisation.members(expandedStack).length < 2)) {
            expandedStack = ""
            expandedRepresentative = ""
            applyingOrganisation = true
            applyOrganisation()
            applyingOrganisation = false
            return
        }
        refreshPresentedTaskCount()
        var signature = presentationSignature()
        if (organisationSignature !== signature) {
            organisationSignature = signature
            organisationTick++
        }
    }

    function collapseStack() {
        if (expandedStack === "")
            return
        expandedStack = ""
        expandedRepresentative = ""
        applyOrganisation()
        relayout()
        if (bar.servicesHost && bar.servicesHost.syncStackFlyout)
            bar.servicesHost.syncStackFlyout()
    }

    function stackAnchorRect() {
        if (!organisation)
            return []
        var stackId = expandedStack
        if (stackId === "") {
            var rows = organisation.entries
            for (var r = 0; r < rows.length; r++)
                if (organisation.isStack(rows[r].id)) { stackId = rows[r].id; break }
        }
        if (stackId === "")
            return []
        var cell = find(representativeId(stackId))
        if (!cellPresentedOnTaskbar(cell)) {
            cell = null
            var members = organisation.members(stackId)
            for (var i = 0; i < members.length; i++) {
                var fallback = find(members[i])
                if (cellPresentedOnTaskbar(fallback) || (cellShownOnTaskbar(fallback) && !fallback.flyoutMember)) {
                    cell = fallback
                    break
                }
            }
        }
        if (!cellShownOnTaskbar(cell) || cell.flyoutMember)
            return []
        var at = cell.mapToItem(null, 0, 0)
        return [at.x, at.y, cell.width, cell.height]
    }

    function visibleCells() {
        var list = []
        if (organisation) {
            var rows = organisation.entries
            for (var r = 0; r < rows.length; r++) {
                var id = representativeId(rows[r].id)
                var cell = find(id)
                if (cellPresentedOnTaskbar(cell)) {
                    list.push(cell)
                    continue
                }
                var members = organisation.members(rows[r].id)
                var fallback = null
                for (var m = 0; m < members.length; m++) {
                    var candidate = find(members[m])
                    if (cellPresentedOnTaskbar(candidate)) {
                        fallback = candidate
                        break
                    }
                    if (!fallback && cellShownOnTaskbar(candidate) && !candidate.flyoutMember)
                        fallback = candidate
                }
                if (fallback)
                    list.push(fallback)
            }
            return list
        }
        for (var i = 0; i < cells.length; i++)
            if (cellPresentedOnTaskbar(cells[i])) list.push(cells[i])
        return list
    }

    function noteActivation() {
        if (!organisation) return
        applyOrganisation()
        relayout()
    }

    function entryIdForCell(cell) {
        if (!cell || !cell.handle) return ""
        return organisation ? organisation.entryForWindow(cell.handle.id) : cell.handle.id
    }

    function beginDrag(cell) {
        dragCell = cell
        dragIndex = organisation ? organisation.indexOf(entryIdForCell(cell)) : -1
        dragGrouping = false
        dropTarget = null
        flick.interactive = false
        if (cell) cell.forceActiveFocus()
    }

    function updateDrag(cell, globalX) {
        if (!organisation || !cell) return
        var visible = visibleCells()
        var insert = visible.length
        dragGrouping = false
        dropTarget = null
        dropX = 4
        for (var i = 0; i < visible.length; i++) {
            var other = visible[i]
            if (other === cell) continue
            var at = other.mapToItem(null, 0, 0)
            var mid = vertical ? at.y + other.height / 2 : at.x + other.width / 2
            var zone = Math.max(18, (vertical ? other.height : other.width) * 0.28)
            if (globalX >= mid - zone && globalX <= mid + zone) {
                dragIndex = organisation.indexOf(entryIdForCell(other))
                dragGrouping = true
                dropTarget = other
                dropX = vertical ? other.mapToItem(stage, 0, 0).y : other.mapToItem(stage, 0, 0).x
                return
            }
            if (globalX < mid) {
                insert = organisation.indexOf(entryIdForCell(other))
                dropX = (vertical ? other.mapToItem(stage, 0, 0).y : other.mapToItem(stage, 0, 0).x) - 2
                break
            }
            dropX = vertical ? other.mapToItem(stage, 0, other.height).y + 2
                             : other.mapToItem(stage, other.width, 0).x + 2
        }
        dragIndex = insert
        if (vertical) {
            if (globalX < flick.mapToItem(null, 0, 24).y)
                clampViewport(viewportX - 16)
            else if (globalX > flick.mapToItem(null, 0, flick.height - 24).y)
                clampViewport(viewportX + 16)
        } else if (globalX < flick.mapToItem(null, 24, 0).x)
            clampViewport(viewportX - 16)
        else if (globalX > flick.mapToItem(null, flick.width - 24, 0).x)
            clampViewport(viewportX + 16)
    }

    function mergeInto(sourceEntry, targetId, targetWindow) {
        if (!organisation || !sourceEntry || sourceEntry === targetId)
            return
        var members = organisation.members(sourceEntry).slice()
        if (!organisation.isStack(sourceEntry)) {
            if (organisation.isStack(targetId))
                organisation.addToStack(members[0], targetId)
            else
                organisation.group(members[0], targetWindow)
            return
        }
        var stackId = organisation.isStack(targetId) ? targetId : organisation.group(members[0], targetWindow)
        var start = organisation.isStack(targetId) ? 0 : 1
        for (var i = start; i < members.length; i++)
            organisation.addToStack(members[i], stackId)
    }

    function endDrag(cell, cancelled) {
        flick.interactive = overflowing
        if (!cell || !organisation || cancelled) {
            dragCell = null
            dragIndex = -1
            dragGrouping = false
            dropTarget = null
            relayout()
            return
        }
        var sourceEntry = entryIdForCell(cell)
        if (cell.flyoutMember) {
            var fromStack = cell.stackId
            if (dragGrouping && dragIndex >= 0) {
                var flyTarget = organisation.entries[dragIndex]
                if (flyTarget && flyTarget.id !== fromStack)
                    mergeInto(cell.handle.id, flyTarget.id, representativeId(flyTarget.id))
            } else {
                organisation.detach(cell.handle.id)
                if (dragIndex >= 0)
                    organisation.move(cell.handle.id, dragIndex)
            }
            if (expandedStack === fromStack) {
                expandedStack = ""
                expandedRepresentative = ""
            }
        } else if (dragGrouping && dragIndex >= 0) {
            var target = organisation.entries[dragIndex]
            if (target)
                mergeInto(sourceEntry, target.id, representativeId(target.id))
            if (expandedStack !== "") {
                expandedStack = ""
                expandedRepresentative = ""
            }
        } else if (dragIndex >= 0) {
            organisation.move(sourceEntry, dragIndex)
        }
        dragCell = null
        dragIndex = -1
        dragGrouping = false
        dropTarget = null
        applyOrganisation()
        relayout()
        if (bar.servicesHost && bar.servicesHost.saveOrganisation)
            bar.servicesHost.saveOrganisation()
    }

    function cancelDrag() {
        if (dragCell) endDrag(dragCell, true)
    }

    function focusIndex(visible) {
        var target = hoverCell && hoverCell.visible ? hoverCell : focusCell
        if (!target) {
            for (var i = 0; i < visible.length; i++)
                if (visible[i].handle && visible[i].handle.active) return i
            return -1
        }
        return visible.indexOf(target)
    }

    function hoverIndex(visible) {
        if (hoverCell && hoverCell.visible)
            return visible.indexOf(hoverCell)
        return -1
    }

    function publishLater() {}

    Timer {
        id: layoutTimer
        interval: 0
        onTriggered: {
            bar.applyLayout()
            bar.refreshPresentedTaskCount()
            bar.refreshSizingTaskCount()
        }
    }

    function relayout() {
        applyLayout()
        layoutTimer.restart()
    }

    function applyLayout() {
        if (applyingLayout) {
            layoutTimer.restart()
            return
        }
        applyingLayout = true
        if (organisation && !applyingOrganisation)
            applyOrganisation()
        var visible = visibleCells()
        var widths = []
        var heights = []
        for (var i = 0; i < visible.length; i++) {
            widths.push(visible[i].cardWidth !== undefined ? visible[i].cardWidth : visible[i].width)
            var face = visible[i].faceHeight !== undefined ? visible[i].faceHeight : visible[i].height
            var bezel = visible[i].bezelBand || bezelBand
            // The bezel is part of the blade assembly, so layout projects the
            // complete display rather than a detached title strip.
            heights.push(face + bezel)
        }
        var hover = hoverIndex(visible)
        var placed = layoutEngine.placeCards(layoutMode, angledStyle, widths, heights, cellSpacing,
                                             vertical ? flick.height : flick.width,
                                             focusIndex(visible), hover)
        var end = 0
        for (var j = 0; j < visible.length; j++) {
            var cell = visible[j]
            var spot = placed[j] || { x: 0, y: 0, z: j, yaw: 0, pitch: 0, projectedWidth: cell.width, along: 0 }
            if (vertical) {
                cell.y = spot.along !== undefined ? spot.along : (spot.y || 0)
                cell.x = screenEdge === "right" ? Math.min(0, spot.x || 0) : Math.max(0, spot.x || 0)
            } else {
                cell.x = spot.x
            }
            cell.z = spot.z
            if (cell.yaw !== undefined) cell.yaw = cell.flyoutMember ? 0 : spot.yaw
            if (cell.pitch !== undefined) cell.pitch = cell.flyoutMember ? 0 : (spot.pitch || 0)
            if (cell.face !== undefined) cell.face = cell.flyoutMember ? 0 : (spot.face || 0)
            if (cell.thickness !== undefined) cell.thickness = cell.flyoutMember ? 0 : (spot.thickness || 0)
            if (cell.layoutProjectedWidth !== undefined)
                cell.layoutProjectedWidth = layoutMode === "angled" ? (spot.projectedWidth || cell.cardWidth || cell.width) : 0
            if (cell.layoutProjectedHeight !== undefined)
                cell.layoutProjectedHeight = layoutMode === "angled" && angledStyle !== "perspective"
                                            ? (spot.projectedHeight || cell.height) : 0
            if (cell.layoutRise !== undefined) {
                var rise = vertical ? 0 : (spot.y || 0)
                cell.layoutRise = cell.flyoutMember ? 0
                                  : (screenEdge === "top" ? -rise : rise)
            }
            if (cell.layoutHitPolygon !== undefined)
                cell.layoutHitPolygon = cell.flyoutMember ? [] : (spot.hitPolygon || [])
            if (cell.layoutHitX !== undefined)
                cell.layoutHitX = cell.flyoutMember ? 0 : (spot.hitX || 0)
            if (cell.layoutHitY !== undefined)
                cell.layoutHitY = cell.flyoutMember ? 0 : (spot.hitY || 0)
            if (cell.mountToHousing)
                cell.mountToHousing()
            if (cell.alignRenderedTipToPerimeter)
                Qt.callLater(function() { cell.alignRenderedTipToPerimeter() })
            var span = spot.span !== undefined ? spot.span
                       : (vertical ? cell.height : (layoutMode === "angled" ? (spot.projectedWidth || cell.width) : cell.width))
            var along = spot.along !== undefined ? spot.along : (vertical ? cell.y : spot.x)
            end = Math.max(end, along + span)
        }
        if (vertical)
            stage.height = end
        else
            stage.width = end
        if (bar.publishPreviewGeometry) bar.publishPreviewGeometry()
        if (bar.servicesHost && bar.servicesHost.maskSyncRestart)
            bar.servicesHost.maskSyncRestart()
        applyingLayout = false
    }

    function noteHover(cell, on) {
        if (on) hoverCell = cell
        else if (hoverCell === cell) hoverCell = null
        if (bar.servicesHost && bar.servicesHost.syncHousingPointer)
            bar.servicesHost.syncHousingPointer()
        else if (bar.servicesHost && bar.servicesHost.noteHousingPointer)
            bar.servicesHost.noteHousingPointer(!!hoverCell)
        if (hoverCell)
            beginPeek(hoverCell)
        else if (!(bar.servicesHost && bar.servicesHost.housingPointerInside
                   && bar.servicesHost.housingPointerInside()))
            peekClearTimer.restart()
        relayout()
    }

    function beginPeek(cell) {
        var housing = bar.servicesHost && bar.servicesHost.housing ? bar.servicesHost.housing : null
        if (!cell || !housing || !housing.retractable || housing.progress > 0.98)
            return
        peekTimer.stop()
        peekClearTimer.stop()
        bar.peekCandidate = cell
        bar.peekCell = cell
        if (cell.stackId && bar.toggleStack && bar.expandedStack !== cell.stackId)
            bar.toggleStack(cell.stackId)
        if (bar.servicesHost && bar.servicesHost.maskSyncRestart)
            bar.servicesHost.maskSyncRestart()
    }

    function cellNearPointer(x, y) {
        if (bar.hoverCell)
            return bar.hoverCell
        var cells = visibleCells()
        var best = null
        var bestDist = 1e9
        for (var i = 0; i < cells.length; i++) {
            var cell = cells[i]
            if (!cell || cell.flyoutMember)
                continue
            var at = cell.mapToItem(null, 0, 0)
            if (x >= at.x && x <= at.x + cell.width)
                return cell
            var dist = Math.abs(x - (at.x + cell.width * 0.5))
            if (dist < bestDist) {
                bestDist = dist
                best = cell
            }
        }
        return best
    }

    function peekFromPointer(x, y, inside) {
        var housing = bar.servicesHost && bar.servicesHost.housing ? bar.servicesHost.housing : null
        if (!housing || !housing.retractable || housing.progress > 0.98) {
            if (bar.peekCell)
                peekClearTimer.restart()
            return
        }
        if (!inside) {
            peekTimer.stop()
            peekClearTimer.stop()
            if (bar.peekCell && bar.peekCell.stackId && bar.expandedStack === bar.peekCell.stackId
                    && bar.collapseStack)
                bar.collapseStack()
            bar.peekCell = null
            bar.peekCandidate = null
            return
        }
        var candidate = cellNearPointer(x, y)
        if (!candidate) {
            var cells = visibleCells()
            for (var i = 0; i < cells.length; i++) {
                var cell = cells[i]
                if (cell && cell.renderedFaceWindowPolygon
                        && cell.pointInPolygon
                        && cell.pointInPolygon(cell.renderedFaceWindowPolygon(), x, y)) {
                    candidate = cell
                    break
                }
            }
        }
        var overTasks = !!candidate || !!bar.hoverCell
                        || !!(bar.servicesHost && bar.servicesHost.housingCentreHovered)
                        || !!(bar.servicesHost && bar.servicesHost.housingChromeHovered)
        if (!overTasks)
            return
        bar.peekCandidate = candidate || cellNearPointer(x, y)
        if (bar.peekCandidate)
            beginPeek(bar.peekCandidate)
    }

    Timer {
        id: peekTimer
        interval: 80
        onTriggered: beginPeek(bar.hoverCell || bar.peekCandidate)
    }

    Timer {
        id: peekClearTimer
        interval: 180
        onTriggered: {
            if (bar.hoverCell || (bar.servicesHost && bar.servicesHost.housingPointerInside
                    && bar.servicesHost.housingPointerInside()))
                return
            if (bar.peekCell && bar.peekCell.stackId && bar.expandedStack === bar.peekCell.stackId
                    && bar.collapseStack)
                bar.collapseStack()
            bar.peekCell = null
            if (bar.servicesHost && bar.servicesHost.maskSyncRestart)
                bar.servicesHost.maskSyncRestart()
        }
    }

    function noteFocus(cell, on) {
        if (on) focusCell = cell
        else if (focusCell === cell) focusCell = null
        if (bar.servicesHost && bar.servicesHost.housing && on
                && (!bar.servicesHost.housing.retractable
                    || bar.servicesHost.housing.progress > 0.98))
            bar.servicesHost.housing.deploy(true)
        if (bar.servicesHost && bar.servicesHost.syncHousingPointer)
            bar.servicesHost.syncHousingPointer()
        else if (bar.servicesHost && bar.servicesHost.noteHousingPointer)
            bar.servicesHost.noteHousingPointer(!!focusCell || !!hoverCell)
        relayout()
    }

    onLayoutModeChanged: relayout()
    onAngledStyleChanged: relayout()
    onCellSpacingChanged: relayout()
    onCellsChanged: relayout()
    onScreenEdgeChanged: Qt.callLater(bar.relayout)
    onVerticalChanged: Qt.callLater(bar.relayout)
    Connections {
        target: bar.config
        function onChanged() {
            bar.layoutMode = bar.config && bar.config.taskbarLayout ? bar.config.taskbarLayout : "flat"
            bar.angledStyle = bar.config && bar.config.taskbarAngledStyle ? bar.config.taskbarAngledStyle : "isometric"
            bar.relayout()
        }
    }

    Rectangle {
        anchors.left: parent.left
        anchors.top: parent.top
        anchors.bottom: parent.bottom
        width: 18
        enabled: false
        visible: bar.canScrollLeft
        gradient: Gradient {
            orientation: Gradient.Horizontal
            GradientStop { position: 0; color: Theme.surface }
            GradientStop { position: 1; color: "transparent" }
        }
    }
    Rectangle {
        anchors.right: parent.right
        anchors.top: parent.top
        anchors.bottom: parent.bottom
        width: 18
        enabled: false
        visible: bar.canScrollRight
        gradient: Gradient {
            orientation: Gradient.Horizontal
            GradientStop { position: 0; color: "transparent" }
            GradientStop { position: 1; color: Theme.surface }
        }
    }

    Component {
        id: cellComponent
        ScheduledCell {}
    }

    Connections {
        target: bar.config
        function onChanged() {
            if (!bar.organisation) return
            bar.applyOrganisation()
            bar.relayout()
        }
    }

    Instantiator {
        model: bar.adapter.windows
        delegate: bar.adapter.windowHandle
        onObjectAdded: function(index, handle) {
            handle.adapter = bar.adapter
            bar.cells.push((bar.cellDelegate || cellComponent).createObject(stage, { handle: handle, bar: bar }))
            bar.cellsChanged()
            bar.syncOrganisation()
            bar.relayout()
        }
        onObjectRemoved: function(index, handle) {
            for (var i = 0; i < bar.cells.length; i++) {
                if (bar.cells[i].handle === handle) {
                    var cell = bar.cells.splice(i, 1)[0]
                    cell.capture.close()
                    cell.destroy()
                    break
                }
            }
            bar.cellsChanged()
            bar.syncOrganisation()
            bar.relayout()
        }
    }

    function outputOf(geometry) {
        if (!geometry) return 0
        var screens = Qt.application.screens
        for (var i = 0; i < screens.length; i++)
            if (screens[i].virtualX === geometry.x && screens[i].virtualY === geometry.y) return i
        return 0
    }

    function find(id) {
        if (!id) return null
        for (var i = 0; i < cells.length; i++)
            if (cells[i].handle && cells[i].handle.id === id) return cells[i]
        return null
    }

    function snapshot() {
        var list = []
        for (var i = 0; i < cells.length; i++) {
            var c = cells[i], h = c.handle, v = c.view
            if (!h.isWindow) continue
            var p = c.capture.report()
            var d = v.drawnRect, at = v.mapToItem(null, d.x, d.y)
            p.ready = p.content === "live"
            p.source = [v.sourceSize.width, v.sourceSize.height]
            p.drawn = [at.x, at.y, d.width, d.height]
            p.path = v.path
            var o = c.mapToItem(null, 0, 0)
            list.push({
                id: h.id, title: h.title, app_id: h.appId, pid: h.pid, active: h.active,
                minimized: h.minimized, workspace: h.workspace, fullscreen: h.fullscreen,
                geometry: [h.geometry.x, h.geometry.y, h.geometry.width, h.geometry.height],
                cell: c.visible ? [o.x, o.y, c.width, c.height] : [0, 0, 0, 0], preview: p
            })
            if (describeCell) describeCell(c, list[list.length - 1])
            list[list.length - 1].stack = c.stackId || ""
            list[list.length - 1].stack_count = c.stackCount || 0
            list[list.length - 1].flyout = !!c.flyoutMember
            list[list.length - 1].stack_anchor = !!c.stackAnchor
        }
        return list
    }

    function policy(name, limit) {
        if (name === "scheduled") return runtime.setOverride("")
        if (name === "limited") return runtime.setOverride("limited", limit)
        var dash = name.indexOf("-")
        if (dash > 0) {
            var kind = name.substring(0, dash)
            return runtime.setOverride(kind === "rate" ? "limited" : kind, parseFloat(name.substring(dash + 1)))
        }
        return runtime.setOverride(name)
    }

    // Entry point for instrumentation. Every verb maps onto a runtime or window action.
    function hiddenStackMembers() {
        var hidden = []
        for (var i = 0; i < cells.length; i++) {
            var cell = cells[i]
            if (cell.handle && cell.handle.isWindow && cell.organisationHidden)
                hidden.push(cell.handle.id)
        }
        return hidden
    }

    function captureStates() {
        var states = {}
        for (var i = 0; i < cells.length; i++) {
            var cell = cells[i]
            if (!cell.handle || !cell.handle.isWindow || !cell.capture)
                continue
            var report = cell.capture.report()
            states[cell.handle.id] = {
                content: report.content,
                state: report.state,
                visible: !!cell.visible,
                organisationHidden: !!cell.organisationHidden
            }
        }
        return states
    }

    function recordFrame() {
        if (!frameDiag)
            return
        var shown = visibleCells()
        var ids = []
        var frames = []
        for (var i = 0; i < shown.length; i++) {
            var cell = shown[i]
            var at = cell.mapToItem(null, 0, 0)
            ids.push(cell.handle.id)
            frames.push({
                id: cell.handle.id,
                visible: !!cell.visible,
                opacity: cell.opacity,
                geometry: [at.x, at.y, cell.width, cell.height],
                stack: cell.stackId || "",
                anchor: !!cell.stackAnchor
            })
        }
        frameSeq++
        var log = frameLog.slice()
        log.push({
            frame: frameSeq,
            tick: organisationTick,
            visible: ids,
            cells: frames,
            expandedStack: expandedStack,
            taskCount: liveWindowIds().length,
            visibleCount: ids.length
        })
        if (log.length > 1200)
            log = log.slice(log.length - 1200)
        frameLog = log
    }

    function individualTaskIds() {
        var ids = []
        if (!organisation)
            return liveWindowIds()
        var rows = organisation.entries
        for (var i = 0; i < rows.length; i++)
            if (!rows[i].stack)
                ids.push(rows[i].id)
        return ids
    }

    function inventorySnapshot() {
        var windows = snapshot()
        var visible = []
        var shown = visibleCells()
        for (var i = 0; i < shown.length; i++)
            visible.push(shown[i].handle.id)
        var stacks = organisation ? organisation.snapshot().stacks : []
        var eligible = liveWindowIds()
        var activeWindow = null
        for (var w = 0; w < windows.length; w++)
            if (windows[w].active) activeWindow = windows[w].id
        var overflow = overflowState()
        var overflowed = []
        if (overflow.active) {
            for (var o = 0; o < shown.length; o++) {
                var oc = shown[o]
                var oat = oc.mapToItem(flick, 0, 0)
                if (bar.vertical) {
                if (oat.y + oc.height < 1 || oat.y > flick.height - 1)
                    overflowed.push(oc.handle.id)
            } else if (oat.x + oc.width < 1 || oat.x > flick.width - 1)
                    overflowed.push(oc.handle.id)
            }
        }
        var cellDebug = []
        for (var c = 0; c < cells.length; c++) {
            var cell = cells[c]
            cellDebug.push({
                id: cell.handle ? cell.handle.id : "",
                visible: !!cell.visible,
                isWindow: !!(cell.handle && cell.handle.isWindow),
                representation: cell.representation || "",
                organisationHidden: !!cell.organisationHidden,
                width: cell.width,
                height: cell.height,
                parentVisible: cell.parent ? !!cell.parent.visible : null,
                barVisible: !!bar.visible,
                barWidth: bar.width,
                barHeight: bar.height
            })
        }
        return {
            ok: true,
            windows: windows,
            eligibleWindows: eligible,
            individualTasks: individualTaskIds(),
            stacks: stacks,
            visibleTasks: visible,
            hiddenStackMembers: hiddenStackMembers(),
            overflowTasks: overflowed,
            logicalTaskCount: logicalTaskCount(),
            overflow: overflow,
            activeWindow: activeWindow,
            expandedStack: expandedStack,
            captureStates: captureStates(),
            layout: layoutMode,
            angledStyle: angledStyle,
            revision: organisation ? organisation.revision : 0,
            layoutGeneration: organisationTick,
            frameSeq: frameSeq,
            invariants: organisation ? organisation.invariantErrors(eligible) : [],
            cellDebug: cellDebug,
            organisationEntries: organisation ? organisation.entries : []
        }
    }

    function command(verb, id, arg) {
        if (extendCommand) {
            var extended = extendCommand(verb, id, arg)
            if (extended) return JSON.stringify(extended)
        }
        var ok = { ok: true }
        switch (verb) {
        case "list":
            return JSON.stringify({ ok: true, workspace: adapter.currentDesktop, visible: taskbarShown,
                                    locked: runtime.locked, overflow: overflowState(), layout: layoutMode,
                                    angledStyle: angledStyle,
                                    windows: snapshot() })
        case "inventory":
            return JSON.stringify(inventorySnapshot())
        case "frames":
            if (id === "1" || id === "start") {
                frameDiag = true
                frameLog = []
                frameSeq = 0
                return JSON.stringify({ ok: true, recording: true })
            }
            if (id === "0" || id === "stop") {
                frameDiag = false
                return JSON.stringify({ ok: true, recording: false, frames: frameLog })
            }
            return JSON.stringify({ ok: true, recording: frameDiag, frames: frameLog })
        case "policy":
            return JSON.stringify({ ok: policy(id, parseFloat(arg) || 10), policy: runtime.describe() })
        case "configure": return JSON.stringify({ ok: runtime.configure(id, arg) })
        case "retain": runtime.retainStream = id === "1"; return JSON.stringify(ok)
        case "bar": taskbarShown = id === "1"; visible = taskbarShown; return JSON.stringify(ok)
        case "pointer": pointerHover = id === "1"; return JSON.stringify(ok)
        case "hover": hoverOverride = id === "-" ? "" : id; return JSON.stringify(ok)
        case "scroll":
            clampViewport(parseFloat(id))
            return JSON.stringify({ ok: true, overflow: overflowState() })
        case "reveal":
            reveal(find(id))
            return JSON.stringify({ ok: true, overflow: overflowState() })
        case "battery": runtime.batterySaving = id === "1"; return JSON.stringify(ok)
        case "pressure": runtime.pressure = parseFloat(id); return JSON.stringify(ok)
        case "services":
            if (!servicesHost) return JSON.stringify({ ok: false, error: "services unavailable" })
            if (id === "list") return JSON.stringify(servicesHost.servicesState())
            if (id === "open") { servicesHost.setServicesOpen(true); return JSON.stringify(servicesHost.servicesState()) }
            if (id === "close") { servicesHost.setServicesOpen(false); return JSON.stringify(servicesHost.servicesState()) }
            if (id === "launch") {
                var launched = servicesHost.launchApplication(arg)
                var state = servicesHost.servicesState()
                state.ok = launched
                return JSON.stringify(state)
            }
            if (id === "activate") {
                var activated = servicesHost.activateWindow ? servicesHost.activateWindow(arg) : false
                var activatedState = servicesHost.servicesState()
                activatedState.ok = activated
                return JSON.stringify(activatedState)
            }
            if (id === "show") {
                var shown = servicesHost.showApplication ? servicesHost.showApplication(arg) : false
                var shownState = servicesHost.servicesState()
                shownState.ok = shown
                return JSON.stringify(shownState)
            }
            if (id === "relations") {
                if (servicesHost.refreshRelations) servicesHost.refreshRelations()
                return JSON.stringify({ ok: true, overview: servicesHost.relations ? servicesHost.relations.overview() : [] })
            }
            return JSON.stringify({ ok: false, error: "unknown services command" })
        }
        var c = find(id)
        if (!c) return JSON.stringify({ ok: false, error: "unknown window" })
        var h = c.handle
        switch (verb) {
        case "activate": h.activate(); break
        case "minimize": h.minimize(); break
        case "restore": h.restore(); break
        case "close": h.close(); break
        case "retry": c.capture.retry(); break
        case "exclude": h.toggleCaptureExclusion(); break
        case "rebind": c.identityOverride = arg === "-" ? "" : arg; break
        case "fail": c.capture.failed(c.capture.generation, "injected failure"); break
        default: return JSON.stringify({ ok: false, error: "unknown command" })
        }
        return JSON.stringify(ok)
    }
}
