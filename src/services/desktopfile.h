// Minimal XDG desktop-entry reader used by autostart listing and historical field-code tests.
#pragma once

#include <QHash>
#include <QString>
#include <QStringList>
#include <QVariantMap>

struct DesktopEntry {
    QString path;
    QString id;
    QString name;
    QString comment;
    QString icon;
    QString exec;
    QString tryExec;
    QString workingDirectory;
    QString type;
    QStringList onlyShowIn;
    QStringList notShowIn;
    QStringList categories;
    QStringList actions;
    QHash<QString, QString> actionExec;
    bool hidden = false;
    bool noDisplay = false;
    bool terminal = false;
    bool singleMainWindow = false;
};

DesktopEntry readDesktopEntry(const QString &path);
bool desktopEntryAvailable(const DesktopEntry &entry);
QStringList desktopExecCommand(const QString &exec);
QString findExecutable(const QString &name);
QStringList currentDesktops();
QString findDesktopFile(const QString &desktopId);
