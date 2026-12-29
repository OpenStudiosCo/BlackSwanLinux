#include "geometry.h"

#include <QDBusConnection>
#include <QDBusPendingCallWatcher>
#include <QDBusPendingReply>
#include <QJsonDocument>

namespace {
const QString Service = QStringLiteral("org.blackswan.Presentation");
const QString Path = QStringLiteral("/Presentation");
const QString Plugin = QStringLiteral("blackswan-geometry");
}

GeometryBridge::GeometryBridge(QObject *parent)
    : QObject(parent)
{
    m_timeout.setSingleShot(true);
    // Well inside the default D-Bus reply timeout.
    m_timeout.setInterval(10000);
    connect(&m_timeout, &QTimer::timeout, this, &GeometryBridge::flush);
}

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
    loadScript(script);
    return true;
}

void GeometryBridge::loadScript(const QString &script)
{
    auto bus = QDBusConnection::sessionBus();
    auto loaded = QDBusMessage::createMethodCall(QStringLiteral("org.kde.KWin"), QStringLiteral("/Scripting"),
                                                 QStringLiteral("org.kde.kwin.Scripting"), QStringLiteral("isScriptLoaded"));
    loaded << Plugin;
    auto *watcher = new QDBusPendingCallWatcher(bus.asyncCall(loaded), this);
    connect(watcher, &QDBusPendingCallWatcher::finished, this, [this, script](QDBusPendingCallWatcher *w) {
        w->deleteLater();
        QDBusPendingReply<bool> reply = *w;
        // A script left by an earlier shell keeps the geometry it saved.
        if (reply.isError() || reply.value())
            return;
        auto load = QDBusMessage::createMethodCall(QStringLiteral("org.kde.KWin"), QStringLiteral("/Scripting"),
                                                   QStringLiteral("org.kde.kwin.Scripting"), QStringLiteral("loadScript"));
        load << script << Plugin;
        auto *loader = new QDBusPendingCallWatcher(QDBusConnection::sessionBus().asyncCall(load), this);
        connect(loader, &QDBusPendingCallWatcher::finished, this, [](QDBusPendingCallWatcher *l) {
            l->deleteLater();
            QDBusPendingReply<int> id = *l;
            if (id.isError() || id.value() < 0)
                return;
            QDBusConnection::sessionBus().asyncCall(QDBusMessage::createMethodCall(
                QStringLiteral("org.kde.KWin"), QStringLiteral("/Scripting/Script%1").arg(id.value()),
                QStringLiteral("org.kde.kwin.Script"), QStringLiteral("run")));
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
    if (!m_connected) {
        m_connected = true;
        Q_EMIT connectedChanged();
    }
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
