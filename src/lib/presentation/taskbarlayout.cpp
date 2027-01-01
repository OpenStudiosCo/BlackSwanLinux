#include "taskbarlayout.h"

#include <QtMath>
#include <algorithm>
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

struct Point3 {
    qreal x = 0;
    qreal y = 0;
    qreal z = 0;
};

Point3 rotatePoint(Point3 p, qreal yawDeg, qreal pitchDeg, qreal rollDeg)
{
    const qreal yaw = qDegreesToRadians(yawDeg);
    const qreal pitch = qDegreesToRadians(pitchDeg);
    const qreal roll = qDegreesToRadians(rollDeg);
    const qreal cy = std::cos(yaw);
    const qreal sy = std::sin(yaw);
    const qreal x1 = p.x * cy + p.z * sy;
    const qreal z1 = -p.x * sy + p.z * cy;
    const qreal cp = std::cos(pitch);
    const qreal sp = std::sin(pitch);
    const qreal y2 = p.y * cp - z1 * sp;
    const qreal z2 = p.y * sp + z1 * cp;
    const qreal cr = std::cos(roll);
    const qreal sr = std::sin(roll);
    return {x1 * cr - y2 * sr, x1 * sr + y2 * cr, z2};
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

QString TaskbarLayout::normalizeStyle(const QString &value)
{
    const QString name = value.trimmed().toLower();
    if (name == QLatin1String("isometric") || name == QLatin1String("perspective"))
        return name;
    return {};
}

QRectF TaskbarLayout::projectBounds(qreal width, qreal height, qreal yaw, qreal pitch, qreal roll,
                                    bool perspective, qreal cameraDistance)
{
    const qreal hw = qMax<qreal>(1, width) / 2;
    const qreal hh = qMax<qreal>(1, height) / 2;
    const Point3 corners[4] = {{-hw, -hh, 0}, {hw, -hh, 0}, {hw, hh, 0}, {-hw, hh, 0}};
    qreal minX = 0, maxX = 0, minY = 0, maxY = 0;
    const qreal distance = qMax<qreal>(80, cameraDistance);
    for (int i = 0; i < 4; ++i) {
        Point3 p = rotatePoint(corners[i], yaw, pitch, roll);
        qreal x = p.x;
        qreal y = p.y;
        if (perspective) {
            const qreal denom = qMax<qreal>(1, distance - p.z);
            const qreal scale = distance / denom;
            x *= scale;
            y *= scale;
        }
        if (i == 0) {
            minX = maxX = x;
            minY = maxY = y;
        } else {
            minX = qMin(minX, x);
            maxX = qMax(maxX, x);
            minY = qMin(minY, y);
            maxY = qMax(maxY, y);
        }
    }
    return QRectF(minX, minY, qMax<qreal>(1, maxX - minX), qMax<qreal>(1, maxY - minY));
}

void TaskbarLayout::setAngledStyle(const QString &value)
{
    const QString name = normalizeStyle(value);
    if (name.isEmpty() || name == m_angledStyle)
        return;
    m_angledStyle = name;
    emit angledStyleChanged();
}

void TaskbarLayout::setIsometricYaw(qreal value)
{
    value = qBound(0.0, value, 70.0);
    if (qFuzzyCompare(value, m_isometricYaw))
        return;
    m_isometricYaw = value;
    emit tuningChanged();
}

void TaskbarLayout::setIsometricPitch(qreal value)
{
    value = qBound(0.0, value, 30.0);
    if (qFuzzyCompare(value, m_isometricPitch))
        return;
    m_isometricPitch = value;
    emit tuningChanged();
}

void TaskbarLayout::setPerspectiveYaw(qreal value)
{
    value = qBound(8.0, value, 70.0);
    if (qFuzzyCompare(value, m_perspectiveYaw))
        return;
    m_perspectiveYaw = value;
    emit tuningChanged();
}

void TaskbarLayout::setPerspectivePitch(qreal value)
{
    value = qBound(0.0, value, 30.0);
    if (qFuzzyCompare(value, m_perspectivePitch))
        return;
    m_perspectivePitch = value;
    emit tuningChanged();
}

void TaskbarLayout::setCameraDistance(qreal value)
{
    value = qBound(80.0, value, 2400.0);
    if (qFuzzyCompare(value, m_cameraDistance))
        return;
    m_cameraDistance = value;
    emit tuningChanged();
}

QVariantList TaskbarLayout::place(const QString &mode, const QVariantList &widths,
                                  qreal spacing, qreal available, int focus) const
{
    QVariantList heights;
    heights.reserve(widths.size());
    for (int i = 0; i < widths.size(); ++i)
        heights.push_back(72);
    return placeCards(mode, m_angledStyle, widths, heights, spacing, available, focus, -1);
}

QVariantList TaskbarLayout::placeCards(const QString &mode, const QString &style,
                                       const QVariantList &widths, const QVariantList &heights,
                                       qreal spacing, qreal available, int focus, int hover) const
{
    Q_UNUSED(available);
    const QString layout = normalize(mode).isEmpty() ? QStringLiteral("flat") : normalize(mode);
    const QString angled = normalizeStyle(style).isEmpty() ? m_angledStyle : normalizeStyle(style);
    const int count = widths.size();
    QVariantList placed;
    if (count <= 0)
        return placed;

    QVector<qreal> w;
    QVector<qreal> h;
    w.reserve(count);
    h.reserve(count);
    for (int i = 0; i < count; ++i) {
        w.push_back(qMax<qreal>(28, widths[i].toDouble()));
        const qreal height = i < heights.size() ? heights[i].toDouble() : 72;
        h.push_back(qMax<qreal>(24, height));
    }

    const bool compact = layout != QLatin1String("flat");
    const bool angledLayout = layout == QLatin1String("angled");
    const qreal overlap = compact ? overlapFor(layout, count) : 0;
    const qreal minStrip = compact ? 36 : 0;
    const int focused = (focus >= 0 && focus < count) ? focus : -1;
    const int hovered = (hover >= 0 && hover < count) ? hover : -1;
    QVector<qreal> projected;
    QVector<qreal> yaws;
    QVector<qreal> pitches;
    projected.reserve(count);
    yaws.reserve(count);
    pitches.reserve(count);

    for (int i = 0; i < count; ++i) {
        qreal yaw = 0;
        qreal pitch = 0;
        if (angledLayout) {
            const int centre = focused >= 0 ? focused : (count - 1) / 2;
            if (angled == QLatin1String("perspective")) {
                yaw = qBound(-m_perspectiveYaw, 12.0 * (i - centre), m_perspectiveYaw);
                pitch = m_perspectivePitch;
            } else {
                yaw = -m_isometricYaw;
                pitch = m_isometricPitch;
            }
            if (i == focused) {
                yaw *= 0.45;
                pitch *= 0.45;
            }
        }
        const QRectF bounds = angledLayout
            ? projectBounds(w[i], h[i], yaw, pitch, 0, angled == QLatin1String("perspective"), m_cameraDistance)
            : QRectF(0, 0, w[i], h[i]);
        yaws.push_back(yaw);
        pitches.push_back(pitch);
        projected.push_back(bounds.width());
    }

    qreal x = 0;
    for (int i = 0; i < count; ++i) {
        const qreal span = angledLayout ? projected[i] : w[i];
        if (i > 0) {
            const qreal previous = angledLayout ? projected[i - 1] : w[i - 1];
            qreal step = previous + spacing;
            if (compact) {
                step = qMax(minStrip, previous * (1.0 - overlap));
                if (focused == i - 1)
                    step = qMax(step, qMin(previous + spacing, previous * 0.78 + spacing));
            }
            x += step;
        }
        qreal z = i;
        if (i == focused)
            z = count + 2;
        else if (i == hovered)
            z = count + 1;
        else if (focused >= 0)
            z = count - std::abs(i - focused);
        QVariantMap cell;
        cell.insert(QStringLiteral("x"), x);
        cell.insert(QStringLiteral("z"), z);
        cell.insert(QStringLiteral("yaw"), yaws[i]);
        cell.insert(QStringLiteral("pitch"), pitches[i]);
        cell.insert(QStringLiteral("roll"), 0);
        cell.insert(QStringLiteral("raised"), i == focused || i == hovered);
        cell.insert(QStringLiteral("cardWidth"), w[i]);
        cell.insert(QStringLiteral("cardHeight"), h[i]);
        cell.insert(QStringLiteral("projectedWidth"), projected[i]);
        cell.insert(QStringLiteral("projectedHeight"),
                    angledLayout ? projectBounds(w[i], h[i], yaws[i], pitches[i], 0,
                                                 angled == QLatin1String("perspective"), m_cameraDistance).height()
                                 : h[i]);
        cell.insert(QStringLiteral("hitX"), x);
        cell.insert(QStringLiteral("hitY"), 0);
        cell.insert(QStringLiteral("hitWidth"), span);
        cell.insert(QStringLiteral("hitHeight"), h[i]);
        placed.push_back(cell);
        if (i == count - 1)
            x += span;
    }
    return placed;
}

bool TaskbarLayout::containsPoint(const QVariantMap &card, qreal x, qreal y) const
{
    const qreal left = card.value(QStringLiteral("hitX"), card.value(QStringLiteral("x"))).toDouble();
    const qreal top = card.value(QStringLiteral("hitY")).toDouble();
    const qreal width = card.value(QStringLiteral("hitWidth"), card.value(QStringLiteral("projectedWidth"))).toDouble();
    const qreal height = card.value(QStringLiteral("hitHeight"), card.value(QStringLiteral("projectedHeight"))).toDouble();
    return x >= left && x <= left + width && y >= top && y <= top + height;
}

int TaskbarLayout::hitCard(const QVariantList &placed, qreal x, qreal y) const
{
    int found = -1;
    qreal bestZ = -1e9;
    for (int i = 0; i < placed.size(); ++i) {
        const QVariantMap card = placed[i].toMap();
        if (!containsPoint(card, x, y))
            continue;
        const qreal z = card.value(QStringLiteral("z")).toDouble();
        if (found < 0 || z >= bestZ) {
            found = i;
            bestZ = z;
        }
    }
    return found;
}
