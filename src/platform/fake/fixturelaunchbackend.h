// Launch backend used to replace the production KIO adapter in tests.
#pragma once

#include "applicationlaunchbackend.h"

#include <QHash>
#include <QSet>

class FixtureLaunchBackend : public ApplicationLaunchBackend
{
    Q_OBJECT

public:
    explicit FixtureLaunchBackend(QObject *parent = nullptr);

    void setLaunchable(const QStringList &ids);
    void setUnavailable(const QString &id);
    void setFailing(const QString &id, const QString &reason);
    void setDelayMs(int delayMs);
    void setNewWindow(const QString &id, bool allowed);
    QString lastTerminalDirectory() const { return m_terminalDirectory; }
    QStringList launched() const { return m_launched; }

    bool launchApplication(const QString &id, const QList<QUrl> &urls = {}, const QString &action = {}) override;
    bool canOpenNewWindow(const QString &id) const override;
    bool openNewWindow(const QString &id) override;
    bool launchCommand(const QStringList &command, const QString &workingDirectory = {}) override;
    bool launchTerminal(const QString &workingDirectory = {}) override;
    bool openResource(const QUrl &url) override;

private:
    void complete(const QString &id, bool ok, const QString &reason);

    QSet<QString> m_launchable;
    QSet<QString> m_unavailable;
    QHash<QString, QString> m_failing;
    QHash<QString, bool> m_newWindow;
    QStringList m_launched;
    QString m_terminalDirectory;
    int m_delayMs = 0;
    quint64 m_generation = 0;
};
