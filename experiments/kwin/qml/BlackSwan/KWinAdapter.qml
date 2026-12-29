import QtQuick
import org.kde.taskmanager as TaskManager

// Compositor adapter for KWin.
//
// Contract used by TaskBar:
//   windows         an item model; each row is one application window
//   windowHandle    a Component producing a handle for one row, exposing the
//                   neutral properties and methods of KWinWindow
//   preview         a Component with properties handle and suspended, exposing
//                   ready, sourceSize and drawnRect
QtObject {
    id: adapter

    readonly property TaskManager.TasksModel tasks: TaskManager.TasksModel {
        filterByVirtualDesktop: false
        filterByScreen: false
        filterByActivity: false
        filterHidden: false
        filterMinimized: false
        groupMode: TaskManager.TasksModel.GroupDisabled
        sortMode: TaskManager.TasksModel.SortManual
        launcherList: []
    }

    readonly property TaskManager.VirtualDesktopInfo desktops: TaskManager.VirtualDesktopInfo {}

    readonly property var windows: tasks
    readonly property Component windowHandle: Component { KWinWindow {} }
    readonly property Component preview: Component { KWinPreview {} }

    function desktopNumber(ids) {
        if (!ids || !ids.length) return 0
        for (var i = 0; i < desktops.desktopIds.length; i++)
            if (String(desktops.desktopIds[i]) === String(ids[0])) return i
        return 0
    }

    readonly property int currentDesktop: desktopNumber([desktops.currentDesktop])
}
