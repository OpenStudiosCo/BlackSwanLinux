import QtQuick
import BlackSwan.Config 1.0
import BlackSwan.Theme 1.0
import "../../platform/kde/theme"

// Visual tokens for the production desktop. Swan is the Cygnet v0.2 appearance.
// Baseline, cygnet, glass and classic remain evaluation treatments.
QtObject {
    id: look

    readonly property string treatment: DesktopConfig.treatment
    readonly property bool swan: treatment === "swan"
    readonly property bool animations: DesktopConfig.animations && !Theme.session.reducedMotion
    readonly property int duration: animations ? 140 : 0
    readonly property int durationFast: animations ? 90 : 0
    readonly property int durationSlow: animations ? 180 : 0

    readonly property int radius: treatment === "classic" ? 0
                                  : treatment === "glass" ? 16
                                  : treatment === "cygnet" ? 10
                                  : swan ? 10
                                  : DesktopConfig.taskbarRadius
    readonly property int chromeRadius: treatment === "baseline" ? DesktopConfig.taskbarRadius
                                        : swan ? 5 : radius
    readonly property int cellRadius: treatment === "classic" ? 0
                                      : treatment === "glass" ? 8
                                      : treatment === "cygnet" ? 5
                                      : swan ? 4
                                      : 3
    readonly property int launcherRadius: swan ? 5 : chromeRadius
    readonly property real chromeOpacity: treatment === "glass" ? Math.min(DesktopConfig.taskbarOpacity, 0.72)
                                          : DesktopConfig.taskbarOpacity
    readonly property real panelOpacity: treatment === "glass" ? 0.84 : 1
    readonly property color chromeBase: treatment === "cygnet" ? Qt.darker(Theme.surface, 1.18)
                                        : treatment === "classic" ? Theme.surfaceSunken
                                        : Theme.surface
    readonly property color chrome: Qt.rgba(chromeBase.r, chromeBase.g, chromeBase.b, chromeOpacity)
    readonly property color panel: treatment === "classic" ? Theme.surfaceSunken
                                   : Qt.rgba(Theme.surface.r, Theme.surface.g, Theme.surface.b, panelOpacity)
    readonly property color paper: swan ? Theme.control : Theme.surface
    readonly property color rail: Theme.surfaceSunken
    readonly property color raised: treatment === "classic" ? Theme.surface : Theme.surfaceRaised
    readonly property color hover: Theme.rowHover
    readonly property color line: treatment === "classic" ? Theme.text
                                  : treatment === "cygnet" ? Theme.mix(Theme.separator, Theme.accent, 0.18)
                                  : treatment === "glass" ? Qt.rgba(Theme.text.r, Theme.text.g, Theme.text.b, 0.28)
                                  : swan ? Theme.mix(Theme.surface, Theme.text, 0.28)
                                  : Theme.separator
    readonly property color edge: swan ? Theme.mix(Theme.surface, Theme.text, 0.38) : line
    readonly property int border: treatment === "classic" ? 2 : 1
    readonly property int pad: treatment === "classic" ? 6 : treatment === "glass" ? 10 : swan ? 10 : 8
    readonly property int navWidth: 168
    readonly property int icon: 17
    readonly property font titleFont: treatment === "classic" ? Theme.fixedFont : Theme.titleFont
    readonly property font headingFont: swan ? Theme.titleFont : Theme.text13
    readonly property font uiFont: Theme.text13
    readonly property font monoFont: Theme.monoFont
}
