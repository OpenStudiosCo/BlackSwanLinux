import QtQuick
import QtQuick.Window

// Real application window used to observe how a desktop renders its clients.
// Use probe.sh to launch it. Each event is one JSON line.
// Wayland clients cannot reliably observe minimization, so minimizeRequested records the request.
Window {
    id: probe
    width: 480
    height: 320
    x: 40 + (probeId % 5) * 30
    y: 40 + (probeId % 5) * 24
    visible: true
    title: "BlackSwanProbe " + probeId

    property int probeId: 0
    property bool animate: true
    property real minimizeAfter: 0
    property real quitAfter: 0
    property real pulse: 0
    property int pulsePhase: 0
    property real resizeAfter: 0
    property real resizeWidth: 0
    property real resizeHeight: 0
    property bool ready: false
    property bool secondAnimated: false
    property int secondFrames: 0
    property bool minimizeRequested: false
    property int frames: 0
    property int phase: 0
    property double started: Date.now()
    property double lastSample: Date.now()
    property string visibilityName: {
        switch (visibility) {
        case Window.Hidden: return "hidden"
        case Window.AutomaticVisibility: return "automatic"
        case Window.Windowed: return "windowed"
        case Window.Minimized: return "minimized"
        case Window.Maximized: return "maximized"
        case Window.FullScreen: return "fullscreen"
        }
        return "unknown"
    }

    function emit(event, fields) {
        var record = fields || ({})
        if (!ready) return
        record.event = event
        record.id = probeId
        record.t = (Date.now() - started) / 1000
        record.wall = Date.now() / 1000
        record.visibility = visibilityName
        record.active = active
        record.minimizeRequested = minimizeRequested
        console.log(JSON.stringify(record))
    }

    Component.onCompleted: {
        var args = Qt.application.arguments
        for (var i = 0; i < args.length; i++) {
            switch (args[i]) {
            case "--id": probeId = parseInt(args[++i]); break
            case "--static": animate = false; break
            case "--maximize": showMaximized(); break
            case "--minimize-after": minimizeAfter = parseFloat(args[++i]); break
            case "--quit-after": quitAfter = parseFloat(args[++i]); break
            case "--pulse": pulse = parseFloat(args[++i]); animate = false; break
            case "--second": second.visible = true; break
            case "--second-animated": second.visible = true; secondAnimated = true; break
            case "--resize-after":
                resizeAfter = parseFloat(args[++i])
                var size = args[++i].split("x")
                resizeWidth = parseInt(size[0]); resizeHeight = parseInt(size[1])
                break
            }
        }
        ready = true
        emit("ready", { windowSystem: Qt.platform.pluginName, graphicsApi: ["Unknown", "Software", "OpenVG", "OpenGL", "Direct3D11", "Vulkan", "Metal", "Null", "Direct3D12"][canvas.GraphicsInfo.api], animated: animate })
    }

    onFrameSwapped: frames++
    onActiveChanged: emit("focus")
    onVisibilityChanged: emit("visibility")

    Timer {
        interval: 16
        repeat: true
        running: probe.animate
        onTriggered: probe.phase++
    }

    Rectangle {
        id: canvas
        anchors.fill: parent
        color: probe.pulse > 0 ? (probe.pulsePhase ? "#f0f0f0" : "#101010")
             : Qt.hsva(((probe.probeId * 0.13) + (probe.phase % 120) / 120) % 1.0, 0.8, 0.9, 1.0)

        Rectangle {
            visible: probe.pulse <= 0
            width: 48
            height: 48
            y: parent.height - height - 12
            x: (probe.phase * 4) % Math.max(1, parent.width - width)
            color: "white"
        }

        Text {
            visible: probe.pulse <= 0
            anchors.centerIn: parent
            text: probe.probeId + ":" + probe.phase
            font.pixelSize: 56
            color: "black"
        }
    }

    // Latency source: toggles between two flat colours and logs each change.
    Timer {
        interval: Math.max(1, probe.pulse)
        repeat: true
        running: probe.pulse > 0
        onTriggered: {
            probe.pulsePhase = 1 - probe.pulsePhase
            probe.emit("pulse", { level: probe.pulsePhase })
        }
    }

    Timer {
        interval: Math.max(1, probe.resizeAfter * 1000)
        running: probe.resizeAfter > 0
        onTriggered: {
            probe.width = probe.resizeWidth
            probe.height = probe.resizeHeight
            probe.emit("resize", { width: probe.width, height: probe.height })
        }
    }

    // A second top-level window owned by the same application process.
    Window {
        id: second
        transientParent: null
        width: 360
        height: 240
        visible: false
        title: "BlackSwanProbe " + probe.probeId + "b"
        color: probe.secondAnimated ? Qt.hsva(((probe.phase % 90) / 90), 0.7, 0.8, 1.0) : "#3060a0"
        onFrameSwapped: probe.secondFrames++
        Text { anchors.centerIn: parent; text: second.title; color: "white"; font.pixelSize: 24 }
    }

    Timer {
        interval: 1000
        repeat: true
        running: true
        onTriggered: {
            var now = Date.now()
            var fields = { fps: Math.round(probe.frames * 10000 / (now - probe.lastSample)) / 10, phase: probe.phase }
            if (probe.secondAnimated) {
                fields.second_fps = Math.round(probe.secondFrames * 10000 / (now - probe.lastSample)) / 10
                probe.secondFrames = 0
            }
            probe.emit("frames", fields)
            probe.frames = 0
            probe.lastSample = now
        }
    }

    Timer {
        interval: Math.max(1, probe.minimizeAfter * 1000)
        running: probe.minimizeAfter > 0
        onTriggered: {
            probe.minimizeRequested = true
            probe.emit("request_minimize")
            probe.showMinimized()
        }
    }

    Timer {
        interval: Math.max(1, probe.quitAfter * 1000)
        running: probe.quitAfter > 0
        onTriggered: Qt.quit()
    }
}
