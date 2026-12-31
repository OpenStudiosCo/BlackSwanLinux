// Preferred applications from KDE and FreeDesktop configuration.
#pragma once

#include "preferredapplications.h"

#include <KConfigWatcher>
#include <KSharedConfig>

class KPreferredApplications : public PreferredApplications
{
    Q_OBJECT

public:
    explicit KPreferredApplications(QObject *parent = nullptr);

    void refresh() override;
    QString application(const QString &role) const override;

private:
    QString terminalApplication() const;
    QString mimeApplication(const QStringList &mimeTypes) const;

    KSharedConfigPtr m_globals;
    KConfigWatcher::Ptr m_watcher;
};
