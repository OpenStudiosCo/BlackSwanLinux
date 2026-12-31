#include "fixturelaunchbackend.h"

#include <QTimer>

FixtureLaunchBackend::FixtureLaunchBackend(QObject *parent)
    : ApplicationLaunchBackend(parent)
{
}

void FixtureLaunchBackend::setLaunchable(const QStringList &ids)
{
    m_launchable = QSet<QString>(ids.begin(), ids.end());
}

void FixtureLaunchBackend::setUnavailable(const QString &id)
{
    m_unavailable.insert(id);
}

void FixtureLaunchBackend::setFailing(const QString &id, const QString &reason)
{
    m_failing.insert(id, reason);
}

void FixtureLaunchBackend::setDelayMs(int delayMs)
{
    m_delayMs = delayMs;
}

void FixtureLaunchBackend::setNewWindow(const QString &id, bool allowed)
{
    m_newWindow.insert(id, allowed);
}

void FixtureLaunchBackend::complete(const QString &id, bool ok, const QString &reason)
{
    const quint64 generation = ++m_generation;
    auto finish = [this, id, ok, reason, generation] {
        if (generation != m_generation && m_delayMs > 0) {
            emit failed(id, QStringLiteral("stale"));
            return;
        }
        if (ok) {
            m_launched << id;
            emit started(id);
        } else {
            emit failed(id, reason);
        }
    };
    if (m_delayMs > 0)
        QTimer::singleShot(m_delayMs, this, finish);
    else
        finish();
}

bool FixtureLaunchBackend::launchApplication(const QString &id, const QList<QUrl> &, const QString &)
{
    if (m_unavailable.contains(id) || !m_launchable.contains(id)) {
        complete(id, false, QStringLiteral("unavailable"));
        return false;
    }
    if (m_failing.contains(id)) {
        complete(id, false, m_failing.value(id));
        return true;
    }
    complete(id, true, {});
    return true;
}

bool FixtureLaunchBackend::canOpenNewWindow(const QString &id) const
{
    return m_newWindow.value(id, m_launchable.contains(id));
}

bool FixtureLaunchBackend::openNewWindow(const QString &id)
{
    if (!canOpenNewWindow(id)) {
        complete(id, false, QStringLiteral("new window unavailable"));
        return false;
    }
    return launchApplication(id);
}

bool FixtureLaunchBackend::launchCommand(const QStringList &command, const QString &)
{
    if (command.isEmpty()) {
        complete(QStringLiteral("command"), false, QStringLiteral("start failed"));
        return false;
    }
    complete(command.constFirst(), true, {});
    return true;
}

bool FixtureLaunchBackend::launchTerminal(const QString &workingDirectory)
{
    m_terminalDirectory = workingDirectory;
    complete(QStringLiteral("terminal"), true, {});
    return true;
}

bool FixtureLaunchBackend::openResource(const QUrl &url)
{
    if (!url.isValid()) {
        complete(url.toString(), false, QStringLiteral("unavailable"));
        return false;
    }
    complete(url.toString(), true, {});
    return true;
}
