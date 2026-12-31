#include "taskbarlayout.h"

#include <QVariantMap>
#include <QtGlobal>
#include <cmath>

namespace {

qreal overlapFor(const QString &mode, int count)
{
    if (count <= 1)
        return 0;
    if (mode == QLatin1String("angled")) {
        if (count <= 2)
            return 0.18;
        if (count <= 4)
            return 0.28;
        if (count <= 8)
            return 0.38;
        return 0.48;
    }
    if (count <= 2)
        return 0.24;
    if (count <= 4)
        return 0.34;
    if (count <= 8)
        return 0.44;
    if (count <= 12)
        return 0.52;
    return 0.58;
}

} // namespace

TaskbarLayout::TaskbarLayout(QObject *parent)
    : QObject(parent)
{
}

QString TaskbarLayout::normalize(const QString &value)
{
    const QString name = value.trimmed().toLower();
    if (name == QLatin1String("flat") || name == QLatin1String("stacked") || name == QLatin1String("angled"))
        return name;
    return {};
}

QVariantList TaskbarLayout::place(const QString &mode, const QVariantList &widths,
                                  qreal spacing, qreal available, int focus) const
{
    Q_UNUSED(available);
    const QString layout = normalize(mode).isEmpty() ? QStringLiteral("flat") : normalize(mode);
    const int count = widths.size();
    QVariantList placed;
    if (count <= 0)
        return placed;

    QVector<qreal> w;
    w.reserve(count);
    for (const QVariant &value : widths)
        w.push_back(qMax<qreal>(28, value.toDouble()));

    const bool compact = layout != QLatin1String("flat");
    const qreal overlap = compact ? overlapFor(layout, count) : 0;
    const qreal minStrip = compact ? 36 : 0;
    const int focused = (focus >= 0 && focus < count) ? focus : -1;
    qreal x = 0;
    for (int i = 0; i < count; ++i) {
        if (i > 0) {
            qreal step = w[i - 1] + spacing;
            if (compact) {
                step = qMax(minStrip, w[i - 1] * (1.0 - overlap));
                // Keep a modest gap after the focused preview so its controls
                // remain reachable without moving the whole stack.
                if (focused == i - 1)
                    step = qMax(step, qMin(w[i - 1] + spacing, w[i - 1] * 0.78 + spacing));
            }
            x += step;
        }
        qreal yaw = 0;
        if (layout == QLatin1String("angled")) {
            const int centre = focused >= 0 ? focused : (count - 1) / 2;
            yaw = qBound(-18.0, 8.0 * (i - centre), 18.0);
            if (i == focused)
                yaw = 0;
        }
        qreal z = i;
        if (i == focused)
            z = count + 2;
        else if (focused >= 0)
            z = count - std::abs(i - focused);
        QVariantMap cell;
        cell.insert(QStringLiteral("x"), x);
        cell.insert(QStringLiteral("z"), z);
        cell.insert(QStringLiteral("yaw"), yaw);
        cell.insert(QStringLiteral("raised"), i == focused);
        placed.push_back(cell);
    }
    return placed;
}
