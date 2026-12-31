// In-memory catalogue used to replace the production adapter in tests.
#pragma once

#include "applicationcatalogue.h"

class FixtureCatalogue : public ApplicationCatalogue
{
    Q_OBJECT

public:
    explicit FixtureCatalogue(QObject *parent = nullptr);

    void refresh() override;
    void setEntries(const QVariantList &programs, const QHash<QString, QVariantMap> &launchRecords = {});
    void setUnavailable(const QString &error);
};
