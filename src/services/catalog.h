// Discovers the curated set of launchable applications.
//
// Presentation asks this object for names and icons. Launching asks it for
// the desktop-entry identity behind a shortcut. Unavailable entries are
// omitted. Shortcut IDs remain a Black Swan policy mapped onto desktop-entry
// IDs.
#pragma once

#include "applicationcatalogue.h"

#include <QHash>
#include <QObject>
#include <QString>
#include <QStringList>
#include <QVariantList>
#include <QVariantMap>

class ApplicationCatalog : public QObject
{
    Q_OBJECT
    Q_PROPERTY(QVariantList applications READ applications NOTIFY applicationsChanged)
    Q_PROPERTY(ApplicationCatalogue *catalogue READ catalogue WRITE setCatalogue NOTIFY catalogueChanged)

public:
    explicit ApplicationCatalog(QObject *parent = nullptr);

    QVariantList applications() const { return m_applications; }
    ApplicationCatalogue *catalogue() const { return m_catalogue; }
    void setCatalogue(ApplicationCatalogue *catalogue);

    Q_INVOKABLE QVariantMap application(const QString &id) const;
    Q_INVOKABLE void refresh();
    QString desktopIdentity(const QString &id) const;
    QStringList workloadCommand(const QString &id) const;

    void setSearchPaths(const QStringList &paths);
    void setWorkloadBinary(const QString &path);

Q_SIGNALS:
    void applicationsChanged();
    void catalogueChanged();

private:
    QVariantMap desktopApplication(const QString &id, const QStringList &desktopIds) const;
    QVariantMap workloadApplication(const QString &id, const QString &name, const QString &mode,
                                    const QStringList &extra) const;
    QString workloadBinary() const;
    ApplicationCatalogue *activeCatalogue() const;

    ApplicationCatalogue *m_catalogue = nullptr;
    QStringList m_searchPaths;
    QString m_workloadBinary;
    QVariantList m_applications;
    QHash<QString, QString> m_identities;
    QHash<QString, QStringList> m_commands;
};
