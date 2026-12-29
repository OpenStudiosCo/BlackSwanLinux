import QtQuick
import org.kde.kwin as KWinCore

// Compositor-side adapter for the shared TaskBar, loaded inside KWin.
QtObject {
    id: adapter

    readonly property KWinCore.WindowFilterModel model: KWinCore.WindowFilterModel {
        windowModel: KWinCore.WindowModel {}
        windowType: KWinCore.WindowFilterModel.Normal
        minimizedWindows: true
    }

    readonly property var windows: model
    readonly property Component windowHandle: Component { NativeWindow {} }
    readonly property Component preview: Component { NativePreview {} }

    function desktopNumber(desktops) {
        if (!desktops || !desktops.length) return 0
        var all = KWinCore.Workspace.desktops
        if (!desktops[0]) return 0
        for (var i = 0; i < all.length; i++)
            if (all[i].id === desktops[0].id) return i
        return 0
    }

    readonly property int currentDesktop: desktopNumber([KWinCore.Workspace.currentDesktop])
}
