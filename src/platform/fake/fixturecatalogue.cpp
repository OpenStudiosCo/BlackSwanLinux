#include "fixturecatalogue.h"

FixtureCatalogue::FixtureCatalogue(QObject *parent)
    : ApplicationCatalogue(parent)
{
}

void FixtureCatalogue::refresh()
{
}

void FixtureCatalogue::setEntries(const QVariantList &programs, const QHash<QString, QVariantMap> &launchRecords)
{
    QHash<QString, QVariantMap> records = launchRecords;
    if (records.isEmpty()) {
        for (const QVariant &value : programs) {
            const QVariantMap item = value.toMap();
            records.insert(item.value(QStringLiteral("id")).toString(), item);
        }
    }
    publish(true, {}, programs, records);
}

void FixtureCatalogue::setUnavailable(const QString &error)
{
    publish(false, error, {}, {});
}
