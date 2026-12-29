// Minimal XDG desktop-entry reader used by discovery and launching.
#pragma once

#include <QString>
#include <QStringList>
#include <QVariantMap>

struct DesktopEntry {
    QString path;
    QString id;
    QString name;
    QString icon;
    QString exec;
    QString tryExec;
    QString workingDirectory;
    QString type;
    QStringList onlyShowIn;
    QStringList notShowIn;
    bool hidden = false;
    bool noDisplay = false;
    bool terminal = false;
};

DesktopEntry readDesktopEntry(const QString &path);
bool desktopEntryAvailable(const DesktopEntry &entry);
QStringList desktopExecCommand(const QString &exec);
QString findExecutable(const QString &name);
QStringList currentDesktops();
