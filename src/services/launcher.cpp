#include "launcher.h"

#include "desktopfile.h"

#include <QStringList>

ApplicationLauncher::ApplicationLauncher(QObject *parent)
    : QObject(parent)
{
}

void ApplicationLauncher::setCatalog(ApplicationCatalog *catalog)
{
    if (m_catalog == catalog)
        return;
    m_catalog = catalog;
    emit catalogChanged();
}

bool ApplicationLauncher::launch(const QString &id)
{
    if (!m_catalog) {
        emit failed(id, QStringLiteral("no catalog"));
        return false;
    }
    const QVariantMap item = m_catalog->application(id);
    if (item.isEmpty()) {
        emit failed(id, QStringLiteral("unavailable"));
        return false;
    }

    bool started = false;
    if (item.value(QStringLiteral("kind")).toString() == QLatin1String("desktop")) {
        started = startDesktopCommand(item.value(QStringLiteral("exec")).toString(),
                                      item.value(QStringLiteral("workingDirectory")).toString());
    } else {
        started = startCommand(item.value(QStringLiteral("command")).toStringList());
    }
    if (!started) {
        emit failed(id, QStringLiteral("start failed"));
        return false;
    }
    emit launched(id);
    return true;
}

bool ApplicationLauncher::launchFile(const QString &path)
{
    const DesktopEntry entry = readDesktopEntry(path);
    if (entry.terminal && !entry.exec.isEmpty()) {
        QStringList command{QStringLiteral("konsole"), QStringLiteral("-e")};
        command += desktopExecCommand(entry.exec);
        if (!startCommand(command, entry.workingDirectory)) {
            emit failed(path, QStringLiteral("start failed"));
            return false;
        }
        emit launched(path);
        return true;
    }
    if (!desktopEntryAvailable(entry)) {
        emit failed(path, QStringLiteral("unavailable"));
        return false;
    }
    if (!startDesktopCommand(entry.exec, entry.workingDirectory)) {
        emit failed(path, QStringLiteral("start failed"));
        return false;
    }
    emit launched(path);
    return true;
}

bool ApplicationLauncher::canOpenNewWindow(const QString &appId) const
{
    return desktopCanOpenNewWindow(readDesktopEntry(findDesktopFile(appId)));
}

bool ApplicationLauncher::openNewWindow(const QString &appId)
{
    const DesktopEntry entry = readDesktopEntry(findDesktopFile(appId));
    if (!desktopCanOpenNewWindow(entry)) {
        emit failed(appId, QStringLiteral("new window unavailable"));
        return false;
    }
    const QString action = desktopNewWindowExec(entry);
    if (!startDesktopCommand(action.isEmpty() ? entry.exec : action, entry.workingDirectory)) {
        emit failed(appId, QStringLiteral("start failed"));
        return false;
    }
    emit launched(appId);
    return true;
}
