#include "relationships.h"

#include "applicationidentity.h"

#include <QHash>
#include <QSet>
#include <QVector>

RelationModel::RelationModel(QObject *parent)
    : QObject(parent)
{
}

void RelationModel::setWindows(const QVariantList &windows)
{
    if (m_windows == windows)
        return;
    m_windows = windows;
    emit changed();
}

void RelationModel::setProcesses(const QVariantList &processes)
{
    if (m_processes == processes)
        return;
    m_processes = processes;
    emit changed();
}

void RelationModel::setApplications(const QVariantList &applications)
{
    if (m_applications == applications)
        return;
    m_applications = applications;
    emit changed();
}

QVector<RelationModel::Process> RelationModel::processRecords() const
{
    QVector<Process> records;
    for (const QVariant &value : m_processes) {
        const QVariantMap item = value.toMap();
        Process process;
        process.pid = item.value(QStringLiteral("pid")).toInt();
        process.ppid = item.value(QStringLiteral("ppid")).toInt();
        process.start = item.value(QStringLiteral("start")).toLongLong();
        process.name = item.value(QStringLiteral("name")).toString();
        process.exe = item.value(QStringLiteral("exe")).toString();
        process.command = item.value(QStringLiteral("command")).toString();
        process.user = item.value(QStringLiteral("user")).toString();
        process.uid = item.value(QStringLiteral("uid")).toInt();
        process.cpu = item.value(QStringLiteral("cpu")).toDouble();
        process.rss = item.value(QStringLiteral("rss")).toLongLong();
        process.owned = item.value(QStringLiteral("owned")).toBool();
        if (process.pid > 0)
            records.push_back(process);
    }
    return records;
}

QVector<RelationModel::Window> RelationModel::windowRecords() const
{
    QVector<Window> records;
    for (const QVariant &value : m_windows) {
        const QVariantMap item = value.toMap();
        Window window;
        window.id = item.value(QStringLiteral("id")).toString();
        window.title = item.value(QStringLiteral("name")).toString();
        if (window.title.isEmpty())
            window.title = item.value(QStringLiteral("title")).toString();
        window.application = applicationIdentity(item.value(QStringLiteral("application")).toString());
        window.appId = applicationIdentity(item.value(QStringLiteral("appId")).toString());
        window.pid = item.value(QStringLiteral("pid")).toInt();
        window.start = item.value(QStringLiteral("start")).toLongLong();
        window.minimized = item.value(QStringLiteral("minimized")).toBool();
        window.active = item.value(QStringLiteral("active")).toBool();
        window.workspace = item.value(QStringLiteral("workspace")).toInt();
        window.representation = item.value(QStringLiteral("representation")).toString();
        if (window.representation.isEmpty())
            window.representation = QStringLiteral("preview");
        window.hidden = item.value(QStringLiteral("hidden")).toBool()
                        || window.representation == QLatin1String("hidden");
        if (!window.id.isEmpty())
            records.push_back(window);
    }
    return records;
}

QHash<QString, RelationModel::Application> RelationModel::applicationRecords() const
{
    QHash<QString, Application> records;
    for (const QVariant &value : m_applications) {
        const QVariantMap item = value.toMap();
        Application application;
        application.id = applicationIdentity(item.value(QStringLiteral("id")).toString());
        application.name = item.value(QStringLiteral("name")).toString();
        application.icon = item.value(QStringLiteral("icon")).toString();
        if (!application.id.isEmpty())
            records.insert(application.id, application);
    }
    return records;
}

const RelationModel::Process *RelationModel::processByPid(const QVector<Process> &records, int pid) const
{
    if (pid <= 0)
        return nullptr;
    const Process *found = nullptr;
    for (const Process &process : records) {
        if (process.pid != pid)
            continue;
        if (found)
            return nullptr;
        found = &process;
    }
    return found;
}

QString RelationModel::catalogueMatch(const Window &window, const QHash<QString, Application> &apps) const
{
    if (!window.application.isEmpty() && apps.contains(window.application))
        return window.application;
    if (!window.appId.isEmpty() && apps.contains(window.appId))
        return window.appId;
    return {};
}

QString RelationModel::processConfidence(const Window &window, const Process *process) const
{
    if (window.pid <= 0)
        return QStringLiteral("unavailable");
    if (!process)
        return QStringLiteral("unavailable");
    if (window.start > 0 && process->start > 0 && window.start != process->start)
        return QStringLiteral("unavailable");
    return QStringLiteral("confirmed");
}

QVariantList RelationModel::overview() const
{
    const QVector<Process> processes = processRecords();
    const QVector<Window> windows = windowRecords();
    const QHash<QString, Application> apps = applicationRecords();

    QHash<int, QString> processApp;
    QHash<int, QString> processConfidenceByPid;
    QHash<QString, QVariantList> windowsByApp;
    QVariantList unresolvedWindows;
    QSet<int> claimed;

    for (const Window &window : windows) {
        const QString appId = catalogueMatch(window, apps);
        const Process *process = processByPid(processes, window.pid);
        const QString confidence = processConfidence(window, process);
        QVariantMap row;
        row.insert(QStringLiteral("id"), window.id);
        row.insert(QStringLiteral("title"), window.title);
        row.insert(QStringLiteral("application"), appId.isEmpty() ? window.application : appId);
        row.insert(QStringLiteral("pid"), window.pid);
        row.insert(QStringLiteral("minimized"), window.minimized);
        row.insert(QStringLiteral("active"), window.active);
        row.insert(QStringLiteral("workspace"), window.workspace);
        row.insert(QStringLiteral("representation"), window.representation);
        row.insert(QStringLiteral("hidden"), window.hidden);
        row.insert(QStringLiteral("process_confidence"), confidence);
        if (appId.isEmpty()) {
            row.insert(QStringLiteral("confidence"), QStringLiteral("unavailable"));
            unresolvedWindows.push_back(row);
        } else {
            row.insert(QStringLiteral("confidence"), QStringLiteral("confirmed"));
            windowsByApp[appId].push_back(row);
        }
        if (process && confidence == QLatin1String("confirmed") && !appId.isEmpty()
            && !(window.start > 0 && process->start > 0 && window.start != process->start)) {
            if (processApp.contains(process->pid) && processApp.value(process->pid) != appId) {
                processApp.insert(process->pid, QString());
                processConfidenceByPid.insert(process->pid, QStringLiteral("ambiguous"));
                claimed.remove(process->pid);
            } else if (!processApp.contains(process->pid)) {
                processApp.insert(process->pid, appId);
                processConfidenceByPid.insert(process->pid, QStringLiteral("confirmed"));
                claimed.insert(process->pid);
            } else if (processConfidenceByPid.value(process->pid) == QLatin1String("ambiguous")) {
                claimed.remove(process->pid);
            }
        }
    }

    bool progressed = true;
    while (progressed) {
        progressed = false;
        for (const Process &process : processes) {
            if (claimed.contains(process.pid) || process.ppid <= 0)
                continue;
            const QString parentApp = processApp.value(process.ppid);
            const QString parentConfidence = processConfidenceByPid.value(process.ppid);
            if (parentApp.isEmpty() || parentConfidence == QLatin1String("ambiguous"))
                continue;
            processApp.insert(process.pid, parentApp);
            processConfidenceByPid.insert(process.pid, QStringLiteral("inferred"));
            claimed.insert(process.pid);
            progressed = true;
        }
    }

    QVariantList rows;
    QStringList appIds = windowsByApp.keys();
    appIds.sort();
    for (const QString &appId : appIds) {
        const Application app = apps.value(appId);
        const QVariantList appWindows = windowsByApp.value(appId);
        QVariantList appProcesses;
        QSet<int> unique;
        double cpu = 0;
        qint64 rss = 0;
        int active = 0;
        int minimized = 0;
        int visible = 0;
        for (const QVariant &value : appWindows) {
            const QVariantMap window = value.toMap();
            if (window.value(QStringLiteral("active")).toBool())
                ++active;
            if (window.value(QStringLiteral("minimized")).toBool())
                ++minimized;
            if (!window.value(QStringLiteral("hidden")).toBool())
                ++visible;
        }
        for (const Process &process : processes) {
            if (processApp.value(process.pid) != appId)
                continue;
            if (unique.contains(process.pid))
                continue;
            unique.insert(process.pid);
            cpu += process.cpu;
            rss += process.rss;
            QVariantMap item;
            item.insert(QStringLiteral("pid"), process.pid);
            item.insert(QStringLiteral("start"), process.start);
            item.insert(QStringLiteral("name"), process.name);
            item.insert(QStringLiteral("exe"), process.exe);
            item.insert(QStringLiteral("cpu"), process.cpu);
            item.insert(QStringLiteral("rss"), process.rss);
            item.insert(QStringLiteral("user"), process.user);
            item.insert(QStringLiteral("owned"), process.owned);
            item.insert(QStringLiteral("confidence"), processConfidenceByPid.value(process.pid));
            appProcesses.push_back(item);
        }
        QVariantMap group;
        group.insert(QStringLiteral("kind"), QStringLiteral("application"));
        group.insert(QStringLiteral("id"), appId);
        group.insert(QStringLiteral("name"), app.name.isEmpty() ? appId : app.name);
        group.insert(QStringLiteral("icon"), app.icon);
        group.insert(QStringLiteral("windows"), appWindows);
        group.insert(QStringLiteral("processes"), appProcesses);
        group.insert(QStringLiteral("window_count"), appWindows.size());
        group.insert(QStringLiteral("process_count"), appProcesses.size());
        group.insert(QStringLiteral("active_count"), active);
        group.insert(QStringLiteral("minimized_count"), minimized);
        group.insert(QStringLiteral("taskbar_count"), visible);
        group.insert(QStringLiteral("cpu"), cpu);
        group.insert(QStringLiteral("rss"), rss);
        group.insert(QStringLiteral("measurement"),
                     QStringLiteral("sum of unique processes belonging to this application"));
        group.insert(QStringLiteral("confidence"), QStringLiteral("confirmed"));
        rows.push_back(group);
    }

    if (!unresolvedWindows.isEmpty()) {
        QVariantMap group;
        group.insert(QStringLiteral("kind"), QStringLiteral("unresolved"));
        group.insert(QStringLiteral("name"), QStringLiteral("Unresolved windows"));
        group.insert(QStringLiteral("windows"), unresolvedWindows);
        group.insert(QStringLiteral("window_count"), unresolvedWindows.size());
        group.insert(QStringLiteral("confidence"), QStringLiteral("unavailable"));
        rows.push_back(group);
    }

    QVariantList background;
    QVariantList system;
    for (const Process &process : processes) {
        if (claimed.contains(process.pid))
            continue;
        QVariantMap item;
        item.insert(QStringLiteral("kind"), QStringLiteral("process"));
        item.insert(QStringLiteral("pid"), process.pid);
        item.insert(QStringLiteral("start"), process.start);
        item.insert(QStringLiteral("name"), process.name);
        item.insert(QStringLiteral("exe"), process.exe);
        item.insert(QStringLiteral("command"), process.command);
        item.insert(QStringLiteral("user"), process.user);
        item.insert(QStringLiteral("uid"), process.uid);
        item.insert(QStringLiteral("cpu"), process.cpu);
        item.insert(QStringLiteral("rss"), process.rss);
        item.insert(QStringLiteral("owned"), process.owned);
        item.insert(QStringLiteral("confidence"),
                    processConfidenceByPid.value(process.pid, QStringLiteral("unavailable")));
        if (process.uid == 0)
            system.push_back(item);
        else
            background.push_back(item);
    }
    if (!background.isEmpty()) {
        QVariantMap group;
        group.insert(QStringLiteral("kind"), QStringLiteral("background"));
        group.insert(QStringLiteral("name"), QStringLiteral("Background"));
        group.insert(QStringLiteral("processes"), background);
        group.insert(QStringLiteral("process_count"), background.size());
        rows.push_back(group);
    }
    if (!system.isEmpty()) {
        QVariantMap group;
        group.insert(QStringLiteral("kind"), QStringLiteral("system"));
        group.insert(QStringLiteral("name"), QStringLiteral("System"));
        group.insert(QStringLiteral("processes"), system);
        group.insert(QStringLiteral("process_count"), system.size());
        rows.push_back(group);
    }
    return rows;
}

QVariantMap RelationModel::windowRelation(const QString &windowId) const
{
    return details(QStringLiteral("window"), windowId);
}

QVariantMap RelationModel::processRelation(int pid) const
{
    return details(QStringLiteral("process"), QString::number(pid));
}

QVariantMap RelationModel::details(const QString &kind, const QString &id) const
{
    const QVariantList groups = overview();
    QVariantMap result;
    result.insert(QStringLiteral("kind"), kind);
    result.insert(QStringLiteral("id"), id);
    result.insert(QStringLiteral("confidence"), QStringLiteral("unavailable"));

    if (kind == QLatin1String("application")) {
        const QString appId = applicationIdentity(id);
        for (const QVariant &value : groups) {
            const QVariantMap group = value.toMap();
            if (group.value(QStringLiteral("kind")).toString() == QLatin1String("application")
                && group.value(QStringLiteral("id")).toString() == appId) {
                result = group;
                result.insert(QStringLiteral("kind"), QStringLiteral("application"));
                return result;
            }
        }
        return result;
    }

    if (kind == QLatin1String("window")) {
        for (const QVariant &value : groups) {
            const QVariantMap group = value.toMap();
            const QVariantList windows = group.value(QStringLiteral("windows")).toList();
            for (const QVariant &windowValue : windows) {
                const QVariantMap window = windowValue.toMap();
                if (window.value(QStringLiteral("id")).toString() != id)
                    continue;
                result = window;
                result.insert(QStringLiteral("kind"), QStringLiteral("window"));
                result.insert(QStringLiteral("application_name"), group.value(QStringLiteral("name")));
                result.insert(QStringLiteral("processes"), group.value(QStringLiteral("processes")));
                return result;
            }
        }
        return result;
    }

    if (kind == QLatin1String("process")) {
        const int pid = id.toInt();
        const QVector<Process> processes = processRecords();
        const Process *process = processByPid(processes, pid);
        if (!process)
            return result;
        result.insert(QStringLiteral("pid"), process->pid);
        result.insert(QStringLiteral("start"), process->start);
        result.insert(QStringLiteral("ppid"), process->ppid);
        result.insert(QStringLiteral("name"), process->name);
        result.insert(QStringLiteral("exe"), process->exe);
        result.insert(QStringLiteral("command"), process->command);
        result.insert(QStringLiteral("user"), process->user);
        result.insert(QStringLiteral("cpu"), process->cpu);
        result.insert(QStringLiteral("rss"), process->rss);
        result.insert(QStringLiteral("owned"), process->owned);
        for (const QVariant &value : groups) {
            const QVariantMap group = value.toMap();
            const QVariantList appProcesses = group.value(QStringLiteral("processes")).toList();
            for (const QVariant &processValue : appProcesses) {
                if (processValue.toMap().value(QStringLiteral("pid")).toInt() != pid)
                    continue;
                result.insert(QStringLiteral("application"), group.value(QStringLiteral("id")));
                result.insert(QStringLiteral("application_name"), group.value(QStringLiteral("name")));
                result.insert(QStringLiteral("windows"), group.value(QStringLiteral("windows")));
                result.insert(QStringLiteral("confidence"),
                              processValue.toMap().value(QStringLiteral("confidence")));
                return result;
            }
        }
        result.insert(QStringLiteral("confidence"), QStringLiteral("unavailable"));
        return result;
    }
    return result;
}
