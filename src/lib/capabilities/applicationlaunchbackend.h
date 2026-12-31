// Platform launch operations used by ApplicationLauncher.
//
// Callers pass a stable application identity, desktop action, resource URL
// or command. Exec strings, D-Bus names and terminal executables stay inside
// the adapter.
#pragma once

#include <QObject>
#include <QString>
#include <QStringList>
#include <QUrl>

class ApplicationLaunchBackend : public QObject
{
    Q_OBJECT

public:
    explicit ApplicationLaunchBackend(QObject *parent = nullptr);

    virtual bool launchApplication(const QString &id, const QList<QUrl> &urls = {},
                                   const QString &action = {}) = 0;
    virtual bool canOpenNewWindow(const QString &id) const = 0;
    virtual bool openNewWindow(const QString &id) = 0;
    virtual bool launchCommand(const QStringList &command, const QString &workingDirectory = {}) = 0;
    virtual bool launchTerminal(const QString &workingDirectory = {}) = 0;
    virtual bool openResource(const QUrl &url) = 0;

Q_SIGNALS:
    void started(const QString &id);
    void failed(const QString &id, const QString &reason);
};
