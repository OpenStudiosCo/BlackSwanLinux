import QtQuick
import org.kde.kirigami as Kirigami

// Compact application list shown above the taskbar.
Rectangle {
    id: drawer

    required property var applications
    property var windows: []
    property var inventory: null
    property var look: null
    // Optional KDE theme roles. Without them the M3.2 colours are used.
    property var theme: null
    // Optional icon for each row. It receives the application's icon as source.
    property Component iconComponent: null
    // Optional limit on the drawer height. The list scrolls beyond it.
    property real limit: 0
    property string query: ""
    signal chosen(string id)
    signal windowChosen(string id)
    signal windowShown(string id)
    signal manageRequested()

    function matches(name) {
        return !query || String(name).toLowerCase().indexOf(query.toLowerCase()) >= 0
    }

    function visibleApplications() {
        if (query && inventory)
            return inventory.search(query)
        var rows = []
        for (var i = 0; i < applications.length; i++)
            if (matches(applications[i].name)) rows.push(applications[i])
        return rows
    }

    readonly property int rowHeight: theme ? Math.max(36, theme.size(36)) : 36
    readonly property int pad: 8
    readonly property int rowCount: visibleApplications().length + windows.length
    implicitWidth: theme ? Math.min(Screen.width - 24, Math.max(248, theme.size(248))) : 248
    readonly property real chromeHeight: 32 + rowHeight
    readonly property real contentHeight: Math.min(8 + chromeHeight + rowCount * rowHeight,
                                                   8 + chromeHeight + 8 * rowHeight)
    implicitHeight: limit > 0 ? Math.min(contentHeight, limit) : contentHeight
    width: implicitWidth
    height: implicitHeight
    radius: look ? look.radius : 6
    color: look ? look.panel : (theme ? theme.surface : "#16161a")
    border.width: look ? look.border : 1
    border.color: look ? look.line : (theme ? theme.separator : "#2c2c32")
    clip: true

    Flickable {
        anchors.fill: parent
        anchors.margins: 4
        contentWidth: width
        contentHeight: column.height
        boundsBehavior: Flickable.StopAtBounds
        clip: true

        Column {
            id: column
            width: parent.width

            Rectangle {
                width: column.width
                height: 32
                color: "transparent"
                TextInput {
                    id: search
                    anchors.fill: parent
                    anchors.margins: 6
                    color: drawer.theme ? drawer.theme.text : "#ececf0"
                    font.pixelSize: 13
                    clip: true
                    focus: drawer.visible
                    text: drawer.query
                    onTextChanged: drawer.query = text
                    Keys.onReturnPressed: {
                        var rows = drawer.visibleApplications()
                        if (rows.length) drawer.chosen(rows[0].id)
                    }
                    Text {
                        visible: !search.text
                        text: "Search applications"
                        color: drawer.theme ? drawer.theme.textMuted : "#9a9aa2"
                        font.pixelSize: 13
                    }
                }
            }

            Repeater {
                model: drawer.visibleApplications()
                delegate: Rectangle {
                    id: row
                    required property var modelData
                    width: column.width
                    height: drawer.rowHeight
                    radius: 4
                    color: !pointer.containsMouse ? "transparent" : drawer.theme ? drawer.theme.rowHover : "#ffffff14"

                    Loader {
                        x: 8
                        anchors.verticalCenter: parent.verticalCenter
                        width: 22
                        height: 22
                        sourceComponent: drawer.iconComponent || plainIcon
                        onLoaded: item.source = Qt.binding(function() { return row.modelData.icon })
                    }

                    Text {
                        anchors.left: parent.left
                        anchors.leftMargin: 38
                        anchors.right: parent.right
                        anchors.rightMargin: 8
                        anchors.verticalCenter: parent.verticalCenter
                        text: row.modelData.name
                        color: drawer.theme ? drawer.theme.text : "#ececf0"
                        font: drawer.theme ? drawer.theme.text13 : Qt.font({ pixelSize: 13 })
                        elide: Text.ElideRight
                    }

                    MouseArea {
                        id: pointer
                        anchors.fill: parent
                        hoverEnabled: true
                        onClicked: drawer.chosen(row.modelData.id)
                    }
                }
            }

            Rectangle {
                width: column.width
                height: drawer.rowHeight
                radius: 4
                color: managePointer.containsMouse ? (drawer.theme ? drawer.theme.rowHover : "#ffffff14") : "transparent"
                Text {
                    anchors.verticalCenter: parent.verticalCenter
                    x: 12
                    text: "Open Services"
                    color: drawer.theme ? drawer.theme.accent : "#8cb4ff"
                    font: drawer.theme ? drawer.theme.text13 : Qt.font({ pixelSize: 13 })
                }
                MouseArea {
                    id: managePointer
                    anchors.fill: parent
                    hoverEnabled: true
                    onClicked: drawer.manageRequested()
                }
            }

            Repeater {
                model: drawer.windows
                delegate: Rectangle {
                    id: hiddenRow
                    required property var modelData
                    width: column.width
                    height: drawer.rowHeight
                    radius: 4
                    color: !hiddenPointer.containsMouse ? "transparent" : drawer.theme ? drawer.theme.rowHover : "#ffffff14"

                    Loader {
                        x: 8
                        anchors.verticalCenter: parent.verticalCenter
                        width: 22
                        height: 22
                        sourceComponent: drawer.iconComponent || plainIcon
                        onLoaded: item.source = Qt.binding(function() { return hiddenRow.modelData.icon })
                    }

                    Text {
                        anchors.left: parent.left
                        anchors.leftMargin: 38
                        anchors.right: showButton.left
                        anchors.rightMargin: 8
                        anchors.verticalCenter: parent.verticalCenter
                        text: hiddenRow.modelData.name
                        color: drawer.theme ? drawer.theme.text : "#ececf0"
                        font: drawer.theme ? drawer.theme.text13 : Qt.font({ pixelSize: 13 })
                        elide: Text.ElideRight
                    }

                    Text {
                        id: showButton
                        anchors.right: parent.right
                        anchors.rightMargin: 8
                        anchors.verticalCenter: parent.verticalCenter
                        text: "Show"
                        color: drawer.theme ? drawer.theme.accent : "#8cb4ff"
                        font: drawer.theme ? drawer.theme.text13 : Qt.font({ pixelSize: 13 })
                        MouseArea {
                            anchors.fill: parent
                            onClicked: drawer.windowShown(hiddenRow.modelData.id)
                        }
                    }

                    MouseArea {
                        id: hiddenPointer
                        anchors.fill: parent
                        anchors.rightMargin: showButton.width + 16
                        hoverEnabled: true
                        onClicked: drawer.windowChosen(hiddenRow.modelData.id)
                    }
                }
            }
        }
    }

    Component {
        id: plainIcon
        // The M3.2 shell's icon.
        Kirigami.Icon {}
    }

    function rowRect(id) {
        for (var i = 0; i < column.children.length; i++) {
            var row = column.children[i]
            if (row.modelData && row.modelData.id === id) {
                var p = row.mapToItem(null, 0, 0)
                return [p.x, p.y, row.width, row.height]
            }
        }
        return []
    }
}
