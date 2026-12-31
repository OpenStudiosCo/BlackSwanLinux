#include "catalog.h"

#include "shortcuts.h"

#include <QDir>
#include <QFileInfo>
#include <QStandardPaths>

namespace {

QVariantMap listed(const QString &id, const QString &name, const QString &icon, const QString &comment = {})
{
    QVariantMap item{
        {QStringLiteral("id"), id},
        {QStringLiteral("name"), name},
        {QStringLiteral("icon"), icon},
    };
    if (!comment.isEmpty())
        item.insert(QStringLiteral("comment"), comment);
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
    if (ApplicationCatalogue *catalogue = activeCatalogue())
        catalogue->setSearchPaths(paths);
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
    return m_catalogue;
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
        return listed(id, item.value(QStringLiteral("name")).toString(), item.value(QStringLiteral("icon")).toString(),
                      item.value(QStringLiteral("comment")).toString());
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
    Q_UNUSED(mode);
    Q_UNUSED(extra);
    return listed(id, name, QStringLiteral("applications-graphics"));
}

void ApplicationCatalog::refresh()
{
    QVariantList next;
    QHash<QString, QString> identities;
    QHash<QString, QStringList> commands;
    for (const ShortcutCandidate &candidate : shortcutCandidates()) {
        ApplicationCatalogue *catalogue = activeCatalogue();
        if (!catalogue || !catalogue->available())
            continue;
        for (const QString &desktopId : candidate.desktopIds) {
            const QVariantMap item = catalogue->application(desktopId);
            if (item.isEmpty())
                continue;
            identities.insert(candidate.id, desktopId);
            next << listed(candidate.id, item.value(QStringLiteral("name")).toString(),
                           item.value(QStringLiteral("icon")).toString(),
                           item.value(QStringLiteral("comment")).toString());
            break;
        }
    }
    auto storeWorkload = [&](const QString &id, const QString &name, const QString &mode, const QStringList &extra) {
        const QString binary = workloadBinary();
        if (binary.isEmpty())
            return;
        QStringList command{binary, mode, QStringLiteral("--size"), QStringLiteral("640x400")};
        command += extra;
        commands.insert(id, command);
        next << listed(id, name, QStringLiteral("applications-graphics"));
    };
    storeWorkload(QStringLiteral("gl-cube"), QStringLiteral("OpenGL Cube"), QStringLiteral("cube"), {});
    storeWorkload(QStringLiteral("gl-swarm"), QStringLiteral("OpenGL Swarm"), QStringLiteral("swarm"),
                  {QStringLiteral("--count"), QStringLiteral("2000")});
    storeWorkload(QStringLiteral("gl-field"), QStringLiteral("OpenGL Field"), QStringLiteral("field"),
                  {QStringLiteral("--complexity"), QStringLiteral("light")});

    if (next == m_applications && identities == m_identities && commands == m_commands)
        return;
    m_applications = next;
    m_identities = identities;
    m_commands = commands;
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

QString ApplicationCatalog::desktopIdentity(const QString &id) const
{
    if (m_identities.contains(id))
        return m_identities.value(id);
    ApplicationCatalogue *catalogue = activeCatalogue();
    if (catalogue && catalogue->contains(id))
        return id;
    return {};
}

QStringList ApplicationCatalog::workloadCommand(const QString &id) const
{
    return m_commands.value(id);
}
