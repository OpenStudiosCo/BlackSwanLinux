// Starts a catalogued application and leaves process management to the session.
#pragma once

#include "catalog.h"

#include <QObject>
#include <QString>

class ApplicationLauncher : public QObject
{
    Q_OBJECT
    Q_PROPERTY(ApplicationCatalog *catalog READ catalog WRITE setCatalog NOTIFY catalogChanged)

public:
    explicit ApplicationLauncher(QObject *parent = nullptr);

    ApplicationCatalog *catalog() const { return m_catalog; }
    void setCatalog(ApplicationCatalog *catalog);

    Q_INVOKABLE bool launch(const QString &id);
    Q_INVOKABLE bool launchFile(const QString &path);
    Q_INVOKABLE bool canOpenNewWindow(const QString &appId) const;
    Q_INVOKABLE bool openNewWindow(const QString &appId);

Q_SIGNALS:
    void catalogChanged();
    void launched(const QString &id);
    void failed(const QString &id, const QString &reason);

private:
    ApplicationCatalog *m_catalog = nullptr;
};
