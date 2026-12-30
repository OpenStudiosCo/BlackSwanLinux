// Neutral network state for the tray.
#pragma once

#include <QObject>
#include <QString>
#include <QVariantList>

class NetworkProvider : public QObject
{
    Q_OBJECT
    Q_PROPERTY(bool available READ available NOTIFY changed)
    Q_PROPERTY(bool connected READ connected NOTIFY changed)
    Q_PROPERTY(QString kind READ kind NOTIFY changed)
    Q_PROPERTY(QString name READ name NOTIFY changed)
    Q_PROPERTY(int strength READ strength NOTIFY changed)
    Q_PROPERTY(QVariantList networks READ networks NOTIFY changed)

public:
    using QObject::QObject;

    bool available() const { return m_available; }
    bool connected() const { return m_connected; }
    QString kind() const { return m_kind; }
    QString name() const { return m_name; }
    int strength() const { return m_strength; }
    QVariantList networks() const { return m_networks; }

    Q_INVOKABLE virtual void requestScan() {}
    Q_INVOKABLE virtual void refresh() {}

Q_SIGNALS:
    void changed();

protected:
    bool m_available = false;
    bool m_connected = false;
    QString m_kind;
    QString m_name;
    int m_strength = -1;
    QVariantList m_networks;
};
