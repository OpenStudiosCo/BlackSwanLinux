import QtQuick
import QtQuick.Layouts
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import BlackSwan 1.0
import BlackSwanApplet 1.0

PlasmoidItem {
    id: root

    preferredRepresentation: fullRepresentation
    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground

    Options { id: options }

    fullRepresentation: TaskBar {
        adapter: KWinAdapter {}
        testHarness: options.testHarness
        Layout.fillWidth: true
        Layout.fillHeight: true
        Layout.minimumWidth: 200
        Layout.preferredWidth: 1240
    }
}
