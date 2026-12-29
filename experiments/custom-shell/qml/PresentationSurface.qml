import QtQuick
import BlackSwan.Capture 1.0

// Transform container for one captured representation.
//
// Placement is expressed as scene-graph transforms. Rotation or a matrix can
// be appended to `transform` for later spatial presentation.
Item {
    id: surface

    required property PreviewCapture capture
    property real offsetX: 0
    property real offsetY: 0
    property real zoom: 1
    property real contentOpacity: 1

    readonly property alias view: view

    transform: [
        Scale {
            origin.x: surface.width / 2
            origin.y: surface.height / 2
            xScale: surface.zoom
            yScale: surface.zoom
        },
        Translate {
            x: surface.offsetX
            y: surface.offsetY
        }
    ]

    CaptureView {
        id: view
        anchors.fill: parent
        capture: surface.capture
        opacity: surface.contentOpacity
    }
}
