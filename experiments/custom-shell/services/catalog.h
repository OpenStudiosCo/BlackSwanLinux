// Discovers the curated set of launchable applications.
//
// Presentation asks this object for names and icons. Launching asks it for
// the resolved command. Unavailable entries are omitted.
#pragma once

#include <QObject>
#include <QString>
#include <QStringList>
#include <QVariantList>
#include <QVariantMap>

class ApplicationCatalog : public QObject
{
    Q_OBJECT
    Q_PROPERTY(QVariantList applications READ applications NOTIFY applicationsChanged)

public:
    explicit ApplicationCatalog(QObject *parent = nullptr);

    QVariantList applications() const { return m_applications; }
    Q_INVOKABLE QVariantMap application(const QString &id) const;
    Q_INVOKABLE void refresh();

    // Used by tests to point discovery at a temporary applications directory.
    void setSearchPaths(const QStringList &paths);
    void setWorkloadBinary(const QString &path);

Q_SIGNALS:
    void applicationsChanged();

private:
    QVariantMap desktopApplication(const QString &id, const QStringList &desktopIds) const;
    QVariantMap workloadApplication(const QString &id, const QString &name, const QString &mode,
                                    const QStringList &extra) const;
    QString findDesktopFile(const QString &desktopId) const;
    QStringList applicationDirs() const;
    QString workloadBinary() const;

    QStringList m_searchPaths;
    QString m_workloadBinary;
    QVariantList m_applications;
};
