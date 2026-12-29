#include "launcher.h"

#include "desktopfile.h"

#include <QProcess>
#include <QProcessEnvironment>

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

    QStringList command;
    QString workingDirectory;
    if (item.value(QStringLiteral("kind")).toString() == QLatin1String("desktop")) {
        command = desktopExecCommand(item.value(QStringLiteral("exec")).toString());
        workingDirectory = item.value(QStringLiteral("workingDirectory")).toString();
    } else {
        command = item.value(QStringLiteral("command")).toStringList();
    }
    if (command.isEmpty()) {
        emit failed(id, QStringLiteral("empty command"));
        return false;
    }

    const QString program = findExecutable(command.takeFirst());
    if (program.isEmpty()) {
        emit failed(id, QStringLiteral("executable missing"));
        return false;
    }

    QProcess process;
    process.setProgram(program);
    process.setArguments(command);
    if (!workingDirectory.isEmpty())
        process.setWorkingDirectory(workingDirectory);
    QProcessEnvironment env = QProcessEnvironment::systemEnvironment();
    if (env.value(QStringLiteral("QT_QPA_PLATFORM")).isEmpty())
        env.insert(QStringLiteral("QT_QPA_PLATFORM"), QStringLiteral("wayland"));
    process.setProcessEnvironment(env);
    if (!process.startDetached()) {
        emit failed(id, QStringLiteral("start failed"));
        return false;
    }
    emit launched(id);
    return true;
}
