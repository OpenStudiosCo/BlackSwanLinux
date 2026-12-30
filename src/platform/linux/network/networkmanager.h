// NetworkManager state over the system D-Bus.
#pragma once

#include "networkprovider.h"

#include <QDBusConnection>

class NetworkManagerProvider : public NetworkProvider
{
    Q_OBJECT
public:
    explicit NetworkManagerProvider(QObject *parent = nullptr);
    void requestScan() override;
    void refresh() override;

private Q_SLOTS:
    void propertiesChanged();

private:
    void watch();
    QDBusConnection m_bus;
};
