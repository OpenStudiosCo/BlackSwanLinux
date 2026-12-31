#include "kpreferredapplications.h"

#include "applicationidentity.h"

#include <KApplicationTrader>
#include <KConfigGroup>
#include <KService>
#include <QFileInfo>
#include <QStandardPaths>

namespace {

QString identityOf(const KService::Ptr &service)
{
    if (!service)
        return {};
    QString id = applicationIdentity(service->storageId());
    if (id.isEmpty())
        id = applicationIdentity(service->desktopEntryName());
    return id;
}

QString desktopFromBinary(const QString &value)
{
    if (value.isEmpty())
        return {};
    const QString trimmed = value.trimmed();
    if (trimmed.contains(QLatin1Char('/'))) {
        const QFileInfo info(trimmed);
        return applicationIdentity(info.completeBaseName());
    }
    if (trimmed.endsWith(QLatin1String(".desktop")))
        return applicationIdentity(trimmed);
    KService::Ptr byName = KService::serviceByDesktopName(trimmed);
    if (byName)
        return identityOf(byName);
    KService::Ptr byStorage = KService::serviceByStorageId(trimmed);
    if (!byStorage)
        byStorage = KService::serviceByStorageId(trimmed + QLatin1String(".desktop"));
    if (byStorage)
        return identityOf(byStorage);
    return applicationIdentity(trimmed);
}

} // namespace

KPreferredApplications::KPreferredApplications(QObject *parent)
    : PreferredApplications(parent)
{
    m_globals = KSharedConfig::openConfig(QStringLiteral("kdeglobals"), KConfig::NoGlobals);
    m_watcher = KConfigWatcher::create(m_globals);
    connect(m_watcher.data(), &KConfigWatcher::configChanged, this, &KPreferredApplications::refresh);
    refresh();
}

void KPreferredApplications::refresh()
{
    m_globals->reparseConfiguration();
    publish(true, {});
    emit changed();
}

QString KPreferredApplications::application(const QString &role) const
{
    const QString key = role.trimmed().toLower();
    if (key == QLatin1String("terminal"))
        return terminalApplication();
    if (key == QLatin1String("filemanager") || key == QLatin1String("files"))
        return mimeApplication({QStringLiteral("inode/directory")});
    if (key == QLatin1String("browser"))
        return mimeApplication({QStringLiteral("x-scheme-handler/https"), QStringLiteral("x-scheme-handler/http"),
                                QStringLiteral("text/html")});
    if (key == QLatin1String("editor") || key == QLatin1String("texteditor"))
        return mimeApplication({QStringLiteral("text/plain")});
    return {};
}

QString KPreferredApplications::terminalApplication() const
{
    const KConfigGroup group = m_globals->group(QStringLiteral("General"));
    const QString service = group.readEntry("TerminalService", QString());
    if (!service.isEmpty()) {
        const QString id = desktopFromBinary(service);
        if (!id.isEmpty())
            return id;
    }
    const QString application = group.readEntry("TerminalApplication", QString());
    if (!application.isEmpty())
        return desktopFromBinary(application);
    if (!QStandardPaths::findExecutable(QStringLiteral("konsole")).isEmpty())
        return QStringLiteral("org.kde.konsole");
    return {};
}

QString KPreferredApplications::mimeApplication(const QStringList &mimeTypes) const
{
    for (const QString &mime : mimeTypes) {
        const KService::Ptr service = KApplicationTrader::preferredService(mime);
        const QString id = identityOf(service);
        if (!id.isEmpty())
            return id;
    }
    return {};
}
