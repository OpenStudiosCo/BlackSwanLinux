#include "inventory.h"

#include "desktopfile.h"

#include <QDir>
#include <QFileInfo>
#include <QSet>
#include <QStandardPaths>

#include <algorithm>

namespace {

QString kindOf(const DesktopEntry &entry)
{
    if (entry.terminal)
        return QStringLiteral("terminal");
    if (entry.categories.contains(QLatin1String("System"))
        && !entry.categories.contains(QLatin1String("Utility"))
        && entry.noDisplay)
        return QStringLiteral("background");
    return QStringLiteral("graphical");
}

bool listed(const DesktopEntry &entry)
{
    if (entry.path.isEmpty() || entry.type != QLatin1String("Application"))
        return false;
    if (entry.hidden || entry.noDisplay || entry.exec.isEmpty())
        return false;
    if (entry.terminal) {
        const QStringList command = desktopExecCommand(entry.exec);
        return !command.isEmpty() && !findExecutable(command.constFirst()).isEmpty()
            && !findExecutable(QStringLiteral("konsole")).isEmpty();
    }
    if (entry.categories.contains(QLatin1String("X-BlackSwan-Internal")))
        return false;
    if (!entry.tryExec.isEmpty() && findExecutable(entry.tryExec).isEmpty())
        return false;
    const QStringList command = desktopExecCommand(entry.exec);
    if (command.isEmpty() || findExecutable(command.constFirst()).isEmpty())
        return false;
    const QStringList desktops = currentDesktops();
    if (!entry.onlyShowIn.isEmpty()) {
        bool matched = false;
        for (const QString &desktop : desktops)
            matched = matched || entry.onlyShowIn.contains(desktop);
        if (!matched)
            return false;
    }
    for (const QString &desktop : desktops) {
        if (entry.notShowIn.contains(desktop))
            return false;
    }
    return true;
}

QString sourceOf(const QString &path)
{
    if (path.contains(QLatin1String("/usr/local/")))
        return QStringLiteral("local");
    if (path.startsWith(QDir::homePath()) || path.contains(QLatin1String("/home/")))
        return QStringLiteral("user");
    return QStringLiteral("system");
}

} // namespace

ApplicationInventory::ApplicationInventory(QObject *parent)
    : QObject(parent)
{
    refresh();
}

void ApplicationInventory::setSearchPaths(const QStringList &paths)
{
    m_searchPaths = paths;
    refresh();
}

QStringList ApplicationInventory::applicationDirs() const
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

void ApplicationInventory::refresh()
{
    QVariantList next;
    QSet<QString> seen;
    for (const QString &dirPath : applicationDirs()) {
        const QDir dir(dirPath);
        const QFileInfoList files = dir.entryInfoList({QStringLiteral("*.desktop")}, QDir::Files, QDir::Name);
        for (const QFileInfo &file : files) {
            const DesktopEntry entry = readDesktopEntry(file.absoluteFilePath());
            if (!listed(entry))
                continue;
            const QString id = file.completeBaseName();
            if (seen.contains(id))
                continue;
            seen.insert(id);
            next << QVariantMap{
                {QStringLiteral("id"), id},
                {QStringLiteral("name"), entry.name.isEmpty() ? id : entry.name},
                {QStringLiteral("comment"), entry.comment},
                {QStringLiteral("icon"), entry.icon.isEmpty() ? QStringLiteral("application-x-executable") : entry.icon},
                {QStringLiteral("kind"), kindOf(entry)},
                {QStringLiteral("source"), sourceOf(entry.path)},
                {QStringLiteral("path"), entry.path},
                {QStringLiteral("exec"), entry.exec},
                {QStringLiteral("terminal"), entry.terminal},
                {QStringLiteral("categories"), entry.categories},
            };
        }
    }
    std::sort(next.begin(), next.end(), [](const QVariant &a, const QVariant &b) {
        return a.toMap().value(QStringLiteral("name")).toString().localeAwareCompare(
                   b.toMap().value(QStringLiteral("name")).toString())
            < 0;
    });
    if (next == m_programs)
        return;
    m_programs = next;
    emit programsChanged();
}

QVariantMap ApplicationInventory::program(const QString &id) const
{
    for (const QVariant &value : m_programs) {
        const QVariantMap item = value.toMap();
        if (item.value(QStringLiteral("id")).toString() == id)
            return item;
    }
    return {};
}

QVariantList ApplicationInventory::search(const QString &query) const
{
    const QString needle = query.trimmed().toLower();
    if (needle.isEmpty())
        return m_programs;
    QVariantList matched;
    for (const QVariant &value : m_programs) {
        const QVariantMap item = value.toMap();
        const QString hay = (item.value(QStringLiteral("name")).toString() + QLatin1Char(' ')
                             + item.value(QStringLiteral("comment")).toString() + QLatin1Char(' ')
                             + item.value(QStringLiteral("id")).toString())
                                .toLower();
        if (hay.contains(needle))
            matched << item;
    }
    return matched;
}
