import QtQuick
import BlackSwan.Config 1.0
import BlackSwan.Services 1.0
import "../../platform/kde/theme"

// Static desktop background. The image is decoded to the output size and is
// not redrawn continuously.
Item {
    id: view

    property var library: null
    readonly property string requested: DesktopConfig.wallpaperImage
    readonly property string resolved: {
        DesktopConfig.wallpaperImage
        if (!library) return ""
        if (requested === "none") return ""
        if (requested) return library.resolve(requested)
        return library.defaultImage()
    }
    readonly property bool missing: requested !== "" && requested !== "none" && resolved === ""
    readonly property string mode: DesktopConfig.wallpaperMode
    readonly property int fillMode: view.mode === "fit" ? Image.PreserveAspectFit
                                   : view.mode === "stretch" ? Image.Stretch
                                   : view.mode === "center" ? Image.Pad
                                   : view.mode === "tile" ? Image.Tile
                                   : Image.PreserveAspectCrop
    readonly property int decodeWidth: view.width > 1 ? Math.ceil(view.width * Screen.devicePixelRatio) : 1
    readonly property int decodeHeight: view.height > 1 ? Math.ceil(view.height * Screen.devicePixelRatio) : 1
    property string shown: ""
    property string previous: ""

    onResolvedChanged: {
        if (shown === resolved)
            return
        previous = shown
        shown = resolved
        if (DesktopConfig.animations && previous !== "" && shown !== "") {
            front.opacity = 0
            fade.start()
        } else {
            front.opacity = 1
            back.opacity = 0
        }
    }
    Component.onCompleted: shown = resolved

    NumberAnimation {
        id: fade
        target: front
        property: "opacity"
        from: 0
        to: 1
        duration: DesktopConfig.animations ? 180 : 0
        onStopped: back.opacity = 0
    }

    Image {
        id: back
        anchors.fill: parent
        visible: previous !== "" && opacity > 0
        source: previous === "" ? "" : "file://" + previous
        asynchronous: true
        cache: true
        fillMode: view.fillMode
        sourceSize.width: view.decodeWidth
        sourceSize.height: view.decodeHeight
        horizontalAlignment: Image.AlignHCenter
        verticalAlignment: Image.AlignVCenter
        mipmap: true
    }

    Image {
        id: front
        anchors.fill: parent
        visible: view.shown !== ""
        source: view.shown === "" ? "" : "file://" + view.shown
        asynchronous: true
        cache: true
        fillMode: view.fillMode
        sourceSize.width: view.decodeWidth
        sourceSize.height: view.decodeHeight
        horizontalAlignment: Image.AlignHCenter
        verticalAlignment: Image.AlignVCenter
        mipmap: true
    }

    Text {
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.bottom: parent.bottom
        anchors.bottomMargin: 152
        visible: view.missing
        text: "Wallpaper file is missing"
        color: Theme.textMuted
        font.pixelSize: 13
    }
}
