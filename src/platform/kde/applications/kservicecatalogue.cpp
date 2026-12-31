#include "kservicecatalogue.h"

#include "applicationidentity.h"

#include <KApplicationTrader>
#include <KDesktopFile>
#include <KService>
#include <KShell>
#include <KSycoca>
#include <QDir>
#include <QFileInfo>
#include <QStandardPaths>

#include <algorithm>

namespace {

QString kindOf(const KService::Ptr &service)
{
    return service->terminal() ? QStringLiteral("terminal") : QStringLiteral("graphical");
}

QString desktopPath(const KService::Ptr &service)
{
    const QString entry = service->entryPath();
    if (entry.isEmpty())
        return {};
    if (QFileInfo(entry).isAbsolute())
        return entry;
    return QStandardPaths::locate(QStandardPaths::ApplicationsLocation, entry);
}

QString executableName(const QString &exec)
{
    const QStringList args = KShell::splitArgs(exec);
    if (args.isEmpty())
        return {};
    QString name = args.constFirst();
    if (name == QLatin1String("env") && args.size() > 1)
        name = args.at(1);
    return name;
}

bool commandAvailable(const QString &exec)
{
    const QString name = executableName(exec);
    if (name.isEmpty())
        return false;
    if (name.contains(QLatin1Char('/')))
        return QFileInfo(name).isExecutable();
    return !QStandardPaths::findExecutable(name).isEmpty();
}

bool listed(const KService::Ptr &service)
{
    if (!service || !service->isValid() || service->isDeleted())
        return false;
    if (service->noDisplay() || !service->showInCurrentDesktop() || !service->showOnCurrentPlatform())
        return false;
    if (service->categories().contains(QLatin1String("X-BlackSwan-Internal")))
        return false;

    const QString path = desktopPath(service);
    if (!path.isEmpty()) {
        KDesktopFile desktop(path);
        if (!desktop.tryExec())
            return false;
    } else {
        const QString tryExec = service->property<QString>(QStringLiteral("TryExec"));
        if (!tryExec.isEmpty() && QStandardPaths::findExecutable(tryExec).isEmpty()
            && !QFileInfo(tryExec).isExecutable())
            return false;
    }

    const bool dbus = service->property<bool>(QStringLiteral("DBusActivatable"));
    if (!service->exec().isEmpty())
        return commandAvailable(service->exec());
    return dbus;
}

QString identityOf(const KService::Ptr &service)
{
    QString id = applicationIdentity(service->storageId());
    if (id.isEmpty())
        id = applicationIdentity(service->desktopEntryName());
    return id;
}

bool supportsNewWindow(const KService::Ptr &service)
{
    if (service->property<bool>(QStringLiteral("SingleMainWindow"))
        || service->property<bool>(QStringLiteral("X-GNOME-SingleWindow")))
        return false;
    return !service->exec().isEmpty() || service->property<bool>(QStringLiteral("DBusActivatable"));
}

} // namespace

KServiceCatalogue::KServiceCatalogue(QObject *parent)
    : ApplicationCatalogue(parent)
{
    connect(KSycoca::self(), &KSycoca::databaseChanged, this, &KServiceCatalogue::refresh);
    refresh();
}

void KServiceCatalogue::setSearchPaths(const QStringList &paths)
{
    m_searchPaths = paths;
    if (!paths.isEmpty()) {
        const QFileInfo info(paths.constFirst());
        const QString root = info.fileName() == QLatin1String("applications") ? info.absolutePath() : info.absoluteFilePath();
        qputenv("XDG_DATA_HOME", root.toUtf8());
        qputenv("XDG_DATA_DIRS", root.toUtf8());
    }
    refresh();
}

void KServiceCatalogue::refresh()
{
    KSycoca::self()->ensureCacheValid();
    if (!KSycoca::isAvailable()) {
        publish(false, QStringLiteral("application cache unavailable"), programs(), {});
        return;
    }

    QVariantList next;
    QHash<QString, QVariantMap> records;
    const KService::List services = KApplicationTrader::query([](const KService::Ptr &service) {
        return listed(service);
    });
    for (const KService::Ptr &service : services) {
        const QString id = identityOf(service);
        if (id.isEmpty() || records.contains(id))
            continue;
        const QString name = service->name().isEmpty() ? id : service->name();
        const QString icon = service->icon().isEmpty() ? QStringLiteral("application-x-executable") : service->icon();
        const QVariantMap item{
            {QStringLiteral("id"), id},
            {QStringLiteral("name"), name},
            {QStringLiteral("comment"), service->comment()},
            {QStringLiteral("icon"), icon},
            {QStringLiteral("kind"), kindOf(service)},
        };
        next << item;
        records.insert(id, QVariantMap{
                               {QStringLiteral("id"), id},
                               {QStringLiteral("kind"), QStringLiteral("desktop")},
                               {QStringLiteral("supportsNewWindow"), supportsNewWindow(service)},
                           });
    }
    std::sort(next.begin(), next.end(), [](const QVariant &a, const QVariant &b) {
        return a.toMap().value(QStringLiteral("name")).toString().localeAwareCompare(
                   b.toMap().value(QStringLiteral("name")).toString())
            < 0;
    });
    publish(true, {}, next, records);
}
