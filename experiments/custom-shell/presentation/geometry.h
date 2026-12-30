// Narrow interface to the KWin geometry script.
//
// KWin scripts can only call out over D-Bus. The script therefore waits on
// next(), which the shell answers with queued commands, and reports results
// through report().
#pragma once

#include <QDBusContext>
#include <QDBusMessage>
#include <QElapsedTimer>
#include <QJsonArray>
#include <QJsonObject>
#include <QObject>
#include <QTimer>

class GeometryBridge : public QObject, protected QDBusContext
{
    Q_OBJECT
    Q_CLASSINFO("D-Bus Interface", "org.blackswan.Presentation")

public:
    explicit GeometryBridge(QObject *parent = nullptr);
    ~GeometryBridge() override;

    bool start(const QString &script);
    bool connected() const { return m_connected; }
    void send(const QJsonObject &command);

public Q_SLOTS:
    QString next(const QString &hello);
    void report(const QString &events);

Q_SIGNALS:
    void connectedChanged();
    void event(const QJsonObject &event);

private:
    void flush();
    void loadScript();
    void runScripts();
    void watch();
    void recover();
    void setConnected(bool v);

    QString m_script;
    QTimer m_watch;
    QElapsedTimer m_seen;
    int m_attempts = 0;
    bool m_loading = false;
    QJsonArray m_queue;
    QDBusMessage m_waiting;
    bool m_hasWaiting = false;
    bool m_connected = false;
    bool m_registered = false;
    QTimer m_timeout;
};
