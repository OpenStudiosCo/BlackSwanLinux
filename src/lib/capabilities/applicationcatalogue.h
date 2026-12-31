// Installed applications as Black Swan sees them.
//
// Consumers receive IDs, names, comments, icons and kinds. Desktop paths,
// Exec lines and upstream cache types stay inside the adapter. A failed load
// is reported as unavailable rather than as an empty catalogue.
#pragma once

#include <QHash>
#include <QObject>
#include <QString>
#include <QStringList>
#include <QVariantList>
#include <QVariantMap>

class ApplicationCatalogue : public QObject
{
    Q_OBJECT
    Q_PROPERTY(bool available READ available NOTIFY changed)
    Q_PROPERTY(QString error READ error NOTIFY changed)
    Q_PROPERTY(QVariantList programs READ programs NOTIFY changed)

public:
    explicit ApplicationCatalogue(QObject *parent = nullptr);

    bool available() const { return m_available; }
    QString error() const { return m_error; }
    QVariantList programs() const { return m_programs; }

    Q_INVOKABLE virtual void refresh();
    Q_INVOKABLE QVariantMap application(const QString &id) const;
    Q_INVOKABLE QVariantList search(const QString &query) const;
    Q_INVOKABLE bool contains(const QString &id) const;
    virtual void setSearchPaths(const QStringList &paths);

    // Adapter-internal launch metadata. Presentation and catalogue consumers
    // must not interpret these records. Launching uses a stable identity.
    QVariantMap launchRecord(const QString &id) const;

Q_SIGNALS:
    void changed();

protected:
    void publish(bool available, const QString &error, const QVariantList &programs,
                 const QHash<QString, QVariantMap> &launchRecords);

private:
    bool m_available = false;
    QString m_error;
    QVariantList m_programs;
    QHash<QString, QVariantMap> m_launch;
};
