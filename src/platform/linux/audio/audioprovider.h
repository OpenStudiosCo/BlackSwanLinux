// Neutral audio state for the tray. Backends fill this contract.
#pragma once

#include <QObject>
#include <QString>
#include <QVariantList>

class AudioProvider : public QObject
{
    Q_OBJECT
    Q_PROPERTY(bool available READ available NOTIFY changed)
    Q_PROPERTY(QString deviceName READ deviceName NOTIFY changed)
    Q_PROPERTY(QString deviceId READ deviceId NOTIFY changed)
    Q_PROPERTY(qreal volume READ volume NOTIFY changed)
    Q_PROPERTY(bool muted READ muted NOTIFY changed)
    Q_PROPERTY(QVariantList devices READ devices NOTIFY changed)

public:
    using QObject::QObject;

    bool available() const { return m_available; }
    QString deviceName() const { return m_deviceName; }
    QString deviceId() const { return m_deviceId; }
    qreal volume() const { return m_volume; }
    bool muted() const { return m_muted; }
    QVariantList devices() const { return m_devices; }

    Q_INVOKABLE virtual void setVolume(qreal volume) = 0;
    Q_INVOKABLE virtual void setMuted(bool muted) = 0;
    Q_INVOKABLE virtual void setDevice(const QString &id) = 0;
    Q_INVOKABLE virtual void refresh() {}

Q_SIGNALS:
    void changed();

protected:
    bool m_available = false;
    QString m_deviceName;
    QString m_deviceId;
    qreal m_volume = 0;
    bool m_muted = false;
    QVariantList m_devices;
};
