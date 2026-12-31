// Starts a catalogued application and leaves process management to the session.
#pragma once

#include "applicationcatalogue.h"
#include "applicationlaunchbackend.h"
#include "catalog.h"
#include "preferredapplications.h"

#include <QObject>
#include <QString>
#include <QStringList>
#include <QUrl>

class ApplicationLauncher : public QObject
{
    Q_OBJECT
    Q_PROPERTY(ApplicationCatalog *catalog READ catalog WRITE setCatalog NOTIFY catalogChanged)
    Q_PROPERTY(ApplicationCatalogue *catalogue READ catalogue WRITE setCatalogue NOTIFY catalogueChanged)
    Q_PROPERTY(PreferredApplications *preferred READ preferred WRITE setPreferred NOTIFY preferredChanged)

public:
    explicit ApplicationLauncher(QObject *parent = nullptr);

    ApplicationCatalog *catalog() const { return m_catalog; }
    void setCatalog(ApplicationCatalog *catalog);
    ApplicationCatalogue *catalogue() const { return m_catalogue; }
    void setCatalogue(ApplicationCatalogue *catalogue);
    PreferredApplications *preferred() const { return m_preferred; }
    void setPreferred(PreferredApplications *preferred);
    void setBackend(ApplicationLaunchBackend *backend);

    Q_INVOKABLE bool launch(const QString &id);
    Q_INVOKABLE bool launchApplication(const QString &id);
    Q_INVOKABLE bool launchWithResources(const QString &id, const QStringList &resources);
    Q_INVOKABLE bool invokeAction(const QString &id, const QString &action);
    Q_INVOKABLE bool canOpenNewWindow(const QString &appId) const;
    Q_INVOKABLE bool openNewWindow(const QString &appId);
    Q_INVOKABLE bool openResource(const QString &resource);
    Q_INVOKABLE bool launchTerminal(const QString &workingDirectory = {});
    Q_INVOKABLE bool launchPreferred(const QString &role, const QString &workingDirectory = {});
    Q_INVOKABLE QString preferredApplication(const QString &role) const;

Q_SIGNALS:
    void catalogChanged();
    void catalogueChanged();
    void preferredChanged();
    void launched(const QString &id);
    void failed(const QString &id, const QString &reason);

private:
    bool startIdentity(const QString &id, const QList<QUrl> &urls = {}, const QString &action = {});
    QString resolveIdentity(const QString &id) const;
    ApplicationCatalogue *activeCatalogue() const;
    ApplicationLaunchBackend *activeBackend();
    PreferredApplications *activePreferred();

    ApplicationCatalog *m_catalog = nullptr;
    ApplicationCatalogue *m_catalogue = nullptr;
    PreferredApplications *m_preferred = nullptr;
    ApplicationLaunchBackend *m_backend = nullptr;
};
