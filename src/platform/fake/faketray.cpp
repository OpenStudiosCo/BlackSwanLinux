#include "faketray.h"

FakeAudio::FakeAudio(QObject *parent)
    : AudioProvider(parent)
{
    restart();
}

void FakeAudio::restart()
{
    m_available = true;
    m_deviceId = QStringLiteral("fake-output");
    m_deviceName = QStringLiteral("Test Output");
    m_volume = 0.6;
    m_muted = false;
    m_devices = {QVariantMap{{QStringLiteral("id"), m_deviceId}, {QStringLiteral("name"), m_deviceName}},
                 QVariantMap{{QStringLiteral("id"), QStringLiteral("fake-headphones")},
                             {QStringLiteral("name"), QStringLiteral("Test Headphones")}}};
    emit changed();
}

void FakeAudio::setAvailable(bool available)
{
    m_available = available;
    emit changed();
}

void FakeAudio::setVolume(qreal volume)
{
    m_volume = qBound(0.0, volume, 1.0);
    emit changed();
}

void FakeAudio::setMuted(bool muted)
{
    m_muted = muted;
    emit changed();
}

void FakeAudio::setDevice(const QString &id)
{
    for (const QVariant &entry : m_devices) {
        const QVariantMap device = entry.toMap();
        if (device.value(QStringLiteral("id")).toString() == id) {
            m_deviceId = id;
            m_deviceName = device.value(QStringLiteral("name")).toString();
            emit changed();
            return;
        }
    }
}

FakeNetwork::FakeNetwork(QObject *parent)
    : NetworkProvider(parent)
{
    restart();
}

void FakeNetwork::restart()
{
    m_available = true;
    m_connected = true;
    m_kind = QStringLiteral("wifi");
    m_name = QStringLiteral("Test Network");
    m_strength = 72;
    m_networks = {QVariantMap{{QStringLiteral("name"), m_name}, {QStringLiteral("strength"), m_strength}}};
    emit changed();
}

void FakeNetwork::setAvailable(bool available)
{
    m_available = available;
    if (!available) {
        m_connected = false;
        m_name.clear();
        m_kind.clear();
        m_strength = -1;
        m_networks.clear();
    }
    emit changed();
}

void FakeNetwork::setState(bool connected, const QString &kind, const QString &name, int strength)
{
    m_available = true;
    m_connected = connected;
    m_kind = kind;
    m_name = name;
    m_strength = strength;
    emit changed();
}

FakePower::FakePower(QObject *parent)
    : PowerProvider(parent)
{
    restart();
}

void FakePower::restart()
{
    m_available = true;
    m_present = true;
    m_onBattery = true;
    m_charging = false;
    m_percentage = 82;
    m_remaining = 5400;
    m_devices = {QVariantMap{{QStringLiteral("name"), QStringLiteral("Battery")},
                             {QStringLiteral("percentage"), m_percentage}}};
    emit changed();
}

void FakePower::setAvailable(bool available)
{
    m_available = available;
    if (!available) {
        m_present = false;
        m_percentage = -1;
        m_remaining = -1;
        m_devices.clear();
    }
    emit changed();
}

void FakePower::setState(bool present, bool charging, int percentage, int remaining)
{
    m_available = true;
    m_present = present;
    m_charging = charging;
    m_onBattery = present && !charging;
    m_percentage = percentage;
    m_remaining = remaining;
    emit changed();
}

FakeStatusNotifier::FakeStatusNotifier(QObject *parent)
    : StatusNotifierHost(parent)
{
    m_available = true;
}

void FakeStatusNotifier::restart()
{
    m_available = true;
    m_items.clear();
    m_lastAction.clear();
    publish();
}

void FakeStatusNotifier::publish()
{
    m_overflowCount = qMax(0, m_items.size() - 4);
    emit changed();
}

void FakeStatusNotifier::addItem(const QString &id, const QString &title, const QString &status)
{
    if (status == QLatin1String("Passive"))
        return;
    m_items.append(QVariantMap{{QStringLiteral("id"), id},
                               {QStringLiteral("title"), title},
                               {QStringLiteral("status"), status},
                               {QStringLiteral("icon"), QStringLiteral("application-x-executable")},
                               {QStringLiteral("tooltip"), title}});
    publish();
}

void FakeStatusNotifier::removeItem(const QString &id)
{
    for (int i = 0; i < m_items.size(); ++i) {
        if (m_items[i].toMap().value(QStringLiteral("id")).toString() == id) {
            m_items.removeAt(i);
            publish();
            return;
        }
    }
}

void FakeStatusNotifier::activate(const QString &id)
{
    m_lastAction = QStringLiteral("activate:") + id;
}

void FakeStatusNotifier::secondaryActivate(const QString &id)
{
    m_lastAction = QStringLiteral("secondary:") + id;
}

QVariantList FakeStatusNotifier::menu(const QString &id)
{
    return {QVariantMap{{QStringLiteral("id"), 1}, {QStringLiteral("text"), QStringLiteral("Open ") + id}},
            QVariantMap{{QStringLiteral("id"), 2}, {QStringLiteral("text"), QStringLiteral("Quit ") + id}}};
}

void FakeStatusNotifier::triggerMenu(const QString &id, int menuId)
{
    m_lastAction = QStringLiteral("menu:%1:%2").arg(id).arg(menuId);
}
