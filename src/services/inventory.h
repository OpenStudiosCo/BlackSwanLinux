// Installed desktop applications for the Services catalogue.
//
// Discovery uses XDG desktop entries. Hidden, unavailable and library-like
// entries are omitted. The curated launcher catalogue stays separate.
#pragma once

#include <QObject>
#include <QString>
#include <QStringList>
#include <QVariantList>
#include <QVariantMap>

class ApplicationInventory : public QObject
{
    Q_OBJECT
    Q_PROPERTY(QVariantList programs READ programs NOTIFY programsChanged)

public:
    explicit ApplicationInventory(QObject *parent = nullptr);

    QVariantList programs() const { return m_programs; }
    Q_INVOKABLE void refresh();
    Q_INVOKABLE QVariantMap program(const QString &id) const;
    Q_INVOKABLE QVariantList search(const QString &query) const;

    void setSearchPaths(const QStringList &paths);

Q_SIGNALS:
    void programsChanged();

private:
    QStringList applicationDirs() const;

    QStringList m_searchPaths;
    QVariantList m_programs;
};
