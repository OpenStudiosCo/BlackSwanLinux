import QtQuick
import BlackSwan.Config 1.0
import "../../platform/kde/theme"

// Visual tokens for the current desktop treatment. Baseline preserves the
// existing taskbar. Other treatments are evaluation directions, not themes.
QtObject {
    id: look

    readonly property string treatment: DesktopConfig.treatment
    readonly property bool animations: DesktopConfig.animations
    readonly property int duration: animations ? 140 : 0

    readonly property int radius: treatment === "classic" ? 0
                                  : treatment === "glass" ? 16
                                  : treatment === "cygnet" ? 10
                                  : DesktopConfig.taskbarRadius
    readonly property int chromeRadius: treatment === "baseline" ? DesktopConfig.taskbarRadius : radius
    readonly property int cellRadius: treatment === "classic" ? 0
                                      : treatment === "glass" ? 8
                                      : treatment === "cygnet" ? 5
                                      : 3
    readonly property real chromeOpacity: treatment === "glass" ? Math.min(DesktopConfig.taskbarOpacity, 0.72)
                                          : DesktopConfig.taskbarOpacity
    readonly property real panelOpacity: treatment === "glass" ? 0.84 : 1
    readonly property color chrome: Qt.rgba(chromeBase.r, chromeBase.g, chromeBase.b, chromeOpacity)
    readonly property color chromeBase: treatment === "cygnet" ? Qt.darker(Theme.surface, 1.18)
                                        : treatment === "classic" ? Theme.surfaceSunken
                                        : Theme.surface
    readonly property color panel: treatment === "classic" ? Theme.surfaceSunken
                                   : Qt.rgba(Theme.surface.r, Theme.surface.g, Theme.surface.b, panelOpacity)
    readonly property color raised: treatment === "classic" ? Theme.surface : Theme.surfaceRaised
    readonly property color line: treatment === "classic" ? Theme.text
                                  : treatment === "cygnet" ? Theme.mix(Theme.separator, Theme.accent, 0.18)
                                  : treatment === "glass" ? Qt.rgba(Theme.text.r, Theme.text.g, Theme.text.b, 0.28)
                                  : Theme.separator
    readonly property int border: treatment === "classic" ? 2 : 1
    readonly property int pad: treatment === "classic" ? 6 : treatment === "glass" ? 10 : 8
    readonly property int navWidth: 168
    readonly property font titleFont: treatment === "classic" ? Theme.fixedFont : Theme.text13
}
