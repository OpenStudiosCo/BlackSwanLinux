import QtQuick

// Shared visual treatment for compact, full-width and island taskbar surfaces.
Item {
    id: surface

    property var look: null
    property color fill: look ? look.chrome : "#202427"
    property color stroke: look ? look.edge : "#5a5a64"
    property real strokeWidth: look ? look.border : 1
    property real radius: look ? look.chromeRadius : 6
    default property alias content: inner.data

    Rectangle {
        anchors.fill: parent
        visible: !(surface.look && surface.look.swan)
        radius: surface.look && surface.look.treatment === "classic" ? 0 : surface.radius
        color: surface.fill
        border.width: surface.strokeWidth
        border.color: surface.look ? surface.look.line : "#2c2c32"
    }

    SwanSurface {
        anchors.fill: parent
        visible: !!(surface.look && surface.look.swan)
        silhouette: true
        fill: surface.fill
        stroke: surface.stroke
        strokeWidth: surface.strokeWidth
    }

    Item {
        id: inner
        anchors.fill: parent
    }
}
