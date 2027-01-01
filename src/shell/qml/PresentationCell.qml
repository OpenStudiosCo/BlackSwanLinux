import QtQuick
import QtQuick.Controls
import BlackSwan.Capture 1.0
import BlackSwan.Presentation 1.0
import "../../platform/kde/theme"

// Taskbar cell with presentation modes and transition handoff.
Rectangle {
    id: cell

    required property var handle
    required property var bar
    property string identityOverride: ""

    readonly property alias capture: capture
    readonly property alias presentation: presentation
    readonly property alias view: previewContent.view
    readonly property alias contentPreview: previewContent
    readonly property alias elsewhere: elsewhereMark.visible
    readonly property var config: cell.bar.config
    readonly property string applicationId: config ? config.applicationId(handle.appId) : ""
    property int configRevision: 0
    readonly property string representation: {
        configRevision
        return applicationId && config ? config.presentation(applicationId) : "preview"
    }
    readonly property size source: view.sourceSize.width > 0 ? view.sourceSize
                                   : Qt.size(handle.geometry.width || 4, handle.geometry.height || 3)
    readonly property bool verticalBar: !!(cell.bar && cell.bar.vertical)
    readonly property real barThickness: bar && bar.chromeCross > 0 ? bar.chromeCross : 136
    readonly property real faceHeight: flyoutMember ? 108
                                       : verticalBar ? Math.max(24, Math.round(Math.max(28, barThickness - 16) * 0.62))
                                       : Math.max(24, barThickness - 8)
    readonly property real innerHeight: Math.max(1, faceHeight - 8)
    property real yaw: 0
    property real pitch: 0
    property real roll: 0
    property real face: 0
    property real thickness: 0
    property real layoutProjectedWidth: 0
    property real layoutProjectedHeight: 0
    property real layoutRise: 0
    property var layoutHitPolygon: []
    property real layoutHitX: 0
    property real layoutHitY: 0
    readonly property bool titlesShown: !!(config && config.showWindowTitles)
    readonly property real titleBand: titlesShown ? ((bar && bar.titleBand) || 18) : 0
    readonly property real titleSpan: {
        cell.bar && cell.bar.organisationTick
        if (!cell.titlesShown)
            return 0
        if (cell.verticalBar)
            // Vertical cards are narrow. Let the upright title extend toward the
            // desktop so filenames remain distinguishable.
            return Math.max(cell.width, Math.min(210, Math.round(168 * Theme.fontScale)))
        if (!cell.isometricCard)
            return cell.width
        return Math.max(48, cell.neighbourTitleSpan())
    }
    readonly property real titleLeft: {
        cell.bar && cell.bar.organisationTick
        if (!cell.isometricCard)
            return 0
        // Keep the title on the resting card origin so hover lift cannot drag
        // the label, and so neighbouring titles stay in their own columns.
        if (cell.verticalBar && cell.bar && cell.bar.screenEdge === "right")
            return Math.min(0, cell.width - cell.titleSpan)
        return cell.bar && cell.bar.screenEdge === "right" ? Math.max(0, cell.width - cell.cardWidth) : 0
    }
    readonly property real titleWidth: {
        if (!cell.titlesShown)
            return 0
        if (cell.verticalBar || !cell.isometricCard)
            return cell.titleSpan
        return Math.max(48, Math.min(cell.width - cell.titleLeft, cell.titleSpan))
    }
    readonly property real hoverRoom: isometricCard ? hoverLift + 2 : 0
    readonly property string accessibleName: (handle.title && handle.title.length) ? handle.title
                                            : (handle.appName || "Window")
    readonly property string titleText: accessibleName
    readonly property bool angledCard: !flyoutMember && cell.bar.layoutMode === "angled"
    readonly property bool isometricCard: angledCard && cell.bar.angledStyle !== "perspective"
    readonly property bool perspectiveCard: angledCard && cell.bar.angledStyle === "perspective"
    readonly property real faceAngle: isometricCard
                                      ? (face > 0 ? face
                                         : (config && config.taskbarIsometricFace > 0 ? config.taskbarIsometricFace : 30))
                                      : 0
    readonly property real faceRad: faceAngle * Math.PI / 180
    readonly property real displayThickness: isometricCard
        ? (thickness > 0 ? thickness
           : (config && config.taskbarIsometricThickness > 0 ? config.taskbarIsometricThickness
              : (barThickness >= 160 ? 5 : barThickness >= 128 ? 4 : barThickness >= 96 ? 3 : 2)))
        : 0
    readonly property real hoverLift: config && config.taskbarIsometricHoverLift > 0 ? config.taskbarIsometricHoverLift
                                      : Math.max(8, Math.min(16, Math.round(faceHeight * 0.1)))
    readonly property real hoverForward: config && config.taskbarIsometricHoverForward > 0 ? config.taskbarIsometricHoverForward
                                         : Math.max(6, Math.min(12, Math.round(faceHeight * 0.07)))
    readonly property bool hoverMotion: isometricCard && cell.hovered && !cell.pointerHeld
                                        && (!cell.config || cell.config.taskbarAngledHover !== false)
                                        && (!cell.config || cell.config.animations)
    readonly property bool illuminated: config && config.taskbarIsometricMaterial === "illuminated"
    readonly property real edgeGain: config && config.taskbarIsometricEdge > 0 ? config.taskbarIsometricEdge
                                     : (illuminated ? 0.92 : 0.55)
    readonly property bool onScreen: visible && (flyoutMember
                                                || (verticalBar
                                                    ? (y + height > bar.viewportX && y < bar.viewportX + bar.height)
                                                    : (x + width > bar.viewportX && x < bar.viewportX + bar.width)))

    property bool flyoutMember: false
    onFlyoutMemberChanged: if (flyoutMember) {
        yaw = 0
        pitch = 0
        roll = 0
        face = 0
        thickness = 0
        layoutProjectedWidth = 0
        layoutProjectedHeight = 0
        layoutRise = 0
        layoutHitPolygon = []
        layoutHitX = 0
        layoutHitY = 0
    }
    readonly property real cardWidth: flyoutMember ? 140
           : verticalBar ? Math.max(28, barThickness - 16)
           : representation === "icon" ? faceHeight
           : Math.max(28, Math.min(bar.cellMax, Math.round(innerHeight * source.width / Math.max(1, source.height)))) + 8
    width: flyoutMember ? 140
           : isometricCard && layoutProjectedWidth > 0 ? layoutProjectedWidth
           : angledCard && layoutProjectedWidth > 0 ? layoutProjectedWidth
           : cardWidth
    height: (flyoutMember ? 108
            : isometricCard && layoutProjectedHeight > 0 ? layoutProjectedHeight
            : verticalBar ? faceHeight
            : Math.max(24, barThickness - 8)) + titleBand + hoverRoom
    Binding {
        target: cell
        property: "y"
        when: cell.flyoutMember || !cell.verticalBar
        value: cell.flyoutMember ? 0
               : cell.isometricCard && cell.bar && cell.bar.screenEdge === "top"
                 // Top overflow grows downward. Keep titles inside the window
                 // instead of lifting the cell above the output.
                 ? 10 + cell.layoutRise
               : cell.isometricCard ? Math.min(4, (cell.bar.height - 8) - cell.height) + cell.layoutRise
               : 4 - (cell.titlesShown && !cell.verticalBar ? cell.titleBand : 0)
    }
    radius: cell.config && cell.config.treatment === "classic" ? 0
            : cell.config && cell.config.treatment === "glass" ? 8
            : cell.config && cell.config.treatment === "cygnet" ? 5
            : cell.config && cell.config.treatment === "swan" ? 4
            : 3
    property bool organisationHidden: false
    property string stackId: ""
    property int stackCount: 0
    property bool stackAnchor: false
    readonly property bool stackExpanded: cell.stackId !== "" && cell.bar.expandedStack === cell.stackId
    property bool dragMoved: false
    property real dragOrigin: 0
    visible: handle.isWindow && representation !== "hidden" && !organisationHidden
    color: angledCard ? "transparent"
           : presentation.inFlight ? Theme.surfaceSunken
           : handle.minimized ? Theme.surfaceSunken
           : handle.active ? Theme.surface
           : Theme.surfaceRaised
    opacity: (cell.bar.dragCell === cell ? 0.5 : 1) * cell.arrive
    property real arrive: 1
    property bool arrived: false
    property color sampledColor: Theme.accent
    readonly property color reactiveColor: {
        if (cell.bar && cell.bar.runtime && cell.bar.runtime.locked)
            return Theme.accent
        var look = cell.bar && cell.bar.servicesHost ? cell.bar.servicesHost.look : null
        if (look && look.reactive)
            return Theme.mix(Theme.accent, sampledColor, 0.55)
        return Theme.neon && look && look.effectsOn ? Theme.illumination : Theme.accent
    }
    SequentialAnimation {
        id: arriveAnim
        NumberAnimation { target: cell; property: "arrive"; from: 0.15; to: 1; duration: 150; easing.type: Easing.OutCubic }
    }
    function beginArrival() {
        var host = cell.bar && cell.bar.servicesHost
        var look = host ? host.look : null
        var known = cell.bar && cell.bar.arrivedIds && cell.handle && cell.bar.arrivedIds[cell.handle.id]
        if (cell.arrived || known || cell.flyoutMember || !look || !look.materialise) {
            cell.arrive = 1
            cell.arrived = true
            if (cell.bar && cell.handle)
                cell.bar.arrivedIds[cell.handle.id] = true
            return
        }
        cell.arrive = 0.15
        arriveAnim.duration = look.materialiseMs
        arriveAnim.restart()
        cell.arrived = true
        if (cell.bar && cell.handle)
            cell.bar.arrivedIds[cell.handle.id] = true
    }
    Timer {
        id: glowSample
        interval: 720
        repeat: true
        running: {
            var host = cell.bar && cell.bar.servicesHost
            var look = host ? host.look : null
            return !!(look && look.reactive && cell.onScreen && cell.representation === "preview"
                      && view.live && cell.bar.runtime && !cell.bar.runtime.locked
                      && capture.mode !== "suspended")
        }
        onTriggered: cell.samplePreview()
        onRunningChanged: if (!running) cell.sampledColor = Theme.accent
    }
    function samplePreview() {
        var source = view.stream && view.stream.source ? view.stream.source : null
        if (!source)
            return
        source.grabToImage(function(result) {
            if (!result || String(result.url) === "")
                return
            glowProbe.source = result.url
        }, Qt.size(12, 8))
    }
    Image {
        id: glowProbe
        visible: false
        cache: false
        onStatusChanged: if (status === Image.Ready) glowCanvas.requestPaint()
    }
    Canvas {
        id: glowCanvas
        visible: false
        width: 12
        height: 8
        onPaint: {
            var ctx = getContext("2d")
            ctx.clearRect(0, 0, width, height)
            ctx.drawImage(glowProbe, 0, 0, width, height)
            var data = ctx.getImageData(0, 0, width, height).data
            var r = 0, g = 0, b = 0, n = 0
            for (var i = 0; i < data.length; i += 4) {
                r += data[i]
                g += data[i + 1]
                b += data[i + 2]
                n++
            }
            if (n > 0)
                cell.sampledColor = Qt.rgba(r / n / 255, g / n / 255, b / n / 255, 1)
        }
    }
    Rectangle {
        anchors.fill: parent
        anchors.margins: -5
        visible: {
            var host = cell.bar && cell.bar.servicesHost
            var look = host ? host.look : null
            return !!(look && look.effectsOn && look.glow > 0.05 && !cell.flyoutMember)
        }
        color: "transparent"
        radius: cell.radius + 2
        border.width: 2
        border.color: {
            var host = cell.bar && cell.bar.servicesHost
            var look = host ? host.look : null
            var gain = look ? look.glow : 0.4
            return Qt.rgba(cell.reactiveColor.r, cell.reactiveColor.g, cell.reactiveColor.b,
                           Math.min(0.85, 0.18 + gain * (Theme.neon ? 0.7 : 0.35)))
        }
        z: -3
    }
    Rectangle {
        id: materialSweep
        visible: cell.arrive < 0.98 && cell.arrive > 0.2
        width: 10
        height: parent.height
        x: (parent.width + width) * cell.arrive - width
        color: Qt.rgba(Theme.illumination.r, Theme.illumination.g, Theme.illumination.b, 0.28)
        z: 8
    }
    border.width: angledCard ? 0
                  : cell.bar.dropTarget === cell ? 3
                  : cell.stackExpanded && cell.stackAnchor ? 2
                  : cell.config && cell.config.treatment === "swan" ? 1 : (handle.active ? 1 : 0)
    border.color: cell.bar.dropTarget === cell ? Theme.accent
                  : cell.stackExpanded && cell.stackAnchor ? Theme.accent
                  : handle.active ? Theme.accent
                  : hovered && !handle.active ? Theme.mix(Theme.surface, Theme.text, 0.45)
                  : Theme.separator

    Item {
        id: card
        width: cell.cardWidth
        height: cell.isometricCard ? cell.faceHeight : Math.max(1, cell.height - cell.titleBand - cell.hoverRoom)
        x: cell.isometricCard
           ? (cell.bar && cell.bar.screenEdge === "right" ? cell.width - cell.cardWidth : 0)
             + (cell.hoverMotion ? (cell.bar && cell.bar.screenEdge === "right" ? cell.hoverForward : -cell.hoverForward) * Math.cos(cell.faceRad) : 0)
             + (cell.hoverMotion && cell.verticalBar
                ? (cell.bar.screenEdge === "left" ? cell.hoverLift : -cell.hoverLift) : 0)
           : (cell.width - width) / 2
        y: cell.isometricCard
           ? cell.titleBand + cell.hoverRoom + cell.displayThickness * Math.sin(cell.faceRad)
             + (cell.hoverMotion && !cell.verticalBar
                ? (cell.bar && cell.bar.screenEdge === "top" ? cell.hoverLift : -cell.hoverLift) : 0)
           : cell.titleBand + (cell.angledCard && cell.hovered && (!cell.config || cell.config.taskbarAngledHover !== false)
              && (!cell.config || cell.config.animations)
              ? (cell.verticalBar ? 0 : (cell.bar && cell.bar.screenEdge === "top" ? 4 : -4)) : 0)
        onXChanged: cell.requestMaskRefresh()
        onYChanged: cell.requestMaskRefresh()
        // Vertical hover emphasis travels toward the desktop interior.
        transformOrigin: cell.isometricCard ? Item.TopLeft : Item.Center
        Behavior on y {
            enabled: (!cell.config || cell.config.animations) && !cell.pointerHeld
            NumberAnimation { duration: cell.isometricCard ? 110 : 140; easing.type: Easing.OutCubic }
        }
        Behavior on x {
            enabled: cell.isometricCard && (!cell.config || cell.config.animations) && !cell.pointerHeld
            NumberAnimation { duration: 110; easing.type: Easing.OutCubic }
        }
        transform: cell.isometricCard
                   ? [isoProjection]
                   : cell.perspectiveCard ? [perspectiveYaw, perspectivePitch]
                   : []
        readonly property real isoShear: (cell.bar && cell.bar.screenEdge === "right" ? -1 : 1) * Math.sin(cell.faceRad)
        Matrix4x4 {
            id: isoProjection
            matrix: Qt.matrix4x4(Math.cos(cell.faceRad), 0, 0, 0,
                                 card.isoShear, 1, 0, 0,
                                 0, 0, 1, 0,
                                 0, 0, 0, 1)
        }
        Rotation {
            id: perspectiveYaw
            origin.x: card.width / 2
            origin.y: card.height / 2
            axis { x: 0; y: 1; z: 0 }
            angle: cell.perspectiveCard ? (cell.hovered ? cell.yaw * 0.45 : cell.yaw) : 0
            Behavior on angle { enabled: !cell.config || cell.config.animations; NumberAnimation { duration: 180 } }
        }
        Rotation {
            id: perspectivePitch
            origin.x: card.width / 2
            origin.y: card.height / 2
            axis { x: 1; y: 0; z: 0 }
            angle: cell.perspectiveCard ? (cell.hovered ? cell.pitch * 0.45 : cell.pitch) : 0
            Behavior on angle { enabled: !cell.config || cell.config.animations; NumberAnimation { duration: 180 } }
        }

        Rectangle {
            visible: cell.stackCount > 1 && !cell.flyoutMember
            x: cell.isometricCard ? cell.displayThickness + 3 : 5
            y: cell.isometricCard ? -cell.displayThickness - 3 : -4
            width: parent.width
            height: parent.height
            radius: cell.radius
            color: Theme.mix(Theme.surfaceRaised, Theme.surfaceSunken, 0.35)
            border.width: 1
            border.color: Theme.separator
            opacity: cell.isometricCard ? 0.82 : 1
            z: -2
        }
        Rectangle {
            visible: cell.stackCount > 2 && !cell.flyoutMember
            x: cell.isometricCard ? cell.displayThickness * 2 + 6 : 10
            y: cell.isometricCard ? -cell.displayThickness * 2 - 6 : -7
            width: parent.width
            height: parent.height
            radius: cell.radius
            color: Theme.surface
            border.width: 1
            border.color: Theme.separator
            opacity: cell.isometricCard ? 0.7 : 1
            z: -3
        }
        Rectangle {
            id: cardFill
            anchors.fill: parent
            radius: cell.radius
            clip: cell.isometricCard
            color: cell.presentation.inFlight ? Theme.surfaceSunken
                   : cell.handle.minimized ? Theme.surfaceSunken
                   : cell.handle.active ? Theme.surface
                   : Theme.mix(Theme.surfaceRaised, Theme.surfaceSunken, cell.isometricCard ? 0.22 : 0)
            border.width: cell.bar.dropTarget === cell ? 2
                          : cell.stackExpanded && cell.stackAnchor ? 2
                          : cell.activeFocus ? 2
                          : cell.handle.active ? 1.5
                          : cell.hovered ? 1.25
                          : 1
            border.color: cell.bar.dropTarget === cell ? Theme.accent
                          : cell.stackExpanded && cell.stackAnchor ? Theme.accent
                          : cell.activeFocus ? Theme.focusRing
                          : cell.handle.active ? Theme.mix(cell.reactiveColor, Theme.surface, 1 - cell.edgeGain)
                          : cell.hovered ? Theme.mix(Theme.accent, Theme.text, cell.illuminated ? 0.15 : 0.45)
                          : Theme.mix(Theme.separator, Theme.text, cell.isometricCard ? 0.12 : 0)
            opacity: cell.isometricCard ? 0.98 : 1

            PreviewContent {
                id: previewContent
                anchors.fill: parent
                cell: cell
            }
        }
    }

    Item {
        id: thicknessPlate
        visible: cell.isometricCard
        width: cell.cardWidth
        height: cell.faceHeight
        x: card.x + (cell.bar && cell.bar.screenEdge === "right" ? -1 : 1) * cell.displayThickness * Math.cos(cell.faceRad)
        y: card.y - cell.displayThickness * Math.sin(cell.faceRad)
        z: -2
        transformOrigin: Item.TopLeft
        transform: Matrix4x4 {
            matrix: Qt.matrix4x4(Math.cos(cell.faceRad), 0, 0, 0,
                                 card.isoShear, 1, 0, 0,
                                 0, 0, 1, 0,
                                 0, 0, 0, 1)
        }
        Rectangle {
            anchors.fill: parent
            radius: cell.radius
            color: Theme.mix(Theme.surfaceSunken, "#000000", cell.illuminated ? 0.12 : 0.38)
            border.width: 1
            border.color: Theme.mix(Theme.separator, Theme.text, 0.18)
        }
    }

    PreviewCapture {
        id: capture
        runtime: cell.bar.runtime
        excluded: !cell.handle.capturable || cell.representation !== "preview"
        windowId: cell.handle.isWindow && cell.representation === "preview" ? (cell.identityOverride || cell.handle.id) : ""
        hovered: (cell.bar.pointerHover && cell.hovered) || cell.bar.hoverOverride === cell.handle.id
        // A pending resize refreshes capture so the hidden client draws.
        refresh: presentation.wake
        onRefreshFrame: function(width, height) { presentation.frame(width, height) }
        focused: cell.handle.active
        minimized: cell.handle.minimized
        otherWorkspace: !cell.handle.onAllWorkspaces && cell.handle.workspace !== cell.bar.adapter.currentDesktop
        fullscreen: cell.handle.fullscreen
        output: cell.bar.outputOf(cell.handle.screenGeometry)
        previewVisible: cell.onScreen && cell.representation === "preview"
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

    Rectangle {
        // Angled cards overlap, so the count sits on the visible centre of the card.
        x: cell.isometricCard ? Math.max(4, card.x + cell.cardWidth * Math.cos(cell.faceRad) * 0.42 - width / 2)
           : cell.angledCard ? Math.max(4, (cell.width - width) / 2) : 4
        y: cell.isometricCard ? Math.max(2, card.y + cell.cardWidth * Math.sin(cell.faceRad) * 0.42 - 4) : 4
        width: Math.max(18, stackLabel.implicitWidth + 10)
        height: 18
        radius: 9
        z: 6
        color: Theme.accent
        visible: cell.stackCount > 1 && !cell.flyoutMember
        Text {
            id: stackLabel
            anchors.centerIn: parent
            text: cell.stackCount
            color: Theme.accentText || Theme.text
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

    Rectangle {
        id: activeMark
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        anchors.margins: 1
        height: 3
        color: Theme.accent
        visible: cell.handle.active && !presentation.inFlight && !cell.isometricCard
    }

    Rectangle {
        id: elsewhereMark
        anchors.bottom: parent.bottom
        anchors.bottomMargin: activeMark.visible ? 3 : 0
        width: parent.width
        height: 3
        color: Theme.secondary
        visible: !cell.handle.onAllWorkspaces && cell.handle.workspace !== cell.bar.adapter.currentDesktop
    }

    function requestMaskRefresh() {
        if (cell.bar && cell.bar.servicesHost && cell.bar.servicesHost.maskSyncRestart)
            cell.bar.servicesHost.maskSyncRestart()
    }

    function mapCellPoint(item, x, y) {
        var point = item.mapToItem(cell, x, y)
        return [point.x, point.y]
    }

    function renderedFaceLocalPolygon() {
        if (cell.isometricCard) {
            return [
                mapCellPoint(card, 0, 0),
                mapCellPoint(card, card.width, 0),
                mapCellPoint(card, card.width, card.height),
                mapCellPoint(card, 0, card.height)
            ]
        }
        var top = cell.titleBand
        return [[0, top], [cell.width, top], [cell.width, cell.height], [0, cell.height]]
    }

    function renderedFaceWindowPolygon() {
        var local = renderedFaceLocalPolygon()
        var mapped = []
        for (var i = 0; i < local.length; i++) {
            var point = cell.mapToItem(null, local[i][0], local[i][1])
            mapped.push([point.x, point.y])
        }
        return mapped
    }

    function neighbourTitleSpan() {
        if (!cell.bar || !cell.bar.visibleCells)
            return cell.width
        var visible = cell.bar.visibleCells()
        var at = visible.indexOf(cell)
        if (at < 0)
            return cell.width
        var next = visible[at + 1]
        if (!next)
            return Math.max(48, cell.width - cell.titleLeft)
        var step = cell.verticalBar ? (next.y - cell.y) : (next.x - cell.x)
        if (!(step > 0))
            return Math.max(48, cell.width - cell.titleLeft)
        // Use the exposed step between overlapping cards so neighbouring
        // titles remain distinguishable instead of sharing the same pixels.
        return Math.max(48, step - 6)
    }

    function titleLocalRect() {
        if (!cell.titlesShown)
            return []
        return [cell.titleLeft, 0, cell.titleWidth, cell.titleBand]
    }

    function titleWindowRect() {
        var local = titleLocalRect()
        if (local.length < 4)
            return []
        var at = cell.mapToItem(null, local[0], local[1])
        return [at.x, at.y, local[2], local[3]]
    }

    function pointInPolygon(polygon, x, y) {
        var inside = false
        if (!polygon || polygon.length < 3)
            return false
        var j = polygon.length - 1
        for (var i = 0; i < polygon.length; i++) {
            var yi = polygon[i][1]
            var yj = polygon[j][1]
            if ((yi > y) !== (yj > y)
                    && x < (polygon[j][0] - polygon[i][0]) * (y - yi) / ((yj - yi) || 1e-9) + polygon[i][0])
                inside = !inside
            j = i
        }
        return inside
    }

    function containsInteractive(x, y) {
        if (cell.titlesShown) {
            var title = titleLocalRect()
            if (title.length === 4 && x >= title[0] && x <= title[0] + title[2]
                    && y >= title[1] && y <= title[1] + title[3])
                return true
        }
        return pointInPolygon(renderedFaceLocalPolygon(), x, y)
    }

    function syncHoverLatch() {
        var point = hover.point.position
        var onSurface = hover.hovered && (containsInteractive(point.x, point.y) || titleHover.hovered)
        var next = cell.pointerHeld || titleHover.hovered || onSurface
                   || (cell.hoverLatched && hover.hovered)
        if (next === cell.hoverLatched)
            return
        cell.hoverLatched = next
        if (cell.bar.noteHover)
            cell.bar.noteHover(cell, cell.hovered)
        cell.requestMaskRefresh()
    }

    function renderedMaskPolygons() {
        var entries = []
        var face = renderedFaceWindowPolygon()
        if (face.length >= 3) {
            var polygon = []
            for (var i = 0; i < face.length; i++)
                polygon.push(face[i])
            polygon.push("polygon")
            entries.push(polygon)
        }
        var title = titleWindowRect()
        if (title.length === 4)
            entries.push(title)
        return entries
    }

    function facePoint(lx, ly) {
        if (!cell.isometricCard)
            return Qt.point(lx, ly)
        return Qt.point(card.x + lx * Math.cos(cell.faceRad),
                        card.y + lx * Math.sin(cell.faceRad) + ly)
    }

    function controlRect(item) {
        if (!item.visible) return []
        var at = item.mapToItem(null, 0, 0)
        return [at.x, at.y, item.width, item.height]
    }

    function controls() {
        return { shown: controlsShown, focused: activeFocus, can_new: handle.canLaunchNewInstance,
                 coarse: coarsePointer, hover_effects: Qt.styleHints.useHoverEffects,
                 menu: controlRect(menuButton), close: controlRect(closeButton), add: controlRect(newButton),
                 more: controlRect(moreButton), layout: cell.bar.layoutMode || "flat",
                 yaw: cell.yaw, pitch: cell.pitch, face: cell.faceAngle, thickness: cell.displayThickness,
                 style: cell.bar.angledStyle || "", isometric: cell.isometricCard }
    }

    function look() {
        return { color: Theme.rgb(angledCard ? cardFill.color : color), opacity: view.opacity,
                 placeholder: previewContent.placeholderText,
                 label: previewContent.labelText, icon: previewContent.iconVisible, badge: debugBadge.active,
                 active: cell.handle.active, accent: activeMark.visible,
                 border: Theme.rgb(border.color),
                 yaw: cell.yaw, pitch: cell.pitch, face: cell.faceAngle, thickness: cell.displayThickness,
                 style: cell.bar.angledStyle || "", isometric: cell.isometricCard,
                 label_rect: previewContent.labelRect,
                 placeholder_rect: previewContent.placeholderRect }
    }

    function show() {
        if (presentation.requestShow()) handle.activate()
    }

    function hide() {
        presentation.cancelShow()
        handle.minimize()
    }

    function toggle() {
        if (cell.handle.active && !cell.handle.minimized) cell.hide()
        else cell.show()
    }

    function activateFromPointer() {
        if (cell.flyoutMember) {
            cell.show()
            if (cell.bar.collapseStack) cell.bar.collapseStack()
            return
        }
        if (cell.stackAnchor && cell.stackExpanded) {
            if (cell.bar.collapseStack) cell.bar.collapseStack()
            return
        }
        if (cell.bar.expandedStack && cell.bar.collapseStack)
            cell.bar.collapseStack()
        if (cell.stackId && cell.bar.toggleStack)
            cell.bar.toggleStack(cell.stackId)
        else
            cell.toggle()
    }

    function setRepresentation(value) {
        if (!applicationId || !config) return
        config.setPresentation(applicationId, value)
    }

    function setPreviewChoice(value) {
        presentation.choice = value
        if (applicationId && config) config.setPreview(applicationId, value)
    }

    function applyStoredPreview() {
        if (!applicationId || !config) return
        if (!config.hasPreview(applicationId)) return
        var stored = config.preview(applicationId)
        if (stored && presentation.choice !== stored) presentation.choice = stored
    }

    readonly property bool coarsePointer: !Qt.styleHints.useHoverEffects
    property bool hoverLatched: false
    property bool pointerHeld: false
    onPointerHeldChanged: cell.requestMaskRefresh()
    readonly property bool hovered: hoverLatched || pointerHeld
    readonly property bool controlsShown: (!cell.config || cell.config.overlayControls)
                                          && !presentation.inFlight && (hovered || activeFocus || coarsePointer
                                                                   || cell.bar.hoverOverride === cell.handle.id)
    readonly property int controlSize: Math.max(16, Math.min(22, Math.floor(Math.min(width, height) / 3)))
    readonly property bool roomForMenu: width >= controlSize * 2 + 10 && height >= controlSize * 2 + 10
    readonly property bool roomForNew: roomForMenu && handle.canLaunchNewInstance
    readonly property bool roomForClose: width >= controlSize + 6 && height >= controlSize + 6
    readonly property bool roomForMore: controlsShown && !roomForMenu && width >= controlSize + 6

    HoverHandler {
        id: hover
        // Hover starts on the visible face or title. Once acquired, the latch
        // stays while the pointer remains in the cell so lift cannot escape it.
        onHoveredChanged: cell.syncHoverLatch()
        onPointChanged: cell.syncHoverLatch()
    }

    Item {
        id: titleStrip
        visible: cell.titlesShown
        x: cell.titleLeft
        y: 0
        width: cell.titleWidth
        height: cell.titleBand
        z: 9
        onWidthChanged: cell.requestMaskRefresh()
        onXChanged: cell.requestMaskRefresh()
        Rectangle {
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.bottom: parent.bottom
            height: 1
            color: Theme.neon ? Theme.illumination : Theme.accent
            opacity: cell.handle.active || cell.hovered ? 0.55 : (Theme.neon ? 0.28 : 0.18)
        }
        Text {
            id: titleLabel
            anchors.fill: parent
            anchors.leftMargin: 2
            anchors.rightMargin: 2
            anchors.bottomMargin: 1
            verticalAlignment: Text.AlignVCenter
            horizontalAlignment: cell.verticalBar ? Text.AlignHCenter : Text.AlignLeft
            elide: Text.ElideMiddle
            textFormat: Text.PlainText
            text: cell.titleText
            font: Theme.text11
            color: {
                if (cell.handle.active || cell.hovered)
                    return Theme.neon ? Theme.illumination : Theme.accent
                if (Theme.neon)
                    return Theme.mix(Theme.text, Theme.illumination, 0.35)
                if (Theme.light)
                    return Theme.mix(Theme.text, "#1b1f24", 0.15)
                return Theme.text
            }
            style: Theme.neon && cell.config && cell.config.effectsLevel !== "off" ? Text.Outline : Text.Normal
            styleColor: Theme.neon ? Qt.rgba(0.08, 0.04, 0.12, 0.85) : Qt.rgba(0, 0, 0, 0.55)
        }
        Text {
            anchors.fill: titleLabel
            anchors.topMargin: 1
            visible: !Theme.neon
            verticalAlignment: Text.AlignVCenter
            horizontalAlignment: titleLabel.horizontalAlignment
            elide: Text.ElideMiddle
            textFormat: Text.PlainText
            text: cell.titleText
            font: Theme.text11
            color: Qt.rgba(0, 0, 0, Theme.light ? 0.42 : 0.62)
            z: -1
        }
        MouseArea {
            anchors.fill: parent
            acceptedButtons: Qt.LeftButton | Qt.RightButton | Qt.MiddleButton
            onPressed: cell.pointerHeld = true
            onReleased: function(mouse) {
                cell.pointerHeld = false
                cell.forceActiveFocus()
                if (mouse.button === Qt.MiddleButton) cell.handle.close()
                else if (mouse.button === Qt.RightButton) cell.openMenu()
                else cell.activateFromPointer()
            }
            onCanceled: cell.pointerHeld = false
        }
        HoverHandler {
            id: titleHover
            onHoveredChanged: cell.syncHoverLatch()
        }
        ToolTip.visible: titleHover.hovered && titleLabel.truncated
        ToolTip.text: cell.accessibleName
        ToolTip.delay: 400
    }

    Accessible.role: Accessible.Button
    Accessible.name: cell.accessibleName
    Accessible.onPressAction: cell.activateFromPointer()

    MouseArea {
        id: pointer
        parent: card
        anchors.fill: parent
        hoverEnabled: true
        acceptedButtons: Qt.LeftButton | Qt.MiddleButton | Qt.RightButton
        onPressed: function(mouse) {
            cell.pointerHeld = true
            cell.dragMoved = false
            cell.dragOrigin = cell.verticalBar ? mouse.y : mouse.x
            cell.forceActiveFocus()
        }
        onPositionChanged: function(mouse) {
            if (!pressed || !(mouse.buttons & Qt.LeftButton))
                return
            var threshold = Qt.styleHints.startDragDistance || 10
            var delta = cell.verticalBar ? Math.abs(mouse.y - cell.dragOrigin) : Math.abs(mouse.x - cell.dragOrigin)
            if (!cell.dragMoved && delta < threshold)
                return
            cell.dragMoved = true
            if (cell.bar.beginDrag && !cell.bar.dragCell)
                cell.bar.beginDrag(cell)
            // mouse is local to the card face. Mapping from the cell would ignore
            // the isometric transform and title offset, so reorder would miss.
            var global = pointer.mapToItem(null, mouse.x, mouse.y)
            if (cell.bar.updateDrag)
                cell.bar.updateDrag(cell, cell.verticalBar ? global.y : global.x)
        }
        onReleased: function(mouse) {
            cell.pointerHeld = false
            if (cell.dragMoved && cell.bar.dragCell === cell && cell.bar.endDrag) {
                cell.bar.endDrag(cell, false)
                return
            }
            if (cell.dragMoved) {
                cell.dragMoved = false
                return
            }
            // Release still belongs to this card even if hover lift moved the face.
            cell.forceActiveFocus()
            if (mouse.button === Qt.MiddleButton) cell.handle.close()
            else if (mouse.button === Qt.RightButton) cell.openMenu(mouse.x)
            else cell.activateFromPointer()
        }
        onCanceled: cell.pointerHeld = false
    }

    WindowControl {
        id: menuButton
        visible: cell.controlsShown && cell.roomForMenu
        width: cell.controlSize
        height: cell.controlSize
        x: cell.isometricCard ? cell.facePoint(3, card.height - height - 3).x : 3
        y: cell.isometricCard ? cell.facePoint(3, card.height - height - 3).y : cell.height - height - 3
        icon: "application-menu"
        label: "Window menu"
        z: 8
        onActivated: cell.openMenu()
    }

    WindowControl {
        id: closeButton
        visible: cell.controlsShown && cell.roomForClose
        width: cell.controlSize
        height: cell.controlSize
        x: cell.isometricCard ? cell.facePoint(card.width - width - 3, 3).x : cell.width - width - 3
        y: cell.isometricCard ? cell.facePoint(card.width - width - 3, 3).y : 3
        icon: "dialog-close"
        label: "Close window"
        z: 8
        onActivated: cell.handle.close()
    }

    WindowControl {
        id: newButton
        visible: cell.controlsShown && cell.roomForNew
        width: cell.controlSize
        height: cell.controlSize
        x: cell.isometricCard ? cell.facePoint(card.width - width - 3, card.height - height - 3).x : cell.width - width - 3
        y: cell.isometricCard ? cell.facePoint(card.width - width - 3, card.height - height - 3).y : cell.height - height - 3
        icon: "list-add"
        label: "New window"
        z: 8
        onActivated: cell.handle.newInstance()
    }

    WindowControl {
        id: moreButton
        visible: cell.roomForMore
        width: cell.controlSize
        height: cell.controlSize
        x: cell.isometricCard ? cell.facePoint(3, card.height - height - 3).x : 3
        y: cell.isometricCard ? cell.facePoint(3, card.height - height - 3).y : cell.height - height - 3
        icon: "application-menu"
        label: "Window actions"
        z: 8
        onActivated: cell.openMenu()
    }

    onActiveFocusChanged: {
        if (cell.bar.noteFocus) cell.bar.noteFocus(cell, activeFocus)
        if (activeFocus) cell.bar.reveal(cell)
    }
    activeFocusOnTab: true
    Keys.onPressed: function(event) {
        if (event.key === Qt.Key_Return || event.key === Qt.Key_Enter || event.key === Qt.Key_Space) {
            cell.activateFromPointer()
            event.accepted = true
        } else if (event.key === Qt.Key_Menu || (event.key === Qt.Key_F10 && event.modifiers & Qt.ShiftModifier)) {
            cell.openMenu()
            event.accepted = true
        } else if ((event.key === Qt.Key_Left || event.key === Qt.Key_Right) && (event.modifiers & Qt.ControlModifier)) {
            if (cell.bar.nudgeCell)
                cell.bar.nudgeCell(cell, event.key === Qt.Key_Right ? 1 : -1)
            event.accepted = true
        } else if (event.key === Qt.Key_Left || event.key === Qt.Key_Right) {
            cell.bar.moveFocus(cell, event.key === Qt.Key_Right ? 1 : -1)
            event.accepted = true
        } else if (event.key === Qt.Key_Escape) {
            if (cell.bar.cancelDrag) cell.bar.cancelDrag()
            if (cell.bar.expandedStack && cell.bar.collapseStack)
                cell.bar.collapseStack()
            event.accepted = true
        }
    }

    Rectangle {
        anchors.fill: parent
        radius: parent.radius
        color: "transparent"
        border.width: cell.activeFocus ? 2 : 0
        border.color: Theme.focusRing
        visible: cell.activeFocus && !cell.isometricCard
    }

    component Choice: MenuItem {
        required property string choice
        required property var target
        checkable: true
        checked: target.choice === choice
        onTriggered: {
            cell.setPreviewChoice(choice)
            checked = Qt.binding(function() { return target.choice === choice })
        }
    }

    component Representation: MenuItem {
        required property string value
        checkable: true
        checked: cell.representation === value
        onTriggered: {
            cell.setRepresentation(value || text.toLowerCase())
            checked = Qt.binding(function() { return cell.representation === value })
        }
    }

    // The menu is created on first use.
    property Menu menu: null
    Component {
        id: menuComponent
        ThemeMenu {
            parent: cell.bar.menuHost || cell
            popupType: Popup.Item
            margins: 8
            focus: true
            closePolicy: Popup.CloseOnEscape | Popup.CloseOnPressOutside
            title: cell.handle.title
            id: popup
            // The KDE style settles the menu height after opening.
            property real anchorX: 0
            property real anchorY: 0
            property bool scrollable: false
            width: cell.bar.menuHost && cell.bar.menuHost.width > 0 ? Math.min(implicitWidth, cell.bar.menuHost.width - 16) : implicitWidth
            function fitHeight() {
                var host = cell.bar.menuHost || cell
                var limit = cell.bar.menuLimit > 0 ? cell.bar.menuLimit : Math.max(1, host.height - 16)
                var nextScrollable = implicitHeight > limit
                var nextHeight = nextScrollable ? limit : implicitHeight
                if (scrollable !== nextScrollable) scrollable = nextScrollable
                if (Math.abs(height - nextHeight) > 0.5) height = nextHeight
                if (visible)
                    popup.place()
            }
            function place() {
                var host = cell.bar.menuHost || cell
                if (!cell.bar.placement || host.width <= 0 || host.height <= 0)
                    return
                var placed = cell.bar.placement.place(popup.anchorX, popup.anchorY, popup.width, popup.height,
                                                      host.width, host.height, 8, true,
                                                      Qt.application.layoutDirection === Qt.RightToLeft)
                popup.x = placed.x
                popup.y = placed.y
                if (placed.scroll && Math.abs(popup.height - placed.height) > 0.5)
                    popup.height = placed.height
                cell.bar.menuHeight = implicitHeight
            }
            onImplicitHeightChanged: fitHeight()
            onHeightChanged: if (visible) place()
            onOpened: fitHeight()
            Component.onCompleted: fitHeight()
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
            onAboutToShow: {
                cell.syncNewWindowItem()
                cell.syncRepresentationItems()
                cell.bar.menuOpen = true
                fitHeight()
            }
            Connections {
                target: cell.bar
                function onMenuLimitChanged() { popup.fitHeight() }
            }
            Connections {
                target: cell.Window.window
                function onHeightChanged() { if (popup.visible) popup.place() }
                function onWidthChanged() { if (popup.visible) popup.place() }
            }
            onClosed: cell.bar.menuOpen = false
            MenuItem {
                id: openItem
                text: cell.handle.minimized || !cell.handle.active ? "Open" : "Minimize"
                onTriggered: cell.toggle()
            }
            MenuItem {
                text: "Close"
                onTriggered: cell.handle.close()
            }
            MenuSeparator {}
            MenuItem {
                text: "Move left"
                onTriggered: if (cell.bar.nudgeCell) cell.bar.nudgeCell(cell, -1)
            }
            MenuItem {
                text: "Move right"
                onTriggered: if (cell.bar.nudgeCell) cell.bar.nudgeCell(cell, 1)
            }
            MenuItem {
                text: cell.stackId ? "Remove from stack" : "Stack with next"
                onTriggered: if (cell.bar.stackAction) cell.bar.stackAction(cell)
            }
            MenuItem {
                text: "Ungroup stack"
                visible: cell.stackId !== ""
                onTriggered: if (cell.bar.ungroupStack) cell.bar.ungroupStack(cell.stackId)
            }
            MenuSeparator {}
            Choice { text: "Default"; choice: "default"; target: presentation }
            Choice { text: "Scale"; choice: "scale"; target: presentation }
            Choice { text: "Reflow"; choice: "reflow"; target: presentation }
        }
    }

    function ensureMenu() {
        if (!menu) menu = menuComponent.createObject(cell, {})
        syncNewWindowItem()
        syncRepresentationItems()
        return menu
    }

    function syncNewWindowItem() {
        if (!menu) return
        if (cell.handle.canLaunchNewInstance && !newWindowItem) {
            newWindowItem = newWindowComponent.createObject(cell, {})
            menu.insertItem(1, newWindowItem)
        }
        if (!cell.handle.canLaunchNewInstance && newWindowItem) {
            menu.removeItem(newWindowItem)
            newWindowItem.destroy()
            newWindowItem = null
        }
    }

    function listedMenuItem(item) {
        if (!item || item.text === undefined || item.text === "") return false
        if (item.text === "New Window") return cell.handle.canLaunchNewInstance
        if (item.text === "Preview" || item.text === "Icon" || item.text === "Hidden")
            return cell.applicationId !== ""
        if (item.text === "Ungroup stack" || item.text === "Remove from stack")
            return cell.stackId !== ""
        if (item.text === "Stack with next")
            return cell.stackId === ""
        return true
    }

    property var representationItems: []
    property MenuSeparator representationSeparator: null
    Component {
        id: representationComponent
        Representation {}
    }
    Component {
        id: representationSeparatorComponent
        MenuSeparator {}
    }

    function syncRepresentationItems() {
        if (!menu) return
        if (cell.applicationId !== "" && representationItems.length === 0) {
            var labels = [["Preview", "preview"], ["Icon", "icon"], ["Hidden", "hidden"]]
            var at = 0
            for (var i = 0; i < menu.count; i++)
                if (menu.itemAt(i).text === "Default") { at = i; break }
            for (var j = 0; j < labels.length; j++) {
                var item = representationComponent.createObject(cell, { text: labels[j][0], value: labels[j][1] })
                menu.insertItem(at + j, item)
                representationItems.push(item)
            }
            representationSeparator = representationSeparatorComponent.createObject(cell, {})
            menu.insertItem(at + labels.length, representationSeparator)
        }
        if (cell.applicationId === "" && representationItems.length) {
            for (var k = 0; k < representationItems.length; k++) {
                menu.removeItem(representationItems[k])
                representationItems[k].destroy()
            }
            representationItems = []
            if (representationSeparator) {
                menu.removeItem(representationSeparator)
                representationSeparator.destroy()
                representationSeparator = null
            }
        }
    }

    function menuState() {
        var m = ensureMenu()
        var items = []
        for (var i = 0; i < m.count; i++) {
            var item = m.itemAt(i)
            if (!listedMenuItem(item)) continue
            items.push({ text: item.text, checked: !!item.checked })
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
            if (!listedMenuItem(item)) continue
            var p = item.mapToItem(null, 0, 0)
            items.push([p.x, p.y, item.width, item.height])
        }
        var current = -1
        var visible = 0
        for (var j = 0; j < m.count; j++) {
            var entry = m.itemAt(j)
            if (!listedMenuItem(entry)) continue
            if (j === m.currentIndex) current = visible
            visible++
        }
        // Layer-shell windows report x/y as 0. Convert the window-local menu
        // rectangle to output coordinates from the current output and surface size.
        var originX = w ? (Math.abs(w.width - cell.Screen.width) < 1.5 ? 0 : Math.max(0, (cell.Screen.width - w.width) / 2)) : 0
        var originY = w ? Math.max(0, cell.Screen.height - w.height) : 0
        return { open: m.visible, rect: [at.x, at.y, m.width, m.height], window: w ? [w.width, w.height] : [],
                 screen: [originX + at.x, originY + at.y, m.width, m.height],
                 output: [cell.Screen.width, cell.Screen.height],
                 items: items, current: current, offset: m.contentItem.contentY,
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

    property MenuItem newWindowItem: null
    Component {
        id: newWindowComponent
        MenuItem {
            text: "New Window"
            onTriggered: cell.handle.newInstance()
        }
    }

    function openMenu(x) {
        if (cell.bar.expandedStack && cell.bar.collapseStack)
            cell.bar.collapseStack()
        var m = ensureMenu()
        cell.bar.menuOpen = true
        var host = cell.bar.menuHost || cell
        var invoke = x === undefined ? width / 2 : x
        var at = cell.mapToItem(host, invoke, 0)
        m.anchorX = at.x
        m.anchorY = at.y
        cell.bar.menuHeight = m.implicitHeight
        m.fitHeight()
        m.popup(host, m.anchorX, m.anchorY)
        m.place()
        Qt.callLater(function() {
            if (!m)
                return
            var laterHost = cell.bar.menuHost || cell
            var later = cell.mapToItem(laterHost, invoke, 0)
            m.anchorX = later.x
            m.anchorY = later.y
            m.fitHeight()
            m.place()
        })
    }
    function closeMenu() { if (menu) menu.close() }

    // TasksModel publishes the delegate item's own bounds, so this item
    // covers exactly the drawn preview.
    Item {
        id: landing
        x: view.x + view.drawnRect.x
        y: view.y + view.drawnRect.y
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
    onCardWidthChanged: {
        if (bar && bar.relayout) bar.relayout()
        else if (bar) bar.publishLater()
    }
    onWidthChanged: if (bar) bar.publishLater()
    Connections {
        target: view
        function onDrawnRectChanged() { cell.bar.publishLater() }
    }
    Connections {
        target: presentation
        function onPublishesChanged() { cell.bar.publishLater() }
    }

    Component.onCompleted: {
        presentation.observe()
        applyStoredPreview()
        beginArrival()
        bar.publishLater()
    }
    Connections {
        target: cell.config
        function onChanged() {
            cell.configRevision++
            cell.applyStoredPreview()
        }
    }
    Connections {
        target: cell.handle
        function onActiveChanged() {
            if (cell.bar && cell.bar.noteActivation)
                cell.bar.noteActivation()
        }
        function onIdChanged() {
            if (cell.bar && cell.bar.syncOrganisation)
                cell.bar.syncOrganisation()
        }
    }
    Component.onDestruction: {
        if (menu && menu.visible) bar.menuOpen = false
        capture.close()
    }
}
