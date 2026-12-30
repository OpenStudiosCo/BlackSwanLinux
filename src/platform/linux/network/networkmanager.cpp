#include "networkmanager.h"

#include <QDBusConnectionInterface>
#include <QDBusInterface>
#include <QDBusObjectPath>
#include <QDBusReply>
#include <QVariantMap>

namespace {

QList<QDBusObjectPath> objectPaths(const QVariant &value)
{
    if (value.canConvert<QDBusArgument>())
        return qdbus_cast<QList<QDBusObjectPath>>(value.value<QDBusArgument>());
    return qdbus_cast<QList<QDBusObjectPath>>(value);
}

QDBusObjectPath objectPath(const QVariant &value)
{
    if (value.canConvert<QDBusObjectPath>())
        return value.value<QDBusObjectPath>();
    if (value.canConvert<QDBusArgument>())
        return qdbus_cast<QDBusObjectPath>(value.value<QDBusArgument>());
    return {};
}

QString deviceKind(uint type)
{
    switch (type) {
    case 1: return QStringLiteral("ethernet");
    case 2: return QStringLiteral("wifi");
    default: return QStringLiteral("other");
    }
}

bool present(QDBusConnection &bus)
{
    return bus.isConnected() && bus.interface()
        && bus.interface()->isServiceRegistered(QStringLiteral("org.freedesktop.NetworkManager"));
}

} // namespace

NetworkManagerProvider::NetworkManagerProvider(QObject *parent)
    : NetworkProvider(parent)
    , m_bus(QDBusConnection::systemBus())
{
    watch();
    refresh();
}

void NetworkManagerProvider::watch()
{
    if (!m_bus.isConnected())
        return;
    m_bus.connect(QStringLiteral("org.freedesktop.NetworkManager"),
                  QStringLiteral("/org/freedesktop/NetworkManager"),
                  QStringLiteral("org.freedesktop.DBus.Properties"),
                  QStringLiteral("PropertiesChanged"), this, SLOT(propertiesChanged()));
    m_bus.connect(QStringLiteral("org.freedesktop.NetworkManager"),
                  QStringLiteral("/org/freedesktop/NetworkManager"),
                  QStringLiteral("org.freedesktop.NetworkManager"),
                  QStringLiteral("StateChanged"), this, SLOT(propertiesChanged()));
    m_bus.connect(QStringLiteral("org.freedesktop.DBus"), QStringLiteral("/org/freedesktop/DBus"),
                  QStringLiteral("org.freedesktop.DBus"), QStringLiteral("NameOwnerChanged"),
                  this, SLOT(propertiesChanged()));
}

void NetworkManagerProvider::propertiesChanged()
{
    refresh();
}

void NetworkManagerProvider::refresh()
{
    m_available = false;
    m_connected = false;
    m_kind.clear();
    m_name.clear();
    m_strength = -1;
    m_networks.clear();
    if (!present(m_bus)) {
        emit changed();
        return;
    }
    QDBusInterface manager(QStringLiteral("org.freedesktop.NetworkManager"),
                           QStringLiteral("/org/freedesktop/NetworkManager"),
                           QStringLiteral("org.freedesktop.NetworkManager"), m_bus);
    if (!manager.isValid()) {
        emit changed();
        return;
    }
    m_available = true;
    const uint state = manager.property("State").toUInt();
    m_connected = state >= 50;
    const QDBusObjectPath primary = objectPath(manager.property("PrimaryConnection"));
    if (!primary.path().isEmpty() && primary.path() != QLatin1String("/")) {
        QDBusInterface active(QStringLiteral("org.freedesktop.NetworkManager"), primary.path(),
                              QStringLiteral("org.freedesktop.NetworkManager.Connection.Active"), m_bus);
        m_name = active.property("Id").toString();
        const QString type = active.property("Type").toString();
        if (type.contains(QLatin1String("wireless")))
            m_kind = QStringLiteral("wifi");
        else if (type.contains(QLatin1String("ethernet")))
            m_kind = QStringLiteral("ethernet");
        else
            m_kind = type;
        const QList<QDBusObjectPath> devices = objectPaths(active.property("Devices"));
        if (!devices.isEmpty()) {
            QDBusInterface device(QStringLiteral("org.freedesktop.NetworkManager"), devices.first().path(),
                                  QStringLiteral("org.freedesktop.NetworkManager.Device"), m_bus);
            const uint deviceType = device.property("DeviceType").toUInt();
            if (m_kind.isEmpty())
                m_kind = deviceKind(deviceType);
            if (deviceType == 2) {
                QDBusInterface wifi(QStringLiteral("org.freedesktop.NetworkManager"), devices.first().path(),
                                    QStringLiteral("org.freedesktop.NetworkManager.Device.Wireless"), m_bus);
                const QDBusObjectPath ap = objectPath(wifi.property("ActiveAccessPoint"));
                if (!ap.path().isEmpty() && ap.path() != QLatin1String("/")) {
                    QDBusInterface point(QStringLiteral("org.freedesktop.NetworkManager"), ap.path(),
                                         QStringLiteral("org.freedesktop.NetworkManager.AccessPoint"), m_bus);
                    m_strength = point.property("Strength").toInt();
                    if (m_name.isEmpty())
                        m_name = QString::fromUtf8(point.property("Ssid").toByteArray());
                }
                const QList<QDBusObjectPath> points = objectPaths(wifi.property("AccessPoints"));
                for (const QDBusObjectPath &path : points) {
                    QDBusInterface point(QStringLiteral("org.freedesktop.NetworkManager"), path.path(),
                                         QStringLiteral("org.freedesktop.NetworkManager.AccessPoint"), m_bus);
                    const QString ssid = QString::fromUtf8(point.property("Ssid").toByteArray());
                    if (ssid.isEmpty())
                        continue;
                    m_networks.append(QVariantMap{{QStringLiteral("name"), ssid},
                                                  {QStringLiteral("strength"), point.property("Strength").toInt()}});
                }
            }
        }
    }
    emit changed();
}

void NetworkManagerProvider::requestScan()
{
    if (!present(m_bus))
        return;
    QDBusInterface manager(QStringLiteral("org.freedesktop.NetworkManager"),
                           QStringLiteral("/org/freedesktop/NetworkManager"),
                           QStringLiteral("org.freedesktop.NetworkManager"), m_bus);
    const QDBusReply<QList<QDBusObjectPath>> devices = manager.call(QStringLiteral("GetDevices"));
    if (!devices.isValid())
        return;
    for (const QDBusObjectPath &path : devices.value()) {
        QDBusInterface device(QStringLiteral("org.freedesktop.NetworkManager"), path.path(),
                              QStringLiteral("org.freedesktop.NetworkManager.Device"), m_bus);
        if (device.property("DeviceType").toUInt() != 2)
            continue;
        QDBusInterface wifi(QStringLiteral("org.freedesktop.NetworkManager"), path.path(),
                            QStringLiteral("org.freedesktop.NetworkManager.Device.Wireless"), m_bus);
        wifi.call(QStringLiteral("RequestScan"), QVariantMap());
    }
    refresh();
}
