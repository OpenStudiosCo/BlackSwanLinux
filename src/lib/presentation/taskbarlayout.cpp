#include "taskbarlayout.h"

#include <QtMath>
#include <algorithm>
#include <cmath>

namespace {

qreal overlapFor(const QString &mode, int count, qreal isometricOverlap)
{
    if (count <= 1)
        return 0;
    if (mode == QLatin1String("angled")) {
        if (isometricOverlap > 0)
            return isometricOverlap;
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

QVariantList point(qreal x, qreal y)
{
    QVariantList pair;
    pair << x << y;
    return pair;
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

QString TaskbarLayout::normalizePreset(const QString &value)
{
    const QString name = value.trimmed().toLower();
    if (name == QLatin1String("taskbar") || name == QLatin1String("reference"))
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

QVariantMap TaskbarLayout::projectIsometric(qreal width, qreal height, qreal faceDeg, qreal thickness)
{
    const qreal face = qDegreesToRadians(qBound(0.0, faceDeg, 40.0));
    const qreal c = std::cos(face);
    const qreal s = std::sin(face);
    const qreal w = qMax<qreal>(1, width);
    const qreal h = qMax<qreal>(1, height);
    const qreal t = qMax<qreal>(0, thickness);
    // Parallel projection of an upright plane. Local x travels down-right,
    // local y stays vertical, and depth travels up-right.
    const qreal originX = 0;
    const qreal originY = t * s;
    const qreal faceX[4] = {originX, originX + w * c, originX + w * c, originX};
    const qreal faceY[4] = {originY, originY + w * s, originY + w * s + h, originY + h};
    const qreal backX[4] = {faceX[0] + t * c, faceX[1] + t * c, faceX[2] + t * c, faceX[3] + t * c};
    const qreal backY[4] = {faceY[0] - t * s, faceY[1] - t * s, faceY[2] - t * s, faceY[3] - t * s};

    qreal minX = faceX[0];
    qreal maxX = faceX[0];
    qreal minY = faceY[0];
    qreal maxY = faceY[0];
    for (int i = 0; i < 4; ++i) {
        minX = qMin(minX, qMin(faceX[i], backX[i]));
        maxX = qMax(maxX, qMax(faceX[i], backX[i]));
        minY = qMin(minY, qMin(faceY[i], backY[i]));
        maxY = qMax(maxY, qMax(faceY[i], backY[i]));
    }

    QVariantList polygon;
    for (int i = 0; i < 4; ++i)
        polygon << QVariant(point(faceX[i] - minX, faceY[i] - minY));

    QVariantMap projected;
    projected.insert(QStringLiteral("width"), qMax<qreal>(1, maxX - minX));
    projected.insert(QStringLiteral("height"), qMax<qreal>(1, maxY - minY));
    projected.insert(QStringLiteral("originX"), originX - minX);
    projected.insert(QStringLiteral("originY"), originY - minY);
    projected.insert(QStringLiteral("cosine"), c);
    projected.insert(QStringLiteral("sine"), s);
    projected.insert(QStringLiteral("polygon"), polygon);
    projected.insert(QStringLiteral("face"), qBound(0.0, faceDeg, 40.0));
    projected.insert(QStringLiteral("thickness"), t);
    return projected;
}

bool TaskbarLayout::containsPolygon(const QVariantList &polygon, qreal x, qreal y)
{
    if (polygon.size() < 3)
        return false;
    bool inside = false;
    QVector<qreal> xs;
    QVector<qreal> ys;
    xs.reserve(polygon.size());
    ys.reserve(polygon.size());
    for (const QVariant &value : polygon) {
        const QVariantList pair = value.toList();
        if (pair.size() < 2)
            return false;
        xs.push_back(pair[0].toDouble());
        ys.push_back(pair[1].toDouble());
    }
    for (int i = 0, j = xs.size() - 1; i < xs.size(); j = i++) {
        const bool crosses = ((ys[i] > y) != (ys[j] > y))
            && (x < (xs[j] - xs[i]) * (y - ys[i]) / ((ys[j] - ys[i]) + 1e-9) + xs[i]);
        if (crosses)
            inside = !inside;
    }
    return inside;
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
    if (qFuzzyCompare(value + 1.0, m_isometricYaw + 1.0))
        return;
    m_isometricYaw = value;
    emit tuningChanged();
}

void TaskbarLayout::setIsometricPitch(qreal value)
{
    value = qBound(0.0, value, 40.0);
    if (qFuzzyCompare(value + 1.0, m_isometricPitch + 1.0))
        return;
    m_isometricPitch = value;
    m_isometricFace = value;
    emit tuningChanged();
}

void TaskbarLayout::setIsometricFace(qreal value)
{
    value = qBound(8.0, value, 36.0);
    if (qFuzzyCompare(value + 1.0, m_isometricFace + 1.0))
        return;
    m_isometricFace = value;
    m_isometricPitch = value;
    emit tuningChanged();
}

void TaskbarLayout::setIsometricThickness(qreal value)
{
    value = qBound(1.0, value, 8.0);
    if (qFuzzyCompare(value + 1.0, m_isometricThickness + 1.0))
        return;
    m_isometricThickness = value;
    emit tuningChanged();
}

void TaskbarLayout::setIsometricDepth(qreal value)
{
    value = qBound(4.0, value, 48.0);
    if (qFuzzyCompare(value + 1.0, m_isometricDepth + 1.0))
        return;
    m_isometricDepth = value;
    emit tuningChanged();
}

void TaskbarLayout::setIsometricRise(qreal value)
{
    value = qBound(0.0, value, 24.0);
    if (qFuzzyCompare(value + 1.0, m_isometricRise + 1.0))
        return;
    m_isometricRise = value;
    emit tuningChanged();
}

void TaskbarLayout::setIsometricOverlap(qreal value)
{
    value = qBound(0.08, value, 0.62);
    if (qFuzzyCompare(value + 1.0, m_isometricOverlap + 1.0))
        return;
    m_isometricOverlap = value;
    emit tuningChanged();
}

void TaskbarLayout::setIsometricRiseCap(int value)
{
    value = qBound(0, value, 12);
    if (value == m_isometricRiseCap)
        return;
    m_isometricRiseCap = value;
    emit tuningChanged();
}

void TaskbarLayout::setIsometricPreset(const QString &value)
{
    applyIsometricPreset(value);
}

void TaskbarLayout::applyIsometricPreset(const QString &value)
{
    const QString name = normalizePreset(value);
    if (name.isEmpty())
        return;
    m_isometricPreset = name;
    m_isometricFace = 30;
    m_isometricPitch = 30;
    m_isometricYaw = 0;
    if (name == QLatin1String("reference")) {
        m_isometricThickness = 4;
        m_isometricDepth = 22;
        m_isometricRise = 14;
        m_isometricOverlap = 0.42;
        m_isometricRiseCap = 8;
    } else {
        m_isometricThickness = 4;
        m_isometricDepth = 18;
        m_isometricRise = 11;
        m_isometricOverlap = 0.34;
        m_isometricRiseCap = 3;
    }
    emit tuningChanged();
}

void TaskbarLayout::setPerspectiveYaw(qreal value)
{
    value = qBound(8.0, value, 70.0);
    if (qFuzzyCompare(value + 1.0, m_perspectiveYaw + 1.0))
        return;
    m_perspectiveYaw = value;
    emit tuningChanged();
}

void TaskbarLayout::setPerspectivePitch(qreal value)
{
    value = qBound(0.0, value, 30.0);
    if (qFuzzyCompare(value + 1.0, m_perspectivePitch + 1.0))
        return;
    m_perspectivePitch = value;
    emit tuningChanged();
}

void TaskbarLayout::setCameraDistance(qreal value)
{
    value = qBound(80.0, value, 2400.0);
    if (qFuzzyCompare(value + 1.0, m_cameraDistance + 1.0))
        return;
    m_cameraDistance = value;
    emit tuningChanged();
}

void TaskbarLayout::setOrientation(const QString &value)
{
    const QString name = value.trimmed().toLower() == QLatin1String("vertical")
                             ? QStringLiteral("vertical")
                             : QStringLiteral("horizontal");
    if (name == m_orientation)
        return;
    m_orientation = name;
    emit tuningChanged();
}

void TaskbarLayout::setMirror(bool value)
{
    if (value == m_mirror)
        return;
    m_mirror = value;
    emit tuningChanged();
}

qreal TaskbarLayout::projectedOverflow(qreal faceHeight, qreal faceWidth) const
{
    const QVariantMap projected = projectIsometric(faceWidth, faceHeight, m_isometricFace, m_isometricThickness);
    const qreal extraH = projected.value(QStringLiteral("height")).toDouble() - faceHeight;
    const qreal extraW = projected.value(QStringLiteral("width")).toDouble() - faceWidth;
    const qreal extra = m_orientation == QLatin1String("vertical") ? extraW : extraH;
    const bool spatialRise = m_isometricPreset == QLatin1String("reference");
    const qreal rise = spatialRise ? m_isometricRise * qMax(0, m_isometricRiseCap) : 0;
    return qMax<qreal>(0, extra + rise + 16);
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
    const bool isometric = angledLayout && angled == QLatin1String("isometric");
    const qreal overlap = compact ? overlapFor(layout, count, isometric ? m_isometricOverlap : 0) : 0;
    const qreal minStrip = compact ? 36 : 0;
    const int focused = (focus >= 0 && focus < count) ? focus : -1;
    const int hovered = (hover >= 0 && hover < count) ? hover : -1;
    QVector<qreal> projectedW;
    QVector<qreal> projectedH;
    QVector<qreal> yaws;
    QVector<qreal> pitches;
    QVector<QVariantList> polygons;
    projectedW.reserve(count);
    projectedH.reserve(count);
    yaws.reserve(count);
    pitches.reserve(count);
    polygons.reserve(count);

    for (int i = 0; i < count; ++i) {
        qreal yaw = 0;
        qreal pitch = 0;
        QVariantList polygon;
        qreal width = w[i];
        qreal height = h[i];
        if (isometric) {
            const QVariantMap projected = projectIsometric(w[i], h[i], m_isometricFace, m_isometricThickness);
            width = projected.value(QStringLiteral("width")).toDouble();
            height = projected.value(QStringLiteral("height")).toDouble();
            pitch = m_isometricFace;
            polygon = projected.value(QStringLiteral("polygon")).toList();
            if (m_mirror) {
                QVariantList flipped;
                for (const QVariant &value : polygon) {
                    const QVariantList pair = value.toList();
                    if (pair.size() < 2)
                        continue;
                    flipped << QVariant(point(width - pair[0].toDouble(), pair[1].toDouble()));
                }
                polygon = flipped;
            }
        } else if (angledLayout) {
            const int centre = focused >= 0 ? focused : (count - 1) / 2;
            yaw = qBound(-m_perspectiveYaw, 12.0 * (i - centre), m_perspectiveYaw);
            pitch = m_perspectivePitch;
            if (i == focused) {
                yaw *= 0.45;
                pitch *= 0.45;
            }
            const QRectF bounds = projectBounds(w[i], h[i], yaw, pitch, 0, true, m_cameraDistance);
            width = bounds.width();
            height = bounds.height();
        }
        yaws.push_back(yaw);
        pitches.push_back(pitch);
        projectedW.push_back(width);
        projectedH.push_back(height);
        polygons.push_back(polygon);
    }

    const bool vertical = m_orientation == QLatin1String("vertical");
    qreal x = 0;
    for (int i = 0; i < count; ++i) {
        const qreal span = vertical ? (angledLayout ? projectedH[i] : h[i])
                                    : (angledLayout ? projectedW[i] : w[i]);
        if (i > 0) {
            const qreal previous = vertical ? (angledLayout ? projectedH[i - 1] : h[i - 1])
                                            : (angledLayout ? projectedW[i - 1] : w[i - 1]);
            qreal step = previous + spacing;
            if (compact) {
                step = qMax(minStrip, previous * (1.0 - overlap));
                if (isometric)
                    step += m_isometricDepth * 0.35;
                if (focused == i - 1)
                    step = qMax(step, qMin(previous + spacing, previous * 0.78 + spacing));
            }
            x += step;
        }
        qreal z = i;
        if (isometric)
            // Horizontal rows keep earlier cards in front. On a vertical bar the
            // title sits at the top of each card, so later cards come forward
            // and leave that identifying strip visible.
            z = vertical ? (i + 1) : (count - i);
        if (i == focused)
            z = count + 2;
        else if (i == hovered)
            z = count + 1;
        else if (!isometric && focused >= 0)
            z = count - std::abs(i - focused);
        // The Taskbar preset mounts every blade on one housing edge. Cumulative
        // rise remains available only on the experimental Reference preset.
        const bool spatialRise = isometric && m_isometricPreset == QLatin1String("reference");
        const int riseSteps = spatialRise ? qMin(i, m_isometricRiseCap) : 0;
        const qreal rise = riseSteps * m_isometricRise;
        QVariantList hitPolygon;
        for (const QVariant &value : polygons[i]) {
            const QVariantList pair = value.toList();
            if (pair.size() < 2)
                continue;
            if (vertical)
                hitPolygon << QVariant(point(pair[0].toDouble() + (m_mirror ? -rise : rise),
                                             x + pair[1].toDouble()));
            else
                hitPolygon << QVariant(point(x + pair[0].toDouble(), pair[1].toDouble() - rise));
        }
        QVariantMap cell;
        cell.insert(QStringLiteral("x"), vertical ? (m_mirror ? -rise : rise) : x);
        cell.insert(QStringLiteral("y"), vertical ? x : -rise);
        cell.insert(QStringLiteral("z"), z);
        cell.insert(QStringLiteral("yaw"), yaws[i]);
        cell.insert(QStringLiteral("pitch"), pitches[i]);
        cell.insert(QStringLiteral("roll"), 0);
        cell.insert(QStringLiteral("face"), isometric ? m_isometricFace : 0);
        cell.insert(QStringLiteral("thickness"), isometric ? m_isometricThickness : 0);
        cell.insert(QStringLiteral("raised"), i == focused || i == hovered);
        cell.insert(QStringLiteral("cardWidth"), w[i]);
        cell.insert(QStringLiteral("cardHeight"), h[i]);
        cell.insert(QStringLiteral("projectedWidth"), projectedW[i]);
        cell.insert(QStringLiteral("projectedHeight"), projectedH[i]);
        cell.insert(QStringLiteral("hitX"), vertical ? (m_mirror ? -rise : rise) : x);
        cell.insert(QStringLiteral("hitY"), vertical ? x : -rise);
        cell.insert(QStringLiteral("hitWidth"), vertical ? projectedW[i] : span);
        cell.insert(QStringLiteral("hitHeight"), vertical ? span : projectedH[i]);
        cell.insert(QStringLiteral("hitPolygon"), hitPolygon);
        cell.insert(QStringLiteral("along"), x);
        cell.insert(QStringLiteral("span"), span);
        placed.push_back(cell);
        if (i == count - 1)
            x += span;
    }
    return placed;
}

bool TaskbarLayout::containsPoint(const QVariantMap &card, qreal x, qreal y) const
{
    const QVariantList polygon = card.value(QStringLiteral("hitPolygon")).toList();
    if (!polygon.isEmpty())
        return containsPolygon(polygon, x, y);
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
