import QtQuick
import org.kde.layershell 1.0 as LayerShell
import BlackSwan 1.0
import BlackSwanApplet 1.0

// Standalone taskbar drawn on one layer-shell surface.
Window {
    id: shell

    property string testHarness: ""

    visible: true
    flags: Qt.FramelessWindowHint
    color: "transparent"
    width: Screen.width - 24
    height: 136
    title: "BlackSwan Taskbar"

    LayerShell.Window.layer: LayerShell.Window.LayerTop
    LayerShell.Window.anchors: LayerShell.Window.AnchorBottom
    LayerShell.Window.exclusionZone: shell.height
    LayerShell.Window.keyboardInteractivity: LayerShell.Window.KeyboardInteractivityNone
    LayerShell.Window.scope: "dock"
    LayerShell.Window.activateOnShow: false

    Window {
        transientParent: null
        visible: true
        flags: Qt.FramelessWindowHint
        color: "#26303a"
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

    Rectangle {
        anchors.horizontalCenter: parent.horizontalCenter
        width: Math.min(shell.width, bar.implicitWidth + 8)
        height: 124
        radius: 6
        color: "#121214"
        visible: bar.cells.length > 0
    }

    TaskBar {
        id: bar
        anchors.horizontalCenter: parent.horizontalCenter
        y: 4
        width: parent.width - 8
        adapter: KWinAdapter {}
        testHarness: shell.testHarness
    }
}
