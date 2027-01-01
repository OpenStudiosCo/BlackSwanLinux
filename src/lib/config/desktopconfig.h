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
    Q_PROPERTY(QString wallpaperImage READ wallpaperImage WRITE setWallpaperImage NOTIFY changed)
    Q_PROPERTY(QString wallpaperMode READ wallpaperMode WRITE setWallpaperMode NOTIFY changed)
    Q_PROPERTY(QString backgroundColor READ backgroundColor WRITE setBackgroundColor NOTIFY changed)
    Q_PROPERTY(QString treatment READ treatment WRITE setTreatment NOTIFY changed)
    Q_PROPERTY(bool animations READ animations WRITE setAnimations NOTIFY changed)
    Q_PROPERTY(int taskbarHeight READ taskbarHeight WRITE setTaskbarHeight NOTIFY changed)
    Q_PROPERTY(int taskbarRadius READ taskbarRadius WRITE setTaskbarRadius NOTIFY changed)
    Q_PROPERTY(qreal taskbarOpacity READ taskbarOpacity WRITE setTaskbarOpacity NOTIFY changed)
    Q_PROPERTY(int taskbarMargin READ taskbarMargin WRITE setTaskbarMargin NOTIFY changed)
    Q_PROPERTY(bool taskbarFloating READ taskbarFloating WRITE setTaskbarFloating NOTIFY changed)
    Q_PROPERTY(bool overlayControls READ overlayControls WRITE setOverlayControls NOTIFY changed)
    Q_PROPERTY(QString clockFormat READ clockFormat WRITE setClockFormat NOTIFY changed)
    Q_PROPERTY(int previewPadding READ previewPadding WRITE setPreviewPadding NOTIFY changed)
    Q_PROPERTY(int cellSpacing READ cellSpacing WRITE setCellSpacing NOTIFY changed)
    Q_PROPERTY(QString taskbarLayout READ taskbarLayout WRITE setTaskbarLayout NOTIFY changed)
    Q_PROPERTY(QString taskbarAngledStyle READ taskbarAngledStyle WRITE setTaskbarAngledStyle NOTIFY changed)
    Q_PROPERTY(QString taskbarComposition READ taskbarComposition WRITE setTaskbarComposition NOTIFY changed)
    Q_PROPERTY(qreal taskbarAngledYaw READ taskbarAngledYaw WRITE setTaskbarAngledYaw NOTIFY changed)
    Q_PROPERTY(qreal taskbarAngledPitch READ taskbarAngledPitch WRITE setTaskbarAngledPitch NOTIFY changed)
    Q_PROPERTY(qreal taskbarAngledDepth READ taskbarAngledDepth WRITE setTaskbarAngledDepth NOTIFY changed)
    Q_PROPERTY(bool taskbarAngledHover READ taskbarAngledHover WRITE setTaskbarAngledHover NOTIFY changed)

public:
    static constexpr int CurrentVersion = 1;

    explicit DesktopConfig(QObject *parent = nullptr);

    int version() const { return m_version; }
    QString path() const { return m_path; }
    QString defaultPresentation() const { return m_defaultPresentation; }
    void setDefaultPresentation(const QString &value);
    bool loaded() const { return m_loaded; }
    QString error() const { return m_error; }

    QString wallpaperImage() const { return m_wallpaperImage; }
    void setWallpaperImage(const QString &value);
    QString wallpaperMode() const { return m_wallpaperMode; }
    void setWallpaperMode(const QString &value);
    QString backgroundColor() const { return m_backgroundColor; }
    void setBackgroundColor(const QString &value);
    QString treatment() const { return m_treatment; }
    void setTreatment(const QString &value);
    bool animations() const { return m_animations; }
    void setAnimations(bool value);
    int taskbarHeight() const { return m_taskbarHeight; }
    void setTaskbarHeight(int value);
    int taskbarRadius() const { return m_taskbarRadius; }
    void setTaskbarRadius(int value);
    qreal taskbarOpacity() const { return m_taskbarOpacity; }
    void setTaskbarOpacity(qreal value);
    int taskbarMargin() const { return m_taskbarMargin; }
    void setTaskbarMargin(int value);
    bool taskbarFloating() const { return m_taskbarFloating; }
    void setTaskbarFloating(bool value);
    bool overlayControls() const { return m_overlayControls; }
    void setOverlayControls(bool value);
    QString clockFormat() const { return m_clockFormat; }
    void setClockFormat(const QString &value);
    int previewPadding() const { return m_previewPadding; }
    void setPreviewPadding(int value);
    int cellSpacing() const { return m_cellSpacing; }
    void setCellSpacing(int value);
    QString taskbarLayout() const { return m_taskbarLayout; }
    void setTaskbarLayout(const QString &value);
    QString taskbarAngledStyle() const { return m_taskbarAngledStyle; }
    void setTaskbarAngledStyle(const QString &value);
    qreal taskbarAngledYaw() const { return m_taskbarAngledYaw; }
    void setTaskbarAngledYaw(qreal value);
    qreal taskbarAngledPitch() const { return m_taskbarAngledPitch; }
    void setTaskbarAngledPitch(qreal value);
    qreal taskbarAngledDepth() const { return m_taskbarAngledDepth; }
    void setTaskbarAngledDepth(qreal value);
    bool taskbarAngledHover() const { return m_taskbarAngledHover; }
    void setTaskbarAngledHover(bool value);
    QString taskbarComposition() const { return m_taskbarComposition; }
    void setTaskbarComposition(const QString &value);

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
    Q_INVOKABLE void restoreAppearance();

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
    void resetAppearance();
    static QString normalizePresentation(const QString &value);
    static QString normalizePreview(const QString &value);
    static QString normalizeWallpaperMode(const QString &value);
    static QString normalizeTreatment(const QString &value);
    static QString normalizeTaskbarLayout(const QString &value);
    static QString normalizeTaskbarAngledStyle(const QString &value);
    static QString normalizeTaskbarComposition(const QString &value);

    QString m_path;
    int m_version = CurrentVersion;
    QString m_defaultPresentation = QStringLiteral("preview");
    QString m_wallpaperImage;
    QString m_wallpaperMode = QStringLiteral("fill");
    QString m_backgroundColor;
    QString m_treatment = QStringLiteral("swan");
    bool m_animations = true;
    int m_taskbarHeight = 136;
    int m_taskbarRadius = 6;
    qreal m_taskbarOpacity = 0.94;
    int m_taskbarMargin = 6;
    bool m_taskbarFloating = true;
    bool m_overlayControls = true;
    QString m_clockFormat;
    int m_previewPadding = 4;
    int m_cellSpacing = 4;
    QString m_taskbarLayout = QStringLiteral("flat");
    QString m_taskbarAngledStyle = QStringLiteral("isometric");
    qreal m_taskbarAngledYaw = 0;
    qreal m_taskbarAngledPitch = 0;
    qreal m_taskbarAngledDepth = 0;
    bool m_taskbarAngledHover = true;
    QString m_taskbarComposition = QStringLiteral("compact");
    QHash<QString, AppPrefs> m_apps;
    QStringList m_presentationExtra;
    QStringList m_wallpaperExtra;
    QStringList m_appearanceExtra;
    QStringList m_taskbarExtra;
    QStringList m_unknown;
    bool m_loaded = false;
    QString m_error;
};
