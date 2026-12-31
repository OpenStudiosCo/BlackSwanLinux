#include "fakesystemmonitor.h"

FakeSystemMonitor::FakeSystemMonitor(QObject *parent)
    : QObject(parent)
{
}

void FakeSystemMonitor::setSampling(bool sampling)
{
    if (m_sampling == sampling)
        return;
    m_sampling = sampling;
    emit samplingChanged();
}

void FakeSystemMonitor::setProcessesAvailable(bool available)
{
    m_processesAvailable = available;
    if (!available)
        m_processes.clear();
    emit updated();
}

void FakeSystemMonitor::setResourcesAvailable(bool available)
{
    m_resourcesAvailable = available;
    emit updated();
}

void FakeSystemMonitor::setSystemdAvailable(bool available)
{
    m_systemdAvailable = available;
    if (!available)
        m_units.clear();
    emit updated();
}

void FakeSystemMonitor::setProcesses(const QVariantList &processes)
{
    m_processes = processes;
    m_processesAvailable = true;
    emit updated();
}

QVariantMap FakeSystemMonitor::process(int pid) const
{
    for (const QVariant &value : m_processes) {
        const QVariantMap item = value.toMap();
        if (item.value(QStringLiteral("pid")).toInt() == pid)
            return item;
    }
    return {};
}
