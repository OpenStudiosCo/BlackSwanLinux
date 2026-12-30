#include "desktopfile.h"

#include <QDir>
#include <QFile>
#include <QFileInfo>
#include <QLocale>
#include <QProcess>
#include <QProcessEnvironment>
#include <QStandardPaths>
#include <QTextStream>

namespace {

QString unescape(QString value)
{
    value.replace(QLatin1String("\\s"), QLatin1String(" "));
    value.replace(QLatin1String("\\n"), QLatin1String("\n"));
    value.replace(QLatin1String("\\t"), QLatin1String("\t"));
    value.replace(QLatin1String("\\r"), QLatin1String("\r"));
    value.replace(QLatin1String("\\\\"), QLatin1String("\\"));
    return value;
}

QStringList splitList(const QString &value)
{
    QStringList items;
    for (const QString &item : value.split(QLatin1Char(';'), Qt::SkipEmptyParts))
        items << item.trimmed();
    return items;
}

bool truthy(const QString &value)
{
    return value.compare(QLatin1String("true"), Qt::CaseInsensitive) == 0;
}

} // namespace

DesktopEntry readDesktopEntry(const QString &path)
{
    DesktopEntry entry;
    entry.path = path;
    QFile file(path);
    if (!file.open(QIODevice::ReadOnly | QIODevice::Text))
        return entry;

    const QString locale = QLocale::system().name();
    const QString language = locale.section(QLatin1Char('_'), 0, 0);
    QString name, genericName, localizedName, localizedGeneric;
    QString group;
    QTextStream in(&file);
    while (!in.atEnd()) {
        const QString line = in.readLine().trimmed();
        if (line.isEmpty() || line.startsWith(QLatin1Char('#')))
            continue;
        if (line.startsWith(QLatin1Char('[')) && line.endsWith(QLatin1Char(']'))) {
            group = line.mid(1, line.size() - 2);
            continue;
        }
        const int eq = line.indexOf(QLatin1Char('='));
        if (eq <= 0)
            continue;
        const QString key = line.left(eq);
        const QString value = unescape(line.mid(eq + 1));
        if (group.startsWith(QLatin1String("Desktop Action "))) {
            if (key == QLatin1String("Exec"))
                entry.actionExec.insert(group.mid(15), value);
            continue;
        }
        if (group != QLatin1String("Desktop Entry"))
            continue;
        if (key == QLatin1String("Type"))
            entry.type = value;
        else if (key == QLatin1String("Name"))
            name = value;
        else if (key == QLatin1String("GenericName"))
            genericName = value;
        else if (key == QLatin1String("Name[") + locale + QLatin1Char(']'))
            localizedName = value;
        else if (key == QLatin1String("Name[") + language + QLatin1Char(']'))
            localizedName = localizedName.isEmpty() ? value : localizedName;
        else if (key == QLatin1String("GenericName[") + locale + QLatin1Char(']'))
            localizedGeneric = value;
        else if (key == QLatin1String("Comment"))
            entry.comment = value;
        else if (key == QLatin1String("Comment[") + locale + QLatin1Char(']'))
            entry.comment = value;
        else if (key == QLatin1String("Comment[") + language + QLatin1Char(']') && entry.comment.isEmpty())
            entry.comment = value;
        else if (key == QLatin1String("Icon"))
            entry.icon = value;
        else if (key == QLatin1String("Exec"))
            entry.exec = value;
        else if (key == QLatin1String("TryExec"))
            entry.tryExec = value;
        else if (key == QLatin1String("Path"))
            entry.workingDirectory = value;
        else if (key == QLatin1String("OnlyShowIn"))
            entry.onlyShowIn = splitList(value);
        else if (key == QLatin1String("NotShowIn"))
            entry.notShowIn = splitList(value);
        else if (key == QLatin1String("Categories"))
            entry.categories = splitList(value);
        else if (key == QLatin1String("Actions"))
            entry.actions = splitList(value);
        else if (key == QLatin1String("Hidden"))
            entry.hidden = truthy(value);
        else if (key == QLatin1String("NoDisplay"))
            entry.noDisplay = truthy(value);
        else if (key == QLatin1String("Terminal"))
            entry.terminal = truthy(value);
        else if (key == QLatin1String("SingleMainWindow") || key == QLatin1String("X-GNOME-SingleWindow"))
            entry.singleMainWindow = entry.singleMainWindow || truthy(value);
    }
    entry.name = !localizedName.isEmpty() ? localizedName : name;
    if (entry.name.isEmpty())
        entry.name = !localizedGeneric.isEmpty() ? localizedGeneric : genericName;
    return entry;
}

QString findExecutable(const QString &name)
{
    if (name.isEmpty())
        return {};
    if (name.contains(QLatin1Char('/'))) {
        const QFileInfo info(name);
        return info.isExecutable() ? info.absoluteFilePath() : QString();
    }
    return QStandardPaths::findExecutable(name);
}

QStringList currentDesktops()
{
    QStringList desktops = splitList(qEnvironmentVariable("XDG_CURRENT_DESKTOP").replace(QLatin1Char(':'), QLatin1Char(';')));
    if (desktops.contains(QLatin1String("BlackSwan")) && !desktops.contains(QLatin1String("KDE")))
        desktops << QStringLiteral("KDE");
    return desktops;
}

bool desktopEntryAvailable(const DesktopEntry &entry)
{
    if (entry.path.isEmpty() || entry.type != QLatin1String("Application"))
        return false;
    if (entry.hidden || entry.noDisplay || entry.exec.isEmpty() || entry.terminal)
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

QStringList desktopExecCommand(const QString &exec)
{
    QStringList tokens;
    QString current;
    bool quoted = false;
    for (int i = 0; i < exec.size(); ++i) {
        const QChar ch = exec.at(i);
        if (ch == QLatin1Char('"')) {
            quoted = !quoted;
            continue;
        }
        if (!quoted && ch.isSpace()) {
            if (!current.isEmpty()) {
                tokens << current;
                current.clear();
            }
            continue;
        }
        if (ch == QLatin1Char('\\') && i + 1 < exec.size()) {
            current += exec.at(++i);
            continue;
        }
        current += ch;
    }
    if (!current.isEmpty())
        tokens << current;

    QStringList command;
    for (QString token : tokens) {
        token.replace(QLatin1String("%%"), QLatin1String("%"));
        if (token.size() == 2 && token.startsWith(QLatin1Char('%')))
            continue;
        QString cleaned;
        for (int i = 0; i < token.size(); ++i) {
            if (token.at(i) == QLatin1Char('%') && i + 1 < token.size()
                && QStringLiteral("fFuUdDnNickvm").contains(token.at(i + 1))) {
                ++i;
                continue;
            }
            cleaned += token.at(i);
        }
        if (!cleaned.isEmpty())
            command << cleaned;
    }
    return command;
}

QString findDesktopFile(const QString &desktopId)
{
    if (desktopId.isEmpty())
        return {};
    QString id = desktopId;
    if (id.endsWith(QLatin1String(".desktop")))
        id.chop(8);
    const QString fileName = id + QStringLiteral(".desktop");
    QStringList dirs;
    const QString dataHome = QStandardPaths::writableLocation(QStandardPaths::GenericDataLocation);
    if (!dataHome.isEmpty())
        dirs << dataHome + QStringLiteral("/applications");
    for (const QString &dir : QStandardPaths::standardLocations(QStandardPaths::GenericDataLocation))
        dirs << dir + QStringLiteral("/applications");
    dirs.removeDuplicates();
    for (const QString &dir : dirs) {
        const QString path = dir + QLatin1Char('/') + fileName;
        if (QFileInfo::exists(path))
            return path;
    }
    return {};
}

namespace {

bool newWindowActionName(const QString &name)
{
    return name.compare(QLatin1String("WindowNew"), Qt::CaseInsensitive) == 0
           || (name.startsWith(QLatin1String("new"), Qt::CaseInsensitive)
               && name.endsWith(QLatin1String("window"), Qt::CaseInsensitive));
}

bool commandAvailable(const QString &exec)
{
    const QStringList command = desktopExecCommand(exec);
    return !command.isEmpty() && !findExecutable(command.constFirst()).isEmpty();
}

} // namespace

QString desktopNewWindowExec(const DesktopEntry &entry)
{
    for (const QString &action : entry.actions) {
        if (newWindowActionName(action) && entry.actionExec.contains(action))
            return entry.actionExec.value(action);
    }
    for (auto it = entry.actionExec.constBegin(); it != entry.actionExec.constEnd(); ++it) {
        if (newWindowActionName(it.key()))
            return it.value();
    }
    return {};
}

bool desktopCanOpenNewWindow(const DesktopEntry &entry)
{
    if (entry.path.isEmpty() || entry.hidden || entry.noDisplay || entry.singleMainWindow)
        return false;
    if (!entry.type.isEmpty() && entry.type != QLatin1String("Application"))
        return false;
    const QString action = desktopNewWindowExec(entry);
    if (!action.isEmpty())
        return commandAvailable(action);
    return commandAvailable(entry.exec);
}

bool startCommand(const QStringList &command, const QString &workingDirectory)
{
    QStringList args = command;
    if (args.isEmpty())
        return false;
    const QString program = findExecutable(args.takeFirst());
    if (program.isEmpty())
        return false;
    QProcess process;
    process.setProgram(program);
    process.setArguments(args);
    if (!workingDirectory.isEmpty())
        process.setWorkingDirectory(workingDirectory);
    QProcessEnvironment env = QProcessEnvironment::systemEnvironment();
    if (env.value(QStringLiteral("QT_QPA_PLATFORM")).isEmpty())
        env.insert(QStringLiteral("QT_QPA_PLATFORM"), QStringLiteral("wayland"));
    process.setProcessEnvironment(env);
    return process.startDetached();
}

bool startDesktopCommand(const QString &exec, const QString &workingDirectory)
{
    return startCommand(desktopExecCommand(exec), workingDirectory);
}
