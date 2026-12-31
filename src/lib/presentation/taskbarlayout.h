// Taskbar presentation geometry for Flat, Stacked and Angled layouts.
#pragma once

#include <QObject>
#include <QString>
#include <QVariantList>
#include <QVector>

class TaskbarLayout : public QObject
{
    Q_OBJECT

public:
    explicit TaskbarLayout(QObject *parent = nullptr);

    static QString normalize(const QString &value);

    Q_INVOKABLE QVariantList place(const QString &mode, const QVariantList &widths,
                                   qreal spacing, qreal available, int focus) const;
};
