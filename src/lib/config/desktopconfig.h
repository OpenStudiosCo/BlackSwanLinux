// Versioned Black Swan desktop preferences stored as TOML.
#pragma once

#include <QHash>
#include <QObject>
#include <QString>
#include <QStringList>

class DesktopConfig : public QObject
{
    Q_OBJECT
    Q_PROPERTY(int version READ version CONSTANT)
    Q_PROPERTY(QString path READ path CONSTANT)
    Q_PROPERTY(QString defaultPresentation READ defaultPresentation WRITE setDefaultPresentation NOTIFY changed)
    Q_PROPERTY(bool loaded READ loaded NOTIFY changed)
    Q_PROPERTY(QString error READ error NOTIFY changed)

public:
    static constexpr int CurrentVersion = 1;

    explicit DesktopConfig(QObject *parent = nullptr);

    int version() const { return m_version; }
    QString path() const { return m_path; }
    QString defaultPresentation() const { return m_defaultPresentation; }
    void setDefaultPresentation(const QString &value);
    bool loaded() const { return m_loaded; }
    QString error() const { return m_error; }

    Q_INVOKABLE QString applicationId(const QString &appId) const;
    Q_INVOKABLE QString presentation(const QString &appId) const;
    Q_INVOKABLE QString preview(const QString &appId) const;
    Q_INVOKABLE bool hasPreview(const QString &appId) const;
    Q_INVOKABLE void setPresentation(const QString &appId, const QString &value);
    Q_INVOKABLE void setPreview(const QString &appId, const QString &value);
    Q_INVOKABLE bool reload();
    Q_INVOKABLE bool save();
    Q_INVOKABLE QString describe() const;
    Q_INVOKABLE QStringList applications() const;
    Q_INVOKABLE void clearApplication(const QString &appId);
    Q_INVOKABLE void restoreDefaults();

    // Tests point the store at a temporary file.
    void setPath(const QString &path);

Q_SIGNALS:
    void changed();

private:
    struct AppPrefs {
        QString presentation;
        QString preview;
        QStringList extra;
    };

    bool parse(const QString &text);
    QString serialize() const;
    static QString normalizePresentation(const QString &value);
    static QString normalizePreview(const QString &value);

    QString m_path;
    int m_version = CurrentVersion;
    QString m_defaultPresentation = QStringLiteral("preview");
    QHash<QString, AppPrefs> m_apps;
    QStringList m_presentationExtra;
    QStringList m_unknown;
    bool m_loaded = false;
    QString m_error;
};
