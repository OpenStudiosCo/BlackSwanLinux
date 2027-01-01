#include "taskbarmetrics.h"

#include <QPoint>
#include <QPolygon>
#include <QRect>
#include <QRegion>
#include <QWindow>
#include <QtGlobal>
#include <cmath>

namespace {

qreal lerp(qreal a, qreal b, qreal t)
{
    return a + (b - a) * t;
}

qreal alongHeight(int height, qreal small, qreal medium, qreal large, qreal spacious)
{
    if (height <= 80)
        return small;
    if (height <= 104)
        return lerp(small, medium, (height - 80) / 24.0);
    if (height <= 136)
        return lerp(medium, large, (height - 104) / 32.0);
    if (height <= 168)
        return lerp(large, spacious, (height - 136) / 32.0);
    return spacious + (height - 168) * 0.08;
}

int iround(qreal value)
{
    return int(std::lround(value));
}

} // namespace

TaskbarMetrics::TaskbarMetrics(QObject *parent)
    : QObject(parent)
{
}

QString TaskbarMetrics::normalizeComposition(const QString &value)
{
    const QString name = value.trimmed().toLower();
    if (name == QLatin1String("compact") || name == QLatin1String("full-width")
        || name == QLatin1String("floating-islands"))
        return name;
    return {};
}

QString TaskbarMetrics::heightPreset(int height)
{
    if (height <= 92)
        return QStringLiteral("small");
    if (height <= 120)
        return QStringLiteral("medium");
    if (height <= 152)
        return QStringLiteral("large");
    return QStringLiteral("spacious");
}

int TaskbarMetrics::presetHeight(const QString &preset)
{
    const QString name = preset.trimmed().toLower();
    if (name == QLatin1String("small"))
        return 80;
    if (name == QLatin1String("medium"))
        return 104;
    if (name == QLatin1String("large"))
        return 136;
    if (name == QLatin1String("spacious"))
        return 168;
    return 0;
}

bool TaskbarMetrics::floatingComposition(const QString &composition)
{
    return normalizeComposition(composition) != QLatin1String("full-width");
}

QString TaskbarMetrics::normalizeEdge(const QString &value)
{
    const QString name = value.trimmed().toLower();
    if (name == QLatin1String("bottom") || name == QLatin1String("top")
        || name == QLatin1String("left") || name == QLatin1String("right"))
        return name;
    return {};
}

bool TaskbarMetrics::verticalEdge(const QString &edge)
{
    const QString name = normalizeEdge(edge);
    return name == QLatin1String("left") || name == QLatin1String("right");
}

int TaskbarMetrics::adaptiveThickness(qreal screenWidth, qreal screenHeight, bool vertical)
{
    Q_UNUSED(screenWidth);
    // Height is the scale signal that matches the starting 720p/1080p/1200p/4K targets.
    const qreal basis = screenHeight;
    qreal thickness = 80;
    if (basis <= 720)
        thickness = 80;
    else if (basis <= 1080)
        thickness = lerp(80, 104, (basis - 720) / 360.0);
    else if (basis <= 1200)
        thickness = lerp(104, 120, (basis - 1080) / 120.0);
    else if (basis <= 1440)
        thickness = lerp(120, 152, (basis - 1200) / 240.0);
    else if (basis <= 2160)
        thickness = lerp(152, 216, (basis - 1440) / 720.0);
    else
        thickness = 216 + (basis - 2160) * 0.02;
    // Landscape previews need extra cross-axis room on a vertical bar.
    if (vertical)
        thickness *= 1.18;
    return qBound(80, iround(thickness), 216);
}

QVariantMap TaskbarMetrics::placeIslands(qreal screenWidth, qreal leftWidth, qreal centreWidth,
                                         qreal rightWidth, qreal edge, qreal gap) const
{
    QVariantMap placed;
    const qreal leftX = edge;
    const qreal rightX = qMax(edge, screenWidth - edge - rightWidth);
    placed.insert(QStringLiteral("leftX"), leftX);
    placed.insert(QStringLiteral("rightX"), rightX);
    placed.insert(QStringLiteral("leftWidth"), leftWidth);
    placed.insert(QStringLiteral("rightWidth"), rightWidth);

    const bool centreVisible = centreWidth > 1;
    placed.insert(QStringLiteral("centreVisible"), centreVisible);
    if (!centreVisible) {
        placed.insert(QStringLiteral("centreX"), (screenWidth - 0) / 2.0);
        placed.insert(QStringLiteral("centreWidth"), 0);
        placed.insert(QStringLiteral("shifted"), false);
        return placed;
    }

    const qreal minX = leftX + leftWidth + gap;
    const qreal maxRight = rightX - gap;
    qreal width = centreWidth;
    const qreal available = qMax<qreal>(0, maxRight - minX);
    if (width > available)
        width = available;
    qreal ideal = (screenWidth - width) / 2.0;
    qreal x = ideal;
    bool shifted = false;
    if (x < minX) {
        x = minX;
        shifted = true;
    }
    if (x + width > maxRight) {
        x = qMax(minX, maxRight - width);
        shifted = true;
    }
    if (x < edge)
        x = edge;
    placed.insert(QStringLiteral("centreX"), x);
    placed.insert(QStringLiteral("centreWidth"), width);
    placed.insert(QStringLiteral("shifted"), shifted);
    placed.insert(QStringLiteral("available"), available);
    return placed;
}

QVariantMap TaskbarMetrics::compute(const QVariantMap &input) const
{
    const QString composition = normalizeComposition(input.value(QStringLiteral("composition")).toString());
    const QString arrangement = composition.isEmpty() ? QStringLiteral("compact") : composition;
    const QString edgeName = normalizeEdge(input.value(QStringLiteral("edge")).toString());
    const QString screenEdge = edgeName.isEmpty() ? QStringLiteral("bottom") : edgeName;
    const bool vertical = verticalEdge(screenEdge);
    const qreal screenWidth = qMax<qreal>(320, input.value(QStringLiteral("screenWidth"), 1280).toDouble());
    const qreal screenHeight = qMax<qreal>(240, input.value(QStringLiteral("screenHeight"), 720).toDouble());
    const bool adaptive = input.value(QStringLiteral("adaptive")).toBool()
                          || input.value(QStringLiteral("sizing")).toString() == QLatin1String("adaptive");
    const int requested = qBound(72, input.value(QStringLiteral("height"), 136).toInt(), 220);
    const int height = adaptive ? adaptiveThickness(screenWidth, screenHeight, vertical) : requested;
    const int margin = qBound(0, input.value(QStringLiteral("margin"), 6).toInt(), 32);
    const qreal tasksImplicit = qMax<qreal>(0, input.value(QStringLiteral("tasksImplicit"), 0).toDouble());
    const int taskCount = qMax(0, input.value(QStringLiteral("taskCount"), 0).toInt());
    const qreal systemImplicit = qMax<qreal>(0, input.value(QStringLiteral("systemImplicit"), 0).toDouble());
    const qreal debugWidth = qMax<qreal>(0, input.value(QStringLiteral("debugWidth"), 0).toDouble());
    const bool overlayOpen = input.value(QStringLiteral("overlayOpen")).toBool();

    const bool floating = floatingComposition(arrangement);
    const bool islands = arrangement == QLatin1String("floating-islands");
    const bool fullWidth = arrangement == QLatin1String("full-width");
    const int bottomMargin = floating ? qMax(4, margin) : 0;
    const int chromeHeight = floating ? qMax(64, height - 12) : height;
    const int pad = qMax(6, iround(chromeHeight * 0.08));
    const int spacing = qMax(4, iround(chromeHeight * 0.06));
    const int islandGap = qMax(10, spacing + 4);
    const int edge = floating ? qMax(8, margin + 6) : qMax(8, pad);
    const int launcher = qMax(40, chromeHeight - pad * 2);
    const int launcherIcon = qBound(18, iround(launcher * 0.58), launcher - 10);
    const bool launcherLabel = height >= 136 && launcher >= 72;
    const int clockPx = qBound(16, iround(alongHeight(height, 18, 22, 28, 34)), 40);
    const int datePx = qBound(10, iround(alongHeight(height, 11, 12, 14, 16)), 20);
    const int trayIcon = qBound(16, iround(alongHeight(height, 20, 24, 28, 32)), 36);
    const int trayHit = qMax(trayIcon + 8, iround(alongHeight(height, 28, 32, 36, 40)));
    const int showDesktop = qMax(28, iround(alongHeight(height, 28, 32, 36, 42)));
    const int splitHeight = qMax(24, chromeHeight - pad * 3);
    const bool twoRow = height >= 160;
    const int previewPad = qMax(4, iround(chromeHeight * 0.06));
    const qreal previewInner = qMax<qreal>(24, chromeHeight - previewPad * 2);
    const int radius = qBound(4, iround(alongHeight(height, 5, 6, 8, 10)), 14);
    const int clockWidth = qMax(iround(clockPx * 3.6), iround(datePx * 7.2));

    const qreal primaryExtent = vertical ? screenHeight : screenWidth;
    const qreal surfaceWidth = fullWidth || islands ? primaryExtent
                                                    : qMax<qreal>(64, primaryExtent - 24);
    const qreal surfaceHeight = height;

    const qreal servicesWidth = launcher;
    qreal systemWidth = systemImplicit > 0 ? systemImplicit
                                           : clockWidth + trayHit * 3 + showDesktop + spacing * 4;
    systemWidth += debugWidth;

    const qreal minTasks = taskCount > 0 ? qMax<qreal>(48, previewInner) : 0;
    const qreal compactContent = pad + servicesWidth + spacing + 1 + spacing
                                 + (taskCount > 0 ? qMax(tasksImplicit, minTasks) : 48)
                                 + spacing + 1 + systemWidth + pad;
    const qreal compactMin = pad + servicesWidth + spacing + 1 + 48 + spacing + 1 + systemWidth + pad;
    const qreal compactMax = surfaceWidth;
    qreal chromeWidth = qBound(compactMin, compactContent, compactMax);
    qreal chromeX = (surfaceWidth - chromeWidth) / 2.0;
    qreal chromeY = floating ? qMax<qreal>(0, surfaceHeight - bottomMargin - chromeHeight) : 0;

    QVariantMap left;
    QVariantMap centre;
    QVariantMap right;
    bool centreVisible = taskCount > 0;

    if (fullWidth) {
        chromeX = 0;
        chromeWidth = surfaceWidth;
        chromeY = 0;
        centreVisible = true;
    } else if (islands) {
        const qreal leftWidth = pad + servicesWidth + pad;
        const qreal rightWidth = pad + systemWidth + pad;
        qreal centreWidth = 0;
        if (centreVisible)
            centreWidth = qMax(minTasks + pad * 2, tasksImplicit + pad * 2);
        const QVariantMap placed = placeIslands(surfaceWidth, leftWidth, centreWidth, rightWidth, edge, islandGap);
        left.insert(QStringLiteral("x"), placed.value(QStringLiteral("leftX")));
        left.insert(QStringLiteral("y"), chromeY);
        left.insert(QStringLiteral("width"), leftWidth);
        left.insert(QStringLiteral("height"), chromeHeight);
        right.insert(QStringLiteral("x"), placed.value(QStringLiteral("rightX")));
        right.insert(QStringLiteral("y"), chromeY);
        right.insert(QStringLiteral("width"), rightWidth);
        right.insert(QStringLiteral("height"), chromeHeight);
        centre.insert(QStringLiteral("x"), placed.value(QStringLiteral("centreX")));
        centre.insert(QStringLiteral("y"), chromeY);
        centre.insert(QStringLiteral("width"), placed.value(QStringLiteral("centreWidth")));
        centre.insert(QStringLiteral("height"), chromeHeight);
        centreVisible = placed.value(QStringLiteral("centreVisible")).toBool()
                        && placed.value(QStringLiteral("centreWidth")).toDouble() > 1;
        chromeX = centreVisible ? placed.value(QStringLiteral("centreX")).toDouble() : leftWidth;
        chromeWidth = centreVisible ? placed.value(QStringLiteral("centreWidth")).toDouble() : leftWidth;
    } else {
        left.insert(QStringLiteral("x"), chromeX);
        left.insert(QStringLiteral("y"), chromeY);
        left.insert(QStringLiteral("width"), chromeWidth);
        left.insert(QStringLiteral("height"), chromeHeight);
        centre = left;
        right = left;
        centreVisible = true;
    }

    const qreal reserved = height;
    QVariantMap out;
    out.insert(QStringLiteral("composition"), arrangement);
    out.insert(QStringLiteral("screenEdge"), screenEdge);
    out.insert(QStringLiteral("orientation"), vertical ? QStringLiteral("vertical") : QStringLiteral("horizontal"));
    out.insert(QStringLiteral("vertical"), vertical);
    out.insert(QStringLiteral("adaptive"), adaptive);
    out.insert(QStringLiteral("preset"), adaptive ? QStringLiteral("adaptive") : heightPreset(height));
    out.insert(QStringLiteral("height"), height);
    out.insert(QStringLiteral("thickness"), height);
    out.insert(QStringLiteral("primaryExtent"), surfaceWidth);
    out.insert(QStringLiteral("crossExtent"), height);
    out.insert(QStringLiteral("floating"), floating);
    out.insert(QStringLiteral("islands"), islands);
    out.insert(QStringLiteral("fullWidth"), fullWidth);
    out.insert(QStringLiteral("surfaceWidth"), surfaceWidth);
    out.insert(QStringLiteral("surfaceHeight"), surfaceHeight + (overlayOpen ? 0 : 0));
    out.insert(QStringLiteral("exclusiveZone"), reserved);
    out.insert(QStringLiteral("chromeHeight"), chromeHeight);
    out.insert(QStringLiteral("chromeWidth"), chromeWidth);
    out.insert(QStringLiteral("chromeX"), chromeX);
    out.insert(QStringLiteral("chromeY"), chromeY);
    out.insert(QStringLiteral("bottomMargin"), bottomMargin);
    out.insert(QStringLiteral("pad"), pad);
    out.insert(QStringLiteral("spacing"), spacing);
    out.insert(QStringLiteral("islandGap"), islandGap);
    out.insert(QStringLiteral("edge"), edge);
    out.insert(QStringLiteral("launcher"), launcher);
    out.insert(QStringLiteral("launcherIcon"), launcherIcon);
    out.insert(QStringLiteral("launcherLabel"), launcherLabel);
    out.insert(QStringLiteral("clockPx"), clockPx);
    out.insert(QStringLiteral("datePx"), datePx);
    out.insert(QStringLiteral("trayIcon"), trayIcon);
    out.insert(QStringLiteral("trayHit"), trayHit);
    out.insert(QStringLiteral("showDesktop"), showDesktop);
    out.insert(QStringLiteral("splitHeight"), splitHeight);
    out.insert(QStringLiteral("twoRow"), twoRow);
    out.insert(QStringLiteral("previewPad"), previewPad);
    out.insert(QStringLiteral("previewInner"), previewInner);
    out.insert(QStringLiteral("radius"), radius);
    out.insert(QStringLiteral("clockWidth"), clockWidth);
    out.insert(QStringLiteral("servicesWidth"), servicesWidth);
    out.insert(QStringLiteral("systemWidth"), systemWidth);
    out.insert(QStringLiteral("tasksMin"), minTasks);
    out.insert(QStringLiteral("centreVisible"), centreVisible);
    out.insert(QStringLiteral("left"), left);
    out.insert(QStringLiteral("centre"), centre);
    out.insert(QStringLiteral("right"), right);
    const qreal reservedCross = vertical ? screenWidth : screenHeight;
    out.insert(QStringLiteral("reservedPercent"), reservedCross > 0 ? (reserved / reservedCross) * 100.0 : 0);
    out.insert(QStringLiteral("workAreaHeight"), vertical ? screenHeight : qMax<qreal>(0, screenHeight - reserved));
    out.insert(QStringLiteral("workAreaWidth"), vertical ? qMax<qreal>(0, screenWidth - reserved) : screenWidth);
    out.insert(QStringLiteral("inward"), screenEdge == QLatin1String("top") || screenEdge == QLatin1String("left")
                                            ? 1 : -1);
    out.insert(QStringLiteral("screenWidth"), screenWidth);
    out.insert(QStringLiteral("screenHeight"), screenHeight);
    return out;
}

void TaskbarMetrics::applyInputMask(QObject *object, const QVariantList &rects) const
{
    auto *window = qobject_cast<QWindow *>(object);
    if (!window)
        return;
    if (rects.isEmpty()) {
        window->setMask(QRegion());
        return;
    }
    QRegion region;
    for (const QVariant &value : rects) {
        const QVariantList parts = value.toList();
        if (parts.size() >= 4 && parts.last().toString() == QLatin1String("polygon")) {
            QPolygon polygon;
            for (int i = 0; i < parts.size() - 1; ++i) {
                const QVariantList pair = parts[i].toList();
                if (pair.size() < 2)
                    continue;
                polygon << QPoint(iround(pair[0].toDouble()), iround(pair[1].toDouble()));
            }
            if (polygon.size() >= 3)
                region += QRegion(polygon);
            continue;
        }
        if (parts.size() < 4)
            continue;
        const QRect rect(iround(parts[0].toDouble()), iround(parts[1].toDouble()),
                         qMax(1, iround(parts[2].toDouble())), qMax(1, iround(parts[3].toDouble())));
        region += rect;
    }
    window->setMask(region);
}
