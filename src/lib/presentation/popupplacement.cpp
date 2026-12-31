#include "popupplacement.h"

#include <QtGlobal>

namespace {

qreal clamp(qreal value, qreal lo, qreal hi)
{
    if (hi < lo)
        return lo;
    return qBound(lo, value, hi);
}

QVariantMap rectMap(qreal x, qreal y, qreal width, qreal height, bool scroll)
{
    QVariantMap out;
    out.insert(QStringLiteral("x"), x);
    out.insert(QStringLiteral("y"), y);
    out.insert(QStringLiteral("width"), width);
    out.insert(QStringLiteral("height"), height);
    out.insert(QStringLiteral("scroll"), scroll);
    return out;
}

} // namespace

PopupPlacement::PopupPlacement(QObject *parent)
    : QObject(parent)
{
}

QVariantMap PopupPlacement::contain(qreal x, qreal y, qreal width, qreal height,
                                    qreal hostWidth, qreal hostHeight, qreal margin) const
{
    const qreal maxW = qMax<qreal>(1, hostWidth - 2 * margin);
    const qreal maxH = qMax<qreal>(1, hostHeight - 2 * margin);
    const bool scroll = width > maxW + 0.5 || height > maxH + 0.5;
    const qreal w = qMin(width, maxW);
    const qreal h = qMin(height, maxH);
    const qreal nx = clamp(x, margin, hostWidth - margin - w);
    const qreal ny = clamp(y, margin, hostHeight - margin - h);
    return rectMap(nx, ny, w, h, scroll);
}

QVariantMap PopupPlacement::place(qreal anchorX, qreal anchorY, qreal popupWidth, qreal popupHeight,
                                  qreal hostWidth, qreal hostHeight, qreal margin,
                                  bool preferAbove, bool rtl) const
{
    const qreal maxW = qMax<qreal>(1, hostWidth - 2 * margin);
    const qreal maxH = qMax<qreal>(1, hostHeight - 2 * margin);
    const bool scroll = popupWidth > maxW + 0.5 || popupHeight > maxH + 0.5;
    const qreal w = qMin(qMax<qreal>(1, popupWidth), maxW);
    const qreal h = qMin(qMax<qreal>(1, popupHeight), maxH);

    qreal x = rtl ? anchorX - w : anchorX;
    if (x + w > hostWidth - margin)
        x = anchorX - w;
    if (x < margin)
        x = anchorX;
    x = clamp(x, margin, hostWidth - margin - w);

    const qreal above = anchorY - h - 4;
    const qreal below = anchorY + 4;
    const bool aboveFits = above >= margin;
    const bool belowFits = below + h <= hostHeight - margin;
    qreal y = preferAbove ? above : below;
    if (preferAbove && !aboveFits && belowFits)
        y = below;
    else if (!preferAbove && !belowFits && aboveFits)
        y = above;
    y = clamp(y, margin, hostHeight - margin - h);
    return rectMap(x, y, w, h, scroll);
}
