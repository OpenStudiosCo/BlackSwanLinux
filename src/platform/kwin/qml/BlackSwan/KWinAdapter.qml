import QtQuick
import org.kde.taskmanager as TaskManager
import BlackSwan.Services 1.0
import "."

// Compositor adapter for KWin.
//
// Contract used by the desktop:
//   windows         an item model; each row is one application window
//   windowHandle    a Component producing a handle for one row, exposing the
//                   neutral properties and methods of KWinWindow
//   currentDesktop  the number of the current workspace
//   preview         a Component with properties handle and suspended, exposing
//                   ready, sourceSize and drawnRect (M3 shell only)
//
// The handle exposes id, title, appId, appName, icon, hasIcon, pid, active,
// minimized, maximized, fullscreen, isWindow, capturable, geometry,
// screenGeometry, workspace, onAllWorkspaces and canLaunchNewInstance, and the
// methods activate, minimize, restore, toggleMaximized, close, newInstance,
// sendTo, canSend, toggleCaptureExclusion and publishPreviewGeometry.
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
    readonly property ApplicationCatalogue catalogue: ApplicationCatalogue {}
    readonly property ApplicationLauncher launcher: ApplicationLauncher { catalogue: adapter.catalogue }

    function canOpenNewWindow(appId) { return launcher.canOpenNewWindow(appId) }
    function openNewWindow(appId) { return launcher.openNewWindow(appId) }

    readonly property var windows: tasks
    readonly property Component windowHandle: Component { KWinWindow {} }
    readonly property Component preview: Component { KWinPreview {} }
    readonly property Component captureStream: Component { CaptureStream {} }

    function desktopNumber(ids) {
        if (!ids || !ids.length) return 0
        for (var i = 0; i < desktops.desktopIds.length; i++)
            if (String(desktops.desktopIds[i]) === String(ids[0])) return i
        return 0
    }

    readonly property int currentDesktop: desktopNumber([desktops.currentDesktop])
}
