// Shared placement for shell-owned menus and popup surfaces.
#pragma once

#include <QObject>
#include <QVariantMap>

class PopupPlacement : public QObject
{
    Q_OBJECT

public:
    explicit PopupPlacement(QObject *parent = nullptr);

    // Place a popup next to an invoking point inside a host rectangle.
    // preferAbove opens upwards when the host is a bottom taskbar.
    Q_INVOKABLE QVariantMap place(qreal anchorX, qreal anchorY, qreal popupWidth, qreal popupHeight,
                                  qreal hostWidth, qreal hostHeight, qreal margin = 8,
                                  bool preferAbove = true, bool rtl = false) const;

    // Keep an already chosen rectangle inside the host, shrinking only when needed.
    Q_INVOKABLE QVariantMap contain(qreal x, qreal y, qreal width, qreal height,
                                    qreal hostWidth, qreal hostHeight, qreal margin = 8) const;
};
