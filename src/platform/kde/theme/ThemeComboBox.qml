import QtQuick
import QtQuick.Controls
import BlackSwan.Presentation 1.0

// ComboBox whose popup stays inside the hosting window.
ComboBox {
    id: control

    PopupPlacement {
        id: placement
    }

    popup.parent: control.Window.window ? control.Window.window.contentItem : control
    popup.popupType: Popup.Item
    popup.margins: 8

    property bool placing: false

    function fitPopup() {
        if (placing || !control.popup || !control.Window.window)
            return
        placing = true
        var host = control.Window.window.contentItem
        var below = control.mapToItem(host, 0, control.height)
        var preferAbove = below.y > host.height / 2
        var anchorY = preferAbove ? control.mapToItem(host, 0, 0).y : below.y
        var placed = placement.place(below.x, anchorY, control.popup.width,
                                     Math.min(control.popup.implicitHeight, host.height - 16),
                                     host.width, host.height, 8, preferAbove,
                                     Qt.application.layoutDirection === Qt.RightToLeft)
        control.popup.x = placed.x
        control.popup.y = placed.y
        if (placed.height > 0)
            control.popup.height = placed.height
        placing = false
    }

    popup.onOpened: fitPopup()
    popup.onHeightChanged: if (popup.visible) fitPopup()
}
