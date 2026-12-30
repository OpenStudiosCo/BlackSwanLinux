// UPower state over the system D-Bus.
#pragma once

#include "powerprovider.h"

#include <QDBusConnection>

class UPowerProvider : public PowerProvider
{
    Q_OBJECT
public:
    explicit UPowerProvider(QObject *parent = nullptr);
    void refresh() override;

private Q_SLOTS:
    void propertiesChanged();

private:
    QDBusConnection m_bus;
};
