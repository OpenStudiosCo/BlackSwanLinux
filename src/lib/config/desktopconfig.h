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
    Q_PROPERTY(QString taskbarIsometricPreset READ taskbarIsometricPreset WRITE setTaskbarIsometricPreset NOTIFY changed)
    Q_PROPERTY(QString taskbarIsometricMaterial READ taskbarIsometricMaterial WRITE setTaskbarIsometricMaterial NOTIFY changed)
    Q_PROPERTY(qreal taskbarIsometricFace READ taskbarIsometricFace WRITE setTaskbarIsometricFace NOTIFY changed)
    Q_PROPERTY(qreal taskbarIsometricThickness READ taskbarIsometricThickness WRITE setTaskbarIsometricThickness NOTIFY changed)
    Q_PROPERTY(qreal taskbarIsometricDepth READ taskbarIsometricDepth WRITE setTaskbarIsometricDepth NOTIFY changed)
    Q_PROPERTY(qreal taskbarIsometricRise READ taskbarIsometricRise WRITE setTaskbarIsometricRise NOTIFY changed)
    Q_PROPERTY(qreal taskbarIsometricOverlap READ taskbarIsometricOverlap WRITE setTaskbarIsometricOverlap NOTIFY changed)
    Q_PROPERTY(qreal taskbarIsometricHoverLift READ taskbarIsometricHoverLift WRITE setTaskbarIsometricHoverLift NOTIFY changed)
    Q_PROPERTY(qreal taskbarIsometricHoverForward READ taskbarIsometricHoverForward WRITE setTaskbarIsometricHoverForward NOTIFY changed)
    Q_PROPERTY(qreal taskbarIsometricEdge READ taskbarIsometricEdge WRITE setTaskbarIsometricEdge NOTIFY changed)
    Q_PROPERTY(QString taskbarEdge READ taskbarEdge WRITE setTaskbarEdge NOTIFY changed)
    Q_PROPERTY(QString taskbarSizing READ taskbarSizing WRITE setTaskbarSizing NOTIFY changed)
    Q_PROPERTY(QString appearanceMode READ appearanceMode WRITE setAppearanceMode NOTIFY changed)
    Q_PROPERTY(QString effectsLevel READ effectsLevel WRITE setEffectsLevel NOTIFY changed)
    Q_PROPERTY(qreal glowIntensity READ glowIntensity WRITE setGlowIntensity NOTIFY changed)
    Q_PROPERTY(bool reactiveIllumination READ reactiveIllumination WRITE setReactiveIllumination NOTIFY changed)
    Q_PROPERTY(bool materialisation READ materialisation WRITE setMaterialisation NOTIFY changed)
    Q_PROPERTY(bool stackTransitions READ stackTransitions WRITE setStackTransitions NOTIFY changed)
    Q_PROPERTY(qreal motionIntensity READ motionIntensity WRITE setMotionIntensity NOTIFY changed)
    Q_PROPERTY(bool showWindowTitles READ showWindowTitles WRITE setShowWindowTitles NOTIFY changed)
    Q_PROPERTY(QString bladeTitles READ bladeTitles WRITE setBladeTitles NOTIFY changed)
    Q_PROPERTY(bool bladeTitleSharpness READ bladeTitleSharpness WRITE setBladeTitleSharpness NOTIFY changed)
    Q_PROPERTY(QString taskbarVisibility READ taskbarVisibility WRITE setTaskbarVisibility NOTIFY changed)
    Q_PROPERTY(bool bladeBackplate READ bladeBackplate WRITE setBladeBackplate NOTIFY changed)
    Q_PROPERTY(int retractedExposure READ retractedExposure WRITE setRetractedExposure NOTIFY changed)
    Q_PROPERTY(int revealDelayMs READ revealDelayMs WRITE setRevealDelayMs NOTIFY changed)
    Q_PROPERTY(int retractDelayMs READ retractDelayMs WRITE setRetractDelayMs NOTIFY changed)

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
    QString taskbarIsometricPreset() const { return m_taskbarIsometricPreset; }
    void setTaskbarIsometricPreset(const QString &value);
    QString taskbarIsometricMaterial() const { return m_taskbarIsometricMaterial; }
    void setTaskbarIsometricMaterial(const QString &value);
    qreal taskbarIsometricFace() const { return m_taskbarIsometricFace; }
    void setTaskbarIsometricFace(qreal value);
    qreal taskbarIsometricThickness() const { return m_taskbarIsometricThickness; }
    void setTaskbarIsometricThickness(qreal value);
    qreal taskbarIsometricDepth() const { return m_taskbarIsometricDepth; }
    void setTaskbarIsometricDepth(qreal value);
    qreal taskbarIsometricRise() const { return m_taskbarIsometricRise; }
    void setTaskbarIsometricRise(qreal value);
    qreal taskbarIsometricOverlap() const { return m_taskbarIsometricOverlap; }
    void setTaskbarIsometricOverlap(qreal value);
    qreal taskbarIsometricHoverLift() const { return m_taskbarIsometricHoverLift; }
    void setTaskbarIsometricHoverLift(qreal value);
    qreal taskbarIsometricHoverForward() const { return m_taskbarIsometricHoverForward; }
    void setTaskbarIsometricHoverForward(qreal value);
    qreal taskbarIsometricEdge() const { return m_taskbarIsometricEdge; }
    void setTaskbarIsometricEdge(qreal value);
    Q_INVOKABLE void applyIsometricPreset(const QString &value);
    Q_INVOKABLE void restoreIsometricDefaults();
    QString taskbarComposition() const { return m_taskbarComposition; }
    void setTaskbarComposition(const QString &value);
    QString taskbarEdge() const { return m_taskbarEdge; }
    void setTaskbarEdge(const QString &value);
    QString taskbarSizing() const { return m_taskbarSizing; }
    void setTaskbarSizing(const QString &value);
    QString appearanceMode() const { return m_appearanceMode; }
    void setAppearanceMode(const QString &value);
    QString effectsLevel() const { return m_effectsLevel; }
    void setEffectsLevel(const QString &value);
    qreal glowIntensity() const { return m_glowIntensity; }
    void setGlowIntensity(qreal value);
    bool reactiveIllumination() const { return m_reactiveIllumination; }
    void setReactiveIllumination(bool value);
    bool materialisation() const { return m_materialisation; }
    void setMaterialisation(bool value);
    bool stackTransitions() const { return m_stackTransitions; }
    void setStackTransitions(bool value);
    qreal motionIntensity() const { return m_motionIntensity; }
    void setMotionIntensity(qreal value);
    bool showWindowTitles() const { return m_bladeTitles != QLatin1String("never"); }
    void setShowWindowTitles(bool value);
    QString bladeTitles() const { return m_bladeTitles; }
    void setBladeTitles(const QString &value);
    bool bladeTitleSharpness() const { return m_bladeTitleSharpness; }
    void setBladeTitleSharpness(bool value);
    QString taskbarVisibility() const { return m_taskbarVisibility; }
    void setTaskbarVisibility(const QString &value);
    bool bladeBackplate() const { return m_bladeBackplate; }
    void setBladeBackplate(bool value);
    int retractedExposure() const { return m_retractedExposure; }
    void setRetractedExposure(int value);
    int revealDelayMs() const { return m_revealDelayMs; }
    void setRevealDelayMs(int value);
    int retractDelayMs() const { return m_retractDelayMs; }
    void setRetractDelayMs(int value);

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
    static QString normalizeTaskbarIsometricPreset(const QString &value);
    static QString normalizeTaskbarIsometricMaterial(const QString &value);
    static QString normalizeTaskbarComposition(const QString &value);
    static QString normalizeTaskbarEdge(const QString &value);
    static QString normalizeTaskbarSizing(const QString &value);
    static QString normalizeAppearanceMode(const QString &value);
    static QString normalizeEffectsLevel(const QString &value);
    static QString normalizeBladeTitles(const QString &value);
    static QString normalizeTaskbarVisibility(const QString &value);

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
    QString m_taskbarIsometricPreset = QStringLiteral("taskbar");
    QString m_taskbarIsometricMaterial = QStringLiteral("restrained");
    qreal m_taskbarIsometricFace = 0;
    qreal m_taskbarIsometricThickness = 0;
    qreal m_taskbarIsometricDepth = 0;
    qreal m_taskbarIsometricRise = 0;
    qreal m_taskbarIsometricOverlap = 0;
    qreal m_taskbarIsometricHoverLift = 0;
    qreal m_taskbarIsometricHoverForward = 0;
    qreal m_taskbarIsometricEdge = 0;
    QString m_taskbarComposition = QStringLiteral("compact");
    QString m_taskbarEdge = QStringLiteral("bottom");
    QString m_taskbarSizing = QStringLiteral("manual");
    QString m_appearanceMode = QStringLiteral("dark");
    QString m_effectsLevel = QStringLiteral("subtle");
    qreal m_glowIntensity = 0.55;
    bool m_reactiveIllumination = true;
    bool m_materialisation = true;
    bool m_stackTransitions = true;
    qreal m_motionIntensity = 1.0;
    bool m_showWindowTitles = true;
    QString m_bladeTitles = QStringLiteral("interaction");
    bool m_bladeTitleSharpness = true;
    QString m_taskbarVisibility = QStringLiteral("screen_edge");
    bool m_bladeBackplate = true;
    int m_retractedExposure = 64;
    int m_revealDelayMs = 1000;
    int m_retractDelayMs = 500;
    QHash<QString, AppPrefs> m_apps;
    QStringList m_presentationExtra;
    QStringList m_wallpaperExtra;
    QStringList m_appearanceExtra;
    QStringList m_taskbarExtra;
    QStringList m_unknown;
    bool m_loaded = false;
    QString m_error;
};
