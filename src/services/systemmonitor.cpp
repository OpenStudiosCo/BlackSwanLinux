#include "systemmonitor.h"

#include "desktopfile.h"

#include <QDBusArgument>
#include <QDBusConnection>
#include <QDBusInterface>
#include <QDBusReply>
#include <QDateTime>
#include <QDir>
#include <QFile>
#include <QFileInfo>
#include <QRegularExpression>
#include <QSet>
#include <QStandardPaths>
#include <QtGlobal>

#include <algorithm>
#include <csignal>
#include <pwd.h>
#include <unistd.h>

namespace {

QString readFile(const QString &path)
{
    QFile file(path);
    if (!file.open(QIODevice::ReadOnly | QIODevice::Text))
        return {};
    return QString::fromUtf8(file.readAll());
}

qint64 kilobytes(const QString &text, const QString &key)
{
    for (const QString &line : text.split(QLatin1Char('\n'))) {
        if (!line.startsWith(key))
            continue;
        const QStringList parts = line.split(QLatin1Char(' '), Qt::SkipEmptyParts);
        if (parts.size() >= 2)
            return parts.at(1).toLongLong();
    }
    return 0;
}

bool nestedSession()
{
    return qEnvironmentVariable("BLACKSWAN_RUN") == QLatin1String("/run/blackswan")
        && qEnvironmentVariable("HOME") == QLatin1String("/home/blackswan");
}

QString userName(uint uid)
{
    if (passwd *pw = getpwuid(uid))
        return QString::fromLocal8Bit(pw->pw_name);
    return QString::number(uid);
}

QStringList autostartDirs()
{
    QStringList dirs;
    const QString configHome = QStandardPaths::writableLocation(QStandardPaths::GenericConfigLocation);
    if (!configHome.isEmpty())
        dirs << configHome + QStringLiteral("/autostart");
    for (const QString &dir : QStandardPaths::standardLocations(QStandardPaths::GenericConfigLocation))
        dirs << dir + QStringLiteral("/autostart");
    dirs.removeDuplicates();
    return dirs;
}

void readCpuTotals(qint64 *total, qint64 *idle)
{
    *total = 0;
    *idle = 0;
    for (const QString &line : readFile(QStringLiteral("/proc/stat")).split(QLatin1Char('\n'))) {
        if (!line.startsWith(QLatin1String("cpu ")))
            continue;
        const QStringList parts = line.split(QLatin1Char(' '), Qt::SkipEmptyParts);
        for (int i = 1; i < parts.size(); ++i)
            *total += parts.at(i).toLongLong();
        if (parts.size() > 4)
            *idle = parts.at(4).toLongLong();
        return;
    }
}

bool modulePresent(const QString &module)
{
    if (module.isEmpty())
        return QStandardPaths::findExecutable(QStringLiteral("systemsettings")).size()
            || QStandardPaths::findExecutable(QStringLiteral("kcmshell6")).size();
    const QString desktop = module.endsWith(QLatin1String(".desktop")) ? module : module + QStringLiteral(".desktop");
    if (!QStandardPaths::locate(QStandardPaths::ApplicationsLocation, desktop).isEmpty())
        return true;
    return QFileInfo::exists(QStringLiteral("/usr/share/applications/") + desktop);
}

} // namespace

SystemMonitor::SystemMonitor(QObject *parent)
    : QObject(parent)
{
    m_timer.setInterval(1500);
    connect(&m_timer, &QTimer::timeout, this, &SystemMonitor::sample);
}

void SystemMonitor::setSampling(bool sampling)
{
    if (m_sampling == sampling)
        return;
    m_sampling = sampling;
    if (m_sampling) {
        sample();
        m_timer.start();
    } else {
        m_timer.stop();
    }
    emit samplingChanged();
}

void SystemMonitor::refresh()
{
    readProcesses();
    readResources();
    readUnits();
    readStartup();
    readUsers();
    emit updated();
}

void SystemMonitor::sample()
{
    readProcesses();
    readResources();
    readUsers();
    emit updated();
}

void SystemMonitor::readProcesses()
{
    m_processesAvailable = QFileInfo::exists(QStringLiteral("/proc/stat")) && QDir(QStringLiteral("/proc")).exists();
    if (!m_processesAvailable) {
        m_processes.clear();
        return;
    }
    QVariantList next;
    QHash<int, qint64> cpuNow;
    qint64 totalNow = 0;
    qint64 idleNow = 0;
    readCpuTotals(&totalNow, &idleNow);
    const qint64 totalDelta = (m_lastTotalCpu > 0 && totalNow > m_lastTotalCpu) ? totalNow - m_lastTotalCpu : 0;
    const QFileInfoList entries = QDir(QStringLiteral("/proc")).entryInfoList(QDir::Dirs | QDir::NoDotAndDotDot);
    const uid_t self = getuid();
    for (const QFileInfo &entry : entries) {
        bool ok = false;
        const int pid = entry.fileName().toInt(&ok);
        if (!ok || pid <= 0)
            continue;
        const QString status = readFile(entry.filePath() + QStringLiteral("/status"));
        if (status.isEmpty())
            continue;
        QString name;
        uint uid = 0;
        qint64 rss = 0;
        for (const QString &line : status.split(QLatin1Char('\n'))) {
            if (line.startsWith(QLatin1String("Name:")))
                name = line.section(QLatin1Char(':'), 1).trimmed();
            else if (line.startsWith(QLatin1String("Uid:")))
                uid = line.section(QLatin1Char('\t'), 1, 1).trimmed().toUInt();
            else if (line.startsWith(QLatin1String("VmRSS:")))
                rss = line.section(QLatin1Char(':'), 1).trimmed().split(QLatin1Char(' '), Qt::SkipEmptyParts).value(0).toLongLong();
        }
        const QString stat = readFile(entry.filePath() + QStringLiteral("/stat"));
        qint64 ticks = 0;
        int ppid = 0;
        qint64 start = 0;
        const int close = stat.lastIndexOf(QLatin1Char(')'));
        if (close > 0) {
            const QStringList fields = stat.mid(close + 2).split(QLatin1Char(' '), Qt::SkipEmptyParts);
            if (fields.size() > 1)
                ppid = fields.at(1).toInt();
            if (fields.size() > 12)
                ticks = fields.at(11).toLongLong() + fields.at(12).toLongLong();
            if (fields.size() > 19)
                start = fields.at(19).toLongLong();
        }
        const QString exe = QFileInfo(entry.filePath() + QStringLiteral("/exe")).symLinkTarget();
        cpuNow.insert(pid, ticks);
        const qint64 previous = m_lastCpu.value(pid, ticks);
        const double cpu = totalDelta > 0 ? qMax(0.0, 100.0 * double(ticks - previous) / double(totalDelta))
                                          : 0.0;
        QString command = readFile(entry.filePath() + QStringLiteral("/cmdline"));
        command.replace(QChar('\0'), QLatin1Char(' '));
        command = command.trimmed();
        next << QVariantMap{
            {QStringLiteral("pid"), pid},
            {QStringLiteral("ppid"), ppid},
            {QStringLiteral("start"), start},
            {QStringLiteral("name"), name},
            {QStringLiteral("exe"), exe},
            {QStringLiteral("user"), userName(uid)},
            {QStringLiteral("uid"), int(uid)},
            {QStringLiteral("rss"), rss},
            {QStringLiteral("cpu"), cpu},
            {QStringLiteral("command"), command},
            {QStringLiteral("owned"), uid == self},
        };
    }
    std::sort(next.begin(), next.end(), [](const QVariant &a, const QVariant &b) {
        return a.toMap().value(QStringLiteral("cpu")).toDouble() > b.toMap().value(QStringLiteral("cpu")).toDouble();
    });
    m_lastCpu = cpuNow;
    m_processes = next;
}

void SystemMonitor::readResources()
{
    qint64 total = 0;
    qint64 idle = 0;
    readCpuTotals(&total, &idle);
    double cpu = 0;
    if (m_lastTotalCpu > 0 && total > m_lastTotalCpu) {
        const qint64 totalDelta = total - m_lastTotalCpu;
        const qint64 idleDelta = idle - m_lastIdleCpu;
        cpu = qBound(0.0, 100.0 * double(totalDelta - idleDelta) / double(totalDelta), 100.0);
    }
    m_lastTotalCpu = total;
    m_lastIdleCpu = idle;

    const QString mem = readFile(QStringLiteral("/proc/meminfo"));
    m_resourcesAvailable = !mem.isEmpty();
    if (!m_resourcesAvailable) {
        m_resources = {{QStringLiteral("available"), false}};
        return;
    }
    const qint64 memTotal = kilobytes(mem, QStringLiteral("MemTotal:"));
    const qint64 memAvailable = kilobytes(mem, QStringLiteral("MemAvailable:"));
    const qint64 swapTotal = kilobytes(mem, QStringLiteral("SwapTotal:"));
    const qint64 swapFree = kilobytes(mem, QStringLiteral("SwapFree:"));

    qint64 disk = 0;
    for (const QString &line : readFile(QStringLiteral("/proc/diskstats")).split(QLatin1Char('\n'))) {
        const QStringList parts = line.split(QLatin1Char(' '), Qt::SkipEmptyParts);
        if (parts.size() < 14)
            continue;
        const QString name = parts.at(2);
        if (name.startsWith(QLatin1String("loop")) || name.startsWith(QLatin1String("ram")))
            continue;
        disk += parts.at(5).toLongLong() + parts.at(9).toLongLong();
    }
    const qint64 diskDelta = m_lastDisk > 0 ? qMax<qint64>(0, disk - m_lastDisk) : 0;
    m_lastDisk = disk;

    qint64 net = 0;
    for (const QString &line : readFile(QStringLiteral("/proc/net/dev")).split(QLatin1Char('\n'))) {
        if (!line.contains(QLatin1Char(':')))
            continue;
        const QString name = line.section(QLatin1Char(':'), 0, 0).trimmed();
        if (name == QLatin1String("lo"))
            continue;
        const QStringList parts = line.section(QLatin1Char(':'), 1).split(QLatin1Char(' '), Qt::SkipEmptyParts);
        if (parts.size() >= 9)
            net += parts.at(0).toLongLong() + parts.at(8).toLongLong();
    }
    const qint64 netDelta = m_lastNet > 0 ? qMax<qint64>(0, net - m_lastNet) : 0;
    m_lastNet = net;

    QVariantMap gpu{{QStringLiteral("available"), false}};
    const QString busy = readFile(QStringLiteral("/sys/class/drm/card0/device/gpu_busy_percent")).trimmed();
    if (!busy.isEmpty()) {
        gpu = {{QStringLiteral("available"), true}, {QStringLiteral("percent"), busy.toDouble()}};
    } else {
        const QString intel = readFile(QStringLiteral("/sys/class/drm/card0/gt_busy_percent")).trimmed();
        if (!intel.isEmpty())
            gpu = {{QStringLiteral("available"), true}, {QStringLiteral("percent"), intel.toDouble()}};
    }

    m_resources = {
        {QStringLiteral("cpu"), cpu},
        {QStringLiteral("memoryTotal"), memTotal},
        {QStringLiteral("memoryUsed"), qMax<qint64>(0, memTotal - memAvailable)},
        {QStringLiteral("memoryAvailable"), memAvailable},
        {QStringLiteral("swapTotal"), swapTotal},
        {QStringLiteral("swapUsed"), qMax<qint64>(0, swapTotal - swapFree)},
        {QStringLiteral("diskSectors"), diskDelta},
        {QStringLiteral("networkBytes"), netDelta},
        {QStringLiteral("gpu"), gpu},
        {QStringLiteral("processes"), m_processes.size()},
        {QStringLiteral("sampled"), QDateTime::currentMSecsSinceEpoch()},
        {QStringLiteral("available"), true},
    };
}

void SystemMonitor::readUnits()
{
    m_units.clear();
    m_systemdAvailable = false;
    m_systemdMutable = false;
    QDBusInterface manager(QStringLiteral("org.freedesktop.systemd1"), QStringLiteral("/org/freedesktop/systemd1"),
                           QStringLiteral("org.freedesktop.systemd1.Manager"), QDBusConnection::systemBus());
    if (!manager.isValid())
        return;
    QDBusMessage call = QDBusMessage::createMethodCall(QStringLiteral("org.freedesktop.systemd1"),
                                                      QStringLiteral("/org/freedesktop/systemd1"),
                                                      QStringLiteral("org.freedesktop.systemd1.Manager"),
                                                      QStringLiteral("ListUnits"));
    const QDBusMessage answer = QDBusConnection::systemBus().call(call, QDBus::Block, 400);
    if (answer.type() != QDBusMessage::ReplyMessage || answer.arguments().isEmpty()) {
        m_systemdAvailable = false;
        return;
    }
    m_systemdAvailable = true;
    m_systemdMutable = !nestedSession();
    const QDBusArgument argument = answer.arguments().constFirst().value<QDBusArgument>();
    argument.beginArray();
    while (!argument.atEnd()) {
        QString name, description, load, active, sub, following, path, jobType, jobPath;
        uint jobId = 0;
        argument.beginStructure();
        argument >> name >> description >> load >> active >> sub >> following >> path >> jobId >> jobType >> jobPath;
        argument.endStructure();
        if (!name.endsWith(QLatin1String(".service")))
            continue;
        m_units << QVariantMap{
            {QStringLiteral("name"), name},
            {QStringLiteral("description"), description},
            {QStringLiteral("load"), load},
            {QStringLiteral("active"), active},
            {QStringLiteral("sub"), sub},
            {QStringLiteral("enabled"), QString()},
        };
    }
    argument.endArray();
}

void SystemMonitor::readStartup()
{
    QVariantList next;
    QSet<QString> seen;
    const QString userDir = QStandardPaths::writableLocation(QStandardPaths::GenericConfigLocation) + QStringLiteral("/autostart");
    for (const QString &dirPath : autostartDirs()) {
        const QDir dir(dirPath);
        for (const QFileInfo &file : dir.entryInfoList({QStringLiteral("*.desktop")}, QDir::Files, QDir::Name)) {
            const QString id = file.completeBaseName();
            if (seen.contains(id))
                continue;
            seen.insert(id);
            const DesktopEntry entry = readDesktopEntry(file.absoluteFilePath());
            if (entry.name.isEmpty() && entry.exec.isEmpty())
                continue;
            const bool userCopy = file.absolutePath() == userDir;
            next << QVariantMap{
                {QStringLiteral("id"), id},
                {QStringLiteral("name"), entry.name.isEmpty() ? id : entry.name},
                {QStringLiteral("icon"), entry.icon},
                {QStringLiteral("path"), file.absoluteFilePath()},
                {QStringLiteral("enabled"), !entry.hidden},
                {QStringLiteral("source"), userCopy ? QStringLiteral("user") : QStringLiteral("system")},
                {QStringLiteral("kind"), QStringLiteral("autostart")},
            };
        }
    }

    QDBusInterface userManager(QStringLiteral("org.freedesktop.systemd1"), QStringLiteral("/org/freedesktop/systemd1"),
                               QStringLiteral("org.freedesktop.systemd1.Manager"), QDBusConnection::sessionBus());
    if (userManager.isValid()) {
        QDBusMessage call = QDBusMessage::createMethodCall(QStringLiteral("org.freedesktop.systemd1"),
                                                          QStringLiteral("/org/freedesktop/systemd1"),
                                                          QStringLiteral("org.freedesktop.systemd1.Manager"),
                                                          QStringLiteral("ListUnitFiles"));
        const QDBusMessage answer = QDBusConnection::sessionBus().call(call, QDBus::Block, 400);
        if (answer.type() == QDBusMessage::ReplyMessage && !answer.arguments().isEmpty()) {
            const QDBusArgument argument = answer.arguments().constFirst().value<QDBusArgument>();
            argument.beginArray();
            while (!argument.atEnd()) {
                QString path, state;
                argument.beginStructure();
                argument >> path >> state;
                argument.endStructure();
                const QString name = QFileInfo(path).fileName();
                if (!name.endsWith(QLatin1String(".service")))
                    continue;
                next << QVariantMap{
                    {QStringLiteral("id"), name},
                    {QStringLiteral("name"), name},
                    {QStringLiteral("enabled"), state == QLatin1String("enabled")},
                    {QStringLiteral("source"), QStringLiteral("systemd-user")},
                    {QStringLiteral("kind"), QStringLiteral("unit")},
                    {QStringLiteral("state"), state},
                };
            }
            argument.endArray();
        }
    }
    m_startup = next;
}

void SystemMonitor::readUsers()
{
    QHash<QString, QVariantMap> grouped;
    for (const QVariant &value : m_processes) {
        const QVariantMap process = value.toMap();
        const QString user = process.value(QStringLiteral("user")).toString();
        QVariantMap row = grouped.value(user);
        row.insert(QStringLiteral("name"), user);
        row.insert(QStringLiteral("processes"), row.value(QStringLiteral("processes")).toInt() + 1);
        row.insert(QStringLiteral("rss"), row.value(QStringLiteral("rss")).toLongLong() + process.value(QStringLiteral("rss")).toLongLong());
        row.insert(QStringLiteral("cpu"), row.value(QStringLiteral("cpu")).toDouble() + process.value(QStringLiteral("cpu")).toDouble());
        grouped.insert(user, row);
    }
    QVariantList next;
    for (auto it = grouped.cbegin(); it != grouped.cend(); ++it) {
        QVariantMap row = it.value();
        row.insert(QStringLiteral("session"), it.key() == userName(getuid()) ? QStringLiteral("active") : QStringLiteral("process"));
        next << row;
    }
    std::sort(next.begin(), next.end(), [](const QVariant &a, const QVariant &b) {
        return a.toMap().value(QStringLiteral("name")).toString() < b.toMap().value(QStringLiteral("name")).toString();
    });
    m_users = next;
}

QVariantMap SystemMonitor::process(int pid) const
{
    for (const QVariant &value : m_processes) {
        const QVariantMap item = value.toMap();
        if (item.value(QStringLiteral("pid")).toInt() == pid)
            return item;
    }
    return {};
}

bool SystemMonitor::endProcess(int pid)
{
    const QVariantMap item = process(pid);
    if (item.isEmpty() || !item.value(QStringLiteral("owned")).toBool() || pid == getpid())
        return false;
    return kill(pid, SIGTERM) == 0;
}

bool SystemMonitor::setStartupEnabled(const QString &id, bool enabled)
{
    if (id.isEmpty())
        return false;
    const QString userDir = QStandardPaths::writableLocation(QStandardPaths::GenericConfigLocation) + QStringLiteral("/autostart");
    QDir().mkpath(userDir);
    const QString userPath = userDir + QLatin1Char('/') + id + QStringLiteral(".desktop");
    QString source = userPath;
    if (!QFileInfo::exists(source)) {
        for (const QVariant &value : m_startup) {
            const QVariantMap item = value.toMap();
            if (item.value(QStringLiteral("id")).toString() == id)
                source = item.value(QStringLiteral("path")).toString();
        }
    }
    if (!QFileInfo::exists(source))
        return false;
    QFile in(source);
    if (!in.open(QIODevice::ReadOnly | QIODevice::Text))
        return false;
    QString text = QString::fromUtf8(in.readAll());
    in.close();
    const QString hidden = enabled ? QStringLiteral("Hidden=false") : QStringLiteral("Hidden=true");
    if (text.contains(QLatin1String("Hidden=")))
        text.replace(QRegularExpression(QStringLiteral("^Hidden=.*$"), QRegularExpression::MultilineOption), hidden);
    else
        text.append(QLatin1Char('\n') + hidden + QLatin1Char('\n'));
    QFile out(userPath);
    if (!out.open(QIODevice::WriteOnly | QIODevice::Text | QIODevice::Truncate))
        return false;
    out.write(text.toUtf8());
    refresh();
    return true;
}

bool SystemMonitor::unitAction(const QString &name, const QString &action)
{
    if (!m_systemdAvailable || nestedSession() || name.isEmpty())
        return false;
    QString method;
    if (action == QLatin1String("start"))
        method = QStringLiteral("StartUnit");
    else if (action == QLatin1String("stop"))
        method = QStringLiteral("StopUnit");
    else if (action == QLatin1String("restart"))
        method = QStringLiteral("RestartUnit");
    else
        return false;
    QDBusInterface manager(QStringLiteral("org.freedesktop.systemd1"), QStringLiteral("/org/freedesktop/systemd1"),
                           QStringLiteral("org.freedesktop.systemd1.Manager"), QDBusConnection::systemBus());
    if (!manager.isValid())
        return false;
    const QDBusReply<QDBusObjectPath> reply = manager.call(method, name, QStringLiteral("replace"));
    refresh();
    return reply.isValid();
}

QVariantList SystemMonitor::settingsModules() const
{
    const QList<QVariantMap> candidates = {
        {{QStringLiteral("id"), QStringLiteral("sound")}, {QStringLiteral("name"), QStringLiteral("Sound")},
         {QStringLiteral("module"), QStringLiteral("kcm_pulseaudio")}, {QStringLiteral("description"), QStringLiteral("Volume and devices")}},
        {{QStringLiteral("id"), QStringLiteral("network")}, {QStringLiteral("name"), QStringLiteral("Network")},
         {QStringLiteral("module"), QStringLiteral("kcm_networkmanagement")}, {QStringLiteral("description"), QStringLiteral("Connections")}},
        {{QStringLiteral("id"), QStringLiteral("displays")}, {QStringLiteral("name"), QStringLiteral("Displays")},
         {QStringLiteral("module"), QStringLiteral("kcm_kscreen")}, {QStringLiteral("description"), QStringLiteral("Resolution and arrangement")}},
        {{QStringLiteral("id"), QStringLiteral("bluetooth")}, {QStringLiteral("name"), QStringLiteral("Bluetooth")},
         {QStringLiteral("module"), QStringLiteral("kcm_bluetooth")}, {QStringLiteral("description"), QStringLiteral("Paired devices")}},
        {{QStringLiteral("id"), QStringLiteral("printers")}, {QStringLiteral("name"), QStringLiteral("Printers")},
         {QStringLiteral("module"), QStringLiteral("kcm_printer_manager")}, {QStringLiteral("description"), QStringLiteral("Print queues")}},
        {{QStringLiteral("id"), QStringLiteral("power")}, {QStringLiteral("name"), QStringLiteral("Power")},
         {QStringLiteral("module"), QStringLiteral("kcm_powerdevilprofilesconfig")}, {QStringLiteral("description"), QStringLiteral("Energy behaviour")}},
        {{QStringLiteral("id"), QStringLiteral("windows")}, {QStringLiteral("name"), QStringLiteral("Window behaviour")},
         {QStringLiteral("module"), QStringLiteral("kcm_kwinoptions")}, {QStringLiteral("description"), QStringLiteral("Focus and placement")}},
        {{QStringLiteral("id"), QStringLiteral("fonts")}, {QStringLiteral("name"), QStringLiteral("Fonts")},
         {QStringLiteral("module"), QStringLiteral("kcm_fonts")}, {QStringLiteral("description"), QStringLiteral("KDE font settings")}},
        {{QStringLiteral("id"), QStringLiteral("icons")}, {QStringLiteral("name"), QStringLiteral("Icons")},
         {QStringLiteral("module"), QStringLiteral("kcm_icons")}, {QStringLiteral("description"), QStringLiteral("Icon theme")}},
        {{QStringLiteral("id"), QStringLiteral("colors")}, {QStringLiteral("name"), QStringLiteral("Colours")},
         {QStringLiteral("module"), QStringLiteral("kcm_colors")}, {QStringLiteral("description"), QStringLiteral("Colour scheme")}},
    };
    QVariantList next;
    for (const QVariantMap &item : candidates) {
        if (modulePresent(item.value(QStringLiteral("module")).toString()))
            next << item;
    }
    return next;
}
