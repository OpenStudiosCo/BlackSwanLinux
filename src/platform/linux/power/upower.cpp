#include "upower.h"

#include <QDBusConnectionInterface>
#include <QDBusInterface>
#include <QDBusObjectPath>
#include <QDBusReply>
#include <QVariantMap>

namespace {

QString stateName(uint state)
{
    switch (state) {
    case 1: return QStringLiteral("charging");
    case 2: return QStringLiteral("discharging");
    case 4: return QStringLiteral("full");
    case 5: return QStringLiteral("pending-charge");
    case 6: return QStringLiteral("pending-discharge");
    default: return QStringLiteral("unknown");
    }
}

bool servicePresent(QDBusConnection &bus)
{
    return bus.isConnected() && bus.interface()
        && bus.interface()->isServiceRegistered(QStringLiteral("org.freedesktop.UPower"));
}

} // namespace

UPowerProvider::UPowerProvider(QObject *parent)
    : PowerProvider(parent)
    , m_bus(QDBusConnection::systemBus())
{
    if (m_bus.isConnected()) {
        m_bus.connect(QStringLiteral("org.freedesktop.UPower"),
                      QStringLiteral("/org/freedesktop/UPower"),
                      QStringLiteral("org.freedesktop.DBus.Properties"),
                      QStringLiteral("PropertiesChanged"), this, SLOT(propertiesChanged()));
        m_bus.connect(QStringLiteral("org.freedesktop.UPower"),
                      QStringLiteral("/org/freedesktop/UPower/devices/DisplayDevice"),
                      QStringLiteral("org.freedesktop.DBus.Properties"),
                      QStringLiteral("PropertiesChanged"), this, SLOT(propertiesChanged()));
        m_bus.connect(QStringLiteral("org.freedesktop.DBus"), QStringLiteral("/org/freedesktop/DBus"),
                      QStringLiteral("org.freedesktop.DBus"), QStringLiteral("NameOwnerChanged"),
                      this, SLOT(propertiesChanged()));
        m_bus.connect(QStringLiteral("org.freedesktop.UPower"),
                      QStringLiteral("/org/freedesktop/UPower"),
                      QStringLiteral("org.freedesktop.UPower"),
                      QStringLiteral("DeviceAdded"), this, SLOT(propertiesChanged()));
        m_bus.connect(QStringLiteral("org.freedesktop.UPower"),
                      QStringLiteral("/org/freedesktop/UPower"),
                      QStringLiteral("org.freedesktop.UPower"),
                      QStringLiteral("DeviceRemoved"), this, SLOT(propertiesChanged()));
    }
    refresh();
}

void UPowerProvider::propertiesChanged()
{
    refresh();
}

void UPowerProvider::refresh()
{
    m_available = false;
    m_present = false;
    m_onBattery = false;
    m_charging = false;
    m_percentage = -1;
    m_remaining = -1;
    m_devices.clear();
    if (!servicePresent(m_bus)) {
        emit changed();
        return;
    }
    QDBusInterface upower(QStringLiteral("org.freedesktop.UPower"),
                          QStringLiteral("/org/freedesktop/UPower"),
                          QStringLiteral("org.freedesktop.UPower"), m_bus);
    if (!upower.isValid()) {
        emit changed();
        return;
    }
    m_available = true;
    m_onBattery = upower.property("OnBattery").toBool();
    QDBusInterface display(QStringLiteral("org.freedesktop.UPower"),
                           QStringLiteral("/org/freedesktop/UPower/devices/DisplayDevice"),
                           QStringLiteral("org.freedesktop.UPower.Device"), m_bus);
    if (display.isValid() && display.property("IsPresent").toBool()) {
        m_present = true;
        m_percentage = qRound(display.property("Percentage").toDouble());
        const uint state = display.property("State").toUInt();
        m_charging = state == 1 || state == 5;
        const qint64 empty = display.property("TimeToEmpty").toLongLong();
        const qint64 full = display.property("TimeToFull").toLongLong();
        m_remaining = int(m_charging ? full : empty);
    }
    const QDBusReply<QList<QDBusObjectPath>> devices = upower.call(QStringLiteral("EnumerateDevices"));
    if (devices.isValid()) {
        for (const QDBusObjectPath &path : devices.value()) {
            QDBusInterface device(QStringLiteral("org.freedesktop.UPower"), path.path(),
                                  QStringLiteral("org.freedesktop.UPower.Device"), m_bus);
            const uint type = device.property("Type").toUInt();
            if (type != 2 && type != 3)
                continue;
            m_devices.append(QVariantMap{
                {QStringLiteral("name"), device.property("Model").toString()},
                {QStringLiteral("percentage"), qRound(device.property("Percentage").toDouble())},
                {QStringLiteral("state"), stateName(device.property("State").toUInt())},
            });
            if (!m_present && type == 2 && device.property("IsPresent").toBool()) {
                m_present = true;
                m_percentage = qRound(device.property("Percentage").toDouble());
            }
        }
    }
    emit changed();
}
