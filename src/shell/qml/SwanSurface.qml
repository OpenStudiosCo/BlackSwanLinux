import QtQuick
import QtQuick.Shapes

// Shared shell surface. Swan uses the Cygnet raised-right-corner silhouette.
Item {
    id: surface

    property color fill: "transparent"
    property color stroke: "transparent"
    property real strokeWidth: 1
    property real radius: 6
    property real radiusTopLeft: radius
    property real radiusTopRight: radius
    property real radiusBottomRight: radius
    property real radiusBottomLeft: radius
    property bool silhouette: false

    readonly property real tl: silhouette ? 5 : radiusTopLeft
    readonly property real tr: silhouette ? 18 : radiusTopRight
    readonly property real br: silhouette ? 5 : radiusBottomRight
    readonly property real bl: silhouette ? 5 : radiusBottomLeft

    Shape {
        anchors.fill: parent
        antialiasing: true
        preferredRendererType: Shape.CurveRenderer
        ShapePath {
            fillColor: surface.fill
            strokeColor: surface.stroke
            strokeWidth: surface.strokeWidth
            joinStyle: ShapePath.RoundJoin
            capStyle: ShapePath.RoundCap
            startX: surface.tl
            startY: surface.strokeWidth / 2
            PathLine { x: Math.max(surface.tl, surface.width - surface.tr); y: surface.strokeWidth / 2 }
            PathArc {
                x: surface.width - surface.strokeWidth / 2
                y: surface.tr
                radiusX: Math.max(0.5, surface.tr - surface.strokeWidth / 2)
                radiusY: Math.max(0.5, surface.tr - surface.strokeWidth / 2)
            }
            PathLine { x: surface.width - surface.strokeWidth / 2; y: Math.max(surface.tr, surface.height - surface.br) }
            PathArc {
                x: surface.width - surface.br
                y: surface.height - surface.strokeWidth / 2
                radiusX: Math.max(0.5, surface.br - surface.strokeWidth / 2)
                radiusY: Math.max(0.5, surface.br - surface.strokeWidth / 2)
            }
            PathLine { x: surface.bl; y: surface.height - surface.strokeWidth / 2 }
            PathArc {
                x: surface.strokeWidth / 2
                y: surface.height - surface.bl
                radiusX: Math.max(0.5, surface.bl - surface.strokeWidth / 2)
                radiusY: Math.max(0.5, surface.bl - surface.strokeWidth / 2)
            }
            PathLine { x: surface.strokeWidth / 2; y: surface.tl }
            PathArc {
                x: surface.tl
                y: surface.strokeWidth / 2
                radiusX: Math.max(0.5, surface.tl - surface.strokeWidth / 2)
                radiusY: Math.max(0.5, surface.tl - surface.strokeWidth / 2)
            }
        }
    }
}
