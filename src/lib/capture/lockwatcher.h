// Follows org.freedesktop.ScreenSaver on a D-Bus connection and feeds LockTracker.
#pragma once

#include "lockstate.h"

#include <QDBusConnection>
#include <QObject>

#include <functional>

class LockWatcher : public QObject
{
    Q_OBJECT

public:
    LockWatcher(const QDBusConnection &bus, blackswan::LockTracker &tracker, std::function<void()> changed,
                QObject *parent);

    // True only inside the experiment sandbox when it explicitly asks to run
    // without a lock service.
    static bool sandboxRequested();

private Q_SLOTS:
    void ownerChanged(const QString &name, const QString &before, const QString &after);
    void activeChanged(bool active);
    void disconnected();

private:
    void follow(const QString &owner);
    void query(blackswan::LockTracker::Token token, int retries);
    void update(const std::function<void()> &change);

    QDBusConnection m_bus;
    blackswan::LockTracker &m_tracker;
    std::function<void()> m_changed;
    QString m_owner;
    bool m_ownerKnown = false;
};
