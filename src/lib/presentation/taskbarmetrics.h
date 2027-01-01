// Shared taskbar geometry for arrangement, height and responsive layout.
#pragma once

#include <QObject>
#include <QString>
#include <QVariantList>
#include <QVariantMap>

class TaskbarMetrics : public QObject
{
    Q_OBJECT

public:
    explicit TaskbarMetrics(QObject *parent = nullptr);

    static QString normalizeComposition(const QString &value);
    static QString heightPreset(int height);
    static int presetHeight(const QString &preset);
    static bool floatingComposition(const QString &composition);
    static QString normalizeEdge(const QString &value);
    static bool verticalEdge(const QString &edge);
    static int adaptiveThickness(qreal screenWidth, qreal screenHeight, bool vertical);

    Q_INVOKABLE QVariantMap compute(const QVariantMap &input) const;
    Q_INVOKABLE QVariantMap placeIslands(qreal screenWidth, qreal leftWidth, qreal centreWidth,
                                         qreal rightWidth, qreal edge, qreal gap) const;
    Q_INVOKABLE void applyInputMask(QObject *window, const QVariantList &rects) const;
};
