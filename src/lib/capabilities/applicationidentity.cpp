#include "applicationidentity.h"

#include <QRegularExpression>

QString applicationIdentity(const QString &id)
{
    QString value = id.trimmed();
    if (value.endsWith(QLatin1String(".desktop")))
        value.chop(8);
    return value;
}

bool isDesktopEntryIdentity(const QString &id)
{
    const QString value = applicationIdentity(id);
    if (value.isEmpty() || isCompositorHandle(value))
        return false;
    return !value.contains(QLatin1Char('/'));
}

bool isCompositorHandle(const QString &id)
{
    QString value = id.trimmed();
    if (value.startsWith(QLatin1Char('{')) && value.endsWith(QLatin1Char('}')))
        value = value.mid(1, value.size() - 2);
    static const QRegularExpression uuid(
        QStringLiteral("^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$"));
    return uuid.match(value).hasMatch();
}
