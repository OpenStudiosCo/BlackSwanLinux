#include "catalog.h"

#include "kservicecatalogue.h"
#include "shortcuts.h"

#include <QDir>
#include <QFileInfo>
#include <QStandardPaths>

namespace {

QVariantMap listed(const QString &id, const QString &name, const QString &icon, const QVariantMap &launch)
{
    QVariantMap item = launch;
    item.insert(QStringLiteral("id"), id);
    item.insert(QStringLiteral("name"), name);
    item.insert(QStringLiteral("icon"), icon);
    item.remove(QStringLiteral("exec"));
    item.remove(QStringLiteral("path"));
    item.remove(QStringLiteral("desktopFile"));
    item.remove(QStringLiteral("workingDirectory"));
    item.remove(QStringLiteral("command"));
    return item;
}

} // namespace

ApplicationCatalog::ApplicationCatalog(QObject *parent)
    : QObject(parent)
{
    refresh();
}

void ApplicationCatalog::setCatalogue(ApplicationCatalogue *catalogue)
{
    if (m_catalogue == catalogue)
        return;
    if (m_catalogue)
        disconnect(m_catalogue, &ApplicationCatalogue::changed, this, &ApplicationCatalog::refresh);
    m_catalogue = catalogue;
    if (m_catalogue)
        connect(m_catalogue, &ApplicationCatalogue::changed, this, &ApplicationCatalog::refresh);
    emit catalogueChanged();
    refresh();
}

void ApplicationCatalog::setSearchPaths(const QStringList &paths)
{
    m_searchPaths = paths;
    if (auto *service = qobject_cast<KServiceCatalogue *>(activeCatalogue()))
        service->setSearchPaths(paths);
    else
        refresh();
}

void ApplicationCatalog::setWorkloadBinary(const QString &path)
{
    m_workloadBinary = path;
    refresh();
}

ApplicationCatalogue *ApplicationCatalog::activeCatalogue() const
{
    if (m_catalogue)
        return m_catalogue;
    return m_owned;
}

QVariantMap ApplicationCatalog::desktopApplication(const QString &id, const QStringList &desktopIds) const
{
    ApplicationCatalogue *catalogue = activeCatalogue();
    if (!catalogue)
        return {};
    for (const QString &desktopId : desktopIds) {
        const QVariantMap item = catalogue->application(desktopId);
        if (item.isEmpty())
            continue;
        QVariantMap launch = catalogue->launchRecord(desktopId);
        launch.insert(QStringLiteral("kind"), QStringLiteral("desktop"));
        launch.insert(QStringLiteral("desktopId"), desktopId);
        QVariantMap presentation = listed(id, item.value(QStringLiteral("name")).toString(),
                                          item.value(QStringLiteral("icon")).toString(), launch);
        presentation.insert(QStringLiteral("comment"), item.value(QStringLiteral("comment")));
        return presentation;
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
    if (!m_catalogue && !m_owned) {
        auto *owned = new KServiceCatalogue(this);
        m_owned = owned;
        if (!m_searchPaths.isEmpty())
            owned->setSearchPaths(m_searchPaths);
        connect(m_owned, &ApplicationCatalogue::changed, this, &ApplicationCatalog::refresh);
    }

    QVariantList next;
    QHash<QString, QVariantMap> records;
    for (const ShortcutCandidate &candidate : shortcutCandidates()) {
        ApplicationCatalogue *catalogue = activeCatalogue();
        if (!catalogue)
            continue;
        for (const QString &desktopId : candidate.desktopIds) {
            const QVariantMap item = catalogue->application(desktopId);
            if (item.isEmpty())
                continue;
            QVariantMap launch = catalogue->launchRecord(desktopId);
            launch.insert(QStringLiteral("kind"), QStringLiteral("desktop"));
            launch.insert(QStringLiteral("desktopId"), desktopId);
            records.insert(candidate.id, launch);
            next << listed(candidate.id, item.value(QStringLiteral("name")).toString(),
                           item.value(QStringLiteral("icon")).toString(), launch);
            break;
        }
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
        if (item.isEmpty())
            continue;
        QVariantMap record = item;
        // listed() already stripped command; recover it from the builder.
        next << item;
    }
    // Rebuild workload records with commands intact.
    auto storeWorkload = [&](const QString &id, const QString &name, const QString &mode, const QStringList &extra) {
        const QString binary = workloadBinary();
        if (binary.isEmpty())
            return;
        QStringList command{binary, mode, QStringLiteral("--size"), QStringLiteral("640x400")};
        command += extra;
        records.insert(id, QVariantMap{{QStringLiteral("kind"), QStringLiteral("command")},
                                       {QStringLiteral("command"), command},
                                       {QStringLiteral("name"), name}});
    };
    storeWorkload(QStringLiteral("gl-cube"), QStringLiteral("OpenGL Cube"), QStringLiteral("cube"), {});
    storeWorkload(QStringLiteral("gl-swarm"), QStringLiteral("OpenGL Swarm"), QStringLiteral("swarm"),
                  {QStringLiteral("--count"), QStringLiteral("2000")});
    storeWorkload(QStringLiteral("gl-field"), QStringLiteral("OpenGL Field"), QStringLiteral("field"),
                  {QStringLiteral("--complexity"), QStringLiteral("light")});

    if (next == m_applications && records == m_records)
        return;
    m_applications = next;
    m_records = records;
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

QVariantMap ApplicationCatalog::launchRecord(const QString &id) const
{
    return m_records.value(id);
}
