#include "lockwatcher.h"

#include <QDBusMessage>
#include <QDBusPendingCallWatcher>
#include <QDBusPendingReply>
#include <QTimer>

namespace {
const QString Service = QStringLiteral("org.freedesktop.ScreenSaver");
const QString Path = QStringLiteral("/ScreenSaver");
const QString Bus = QStringLiteral("org.freedesktop.DBus");
const QString BusPath = QStringLiteral("/org/freedesktop/DBus");
constexpr int QueryTimeout = 5000;
} // namespace

bool LockWatcher::sandboxRequested()
{
    return qEnvironmentVariable("BLACKSWAN_SANDBOX_LOCK") == QLatin1String("absent")
        && qEnvironmentVariable("BLACKSWAN_RUN") == QLatin1String("/run/blackswan")
        && qEnvironmentVariable("HOME") == QLatin1String("/home/blackswan")
        && qEnvironmentVariable("DBUS_SESSION_BUS_ADDRESS") == QLatin1String("unix:path=/run/user/blackswan/bus");
}

LockWatcher::LockWatcher(const QDBusConnection &bus, blackswan::LockTracker &tracker, std::function<void()> changed,
                         QObject *parent)
    : QObject(parent)
    , m_bus(bus)
    , m_tracker(tracker)
    , m_changed(std::move(changed))
{
    if (!m_bus.isConnected()) {
        m_tracker.busLost();
        return;
    }
    m_bus.connect(QString(), QStringLiteral("/org/freedesktop/DBus/Local"), QStringLiteral("org.freedesktop.DBus.Local"),
                  QStringLiteral("Disconnected"), this, SLOT(disconnected()));
    // Watch for owner changes before asking who owns the service.
    const bool watching = m_bus.connect(Bus, BusPath, Bus, QStringLiteral("NameOwnerChanged"), {Service}, QString(), this,
                                        SLOT(ownerChanged(QString, QString, QString)));
    if (!watching) {
        m_tracker.busLost();
        return;
    }
    QDBusMessage call = QDBusMessage::createMethodCall(Bus, BusPath, Bus, QStringLiteral("GetNameOwner"));
    call << Service;
    auto *watcher = new QDBusPendingCallWatcher(m_bus.asyncCall(call, QueryTimeout), this);
    connect(watcher, &QDBusPendingCallWatcher::finished, this, [this](QDBusPendingCallWatcher *w) {
        w->deleteLater();
        if (m_ownerKnown)
            return;
        QDBusPendingReply<QString> reply = *w;
        if (reply.isValid())
            follow(reply.value());
        else if (reply.error().name() == QLatin1String("org.freedesktop.DBus.Error.NameHasNoOwner"))
            follow(QString());
    });
}

void LockWatcher::update(const std::function<void()> &change)
{
    const auto before = m_tracker.state();
    change();
    if (m_tracker.state() != before)
        m_changed();
}

void LockWatcher::ownerChanged(const QString &name, const QString &, const QString &after)
{
    if (name == Service)
        follow(after);
}

void LockWatcher::follow(const QString &owner)
{
    m_ownerKnown = true;
    if (!m_owner.isEmpty())
        m_bus.disconnect(m_owner, Path, Service, QStringLiteral("ActiveChanged"), this, SLOT(activeChanged(bool)));
    m_owner = owner;
    if (owner.isEmpty()) {
        update([this] { m_tracker.serviceGone(); });
        return;
    }
    blackswan::LockTracker::Token token = 0;
    update([&] { token = m_tracker.serviceAppeared(); });
    // Listen to this owner only, and subscribe before querying so that no
    // change is missed.
    if (!m_bus.connect(owner, Path, Service, QStringLiteral("ActiveChanged"), this, SLOT(activeChanged(bool)))) {
        update([&] { m_tracker.queryFailed(token); });
        return;
    }
    query(token, 3);
}

void LockWatcher::query(blackswan::LockTracker::Token token, int retries)
{
    if (!m_tracker.awaits(token))
        return;
    QDBusMessage call = QDBusMessage::createMethodCall(m_owner, Path, Service, QStringLiteral("GetActive"));
    call.setAutoStartService(false);
    auto *watcher = new QDBusPendingCallWatcher(m_bus.asyncCall(call, QueryTimeout), this);
    connect(watcher, &QDBusPendingCallWatcher::finished, this, [this, token, retries](QDBusPendingCallWatcher *w) {
        w->deleteLater();
        QDBusPendingReply<bool> reply = *w;
        if (reply.isValid()) {
            update([&] { m_tracker.answered(token, reply.value()); });
            return;
        }
        // kscreenlocker claims the name before it registers the object.
        const auto type = reply.error().type();
        if (retries > 0 && (type == QDBusError::UnknownObject || type == QDBusError::UnknownInterface
                            || type == QDBusError::UnknownMethod)) {
            QTimer::singleShot(100, this, [this, token, retries] { query(token, retries - 1); });
            return;
        }
        update([&] { m_tracker.queryFailed(token); });
    });
}

void LockWatcher::activeChanged(bool active)
{
    update([&] { m_tracker.notified(active); });
}

void LockWatcher::disconnected()
{
    m_ownerKnown = true;
    m_owner.clear();
    update([this] { m_tracker.busLost(); });
}
