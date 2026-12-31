// Preferred application roles resolved from the platform.
//
// Black Swan asks for a role. KDE and FreeDesktop configuration remain the
// store. A missing provider is distinct from an empty catalogue.
#pragma once

#include <QObject>
#include <QString>

class PreferredApplications : public QObject
{
    Q_OBJECT
    Q_PROPERTY(bool available READ available NOTIFY changed)
    Q_PROPERTY(QString error READ error NOTIFY changed)
    Q_PROPERTY(QString terminal READ terminal NOTIFY changed)
    Q_PROPERTY(QString fileManager READ fileManager NOTIFY changed)
    Q_PROPERTY(QString browser READ browser NOTIFY changed)
    Q_PROPERTY(QString editor READ editor NOTIFY changed)

public:
    explicit PreferredApplications(QObject *parent = nullptr);

    bool available() const { return m_available; }
    QString error() const { return m_error; }
    QString terminal() const { return application(QStringLiteral("terminal")); }
    QString fileManager() const { return application(QStringLiteral("filemanager")); }
    QString browser() const { return application(QStringLiteral("browser")); }
    QString editor() const { return application(QStringLiteral("editor")); }

    Q_INVOKABLE virtual void refresh();
    Q_INVOKABLE virtual QString application(const QString &role) const;

Q_SIGNALS:
    void changed();

protected:
    void publish(bool available, const QString &error);

private:
    bool m_available = true;
    QString m_error;
};
