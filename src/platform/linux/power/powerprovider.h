// Neutral power state for the tray.
#pragma once

#include <QObject>
#include <QString>
#include <QVariantList>

class PowerProvider : public QObject
{
    Q_OBJECT
    Q_PROPERTY(bool available READ available NOTIFY changed)
    Q_PROPERTY(bool present READ present NOTIFY changed)
    Q_PROPERTY(bool onBattery READ onBattery NOTIFY changed)
    Q_PROPERTY(bool charging READ charging NOTIFY changed)
    Q_PROPERTY(int percentage READ percentage NOTIFY changed)
    Q_PROPERTY(int remainingSeconds READ remainingSeconds NOTIFY changed)
    Q_PROPERTY(bool low READ low NOTIFY changed)
    Q_PROPERTY(QVariantList devices READ devices NOTIFY changed)

public:
    using QObject::QObject;

    bool available() const { return m_available; }
    bool present() const { return m_present; }
    bool onBattery() const { return m_onBattery; }
    bool charging() const { return m_charging; }
    int percentage() const { return m_percentage; }
    int remainingSeconds() const { return m_remaining; }
    bool low() const { return m_present && m_percentage >= 0 && m_percentage <= 15 && !m_charging; }
    QVariantList devices() const { return m_devices; }

    Q_INVOKABLE virtual void refresh() {}

Q_SIGNALS:
    void changed();

protected:
    bool m_available = false;
    bool m_present = false;
    bool m_onBattery = false;
    bool m_charging = false;
    int m_percentage = -1;
    int m_remaining = -1;
    QVariantList m_devices;
};
