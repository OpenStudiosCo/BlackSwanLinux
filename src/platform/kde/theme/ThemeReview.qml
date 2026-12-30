import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import org.kde.kirigami as Kirigami

// M3.4.0 review panel. Changes apply to the whole session through KDE.
ApplicationWindow {
    id: review

    readonly property var session: Theme.session
    readonly property var preferredIcons: ["breeze", "breeze-dark", "Papirus", "Papirus-Dark", "oxygen",
                                           "Numix", "elementary", "Adwaita", "suru", "Yaru", "Pop"]
    readonly property var preferredFonts: ["Noto Sans", "Inter", "Adwaita Sans", "Source Sans 3", "Fira Sans",
                                           "Atkinson Hyperlegible", "Open Sans", "Lato", "Roboto", "Cantarell"]

    transientParent: null
    visible: true
    width: 500
    height: 600
    title: "Theme review"
    color: Theme.surface
    Kirigami.Theme.colorSet: Kirigami.Theme.Window

    function indexOf(list, id) {
        for (var i = 0; i < list.length; i++)
            if (list[i].id === id) return i
        return -1
    }

    function ordered(list, preferred) {
        var first = [], rest = []
        for (var i = 0; i < preferred.length; i++) {
            var at = indexOf(list, preferred[i])
            if (at >= 0) first.push(list[at])
        }
        for (var j = 0; j < list.length; j++)
            if (preferred.indexOf(list[j].id) < 0) rest.push(list[j])
        return first.concat(rest)
    }

    readonly property var iconThemes: ordered(session.iconThemes, preferredIcons)
    readonly property var fonts: {
        var first = [], rest = []
        for (var i = 0; i < preferredFonts.length; i++)
            if (session.fonts.indexOf(preferredFonts[i]) >= 0) first.push(preferredFonts[i])
        for (var j = 0; j < session.fonts.length; j++)
            if (preferredFonts.indexOf(session.fonts[j]) < 0) rest.push(session.fonts[j])
        return first.concat(rest)
    }

    component Heading: Label {
        font.weight: Font.DemiBold
        Layout.topMargin: Kirigami.Units.largeSpacing
    }

    ScrollView {
        anchors.fill: parent
        contentWidth: availableWidth

        ColumnLayout {
            width: review.width - 2 * Kirigami.Units.gridUnit
            x: Kirigami.Units.gridUnit
            y: Kirigami.Units.gridUnit
            spacing: Kirigami.Units.largeSpacing

            Label { text: "Colour scheme"; font.weight: Font.DemiBold }

            RowLayout {
                Layout.fillWidth: true
                Button {
                    text: "Dark"
                    checkable: true
                    checked: review.session.colorScheme === "BlackSwanDark"
                    enabled: !review.session.applying
                    Layout.fillWidth: true
                    onClicked: review.choose("BlackSwanDark", this)
                }
                Button {
                    text: "Light"
                    checkable: true
                    checked: review.session.colorScheme === "BlackSwanLight"
                    enabled: !review.session.applying
                    Layout.fillWidth: true
                    onClicked: review.choose("BlackSwanLight", this)
                }
            }

            ComboBox {
                id: schemes
                Layout.fillWidth: true
                model: review.session.colorSchemes
                textRole: "name"
                valueRole: "id"
                enabled: !review.session.applying
                currentIndex: review.indexOf(model, review.session.colorScheme)
                onActivated: review.session.applyColorScheme(currentValue)
            }

            RowLayout {
                Layout.fillWidth: true
                spacing: Kirigami.Units.smallSpacing
                Repeater {
                    model: [Theme.surfaceSunken, Theme.surface, Theme.surfaceRaised, Theme.control,
                            Theme.text, Theme.textMuted, Theme.accent, Theme.secondary]
                    Rectangle {
                        required property color modelData
                        Layout.fillWidth: true
                        implicitHeight: Kirigami.Units.gridUnit
                        radius: 2
                        color: modelData
                        border.color: Theme.separator
                    }
                }
            }

            Heading { text: "Icon theme" }

            ComboBox {
                Layout.fillWidth: true
                model: review.iconThemes
                textRole: "name"
                valueRole: "id"
                currentIndex: review.indexOf(model, review.session.iconTheme)
                onActivated: review.session.applyIconTheme(currentValue)
            }

            Flow {
                Layout.fillWidth: true
                spacing: Kirigami.Units.largeSpacing
                Repeater {
                    model: ["utilities-terminal", "system-file-manager", "firefox", "preferences-system",
                            "kate", "mpv", "folder", "user-home"]
                    ThemeIcon {
                        required property string modelData
                        width: Kirigami.Units.iconSizes.large
                        height: width
                        source: modelData
                    }
                }
            }

            Flow {
                Layout.fillWidth: true
                spacing: Kirigami.Units.largeSpacing
                Repeater {
                    model: ["application-menu", "window-close", "window-minimize", "window-maximize",
                            "edit-find", "go-next", "document-edit", "view-refresh", "list-add", "help-about"]
                    ThemeIcon {
                        required property string modelData
                        width: Kirigami.Units.iconSizes.smallMedium
                        height: width
                        control: modelData
                    }
                }
            }

            Heading { text: "Font" }

            RowLayout {
                Layout.fillWidth: true
                ComboBox {
                    id: family
                    Layout.fillWidth: true
                    model: review.fonts
                    currentIndex: review.fonts.indexOf(Theme.font.family)
                    onActivated: review.session.applyFont(currentText, points.value)
                }
                SpinBox {
                    id: points
                    from: 8
                    to: 16
                    value: Math.round(Theme.font.pointSize)
                    onValueModified: review.session.applyFont(Theme.font.family, value)
                }
            }

            Label {
                Layout.fillWidth: true
                wrapMode: Text.WordWrap
                text: "The quick brown fox jumps over the lazy dog. 0123456789"
            }
            Label {
                Layout.fillWidth: true
                wrapMode: Text.WordWrap
                font: Theme.smallFont
                color: Theme.textMuted
                text: "Small text for secondary information."
            }
            Label {
                Layout.fillWidth: true
                elide: Text.ElideRight
                font: Theme.fixedFont
                text: "$ blackswan --status 0O1lI"
            }

            Heading { text: "Controls" }

            RowLayout {
                Layout.fillWidth: true
                TextField {
                    Layout.fillWidth: true
                    placeholderText: "Search"
                }
                Button {
                    text: "Open"
                    highlighted: true
                }
            }
            RowLayout {
                CheckBox { text: "Enabled"; checked: true }
                Switch { checked: true }
                Slider { value: 0.6 }
            }
            Item { implicitHeight: Kirigami.Units.gridUnit }
        }
    }

    function choose(id, button) {
        session.applyColorScheme(id)
        button.checked = Qt.binding(function() { return session.colorScheme === id })
    }
}
