#include "launcher.h"

#include "applicationidentity.h"
#include "desktopfile.h"

#include <QDBusConnection>
#include <QDBusConnectionInterface>
#include <QDBusInterface>
#include <QDBusReply>
#include <QStringList>

namespace {

QString dbusPath(const QString &desktopId)
{
    QString path = QLatin1Char('/') + applicationIdentity(desktopId);
    path.replace(QLatin1Char('.'), QLatin1Char('/'));
    path.replace(QLatin1Char('-'), QLatin1Char('_'));
    return path;
}

bool dbusActivate(const QString &desktopId)
{
    const QString id = applicationIdentity(desktopId);
    if (id.isEmpty())
        return false;
    QDBusConnection bus = QDBusConnection::sessionBus();
    if (!bus.interface() || !bus.interface()->isServiceRegistered(id)) {
        if (!bus.interface())
            return false;
        const QDBusReply<void> started = bus.interface()->startService(id);
        if (!started.isValid())
            return false;
    }
    QDBusInterface application(id, dbusPath(id), QStringLiteral("org.freedesktop.Application"), bus);
    if (!application.isValid())
        return false;
    const QDBusReply<void> reply = application.call(QStringLiteral("Activate"), QVariantMap{});
    return reply.isValid() || application.lastError().type() == QDBusError::NoError;
}

} // namespace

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

ApplicationCatalogue *ApplicationLauncher::activeCatalogue() const
{
    if (m_catalogue)
        return m_catalogue;
    if (m_catalog)
        return m_catalog->catalogue();
    return nullptr;
}

bool ApplicationLauncher::startRecord(const QString &id, const QVariantMap &record, const QString &execOverride)
{
    if (record.value(QStringLiteral("kind")).toString() == QLatin1String("command"))
        return startCommand(record.value(QStringLiteral("command")).toStringList());

    const QString desktopId = record.value(QStringLiteral("desktopId")).toString().isEmpty()
                                  ? applicationIdentity(id)
                                  : record.value(QStringLiteral("desktopId")).toString();
    if (execOverride.isEmpty() && record.value(QStringLiteral("dbusActivatable")).toBool() && dbusActivate(desktopId))
        return true;

    const QString exec = execOverride.isEmpty() ? record.value(QStringLiteral("exec")).toString() : execOverride;
    if (record.value(QStringLiteral("terminal")).toBool()) {
        QStringList command{QStringLiteral("konsole"), QStringLiteral("-e")};
        command += desktopExecCommand(exec);
        return startCommand(command, record.value(QStringLiteral("workingDirectory")).toString());
    }
    return startDesktopCommand(exec, record.value(QStringLiteral("workingDirectory")).toString());
}

bool ApplicationLauncher::launch(const QString &id)
{
    if (m_catalog) {
        const QVariantMap record = m_catalog->launchRecord(id);
        if (!record.isEmpty()) {
            if (!startRecord(id, record)) {
                emit failed(id, QStringLiteral("start failed"));
                return false;
            }
            emit launched(id);
            return true;
        }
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
    if (!catalogue->available()) {
        emit failed(id, catalogue->error().isEmpty() ? QStringLiteral("catalogue unavailable") : catalogue->error());
        return false;
    }
    const QVariantMap record = catalogue->launchRecord(id);
    if (record.isEmpty()) {
        emit failed(id, QStringLiteral("unavailable"));
        return false;
    }
    if (!startRecord(id, record)) {
        emit failed(id, QStringLiteral("start failed"));
        return false;
    }
    emit launched(id);
    return true;
}

bool ApplicationLauncher::canOpenNewWindow(const QString &appId) const
{
    ApplicationCatalogue *catalogue = activeCatalogue();
    if (!catalogue)
        return false;
    const QVariantMap record = catalogue->launchRecord(appId);
    if (record.isEmpty() || record.value(QStringLiteral("singleMainWindow")).toBool())
        return false;
    const QString action = record.value(QStringLiteral("newWindowExec")).toString();
    const QString exec = action.isEmpty() ? record.value(QStringLiteral("exec")).toString() : action;
    const QStringList command = desktopExecCommand(exec);
    return !command.isEmpty() && !findExecutable(command.constFirst()).isEmpty();
}

bool ApplicationLauncher::openNewWindow(const QString &appId)
{
    if (!canOpenNewWindow(appId)) {
        emit failed(appId, QStringLiteral("new window unavailable"));
        return false;
    }
    ApplicationCatalogue *catalogue = activeCatalogue();
    const QVariantMap record = catalogue->launchRecord(appId);
    const QString action = record.value(QStringLiteral("newWindowExec")).toString();
    if (!startRecord(appId, record, action)) {
        emit failed(appId, QStringLiteral("start failed"));
        return false;
    }
    emit launched(appId);
    return true;
}
