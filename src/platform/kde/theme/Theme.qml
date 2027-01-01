pragma Singleton
import QtQuick
import org.kde.kirigami as Kirigami
import BlackSwan.Theme 1.0

// Names the KDE colour scheme and font roles used by the shell.
// Kirigami reads them from the KDE platform theme and follows changes.
// A plain QtObject keeps the active colour group while the taskbar is unfocused.
QtObject {
    id: theme

    Kirigami.Theme.colorSet: Kirigami.Theme.Window
    readonly property QtObject view: QtObject { Kirigami.Theme.colorSet: Kirigami.Theme.View }
    readonly property QtObject button: QtObject { Kirigami.Theme.colorSet: Kirigami.Theme.Button }
    readonly property QtObject tooltip: QtObject { Kirigami.Theme.colorSet: Kirigami.Theme.Tooltip }

    readonly property color surface: Kirigami.Theme.backgroundColor
    readonly property color surfaceRaised: Kirigami.Theme.alternateBackgroundColor
    readonly property color surfaceSunken: view.Kirigami.Theme.backgroundColor
    readonly property color control: button.Kirigami.Theme.backgroundColor
    readonly property color controlText: button.Kirigami.Theme.textColor
    readonly property color overlay: tooltip.Kirigami.Theme.backgroundColor
    readonly property color overlayText: tooltip.Kirigami.Theme.textColor

    readonly property color text: Kirigami.Theme.textColor
    readonly property color textMuted: session.inactiveText
    readonly property color textDisabled: session.disabledText
    readonly property color link: session.linkText
    readonly property color visitedLink: session.visitedLinkText
    readonly property color accent: Kirigami.Theme.highlightColor
    readonly property color accentText: Kirigami.Theme.highlightedTextColor
    readonly property color emphasis: Kirigami.Theme.activeTextColor
    readonly property color focusRing: Kirigami.Theme.focusColor
    readonly property color hoverRing: Kirigami.Theme.hoverColor
    // ForegroundPositive keeps its hue when the user picks an accent colour.
    readonly property color secondary: Kirigami.Theme.positiveTextColor
    readonly property color warning: tooltip.Kirigami.Theme.neutralTextColor
    readonly property color failure: tooltip.Kirigami.Theme.negativeTextColor
    readonly property color success: tooltip.Kirigami.Theme.positiveTextColor

    readonly property color separator: mix(surface, text, Kirigami.Theme.frameContrast)
    readonly property color controlHover: mix(control, controlText, 0.1)
    readonly property color rowHover: mix(surface, text, 0.08)
    readonly property bool light: session.colorScheme.indexOf("Light") >= 0
    readonly property bool neon: session.colorScheme.indexOf("Neon") >= 0
    readonly property color illumination: neon ? "#36F9F6" : accent
    readonly property color glow: neon ? "#FF7EDB" : accent
    readonly property color displaySubstrate: neon ? "#241B2F" : light ? mix(surface, "#ffffff", 0.35) : mix(surfaceSunken, "#000000", 0.18)
    readonly property color desktop: neon ? "#171520"
                                    : light ? mix(surface, "#8aa0ad", 0.08)
                                    : mix(surfaceSunken, "#000000", 0.22)

    readonly property font font: Kirigami.Theme.defaultFont
    readonly property font smallFont: Kirigami.Theme.smallFont
    readonly property font fixedFont: Kirigami.Theme.fixedWidthFont
    readonly property bool swanFonts: font.family === "DM Sans"
    readonly property string uiFamily: font.family
    readonly property string displayFamily: swanFonts && Qt.font({ family: "Bodoni Moda" }).family === "Bodoni Moda"
                                           ? "Bodoni Moda" : font.family
    readonly property string monoFamily: swanFonts && Qt.font({ family: "DM Mono" }).family === "DM Mono"
                                        ? "DM Mono" : (fixedFont.family || font.family)
    // 1 at the KDE default of 10 points.
    readonly property real fontScale: font.pointSize > 0 ? font.pointSize / 10
                                      : font.pixelSize > 0 ? font.pixelSize / 13.333 : 1

    // The user's font at the sizes the shell was laid out with.
    readonly property font text10: sized(10)
    readonly property font text11: sized(11)
    readonly property font text13: sized(13)
    readonly property font titleFont: Qt.font({
        family: displayFamily,
        italic: swanFonts,
        weight: Font.Medium,
        pixelSize: size(22)
    })
    readonly property font monoFont: Qt.font({
        family: monoFamily,
        pixelSize: size(12)
    })
    readonly property font monoSmall: Qt.font({
        family: monoFamily,
        pixelSize: size(11)
    })

    readonly property var session: ThemeSession

    function mix(base, over, amount) {
        return Qt.tint(base, Qt.rgba(over.r, over.g, over.b, amount))
    }

    // A size designed for the default font, scaled by the user's font.
    function size(pixels) {
        return Math.max(1, Math.round(pixels * fontScale))
    }

    function sized(pixels) {
        return Qt.font({ family: font.family, weight: font.weight, italic: font.italic, pixelSize: size(pixels) })
    }

    function rgb(c) {
        return [Math.round(c.r * 255), Math.round(c.g * 255), Math.round(c.b * 255)]
    }

    function describe() {
        return {
            scheme: session.colorScheme,
            icons: session.iconTheme,
            icon_revision: session.iconRevision,
            applying: session.applying,
            font: font.family,
            font_points: font.pointSize,
            small_points: smallFont.pointSize,
            fixed_font: fixedFont.family,
            display_font: displayFamily,
            mono_font: monoFamily,
            swan_fonts: swanFonts,
            colors: {
                surface: rgb(surface), raised: rgb(surfaceRaised), sunken: rgb(surfaceSunken),
                control: rgb(control), text: rgb(text), muted: rgb(textMuted), accent: rgb(accent),
                accent_text: rgb(accentText), focus: rgb(focusRing), secondary: rgb(secondary),
                desktop: rgb(desktop)
            }
        }
    }
}
