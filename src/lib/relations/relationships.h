// Small application, window and process relationship model.
//
// Identities stay distinct. Ambiguous evidence is reported rather than
// assigned. Process identity is pid plus start time.
#pragma once

#include <QHash>
#include <QObject>
#include <QSet>
#include <QString>
#include <QVariantList>
#include <QVariantMap>
#include <QVector>

class RelationModel : public QObject
{
    Q_OBJECT
    Q_PROPERTY(QVariantList windows READ windows WRITE setWindows NOTIFY changed)
    Q_PROPERTY(QVariantList processes READ processes WRITE setProcesses NOTIFY changed)
    Q_PROPERTY(QVariantList applications READ applications WRITE setApplications NOTIFY changed)

public:
    explicit RelationModel(QObject *parent = nullptr);

    QVariantList windows() const { return m_windows; }
    void setWindows(const QVariantList &windows);
    QVariantList processes() const { return m_processes; }
    void setProcesses(const QVariantList &processes);
    QVariantList applications() const { return m_applications; }
    void setApplications(const QVariantList &applications);

    Q_INVOKABLE QVariantList overview() const;
    Q_INVOKABLE QVariantMap details(const QString &kind, const QString &id) const;
    Q_INVOKABLE QVariantMap windowRelation(const QString &windowId) const;
    Q_INVOKABLE QVariantMap processRelation(int pid) const;

Q_SIGNALS:
    void changed();

private:
    struct Process {
        int pid = 0;
        int ppid = 0;
        qint64 start = 0;
        QString name;
        QString exe;
        QString command;
        QString user;
        int uid = -1;
        double cpu = 0;
        qint64 rss = 0;
        bool owned = false;
    };

    struct Window {
        QString id;
        QString title;
        QString application;
        QString appId;
        int pid = 0;
        qint64 start = 0;
        bool minimized = false;
        bool active = false;
        int workspace = 0;
        QString representation;
        bool hidden = false;
    };

    struct Application {
        QString id;
        QString name;
        QString icon;
    };

    QVector<Process> processRecords() const;
    QVector<Window> windowRecords() const;
    QHash<QString, Application> applicationRecords() const;
    const Process *processByPid(const QVector<Process> &records, int pid) const;
    QString catalogueMatch(const Window &window, const QHash<QString, Application> &apps) const;
    QString processConfidence(const Window &window, const Process *process) const;

    QVariantList m_windows;
    QVariantList m_processes;
    QVariantList m_applications;
};
