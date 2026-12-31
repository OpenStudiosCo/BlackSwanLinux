// Observes the KDE appearance settings of the session and forwards changes
// to KDE's own mechanisms.
//
// Colours and fonts reach the shell through the KDE platform theme and
// Kirigami. This object only reports what is selected and tells icons to
// reload when the icon theme changes.
#pragma once

#include <KConfigWatcher>
#include <KSharedConfig>
#include <QColor>
#include <QObject>
#include <QProcess>
#include <QStringList>
#include <QVariantList>

class ThemeSession : public QObject
{
    Q_OBJECT
    Q_PROPERTY(QString colorScheme READ colorScheme NOTIFY changed)
    Q_PROPERTY(QString iconTheme READ iconTheme NOTIFY iconsChanged)
    Q_PROPERTY(int iconRevision READ iconRevision NOTIFY iconsChanged)
    Q_PROPERTY(bool applying READ applying NOTIFY applyingChanged)
    Q_PROPERTY(QVariantList colorSchemes READ colorSchemes CONSTANT)
    Q_PROPERTY(QVariantList iconThemes READ iconThemes CONSTANT)
    Q_PROPERTY(QStringList fonts READ fonts CONSTANT)
    Q_PROPERTY(QStringList fixedFonts READ fixedFonts CONSTANT)
    Q_PROPERTY(QColor inactiveText READ inactiveText NOTIFY changed)
    Q_PROPERTY(QColor disabledText READ disabledText NOTIFY changed)
    Q_PROPERTY(QColor linkText READ linkText NOTIFY changed)
    Q_PROPERTY(QColor visitedLinkText READ visitedLinkText NOTIFY changed)
    Q_PROPERTY(qreal animationDurationFactor READ animationDurationFactor NOTIFY changed)
    Q_PROPERTY(bool reducedMotion READ reducedMotion NOTIFY changed)

public:
    explicit ThemeSession(QObject *parent = nullptr);
    static ThemeSession *instance();

    QString colorScheme() const { return m_scheme; }
    QString iconTheme() const { return m_icons; }
    int iconRevision() const { return m_revision; }
    bool applying() const { return m_apply.state() != QProcess::NotRunning; }
    QVariantList colorSchemes() const;
    QVariantList iconThemes() const;
    QStringList fonts() const;
    QStringList fixedFonts() const;
    QColor inactiveText() const { return m_inactiveText; }
    QColor disabledText() const { return m_disabledText; }
    QColor linkText() const { return m_linkText; }
    QColor visitedLinkText() const { return m_visitedLinkText; }
    qreal animationDurationFactor() const { return m_animationDurationFactor; }
    bool reducedMotion() const { return m_reducedMotion; }

    // Apply an installed KDE colour scheme to the whole session.
    Q_INVOKABLE bool applyColorScheme(const QString &id);
    // Select an icon theme the way the KDE icons module does.
    Q_INVOKABLE bool applyIconTheme(const QString &id);
    // Set the general interface font the way the KDE fonts module does.
    Q_INVOKABLE bool applyFont(const QString &family, int points);
    Q_INVOKABLE bool applyFixedFont(const QString &family, int points);
    Q_INVOKABLE QString fixedFont() const;
    Q_INVOKABLE bool applyAccentColor(const QString &color);
    Q_INVOKABLE QString accentColor() const;
    // The -symbolic variant of an icon when the current theme has one.
    Q_INVOKABLE QString symbolicIcon(const QString &name, int revision) const;

Q_SIGNALS:
    void changed();
    void iconsChanged();
    void applyingChanged();

protected:
    bool eventFilter(QObject *watched, QEvent *event) override;

private Q_SLOTS:
    void read();
    void iconChanged(int group);

private:
    QString resolvedColorScheme() const;
    void syncKonsoleProfile();
    KSharedConfigPtr m_globals;
    KConfigWatcher::Ptr m_watcher;
    QProcess m_apply;
    QString m_scheme;
    QString m_icons;
    QColor m_inactiveText;
    QColor m_disabledText;
    QColor m_linkText;
    QColor m_visitedLinkText;
    qreal m_animationDurationFactor = 1.0;
    bool m_reducedMotion = false;
    int m_revision = 0;
    bool m_pending = false;
};
