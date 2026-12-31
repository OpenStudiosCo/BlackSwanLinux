#include "fixturepreferredapplications.h"

FixturePreferredApplications::FixturePreferredApplications(QObject *parent)
    : PreferredApplications(parent)
{
}

void FixturePreferredApplications::setApplication(const QString &role, const QString &id)
{
    m_roles.insert(role.trimmed().toLower(), id);
    publish(true, {});
    emit changed();
}

void FixturePreferredApplications::setUnavailable(const QString &error)
{
    m_roles.clear();
    publish(false, error);
    emit changed();
}

QString FixturePreferredApplications::application(const QString &role) const
{
    if (!available())
        return {};
    return m_roles.value(role.trimmed().toLower());
}
