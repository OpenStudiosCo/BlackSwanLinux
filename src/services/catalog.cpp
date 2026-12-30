#include "catalog.h"

#include "desktopfile.h"

#include <QDir>
#include <QFileInfo>
#include <QStandardPaths>

namespace {

struct Candidate {
    const char *id;
    QStringList desktopIds;
};

const Candidate kApplications[] = {
    {"konsole", {QStringLiteral("org.kde.konsole"), QStringLiteral("konsole")}},
    {"dolphin", {QStringLiteral("org.kde.dolphin"), QStringLiteral("dolphin")}},
    {"firefox", {QStringLiteral("firefox"), QStringLiteral("firefox-esr")}},
    {"systemsettings", {QStringLiteral("systemsettings"), QStringLiteral("kdesystemsettings")}},
    {"kate", {QStringLiteral("org.kde.kate"), QStringLiteral("kate"), QStringLiteral("org.kde.kwrite"),
              QStringLiteral("kwrite")}},
    {"mpv", {QStringLiteral("mpv")}},
};

QVariantMap listed(const QString &id, const QString &name, const QString &icon, const QVariantMap &launch)
{
    QVariantMap item = launch;
    item.insert(QStringLiteral("id"), id);
    item.insert(QStringLiteral("name"), name);
    item.insert(QStringLiteral("icon"), icon);
    return item;
}

} // namespace

ApplicationCatalog::ApplicationCatalog(QObject *parent)
    : QObject(parent)
{
    refresh();
}

void ApplicationCatalog::setSearchPaths(const QStringList &paths)
{
    m_searchPaths = paths;
    refresh();
}

void ApplicationCatalog::setWorkloadBinary(const QString &path)
{
    m_workloadBinary = path;
    refresh();
}

QStringList ApplicationCatalog::applicationDirs() const
{
    if (!m_searchPaths.isEmpty())
        return m_searchPaths;
    QStringList dirs;
    const QString dataHome = QStandardPaths::writableLocation(QStandardPaths::GenericDataLocation);
    if (!dataHome.isEmpty())
        dirs << dataHome + QStringLiteral("/applications");
    for (const QString &dir : QStandardPaths::standardLocations(QStandardPaths::GenericDataLocation))
        dirs << dir + QStringLiteral("/applications");
    dirs.removeDuplicates();
    return dirs;
}

QString ApplicationCatalog::findDesktopFile(const QString &desktopId) const
{
    const QString fileName = desktopId.endsWith(QLatin1String(".desktop")) ? desktopId
                                                                          : desktopId + QStringLiteral(".desktop");
    for (const QString &dir : applicationDirs()) {
        const QString path = dir + QLatin1Char('/') + fileName;
        if (QFileInfo::exists(path))
            return path;
    }
    return {};
}

QVariantMap ApplicationCatalog::desktopApplication(const QString &id, const QStringList &desktopIds) const
{
    for (const QString &desktopId : desktopIds) {
        const QString path = findDesktopFile(desktopId);
        if (path.isEmpty())
            continue;
        const DesktopEntry entry = readDesktopEntry(path);
        if (!desktopEntryAvailable(entry))
            continue;
        QVariantMap launch;
        launch.insert(QStringLiteral("kind"), QStringLiteral("desktop"));
        launch.insert(QStringLiteral("desktopFile"), path);
        launch.insert(QStringLiteral("exec"), entry.exec);
        launch.insert(QStringLiteral("workingDirectory"), entry.workingDirectory);
        return listed(id, entry.name.isEmpty() ? desktopId : entry.name,
                      entry.icon.isEmpty() ? QStringLiteral("application-x-executable") : entry.icon, launch);
    }
    return {};
}

QString ApplicationCatalog::workloadBinary() const
{
    if (!m_workloadBinary.isEmpty())
        return QFileInfo(m_workloadBinary).isExecutable() ? QFileInfo(m_workloadBinary).absoluteFilePath() : QString();
    const QString repo = qEnvironmentVariable("BLACKSWAN_REPO");
    const QStringList candidates = {
        repo.isEmpty() ? QString() : repo + QStringLiteral("/build/workloads/glwork"),
        QStringLiteral("/home/repo/build/workloads/glwork"),
        QDir::homePath() + QStringLiteral("/BlackSwanLinux/build/workloads/glwork"),
    };
    for (const QString &path : candidates) {
        if (!path.isEmpty() && QFileInfo(path).isExecutable())
            return QFileInfo(path).absoluteFilePath();
    }
    return {};
}

QVariantMap ApplicationCatalog::workloadApplication(const QString &id, const QString &name, const QString &mode,
                                                    const QStringList &extra) const
{
    const QString binary = workloadBinary();
    if (binary.isEmpty())
        return {};
    QStringList command{binary, mode, QStringLiteral("--size"), QStringLiteral("640x400")};
    command += extra;
    QVariantMap launch;
    launch.insert(QStringLiteral("kind"), QStringLiteral("command"));
    launch.insert(QStringLiteral("command"), command);
    return listed(id, name, QStringLiteral("applications-graphics"), launch);
}

void ApplicationCatalog::refresh()
{
    QVariantList next;
    for (const Candidate &candidate : kApplications) {
        const QVariantMap item = desktopApplication(QLatin1String(candidate.id), candidate.desktopIds);
        if (!item.isEmpty())
            next << item;
    }
    const QVariantMap cube = workloadApplication(QStringLiteral("gl-cube"), QStringLiteral("OpenGL Cube"),
                                                 QStringLiteral("cube"), {});
    const QVariantMap swarm = workloadApplication(QStringLiteral("gl-swarm"), QStringLiteral("OpenGL Swarm"),
                                                  QStringLiteral("swarm"),
                                                  {QStringLiteral("--count"), QStringLiteral("2000")});
    const QVariantMap field = workloadApplication(QStringLiteral("gl-field"), QStringLiteral("OpenGL Field"),
                                                  QStringLiteral("field"),
                                                  {QStringLiteral("--complexity"), QStringLiteral("light")});
    const QVariantMap workloads[] = {cube, swarm, field};
    for (const QVariantMap &item : workloads) {
        if (!item.isEmpty())
            next << item;
    }
    if (next == m_applications)
        return;
    m_applications = next;
    emit applicationsChanged();
}

QVariantMap ApplicationCatalog::application(const QString &id) const
{
    for (const QVariant &value : m_applications) {
        const QVariantMap item = value.toMap();
        if (item.value(QStringLiteral("id")).toString() == id)
            return item;
    }
    return {};
}
