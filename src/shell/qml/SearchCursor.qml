import QtQuick

// Hard caret blink. The Breeze cursor fades with OpacityAnimator, which keeps
// the Services window presenting frames for as long as search stays focused.
Rectangle {
    id: cursor

    required property Item target
    property bool lit: true

    width: Math.max(1, target.cursorRectangle.width)
    height: target.cursorRectangle.height
    color: target.color
    visible: target.activeFocus && !target.readOnly && target.selectionStart === target.selectionEnd
    opacity: lit || Qt.styleHints.cursorFlashTime === 0 ? 1 : 0

    Timer {
        interval: Math.max(250, Math.round(Qt.styleHints.cursorFlashTime / 2) || 500)
        running: cursor.visible && Qt.styleHints.cursorFlashTime !== 0
        repeat: true
        onTriggered: cursor.lit = !cursor.lit
    }

    Connections {
        target: cursor.target
        function onCursorPositionChanged() { cursor.lit = true }
    }
}
