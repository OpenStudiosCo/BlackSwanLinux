import QtQuick
import org.kde.kirigami as Kirigami

// Kirigami icon that also reloads when the icon theme changes.
Kirigami.Icon {
    readonly property int revision: Theme.session.iconRevision
    // Set to show a symbolic control icon in the text colour.
    property string control: ""

    source: control !== "" ? Theme.session.symbolicIcon(control, revision) : ""
    isMask: control !== "" && String(source).endsWith("-symbolic")
    color: Theme.text

    // Kirigami.Icon has no reload call; a polish request re-reads the source.
    onRevisionChanged: {
        smooth = false
        smooth = true
    }
}
