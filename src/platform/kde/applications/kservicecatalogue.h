// Production application catalogue backed by KService and KSycoca.
#pragma once

#include "applicationcatalogue.h"

class KServiceCatalogue : public ApplicationCatalogue
{
    Q_OBJECT

public:
    explicit KServiceCatalogue(QObject *parent = nullptr);

    void refresh() override;

    // Tests point discovery at isolated XDG directories before the first refresh.
    void setSearchPaths(const QStringList &paths) override;

private:
    QStringList m_searchPaths;
};
