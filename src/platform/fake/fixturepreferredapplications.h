// Preferred-application fixture for replacement tests.
#pragma once

#include "preferredapplications.h"

#include <QHash>

class FixturePreferredApplications : public PreferredApplications
{
    Q_OBJECT

public:
    explicit FixturePreferredApplications(QObject *parent = nullptr);

    void setApplication(const QString &role, const QString &id);
    void setUnavailable(const QString &error);

    QString application(const QString &role) const override;

private:
    QHash<QString, QString> m_roles;
};
