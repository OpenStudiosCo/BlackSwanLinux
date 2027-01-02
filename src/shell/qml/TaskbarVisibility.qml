import QtQuick

// Retracted, deploying, deployed and retracting states for the taskbar housing.
// One controller owns deployment so chrome, blades and capture stay in step.
Item {
    id: visibility
    width: 0
    height: 0
    visible: false

    property var shell: null
    property string mode: "retractable"
    property string state: "deployed"
    property real progress: 1
    property bool pointerHold: false
    property bool hoverArmed: false
    readonly property bool retractable: mode === "retractable"
    readonly property bool deployed: !retractable || progress > 0.98
    readonly property bool retracted: retractable && progress < 0.02 && state === "retracted"
    readonly property int deployMs: {
        if (!shell || !shell.look)
            return 0
        if (!shell.look.animations || shell.look.effects === "off")
            return 0
        return shell.look.cinematic ? 220 : 180
    }

    function holds() {
        if (!shell)
            return true
        if (shell.managerOpen || shell.quickOpen || shell.configOpen || shell.taskbarMenuOpen)
            return true
        if (shell.trayMenu && shell.trayMenu.visible)
            return true
        if (shell.overlayMenu && shell.overlayMenu.visible)
            return true
        if (shell.bar && (shell.bar.expandedStack !== "" || shell.bar.dragCell || shell.bar.menuOpen))
            return true
        if (pointerHold)
            return true
        if (shell.bar && (shell.bar.hoverCell || shell.bar.focusCell))
            return true
        if (shell.anyCellPointerHeld && shell.anyCellPointerHeld())
            return true
        return false
    }

    function fullscreenCovered() {
        if (!shell || !shell.bar || !shell.bar.snapshot)
            return false
        var windows = shell.bar.snapshot()
        for (var i = 0; i < windows.length; i++) {
            if (windows[i].fullscreen && windows[i].active && !windows[i].minimized)
                return true
        }
        return false
    }

    function applyMode() {
        if (!retractable) {
            state = "deployed"
            progress = 1
            retractTimer.stop()
            hoverTimer.stop()
            return
        }
        if (fullscreenCovered()) {
            state = "retracted"
            progress = 0
            return
        }
        if (progress < 0.02)
            state = "retracted"
        else if (progress > 0.98)
            state = "deployed"
    }

    function deploy(immediate) {
        hoverTimer.stop()
        retractTimer.stop()
        if (fullscreenCovered() && retractable)
            return
        if (!retractable) {
            state = "deployed"
            progress = 1
            return
        }
        if (progress >= 0.999) {
            state = "deployed"
            return
        }
        state = "deploying"
        if (immediate || deployMs <= 0)
            progress = 1
        else
            deployAnim.restart()
    }

    function retract() {
        hoverTimer.stop()
        if (!retractable || holds() || pointerHold)
            return
        if (progress <= 0.001) {
            state = "retracted"
            return
        }
        state = "retracting"
        if (deployMs <= 0)
            progress = 0
        else
            retractAnim.restart()
    }

    function releaseHold() {
        if (!retractable || pointerHold || holds())
            return
        retractTimer.restart()
    }

    function notePointer(inside) {
        pointerHold = inside
        if (!retractable)
            return
        if (inside) {
            retractTimer.stop()
            if (progress < 0.98)
                hoverTimer.restart()
            else
                deploy(true)
        } else if (!holds()) {
            hoverTimer.stop()
            retractTimer.restart()
        }
    }

    function noteClick() {
        deploy(true)
    }

    onProgressChanged: {
        if (progress >= 0.999)
            state = "deployed"
        else if (progress <= 0.001)
            state = "retracted"
        if (retractable && state === "retracting" && (pointerHold || holds()))
            deploy(false)
        if (shell && shell.maskSyncRestart)
            shell.maskSyncRestart()
        if (shell && shell.syncHousingPointer)
            shell.syncHousingPointer()
    }

    NumberAnimation {
        id: deployAnim
        target: visibility
        property: "progress"
        to: 1
        duration: visibility.deployMs
        easing.type: Easing.OutCubic
    }

    NumberAnimation {
        id: retractAnim
        target: visibility
        property: "progress"
        to: 0
        duration: visibility.deployMs
        easing.type: Easing.InCubic
    }

    Timer {
        id: hoverTimer
        interval: 70
        onTriggered: visibility.deploy(false)
    }

    Timer {
        id: retractTimer
        interval: 320
        onTriggered: visibility.retract()
    }
}
