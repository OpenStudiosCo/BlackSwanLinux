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
    readonly property string effects: DesktopConfig.effectsLevel || "subtle"
    readonly property bool effectsOn: effects !== "off"
    readonly property bool cinematic: effects === "cinematic"
    readonly property real glow: DesktopConfig.glowIntensity
    readonly property bool reactive: effectsOn && DesktopConfig.reactiveIllumination
    readonly property bool materialise: effectsOn && DesktopConfig.materialisation && animations
    readonly property bool spatialStacks: effectsOn && DesktopConfig.stackTransitions && animations
    readonly property real motion: DesktopConfig.motionIntensity
    readonly property int duration: animations ? Math.round((cinematic ? 180 : 140) * motion) : 0
    readonly property int durationFast: animations ? Math.round((cinematic ? 120 : 90) * motion) : 0
    readonly property int durationSlow: animations ? Math.round((cinematic ? 280 : 180) * motion) : 0
    readonly property int materialiseMs: cinematic ? 280 : 150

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
    readonly property color chromeBase: Theme.neon ? Theme.displaySubstrate
                                        : Theme.light ? Theme.mix(Theme.surface, Theme.desktop, 0.12)
                                        : treatment === "cygnet" ? Qt.darker(Theme.surface, 1.22)
                                        : treatment === "classic" ? Theme.surfaceSunken
                                        : Theme.mix(Theme.surface, Theme.surfaceRaised, 0.35)
    readonly property color chrome: Qt.rgba(chromeBase.r, chromeBase.g, chromeBase.b, chromeOpacity)
    readonly property color panel: treatment === "classic" ? Theme.surfaceSunken
                                   : Theme.neon ? Qt.rgba(Theme.surfaceRaised.r, Theme.surfaceRaised.g, Theme.surfaceRaised.b, panelOpacity)
                                   : Theme.light ? Qt.rgba(Theme.surface.r, Theme.surface.g, Theme.surface.b, panelOpacity)
                                   : Qt.rgba(Theme.surface.r, Theme.surface.g, Theme.surface.b, panelOpacity)
    readonly property color paper: swan ? Theme.control : Theme.surface
    readonly property color rail: Theme.surfaceSunken
    readonly property color raised: treatment === "classic" ? Theme.surface : Theme.surfaceRaised
    readonly property color hover: Theme.rowHover
    readonly property color line: treatment === "classic" ? Theme.text
                                  : treatment === "cygnet" ? Theme.mix(Theme.separator, Theme.accent, 0.18)
                                  : treatment === "glass" ? Qt.rgba(Theme.text.r, Theme.text.g, Theme.text.b, 0.28)
                                  : Theme.neon ? Theme.mix(Theme.illumination, Theme.glow, 0.35)
                                  : swan ? Theme.mix(Theme.surface, Theme.text, Theme.light ? 0.22 : 0.34)
                                  : Theme.separator
    readonly property color edge: Theme.neon && effectsOn ? Theme.mix(Theme.glow, Theme.illumination, 0.4)
                                  : swan ? Theme.mix(Theme.surface, Theme.text, Theme.light ? 0.28 : 0.42)
                                  : line
    readonly property int border: treatment === "classic" ? 2 : 1
    readonly property int pad: treatment === "classic" ? 6 : treatment === "glass" ? 10 : swan ? 10 : 8
    readonly property int navWidth: 168
    readonly property int icon: 17
    readonly property font titleFont: treatment === "classic" ? Theme.fixedFont : Theme.titleFont
    readonly property font headingFont: swan ? Theme.titleFont : Theme.text13
    readonly property font uiFont: Theme.text13
    readonly property font monoFont: Theme.monoFont
}
