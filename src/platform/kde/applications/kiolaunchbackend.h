// Application launching through KIO jobs and KService identities.
#pragma once

#include "applicationlaunchbackend.h"

#include <QHash>

class QTimer;

class KioLaunchBackend : public ApplicationLaunchBackend
{
    Q_OBJECT

public:
    explicit KioLaunchBackend(QObject *parent = nullptr);

    bool launchApplication(const QString &id, const QList<QUrl> &urls = {}, const QString &action = {}) override;
    bool canOpenNewWindow(const QString &id) const override;
    bool openNewWindow(const QString &id) override;
    bool launchCommand(const QStringList &command, const QString &workingDirectory = {}) override;
    bool launchTerminal(const QString &workingDirectory = {}) override;
    bool openResource(const QUrl &url) override;

private:
    void watch(QObject *job, const QString &id);
    QString newWindowAction(const QString &id) const;

    QHash<QString, quint64> m_generation;
};
