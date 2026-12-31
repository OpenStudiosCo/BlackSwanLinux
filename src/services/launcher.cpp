#include "launcher.h"

#include "applicationidentity.h"

#include <QFileInfo>
#include <QUrl>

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

void ApplicationLauncher::setCatalogue(ApplicationCatalogue *catalogue)
{
    if (m_catalogue == catalogue)
        return;
    m_catalogue = catalogue;
    emit catalogueChanged();
}

void ApplicationLauncher::setPreferred(PreferredApplications *preferred)
{
    if (m_preferred == preferred)
        return;
    m_preferred = preferred;
    emit preferredChanged();
}

void ApplicationLauncher::setBackend(ApplicationLaunchBackend *backend)
{
    if (m_backend == backend)
        return;
    if (m_backend)
        disconnect(m_backend, nullptr, this, nullptr);
    m_backend = backend;
    if (m_backend) {
        connect(m_backend, &ApplicationLaunchBackend::started, this, &ApplicationLauncher::launched);
        connect(m_backend, &ApplicationLaunchBackend::failed, this, &ApplicationLauncher::failed);
    }
}

ApplicationCatalogue *ApplicationLauncher::activeCatalogue() const
{
    if (m_catalogue)
        return m_catalogue;
    if (m_catalog)
        return m_catalog->catalogue();
    return nullptr;
}

ApplicationLaunchBackend *ApplicationLauncher::activeBackend()
{
    return m_backend;
}

PreferredApplications *ApplicationLauncher::activePreferred()
{
    return m_preferred;
}

QString ApplicationLauncher::resolveIdentity(const QString &id) const
{
    if (m_catalog) {
        const QString desktopId = m_catalog->desktopIdentity(id);
        if (!desktopId.isEmpty())
            return desktopId;
    }
    return applicationIdentity(id);
}

bool ApplicationLauncher::startIdentity(const QString &id, const QList<QUrl> &urls, const QString &action)
{
    if (!activeBackend()) {
        emit failed(id, QStringLiteral("no launch backend"));
        return false;
    }
    ApplicationCatalogue *catalogue = activeCatalogue();
    if (catalogue && !catalogue->available()) {
        emit failed(id, catalogue->error().isEmpty() ? QStringLiteral("catalogue unavailable") : catalogue->error());
        return false;
    }
    const QString identity = resolveIdentity(id);
    if (catalogue && !catalogue->contains(identity) && !catalogue->contains(id)) {
        emit failed(id, QStringLiteral("unavailable"));
        return false;
    }
    if (!activeBackend()->launchApplication(identity, urls, action)) {
        return false;
    }
    return true;
}

bool ApplicationLauncher::launch(const QString &id)
{
    if (m_catalog) {
        const QStringList command = m_catalog->workloadCommand(id);
        if (!command.isEmpty()) {
            if (!activeBackend()) {
                emit failed(id, QStringLiteral("no launch backend"));
                return false;
            }
            if (!activeBackend()->launchCommand(command)) {
                emit failed(id, QStringLiteral("start failed"));
                return false;
            }
            return true;
        }
        if (!m_catalog->application(id).isEmpty() || !m_catalog->desktopIdentity(id).isEmpty())
            return startIdentity(id);
        if (!m_catalog->application(id).isEmpty()) {
            emit failed(id, QStringLiteral("unavailable"));
            return false;
        }
    }
    return launchApplication(id);
}

bool ApplicationLauncher::launchApplication(const QString &id)
{
    ApplicationCatalogue *catalogue = activeCatalogue();
    if (!catalogue) {
        emit failed(id, QStringLiteral("no catalogue"));
        return false;
    }
    return startIdentity(id);
}

bool ApplicationLauncher::launchWithResources(const QString &id, const QStringList &resources)
{
    QList<QUrl> urls;
    for (const QString &resource : resources) {
        const QUrl url = QUrl::fromUserInput(resource);
        if (url.isValid())
            urls << url;
    }
    return startIdentity(id, urls);
}

bool ApplicationLauncher::invokeAction(const QString &id, const QString &action)
{
    if (action.isEmpty()) {
        emit failed(id, QStringLiteral("action unavailable"));
        return false;
    }
    return startIdentity(id, {}, action);
}

bool ApplicationLauncher::canOpenNewWindow(const QString &appId) const
{
    auto *self = const_cast<ApplicationLauncher *>(this);
    ApplicationLaunchBackend *backend = self->activeBackend();
    return backend && backend->canOpenNewWindow(self->resolveIdentity(appId));
}

bool ApplicationLauncher::openNewWindow(const QString &appId)
{
    if (!activeBackend()) {
        emit failed(appId, QStringLiteral("no launch backend"));
        return false;
    }
    const QString identity = resolveIdentity(appId);
    if (!activeBackend()->openNewWindow(identity))
        return false;
    return true;
}

bool ApplicationLauncher::openResource(const QString &resource)
{
    if (!activeBackend()) {
        emit failed(resource, QStringLiteral("no launch backend"));
        return false;
    }
    const QUrl url = QUrl::fromUserInput(resource, QFileInfo(resource).absolutePath());
    if (!activeBackend()->openResource(url)) {
        emit failed(resource, QStringLiteral("unavailable"));
        return false;
    }
    return true;
}

bool ApplicationLauncher::launchTerminal(const QString &workingDirectory)
{
    PreferredApplications *preferred = activePreferred();
    if (preferred && !preferred->available()) {
        emit failed(QStringLiteral("terminal"),
                    preferred->error().isEmpty() ? QStringLiteral("preferred applications unavailable") : preferred->error());
        return false;
    }
    if (preferred && preferred->application(QStringLiteral("terminal")).isEmpty()) {
        emit failed(QStringLiteral("terminal"), QStringLiteral("terminal unavailable"));
        return false;
    }
    if (!activeBackend()) {
        emit failed(QStringLiteral("terminal"), QStringLiteral("no launch backend"));
        return false;
    }
    return activeBackend()->launchTerminal(workingDirectory);
}

bool ApplicationLauncher::launchPreferred(const QString &role, const QString &workingDirectory)
{
    const QString key = role.trimmed().toLower();
    if (key == QLatin1String("terminal"))
        return launchTerminal(workingDirectory);
    PreferredApplications *preferred = activePreferred();
    if (!preferred || !preferred->available()) {
        emit failed(role, preferred && !preferred->error().isEmpty() ? preferred->error()
                                                                    : QStringLiteral("preferred applications unavailable"));
        return false;
    }
    const QString id = preferred->application(key);
    if (id.isEmpty()) {
        emit failed(role, QStringLiteral("unavailable"));
        return false;
    }
    if (key == QLatin1String("filemanager") || key == QLatin1String("files")) {
        if (!workingDirectory.isEmpty())
            return launchWithResources(id, {workingDirectory});
    }
    return launchApplication(id);
}

QString ApplicationLauncher::preferredApplication(const QString &role) const
{
    auto *self = const_cast<ApplicationLauncher *>(this);
    PreferredApplications *preferred = self->activePreferred();
    return preferred ? preferred->application(role) : QString();
}
