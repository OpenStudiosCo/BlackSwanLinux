#include "applicationcatalogue.h"

#include "applicationidentity.h"

ApplicationCatalogue::ApplicationCatalogue(QObject *parent)
    : QObject(parent)
{
}

void ApplicationCatalogue::refresh()
{
}

void ApplicationCatalogue::setSearchPaths(const QStringList &)
{
}

QVariantMap ApplicationCatalogue::application(const QString &id) const
{
    const QString key = applicationIdentity(id);
    for (const QVariant &value : m_programs) {
        const QVariantMap item = value.toMap();
        if (item.value(QStringLiteral("id")).toString() == key)
            return item;
    }
    return {};
}

QVariantList ApplicationCatalogue::search(const QString &query) const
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

bool ApplicationCatalogue::contains(const QString &id) const
{
    return !application(id).isEmpty();
}

QVariantMap ApplicationCatalogue::launchRecord(const QString &id) const
{
    return m_launch.value(applicationIdentity(id));
}

void ApplicationCatalogue::publish(bool available, const QString &error, const QVariantList &programs,
                                   const QHash<QString, QVariantMap> &launchRecords)
{
    if (available == m_available && error == m_error && programs == m_programs && launchRecords == m_launch)
        return;
    m_available = available;
    m_error = error;
    if (available) {
        m_programs = programs;
        m_launch = launchRecords;
    }
    emit changed();
}
