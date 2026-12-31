#include "kiolaunchbackend.h"

#include "applicationidentity.h"

#include <KIO/ApplicationLauncherJob>
#include <KIO/CommandLauncherJob>
#include <KIO/OpenUrlJob>
#include <KJob>
#include <KService>
#include <KServiceAction>
#include <KTerminalLauncherJob>

namespace {

KService::Ptr serviceFor(const QString &id)
{
    const QString key = applicationIdentity(id);
    if (key.isEmpty())
        return {};
    KService::Ptr service = KService::serviceByStorageId(key);
    if (!service)
        service = KService::serviceByStorageId(key + QLatin1String(".desktop"));
    if (!service)
        service = KService::serviceByDesktopName(key);
    if (!service && key.contains(QLatin1Char('.')))
        service = KService::serviceByDesktopName(key.section(QLatin1Char('.'), -1));
    return service;
}

bool singleMainWindow(const KService::Ptr &service)
{
    return service->property<bool>(QStringLiteral("SingleMainWindow"))
        || service->property<bool>(QStringLiteral("X-GNOME-SingleWindow"));
}

bool newWindowName(const QString &name)
{
    return name.compare(QLatin1String("WindowNew"), Qt::CaseInsensitive) == 0
        || (name.startsWith(QLatin1String("new"), Qt::CaseInsensitive)
            && name.endsWith(QLatin1String("window"), Qt::CaseInsensitive));
}

} // namespace

KioLaunchBackend::KioLaunchBackend(QObject *parent)
    : ApplicationLaunchBackend(parent)
{
}

void KioLaunchBackend::watch(QObject *jobObject, const QString &id)
{
    auto *job = qobject_cast<KJob *>(jobObject);
    if (!job)
        return;
    const quint64 generation = ++m_generation[id];
    connect(job, &KJob::result, this, [this, id, generation, job] {
        if (m_generation.value(id) != generation)
            return;
        if (job->error())
            emit failed(id, job->errorString().isEmpty() ? QStringLiteral("start failed") : job->errorString());
        else
            emit started(id);
    });
}

QString KioLaunchBackend::newWindowAction(const QString &id) const
{
    const KService::Ptr service = serviceFor(id);
    if (!service)
        return {};
    for (const KServiceAction &action : service->actions()) {
        if (newWindowName(action.name()))
            return action.name();
    }
    return {};
}

bool KioLaunchBackend::launchApplication(const QString &id, const QList<QUrl> &urls, const QString &action)
{
    const KService::Ptr service = serviceFor(id);
    if (!service || !service->isValid()) {
        emit failed(id, QStringLiteral("unavailable"));
        return false;
    }
    KIO::ApplicationLauncherJob *job = nullptr;
    if (!action.isEmpty()) {
        KServiceAction chosen;
        for (const KServiceAction &candidate : service->actions()) {
            if (candidate.name() == action) {
                chosen = candidate;
                break;
            }
        }
        if (chosen.name().isEmpty()) {
            emit failed(id, QStringLiteral("action unavailable"));
            return false;
        }
        job = new KIO::ApplicationLauncherJob(chosen, this);
    } else {
        job = new KIO::ApplicationLauncherJob(service, this);
    }
    if (!urls.isEmpty())
        job->setUrls(urls);
    watch(job, id);
    job->start();
    return true;
}

bool KioLaunchBackend::canOpenNewWindow(const QString &id) const
{
    const KService::Ptr service = serviceFor(id);
    if (!service || !service->isValid() || singleMainWindow(service))
        return false;
    return !service->exec().isEmpty() || service->property<bool>(QStringLiteral("DBusActivatable"));
}

bool KioLaunchBackend::openNewWindow(const QString &id)
{
    if (!canOpenNewWindow(id)) {
        emit failed(id, QStringLiteral("new window unavailable"));
        return false;
    }
    return launchApplication(id, {}, newWindowAction(id));
}

bool KioLaunchBackend::launchCommand(const QStringList &command, const QString &workingDirectory)
{
    if (command.isEmpty()) {
        emit failed(QStringLiteral("command"), QStringLiteral("start failed"));
        return false;
    }
    QStringList args = command;
    const QString executable = args.takeFirst();
    auto *job = new KIO::CommandLauncherJob(executable, args, this);
    if (!workingDirectory.isEmpty())
        job->setWorkingDirectory(workingDirectory);
    watch(job, executable);
    job->start();
    return true;
}

bool KioLaunchBackend::launchTerminal(const QString &workingDirectory)
{
    auto *job = new KTerminalLauncherJob(QString(), this);
    if (!workingDirectory.isEmpty())
        job->setWorkingDirectory(workingDirectory);
    if (!job->prepare()) {
        const QString reason = job->errorString().isEmpty() ? QStringLiteral("terminal unavailable") : job->errorString();
        job->deleteLater();
        emit failed(QStringLiteral("terminal"), reason);
        return false;
    }
    watch(job, QStringLiteral("terminal"));
    job->start();
    return true;
}

bool KioLaunchBackend::openResource(const QUrl &url)
{
    if (!url.isValid()) {
        emit failed(url.toString(), QStringLiteral("unavailable"));
        return false;
    }
    auto *job = new KIO::OpenUrlJob(url, this);
    job->setRunExecutables(false);
    watch(job, url.toString());
    job->start();
    return true;
}
