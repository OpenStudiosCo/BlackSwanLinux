// Reads live process, resource, session and service information.
//
// Sampling runs only while a management view asks for it. Unavailable
// systemd or GPU sources are reported as unavailable rather than invented.
#pragma once

#include <QHash>
#include <QObject>
#include <QTimer>
#include <QVariantList>
#include <QVariantMap>

class SystemMonitor : public QObject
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
    explicit SystemMonitor(QObject *parent = nullptr);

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
    bool systemdMutable() const { return m_systemdMutable; }

    Q_INVOKABLE void refresh();
    Q_INVOKABLE QVariantMap process(int pid) const;
    Q_INVOKABLE bool endProcess(int pid);
    Q_INVOKABLE bool setStartupEnabled(const QString &id, bool enabled);
    Q_INVOKABLE bool unitAction(const QString &name, const QString &action);
    Q_INVOKABLE QVariantList settingsModules() const;

Q_SIGNALS:
    void samplingChanged();
    void updated();

private:
    void sample();
    void readProcesses();
    void readResources();
    void readUnits();
    void readStartup();
    void readUsers();

    QTimer m_timer;
    bool m_sampling = false;
    bool m_processesAvailable = false;
    bool m_resourcesAvailable = false;
    bool m_systemdAvailable = false;
    bool m_systemdMutable = false;
    QVariantMap m_resources;
    QVariantList m_processes;
    QVariantList m_units;
    QVariantList m_startup;
    QVariantList m_users;
    QHash<int, qint64> m_lastCpu;
    qint64 m_lastTotalCpu = 0;
    qint64 m_lastIdleCpu = 0;
    qint64 m_lastDisk = 0;
    qint64 m_lastNet = 0;
};
