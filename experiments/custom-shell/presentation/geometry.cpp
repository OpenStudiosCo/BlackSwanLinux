#include "geometry.h"

#include <QDBusConnection>
#include <QDBusPendingCallWatcher>
#include <QDBusPendingReply>
#include <QJsonDocument>

#include <functional>

namespace {
const QString Service = QStringLiteral("org.blackswan.Presentation");
const QString Path = QStringLiteral("/Presentation");
const QString Plugin = QStringLiteral("blackswan-geometry");
constexpr int WatchInterval = 2000;
constexpr int SilentLimit = 6000;
constexpr int MaxAttempts = 3;

QDBusPendingCall scripting(const QString &method, const QVariantList &args = {})
{
    auto m = QDBusMessage::createMethodCall(QStringLiteral("org.kde.KWin"), QStringLiteral("/Scripting"),
                                            QStringLiteral("org.kde.kwin.Scripting"), method);
    m.setArguments(args);
    return QDBusConnection::sessionBus().asyncCall(m);
}

template <typename T>
void answer(QObject *context, const QDBusPendingCall &call, std::function<void(bool, T)> done)
{
    auto *w = new QDBusPendingCallWatcher(call, context);
    QObject::connect(w, &QDBusPendingCallWatcher::finished, context, [done](QDBusPendingCallWatcher *w) {
        w->deleteLater();
        QDBusPendingReply<T> reply = *w;
        if (reply.isError()) done(false, T());
        else done(true, reply.value());
    });
}
}

GeometryBridge::GeometryBridge(QObject *parent)
    : QObject(parent)
{
    m_timeout.setSingleShot(true);
    // Well inside the default D-Bus reply timeout.
    m_timeout.setInterval(10000);
    connect(&m_timeout, &QTimer::timeout, this, &GeometryBridge::flush);
    m_watch.setInterval(WatchInterval);
    connect(&m_watch, &QTimer::timeout, this, &GeometryBridge::watch);
}

// The script stays in KWin so that the geometry it saved survives the shell.
// It ends with the compositor.
GeometryBridge::~GeometryBridge()
{
    if (!m_registered)
        return;
    auto bus = QDBusConnection::sessionBus();
    bus.unregisterService(Service);
    bus.unregisterObject(Path);
}

bool GeometryBridge::start(const QString &script)
{
    auto bus = QDBusConnection::sessionBus();
    if (!bus.isConnected() || !bus.registerObject(Path, this, QDBusConnection::ExportAllSlots))
        return false;
    if (!bus.registerService(Service)) {
        bus.unregisterObject(Path);
        return false;
    }
    m_registered = true;
    m_script = script;
    m_seen.start();
    m_watch.start();
    loadScript();
    return true;
}

void GeometryBridge::setConnected(bool v)
{
    if (v == m_connected)
        return;
    m_connected = v;
    Q_EMIT connectedChanged();
}

void GeometryBridge::loadScript()
{
    if (m_loading)
        return;
    m_loading = true;
    ++m_attempts;
    answer<bool>(this, scripting(QStringLiteral("isScriptLoaded"), {Plugin}), [this](bool ok, bool loaded) {
        if (!ok) {
            m_loading = false;
            return;
        }
        // A script left by an earlier shell keeps the geometry it saved.
        if (loaded) {
            runScripts();
            return;
        }
        answer<int>(this, scripting(QStringLiteral("loadScript"), {m_script, Plugin}), [this](bool ok, int) {
            if (ok) runScripts();
            else m_loading = false;
        });
    });
}

// KWin numbers scripts by how many are loaded, so /Scripting/Script<id> can
// belong to another script. start runs every loaded script not yet running.
void GeometryBridge::runScripts()
{
    scripting(QStringLiteral("start"));
    m_loading = false;
}

void GeometryBridge::watch()
{
    if (m_loading)
        return;
    answer<bool>(this, scripting(QStringLiteral("isScriptLoaded"), {Plugin}), [this](bool ok, bool loaded) {
        if (!ok || m_loading)
            return;
        if (m_connected) {
            if (loaded && (m_hasWaiting || m_seen.elapsed() < SilentLimit))
                return;
            // Drop a poll left behind by a script that has gone.
            m_timeout.stop();
            m_hasWaiting = false;
            setConnected(false);
            m_seen.restart();
            if (!loaded) {
                loadScript();
                return;
            }
            recover();
            return;
        }
        if (m_seen.elapsed() < SilentLimit && loaded)
            return;
        if (m_attempts >= MaxAttempts) {
            m_watch.stop();
            qWarning("the KWin geometry script did not connect");
            return;
        }
        m_seen.restart();
        if (loaded) recover();
        else loadScript();
    });
}

// Replace a script that is loaded but does not answer.
void GeometryBridge::recover()
{
    m_loading = true;
    auto *w = new QDBusPendingCallWatcher(scripting(QStringLiteral("unloadScript"), {Plugin}), this);
    connect(w, &QDBusPendingCallWatcher::finished, this, [this](QDBusPendingCallWatcher *w) {
        w->deleteLater();
        // KWin destroys an unloaded script on the next turn of its event loop.
        QTimer::singleShot(200, this, [this] {
            m_loading = false;
            if (!m_connected) loadScript();
        });
    });
}

void GeometryBridge::send(const QJsonObject &command)
{
    m_queue.append(command);
    if (m_hasWaiting)
        flush();
}

void GeometryBridge::flush()
{
    if (!m_hasWaiting)
        return;
    m_timeout.stop();
    m_seen.restart();
    const QString payload = QString::fromUtf8(QJsonDocument(m_queue).toJson(QJsonDocument::Compact));
    m_queue = QJsonArray();
    QDBusConnection::sessionBus().send(m_waiting.createReply(payload));
    m_hasWaiting = false;
}

QString GeometryBridge::next(const QString &hello)
{
    if (!calledFromDBus())
        return QStringLiteral("[]");
    flush();
    if (!hello.isEmpty())
        report(hello);
    m_seen.restart();
    m_attempts = 0;
    if (!m_watch.isActive())
        m_watch.start();
    setConnected(true);
    setDelayedReply(true);
    m_waiting = message();
    m_hasWaiting = true;
    if (!m_queue.isEmpty())
        flush();
    else
        m_timeout.start();
    return QString();
}

void GeometryBridge::report(const QString &events)
{
    const QJsonArray list = QJsonDocument::fromJson(events.toUtf8()).array();
    for (const auto &value : list)
        Q_EMIT event(value.toObject());
}
