import QtQuick
import QtQuick.Window
import QtMultimedia

// Loops a video file in a plain Qt Multimedia window.
Window {
    width: 480
    height: 270
    visible: true
    title: "BlackSwanVideo"
    color: "black"

    MediaPlayer {
        id: player
        videoOutput: output
        loops: MediaPlayer.Infinite
        onErrorOccurred: function(error, message) { console.log("video error: " + message) }
        Component.onCompleted: {
            source = Qt.application.arguments[Qt.application.arguments.length - 1]
            play()
        }
    }

    VideoOutput {
        id: output
        anchors.fill: parent
    }
}
