// Starts a catalogued application and leaves process management to the session.
#pragma once

#include "applicationcatalogue.h"
#include "catalog.h"

#include <QObject>
#include <QString>

class ApplicationLauncher : public QObject
{
    Q_OBJECT
    Q_PROPERTY(ApplicationCatalog *catalog READ catalog WRITE setCatalog NOTIFY catalogChanged)
    Q_PROPERTY(ApplicationCatalogue *catalogue READ catalogue WRITE setCatalogue NOTIFY catalogueChanged)

public:
    explicit ApplicationLauncher(QObject *parent = nullptr);

    ApplicationCatalog *catalog() const { return m_catalog; }
    void setCatalog(ApplicationCatalog *catalog);
    ApplicationCatalogue *catalogue() const { return m_catalogue; }
    void setCatalogue(ApplicationCatalogue *catalogue);

    Q_INVOKABLE bool launch(const QString &id);
    Q_INVOKABLE bool launchApplication(const QString &id);
    Q_INVOKABLE bool canOpenNewWindow(const QString &appId) const;
    Q_INVOKABLE bool openNewWindow(const QString &appId);

Q_SIGNALS:
    void catalogChanged();
    void catalogueChanged();
    void launched(const QString &id);
    void failed(const QString &id, const QString &reason);

private:
    bool startRecord(const QString &id, const QVariantMap &record, const QString &execOverride = {});
    ApplicationCatalogue *activeCatalogue() const;

    ApplicationCatalog *m_catalog = nullptr;
    ApplicationCatalogue *m_catalogue = nullptr;
};
