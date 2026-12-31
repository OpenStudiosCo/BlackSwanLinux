#include "taskbarorganisation.h"

#include <QFile>
#include <QJsonArray>
#include <QJsonDocument>
#include <QJsonObject>
#include <QSet>
#include <QVariantMap>

TaskbarOrganisation::TaskbarOrganisation(QObject *parent)
    : QObject(parent)
{
}

QVariantList TaskbarOrganisation::entries() const
{
    QVariantList out;
    for (const Entry &entry : m_entries) {
        QVariantMap row;
        row.insert(QStringLiteral("id"), entry.id);
        row.insert(QStringLiteral("stack"), entry.stack);
        row.insert(QStringLiteral("windows"), entry.windows);
        row.insert(QStringLiteral("count"), entry.windows.size());
        out.push_back(row);
    }
    return out;
}

void TaskbarOrganisation::sync(const QStringList &liveWindowIds)
{
    const QSet<QString> live(liveWindowIds.begin(), liveWindowIds.end());
    bool dirty = false;
    for (int i = m_entries.size() - 1; i >= 0; --i) {
        QStringList kept;
        for (const QString &id : m_entries[i].windows) {
            if (live.contains(id))
                kept.push_back(id);
        }
        if (kept != m_entries[i].windows) {
            m_entries[i].windows = kept;
            dirty = true;
        }
        if (m_entries[i].windows.isEmpty()) {
            m_entries.removeAt(i);
            dirty = true;
        } else if (m_entries[i].stack && m_entries[i].windows.size() == 1) {
            collapse(i);
            dirty = true;
        }
    }

    QSet<QString> known;
    for (const Entry &entry : m_entries)
        for (const QString &id : entry.windows)
            known.insert(id);

    for (const QString &id : liveWindowIds) {
        if (known.contains(id))
            continue;
        Entry entry;
        entry.id = id;
        entry.windows = {id};
        m_entries.push_back(entry);
        known.insert(id);
        dirty = true;
    }
    if (dirty)
        bump();
}

QStringList TaskbarOrganisation::orderedWindowIds() const
{
    QStringList out;
    for (const Entry &entry : m_entries)
        out.append(entry.windows);
    return out;
}

QString TaskbarOrganisation::entryForWindow(const QString &windowId) const
{
    const int at = findWindow(windowId);
    return at < 0 ? QString() : m_entries[at].id;
}

QStringList TaskbarOrganisation::members(const QString &entryId) const
{
    const int at = findEntry(entryId);
    if (at >= 0)
        return m_entries[at].windows;
    const int window = findWindow(entryId);
    return window < 0 ? QStringList() : m_entries[window].windows;
}

bool TaskbarOrganisation::isStack(const QString &entryId) const
{
    const int at = findEntry(entryId);
    return at >= 0 && m_entries[at].stack;
}

int TaskbarOrganisation::indexOf(const QString &entryId) const
{
    const int at = findEntry(entryId);
    if (at >= 0)
        return at;
    return findWindow(entryId);
}

bool TaskbarOrganisation::move(const QString &entryId, int index)
{
    int from = findEntry(entryId);
    if (from < 0)
        from = findWindow(entryId);
    if (from < 0 || m_entries.isEmpty())
        return false;
    const int to = qBound(0, index, m_entries.size() - 1);
    if (from == to)
        return false;
    m_entries.move(from, to);
    bump();
    return true;
}

bool TaskbarOrganisation::moveBy(const QString &entryId, int delta)
{
    const int from = indexOf(entryId);
    if (from < 0)
        return false;
    return move(m_entries[from].id, from + delta);
}

QString TaskbarOrganisation::group(const QString &sourceWindowId, const QString &targetWindowId)
{
    if (sourceWindowId.isEmpty() || targetWindowId.isEmpty() || sourceWindowId == targetWindowId)
        return {};
    int source = findWindow(sourceWindowId);
    int target = findWindow(targetWindowId);
    if (source < 0 || target < 0)
        return {};
    if (source == target)
        return m_entries[target].stack ? m_entries[target].id : QString();

    extract(sourceWindowId);
    target = findWindow(targetWindowId);
    if (target < 0)
        return {};
    Entry stack = m_entries[target];
    if (!stack.stack) {
        stack.stack = true;
        stack.id = QStringLiteral("stack:%1").arg(m_stackSerial++);
    }
    if (!stack.windows.contains(sourceWindowId))
        stack.windows.push_back(sourceWindowId);
    m_entries[target] = stack;
    bump();
    return stack.id;
}

bool TaskbarOrganisation::addToStack(const QString &windowId, const QString &stackId)
{
    const int stack = findEntry(stackId);
    const int window = findWindow(windowId);
    if (stack < 0 || window < 0 || !m_entries[stack].stack)
        return false;
    if (window == stack)
        return false;
    extract(windowId);
    const int dest = findEntry(stackId);
    if (dest < 0 || !m_entries[dest].stack)
        return false;
    if (!m_entries[dest].windows.contains(windowId))
        m_entries[dest].windows.push_back(windowId);
    bump();
    return true;
}

bool TaskbarOrganisation::detach(const QString &windowId)
{
    const int at = findWindow(windowId);
    if (at < 0 || !m_entries[at].stack)
        return false;
    m_entries[at].windows.removeAll(windowId);
    Entry loose;
    loose.id = windowId;
    loose.windows = {windowId};
    m_entries.insert(at + 1, loose);
    if (m_entries[at].windows.size() <= 1)
        collapse(at);
    bump();
    return true;
}

bool TaskbarOrganisation::ungroup(const QString &stackId)
{
    const int at = findEntry(stackId);
    if (at < 0 || !m_entries[at].stack)
        return false;
    const QStringList windows = m_entries[at].windows;
    m_entries.removeAt(at);
    for (int i = 0; i < windows.size(); ++i) {
        Entry entry;
        entry.id = windows[i];
        entry.windows = {windows[i]};
        m_entries.insert(at + i, entry);
    }
    bump();
    return true;
}

bool TaskbarOrganisation::load(const QString &path)
{
    QFile file(path);
    if (!file.open(QIODevice::ReadOnly))
        return false;
    const QJsonDocument doc = QJsonDocument::fromJson(file.readAll());
    if (!doc.isObject())
        return false;
    const QJsonArray rows = doc.object().value(QStringLiteral("entries")).toArray();
    QVector<Entry> loaded;
    for (const QJsonValue &value : rows) {
        const QJsonObject row = value.toObject();
        Entry entry;
        entry.id = row.value(QStringLiteral("id")).toString();
        entry.stack = row.value(QStringLiteral("stack")).toBool();
        for (const QJsonValue &id : row.value(QStringLiteral("windows")).toArray())
            entry.windows.push_back(id.toString());
        if (entry.id.isEmpty() || entry.windows.isEmpty())
            continue;
        loaded.push_back(entry);
        if (entry.stack && entry.id.startsWith(QLatin1String("stack:")))
            m_stackSerial = qMax(m_stackSerial, entry.id.mid(6).toInt() + 1);
    }
    if (loaded.isEmpty())
        return false;
    m_entries = loaded;
    bump();
    return true;
}

bool TaskbarOrganisation::save(const QString &path) const
{
    QJsonArray rows;
    for (const Entry &entry : m_entries) {
        QJsonObject row;
        row.insert(QStringLiteral("id"), entry.id);
        row.insert(QStringLiteral("stack"), entry.stack);
        row.insert(QStringLiteral("windows"), QJsonArray::fromStringList(entry.windows));
        rows.push_back(row);
    }
    QJsonObject root;
    root.insert(QStringLiteral("entries"), rows);
    QFile file(path);
    if (!file.open(QIODevice::WriteOnly | QIODevice::Truncate))
        return false;
    file.write(QJsonDocument(root).toJson(QJsonDocument::Compact));
    return true;
}

int TaskbarOrganisation::findEntry(const QString &entryId) const
{
    for (int i = 0; i < m_entries.size(); ++i)
        if (m_entries[i].id == entryId)
            return i;
    return -1;
}

int TaskbarOrganisation::findWindow(const QString &windowId) const
{
    for (int i = 0; i < m_entries.size(); ++i)
        if (m_entries[i].windows.contains(windowId))
            return i;
    return -1;
}

void TaskbarOrganisation::extract(const QString &windowId)
{
    const int at = findWindow(windowId);
    if (at < 0)
        return;
    if (!m_entries[at].stack) {
        m_entries.removeAt(at);
        return;
    }
    m_entries[at].windows.removeAll(windowId);
    if (m_entries[at].windows.isEmpty())
        m_entries.removeAt(at);
    else if (m_entries[at].windows.size() == 1)
        collapse(at);
}

void TaskbarOrganisation::collapse(int index)
{
    if (index < 0 || index >= m_entries.size() || m_entries[index].windows.size() != 1)
        return;
    m_entries[index].stack = false;
    m_entries[index].id = m_entries[index].windows.first();
}

void TaskbarOrganisation::bump()
{
    ++m_revision;
    emit changed();
}
