// System capability stand-in with the same QML properties as SystemMonitor.
#pragma once

#include <QObject>
#include <QVariantList>
#include <QVariantMap>

class FakeSystemMonitor : public QObject
{
    Q_OBJECT
    Q_PROPERTY(bool sampling READ sampling WRITE setSampling NOTIFY samplingChanged)
    Q_PROPERTY(bool processesAvailable READ processesAvailable NOTIFY updated)
    Q_PROPERTY(bool resourcesAvailable READ resourcesAvailable NOTIFY updated)
    Q_PROPERTY(QVariantMap resources READ resources NOTIFY updated)
    Q_PROPERTY(QVariantList processes READ processes NOTIFY updated)
    Q_PROPERTY(QVariantList units READ units NOTIFY updated)
    Q_PROPERTY(QVariantList startup READ startup NOTIFY updated)
    Q_PROPERTY(QVariantList users READ users NOTIFY updated)
    Q_PROPERTY(bool systemdAvailable READ systemdAvailable NOTIFY updated)
    Q_PROPERTY(bool systemdMutable READ systemdMutable NOTIFY updated)

public:
    explicit FakeSystemMonitor(QObject *parent = nullptr);

    bool sampling() const { return m_sampling; }
    void setSampling(bool sampling);
    bool processesAvailable() const { return m_processesAvailable; }
    bool resourcesAvailable() const { return m_resourcesAvailable; }
    QVariantMap resources() const { return m_resources; }
    QVariantList processes() const { return m_processes; }
    QVariantList units() const { return m_units; }
    QVariantList startup() const { return m_startup; }
    QVariantList users() const { return m_users; }
    bool systemdAvailable() const { return m_systemdAvailable; }
    bool systemdMutable() const { return false; }

    void setProcessesAvailable(bool available);
    void setResourcesAvailable(bool available);
    void setSystemdAvailable(bool available);
    void setProcesses(const QVariantList &processes);

    Q_INVOKABLE void refresh() { emit updated(); }
    Q_INVOKABLE QVariantMap process(int pid) const;
    Q_INVOKABLE bool endProcess(int) { return false; }
    Q_INVOKABLE bool setStartupEnabled(const QString &, bool) { return false; }
    Q_INVOKABLE bool unitAction(const QString &, const QString &) { return false; }
    Q_INVOKABLE QVariantList settingsModules() const { return {}; }

Q_SIGNALS:
    void samplingChanged();
    void updated();

private:
    bool m_sampling = false;
    bool m_processesAvailable = true;
    bool m_resourcesAvailable = true;
    bool m_systemdAvailable = false;
    QVariantMap m_resources;
    QVariantList m_processes;
    QVariantList m_units;
    QVariantList m_startup;
    QVariantList m_users;
};
