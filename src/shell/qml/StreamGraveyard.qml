import QtQuick

// Holds retired capture streams briefly so PipeWire nodes are released in
// small batches. Destroying dozens of DMA-BUF streams in one frame has
// aborted the nested PipeWire daemon.
Item {
    id: yard

    property var pending: []
    readonly property int batch: 1

    function retire(item) {
        if (!item)
            return
        item.retiring = true
        item.visible = false
        item.parent = yard
        pending.push(item)
        if (!pump.running)
            pump.start()
    }

    function drain() {
        var n = 0
        while (pending.length && n < batch) {
            var item = pending.shift()
            if (item)
                item.destroy()
            n++
        }
        if (pending.length)
            pump.restart()
    }

    Timer {
        id: pump
        interval: 80
        onTriggered: yard.drain()
    }

    Component.onDestruction: {
        pump.stop()
        while (pending.length) {
            var item = pending.shift()
            if (item)
                item.destroy()
        }
    }
}
