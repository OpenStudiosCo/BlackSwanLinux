// Test-only control channel for the scheduled shell.
//
// It forwards commands to the bar's command() function and samples rendered
// pixels. Capture is controlled only through the runtime's own interface.
#pragma once

#include <QFile>
#include <QJsonObject>
#include <QObject>
#include <QQuickItem>
#include <QTimer>

class ScheduledHarness : public QObject
{
    Q_OBJECT
    Q_PROPERTY(QQuickItem *bar MEMBER m_bar NOTIFY barChanged)

public:
    explicit ScheduledHarness(QObject *parent = nullptr);

Q_SIGNALS:
    void barChanged();

private:
    QJsonObject command(const QString &verb, const QString &id = {}, const QString &arg = {});
    void poll();
    void reply(const QString &seq, const QJsonObject &obj);
    void hook();

    QQuickItem *m_bar = nullptr;
    QString m_dir;
    QTimer m_timer;
    QFile m_events;
    bool m_hooked = false;
    bool m_sampling = false;
    bool m_grabbing = false;
};
