import QtQuick.Controls
import org.kde.kirigami as Kirigami

// Menu that keeps the active colours while the taskbar is unfocused.
Menu {
    Kirigami.Theme.inherit: false
    Kirigami.Theme.colorGroup: Kirigami.Theme.Active
}
