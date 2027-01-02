#include "desktopconfig.h"

#include <QDir>
#include <QFile>
#include <QFileInfo>
#include <QSaveFile>
#include <QTextStream>

namespace {

QString configPath()
{
    QString root = qEnvironmentVariable("XDG_CONFIG_HOME");
    if (root.isEmpty())
        root = QDir::homePath() + QStringLiteral("/.config");
    return root + QStringLiteral("/blackswan/desktop.toml");
}

QString unquote(QString value)
{
    value = value.trimmed();
    if (value.size() >= 2 && ((value.startsWith(QLatin1Char('"')) && value.endsWith(QLatin1Char('"')))
                              || (value.startsWith(QLatin1Char('\'')) && value.endsWith(QLatin1Char('\'')))))
        return value.mid(1, value.size() - 2);
    return value;
}

QString quote(const QString &value)
{
    QString escaped = value;
    escaped.replace(QLatin1Char('\\'), QLatin1String("\\\\"));
    escaped.replace(QLatin1Char('"'), QLatin1String("\\\""));
    return QLatin1Char('"') + escaped + QLatin1Char('"');
}

bool parseBool(const QString &value, bool *ok)
{
    const QString name = value.trimmed().toLower();
    if (name == QLatin1String("true") || name == QLatin1String("1")) {
        *ok = true;
        return true;
    }
    if (name == QLatin1String("false") || name == QLatin1String("0")) {
        *ok = true;
        return false;
    }
    *ok = false;
    return false;
}

} // namespace

DesktopConfig::DesktopConfig(QObject *parent)
    : QObject(parent)
    , m_path(configPath())
{
    reload();
}

QString DesktopConfig::applicationId(const QString &appId) const
{
    QString id = appId.trimmed();
    if (id.endsWith(QLatin1String(".desktop")))
        id.chop(8);
    return id;
}

QString DesktopConfig::normalizePresentation(const QString &value)
{
    const QString name = value.trimmed().toLower();
    if (name == QLatin1String("icon") || name == QLatin1String("hidden") || name == QLatin1String("preview"))
        return name;
    return {};
}

QString DesktopConfig::normalizePreview(const QString &value)
{
    const QString name = value.trimmed().toLower();
    if (name == QLatin1String("default") || name == QLatin1String("scale") || name == QLatin1String("reflow"))
        return name;
    return {};
}

QString DesktopConfig::normalizeWallpaperMode(const QString &value)
{
    const QString name = value.trimmed().toLower();
    if (name == QLatin1String("fill") || name == QLatin1String("fit") || name == QLatin1String("stretch")
        || name == QLatin1String("center") || name == QLatin1String("tile"))
        return name;
    return {};
}

QString DesktopConfig::normalizeTreatment(const QString &value)
{
    const QString name = value.trimmed().toLower();
    if (name == QLatin1String("swan") || name == QLatin1String("baseline") || name == QLatin1String("cygnet")
        || name == QLatin1String("glass") || name == QLatin1String("classic"))
        return name;
    return {};
}

QString DesktopConfig::normalizeTaskbarLayout(const QString &value)
{
    const QString name = value.trimmed().toLower();
    if (name == QLatin1String("flat") || name == QLatin1String("stacked") || name == QLatin1String("angled"))
        return name;
    return {};
}

QString DesktopConfig::normalizeTaskbarAngledStyle(const QString &value)
{
    const QString name = value.trimmed().toLower();
    if (name == QLatin1String("isometric") || name == QLatin1String("perspective"))
        return name;
    return {};
}

QString DesktopConfig::normalizeTaskbarIsometricPreset(const QString &value)
{
    const QString name = value.trimmed().toLower();
    if (name == QLatin1String("taskbar") || name == QLatin1String("reference"))
        return name;
    return {};
}

QString DesktopConfig::normalizeTaskbarIsometricMaterial(const QString &value)
{
    const QString name = value.trimmed().toLower();
    if (name == QLatin1String("restrained") || name == QLatin1String("illuminated"))
        return name;
    return {};
}

QString DesktopConfig::normalizeTaskbarComposition(const QString &value)
{
    const QString name = value.trimmed().toLower();
    if (name == QLatin1String("compact") || name == QLatin1String("full-width")
        || name == QLatin1String("floating-islands"))
        return name;
    return {};
}

QString DesktopConfig::normalizeTaskbarEdge(const QString &value)
{
    const QString name = value.trimmed().toLower();
    if (name == QLatin1String("bottom") || name == QLatin1String("top")
        || name == QLatin1String("left") || name == QLatin1String("right"))
        return name;
    return {};
}

QString DesktopConfig::normalizeTaskbarSizing(const QString &value)
{
    const QString name = value.trimmed().toLower();
    if (name == QLatin1String("manual") || name == QLatin1String("adaptive"))
        return name;
    return {};
}

QString DesktopConfig::normalizeAppearanceMode(const QString &value)
{
    const QString name = value.trimmed().toLower();
    if (name == QLatin1String("dark") || name == QLatin1String("light")
        || name == QLatin1String("neon"))
        return name;
    return {};
}

QString DesktopConfig::normalizeEffectsLevel(const QString &value)
{
    const QString name = value.trimmed().toLower();
    if (name == QLatin1String("off") || name == QLatin1String("subtle")
        || name == QLatin1String("cinematic"))
        return name;
    return {};
}

QString DesktopConfig::normalizeBladeTitles(const QString &value)
{
    const QString name = value.trimmed().toLower();
    if (name == QLatin1String("interaction") || name == QLatin1String("always")
        || name == QLatin1String("never"))
        return name;
    return {};
}

QString DesktopConfig::normalizeTaskbarVisibility(const QString &value)
{
    const QString name = value.trimmed().toLower();
    if (name == QLatin1String("retractable") || name == QLatin1String("screen_edge")
        || name == QLatin1String("screen-edge"))
        return QStringLiteral("screen_edge");
    if (name == QLatin1String("taskbar_boundary") || name == QLatin1String("taskbar-boundary")
        || name == QLatin1String("boundary"))
        return QStringLiteral("taskbar_boundary");
    if (name == QLatin1String("always"))
        return name;
    return {};
}

void DesktopConfig::setPath(const QString &path)
{
    m_path = path;
    reload();
}

void DesktopConfig::setDefaultPresentation(const QString &value)
{
    const QString name = normalizePresentation(value);
    if (name.isEmpty() || name == m_defaultPresentation)
        return;
    m_defaultPresentation = name;
    save();
    emit changed();
}

void DesktopConfig::setWallpaperImage(const QString &value)
{
    if (value == m_wallpaperImage)
        return;
    m_wallpaperImage = value;
    save();
    emit changed();
}

void DesktopConfig::setWallpaperMode(const QString &value)
{
    const QString name = normalizeWallpaperMode(value);
    if (name.isEmpty() || name == m_wallpaperMode)
        return;
    m_wallpaperMode = name;
    save();
    emit changed();
}

void DesktopConfig::setBackgroundColor(const QString &value)
{
    if (value == m_backgroundColor)
        return;
    m_backgroundColor = value;
    save();
    emit changed();
}

void DesktopConfig::setTreatment(const QString &value)
{
    const QString name = normalizeTreatment(value);
    if (name.isEmpty() || name == m_treatment)
        return;
    m_treatment = name;
    save();
    emit changed();
}

void DesktopConfig::setAnimations(bool value)
{
    if (value == m_animations)
        return;
    m_animations = value;
    save();
    emit changed();
}

void DesktopConfig::setTaskbarHeight(int value)
{
    value = qBound(72, value, 220);
    if (value == m_taskbarHeight)
        return;
    m_taskbarHeight = value;
    save();
    emit changed();
}

void DesktopConfig::setTaskbarRadius(int value)
{
    value = qBound(0, value, 28);
    if (value == m_taskbarRadius)
        return;
    m_taskbarRadius = value;
    save();
    emit changed();
}

void DesktopConfig::setTaskbarOpacity(qreal value)
{
    value = qBound(0.45, value, 1.0);
    if (qFuzzyCompare(value, m_taskbarOpacity))
        return;
    m_taskbarOpacity = value;
    save();
    emit changed();
}

void DesktopConfig::setTaskbarMargin(int value)
{
    value = qBound(0, value, 32);
    if (value == m_taskbarMargin)
        return;
    m_taskbarMargin = value;
    save();
    emit changed();
}

void DesktopConfig::setTaskbarFloating(bool value)
{
    if (value == m_taskbarFloating)
        return;
    m_taskbarFloating = value;
    if (!value)
        m_taskbarComposition = QStringLiteral("full-width");
    else if (m_taskbarComposition == QLatin1String("full-width"))
        m_taskbarComposition = QStringLiteral("compact");
    save();
    emit changed();
}

void DesktopConfig::setOverlayControls(bool value)
{
    if (value == m_overlayControls)
        return;
    m_overlayControls = value;
    save();
    emit changed();
}

void DesktopConfig::setClockFormat(const QString &value)
{
    if (value == m_clockFormat)
        return;
    m_clockFormat = value;
    save();
    emit changed();
}

void DesktopConfig::setPreviewPadding(int value)
{
    value = qBound(0, value, 16);
    if (value == m_previewPadding)
        return;
    m_previewPadding = value;
    save();
    emit changed();
}

void DesktopConfig::setCellSpacing(int value)
{
    value = qBound(0, value, 16);
    if (value == m_cellSpacing)
        return;
    m_cellSpacing = value;
    save();
    emit changed();
}

void DesktopConfig::setTaskbarLayout(const QString &value)
{
    const QString name = normalizeTaskbarLayout(value);
    if (name.isEmpty() || name == m_taskbarLayout)
        return;
    m_taskbarLayout = name;
    save();
    emit changed();
}

void DesktopConfig::setTaskbarAngledStyle(const QString &value)
{
    const QString name = normalizeTaskbarAngledStyle(value);
    if (name.isEmpty() || name == m_taskbarAngledStyle)
        return;
    m_taskbarAngledStyle = name;
    save();
    emit changed();
}

void DesktopConfig::setTaskbarAngledYaw(qreal value)
{
    value = qBound(0.0, value, 70.0);
    if (qFuzzyCompare(value + 1.0, m_taskbarAngledYaw + 1.0))
        return;
    m_taskbarAngledYaw = value;
    save();
    emit changed();
}

void DesktopConfig::setTaskbarAngledPitch(qreal value)
{
    value = qBound(0.0, value, 30.0);
    if (qFuzzyCompare(value + 1.0, m_taskbarAngledPitch + 1.0))
        return;
    m_taskbarAngledPitch = value;
    save();
    emit changed();
}

void DesktopConfig::setTaskbarAngledDepth(qreal value)
{
    value = qBound(0.0, value, 2400.0);
    if (qFuzzyCompare(value + 1.0, m_taskbarAngledDepth + 1.0))
        return;
    m_taskbarAngledDepth = value;
    save();
    emit changed();
}

void DesktopConfig::setTaskbarAngledHover(bool value)
{
    if (value == m_taskbarAngledHover)
        return;
    m_taskbarAngledHover = value;
    save();
    emit changed();
}

void DesktopConfig::setTaskbarIsometricPreset(const QString &value)
{
    const QString name = normalizeTaskbarIsometricPreset(value);
    if (name.isEmpty() || name == m_taskbarIsometricPreset)
        return;
    m_taskbarIsometricPreset = name;
    save();
    emit changed();
}

void DesktopConfig::setTaskbarIsometricMaterial(const QString &value)
{
    const QString name = normalizeTaskbarIsometricMaterial(value);
    if (name.isEmpty() || name == m_taskbarIsometricMaterial)
        return;
    m_taskbarIsometricMaterial = name;
    save();
    emit changed();
}

void DesktopConfig::setTaskbarIsometricFace(qreal value)
{
    value = value <= 0 ? 0 : qBound(8.0, value, 36.0);
    if (qFuzzyCompare(value + 1.0, m_taskbarIsometricFace + 1.0))
        return;
    m_taskbarIsometricFace = value;
    save();
    emit changed();
}

void DesktopConfig::setTaskbarIsometricThickness(qreal value)
{
    value = value <= 0 ? 0 : qBound(1.0, value, 8.0);
    if (qFuzzyCompare(value + 1.0, m_taskbarIsometricThickness + 1.0))
        return;
    m_taskbarIsometricThickness = value;
    save();
    emit changed();
}

void DesktopConfig::setTaskbarIsometricDepth(qreal value)
{
    value = value <= 0 ? 0 : qBound(4.0, value, 48.0);
    if (qFuzzyCompare(value + 1.0, m_taskbarIsometricDepth + 1.0))
        return;
    m_taskbarIsometricDepth = value;
    save();
    emit changed();
}

void DesktopConfig::setTaskbarIsometricRise(qreal value)
{
    value = value < 0 ? 0 : qBound(0.0, value, 24.0);
    if (qFuzzyCompare(value + 1.0, m_taskbarIsometricRise + 1.0))
        return;
    m_taskbarIsometricRise = value;
    save();
    emit changed();
}

void DesktopConfig::setTaskbarIsometricOverlap(qreal value)
{
    value = value <= 0 ? 0 : qBound(0.08, value, 0.62);
    if (qFuzzyCompare(value + 1.0, m_taskbarIsometricOverlap + 1.0))
        return;
    m_taskbarIsometricOverlap = value;
    save();
    emit changed();
}

void DesktopConfig::setTaskbarIsometricHoverLift(qreal value)
{
    value = value <= 0 ? 0 : qBound(4.0, value, 24.0);
    if (qFuzzyCompare(value + 1.0, m_taskbarIsometricHoverLift + 1.0))
        return;
    m_taskbarIsometricHoverLift = value;
    save();
    emit changed();
}

void DesktopConfig::setTaskbarIsometricHoverForward(qreal value)
{
    value = value <= 0 ? 0 : qBound(2.0, value, 20.0);
    if (qFuzzyCompare(value + 1.0, m_taskbarIsometricHoverForward + 1.0))
        return;
    m_taskbarIsometricHoverForward = value;
    save();
    emit changed();
}

void DesktopConfig::setTaskbarIsometricEdge(qreal value)
{
    value = value <= 0 ? 0 : qBound(0.2, value, 1.0);
    if (qFuzzyCompare(value + 1.0, m_taskbarIsometricEdge + 1.0))
        return;
    m_taskbarIsometricEdge = value;
    save();
    emit changed();
}

void DesktopConfig::applyIsometricPreset(const QString &value)
{
    const QString name = normalizeTaskbarIsometricPreset(value);
    if (name.isEmpty())
        return;
    m_taskbarIsometricPreset = name;
    m_taskbarIsometricFace = 0;
    m_taskbarIsometricThickness = 0;
    m_taskbarIsometricDepth = 0;
    m_taskbarIsometricRise = 0;
    m_taskbarIsometricOverlap = 0;
    save();
    emit changed();
}

void DesktopConfig::restoreIsometricDefaults()
{
    m_taskbarIsometricPreset = QStringLiteral("taskbar");
    m_taskbarIsometricMaterial = QStringLiteral("restrained");
    m_taskbarIsometricFace = 0;
    m_taskbarIsometricThickness = 0;
    m_taskbarIsometricDepth = 0;
    m_taskbarIsometricRise = 0;
    m_taskbarIsometricOverlap = 0;
    m_taskbarIsometricHoverLift = 0;
    m_taskbarIsometricHoverForward = 0;
    m_taskbarIsometricEdge = 0;
    save();
    emit changed();
}

void DesktopConfig::setTaskbarComposition(const QString &value)
{
    const QString name = normalizeTaskbarComposition(value);
    if (name.isEmpty() || name == m_taskbarComposition)
        return;
    m_taskbarComposition = name;
    m_taskbarFloating = name != QLatin1String("full-width");
    save();
    emit changed();
}

void DesktopConfig::setTaskbarEdge(const QString &value)
{
    const QString name = normalizeTaskbarEdge(value);
    if (name.isEmpty() || name == m_taskbarEdge)
        return;
    m_taskbarEdge = name;
    save();
    emit changed();
}

void DesktopConfig::setTaskbarSizing(const QString &value)
{
    const QString name = normalizeTaskbarSizing(value);
    if (name.isEmpty() || name == m_taskbarSizing)
        return;
    m_taskbarSizing = name;
    save();
    emit changed();
}

void DesktopConfig::setAppearanceMode(const QString &value)
{
    const QString name = normalizeAppearanceMode(value);
    if (name.isEmpty() || name == m_appearanceMode)
        return;
    m_appearanceMode = name;
    save();
    emit changed();
}

void DesktopConfig::setEffectsLevel(const QString &value)
{
    const QString name = normalizeEffectsLevel(value);
    if (name.isEmpty() || name == m_effectsLevel)
        return;
    m_effectsLevel = name;
    save();
    emit changed();
}

void DesktopConfig::setGlowIntensity(qreal value)
{
    value = qBound(0.0, value, 1.0);
    if (qFuzzyCompare(value + 1.0, m_glowIntensity + 1.0))
        return;
    m_glowIntensity = value;
    save();
    emit changed();
}

void DesktopConfig::setReactiveIllumination(bool value)
{
    if (value == m_reactiveIllumination)
        return;
    m_reactiveIllumination = value;
    save();
    emit changed();
}

void DesktopConfig::setMaterialisation(bool value)
{
    if (value == m_materialisation)
        return;
    m_materialisation = value;
    save();
    emit changed();
}

void DesktopConfig::setStackTransitions(bool value)
{
    if (value == m_stackTransitions)
        return;
    m_stackTransitions = value;
    save();
    emit changed();
}

void DesktopConfig::setMotionIntensity(qreal value)
{
    value = qBound(0.0, value, 1.5);
    if (qFuzzyCompare(value + 1.0, m_motionIntensity + 1.0))
        return;
    m_motionIntensity = value;
    save();
    emit changed();
}

void DesktopConfig::setShowWindowTitles(bool value)
{
    setBladeTitles(value ? QStringLiteral("always") : QStringLiteral("never"));
}

void DesktopConfig::setBladeTitles(const QString &value)
{
    const QString name = normalizeBladeTitles(value);
    if (name.isEmpty() || name == m_bladeTitles)
        return;
    m_bladeTitles = name;
    m_showWindowTitles = name != QLatin1String("never");
    save();
    emit changed();
}

void DesktopConfig::setTaskbarVisibility(const QString &value)
{
    const QString name = normalizeTaskbarVisibility(value);
    if (name.isEmpty() || name == m_taskbarVisibility)
        return;
    m_taskbarVisibility = name;
    save();
    emit changed();
}

void DesktopConfig::setBladeBackplate(bool value)
{
    if (value == m_bladeBackplate)
        return;
    m_bladeBackplate = value;
    save();
    emit changed();
}

void DesktopConfig::setRetractedExposure(int value)
{
    const int next = qBound(16, value, 96);
    if (next == m_retractedExposure)
        return;
    m_retractedExposure = next;
    save();
    emit changed();
}

void DesktopConfig::setRevealDelayMs(int value)
{
    const int next = qBound(0, value, 2000);
    if (next == m_revealDelayMs)
        return;
    m_revealDelayMs = next;
    save();
    emit changed();
}

void DesktopConfig::setRetractDelayMs(int value)
{
    const int next = qBound(0, value, 2000);
    if (next == m_retractDelayMs)
        return;
    m_retractDelayMs = next;
    save();
    emit changed();
}

void DesktopConfig::setBladeTitleSharpness(bool value)
{
    if (value == m_bladeTitleSharpness)
        return;
    m_bladeTitleSharpness = value;
    save();
    emit changed();
}

QString DesktopConfig::presentation(const QString &appId) const
{
    const QString id = applicationId(appId);
    if (id.isEmpty())
        return m_defaultPresentation;
    const QString value = m_apps.value(id).presentation;
    return value.isEmpty() ? m_defaultPresentation : value;
}

QString DesktopConfig::preview(const QString &appId) const
{
    const QString id = applicationId(appId);
    if (id.isEmpty())
        return QStringLiteral("default");
    const QString value = m_apps.value(id).preview;
    return value.isEmpty() ? QStringLiteral("default") : value;
}

bool DesktopConfig::hasPreview(const QString &appId) const
{
    const QString id = applicationId(appId);
    return !id.isEmpty() && !m_apps.value(id).preview.isEmpty();
}

void DesktopConfig::setPresentation(const QString &appId, const QString &value)
{
    const QString id = applicationId(appId);
    const QString name = normalizePresentation(value);
    if (id.isEmpty() || name.isEmpty())
        return;
    m_apps[id].presentation = name;
    save();
    emit changed();
}

void DesktopConfig::setPreview(const QString &appId, const QString &value)
{
    const QString id = applicationId(appId);
    const QString name = normalizePreview(value);
    if (id.isEmpty() || name.isEmpty())
        return;
    m_apps[id].preview = name;
    save();
    emit changed();
}

void DesktopConfig::resetAppearance()
{
    m_wallpaperImage.clear();
    m_wallpaperMode = QStringLiteral("fill");
    m_backgroundColor.clear();
    m_treatment = QStringLiteral("swan");
    m_animations = true;
    m_taskbarHeight = 136;
    m_taskbarRadius = 6;
    m_taskbarOpacity = 0.94;
    m_taskbarMargin = 6;
    m_taskbarFloating = true;
    m_overlayControls = true;
    m_clockFormat.clear();
    m_previewPadding = 4;
    m_cellSpacing = 4;
    m_taskbarLayout = QStringLiteral("flat");
    m_taskbarAngledStyle = QStringLiteral("isometric");
    m_taskbarAngledYaw = 0;
    m_taskbarAngledPitch = 0;
    m_taskbarAngledDepth = 0;
    m_taskbarAngledHover = true;
    m_taskbarIsometricPreset = QStringLiteral("taskbar");
    m_taskbarIsometricMaterial = QStringLiteral("restrained");
    m_taskbarIsometricFace = 0;
    m_taskbarIsometricThickness = 0;
    m_taskbarIsometricDepth = 0;
    m_taskbarIsometricRise = 0;
    m_taskbarIsometricOverlap = 0;
    m_taskbarIsometricHoverLift = 0;
    m_taskbarIsometricHoverForward = 0;
    m_taskbarIsometricEdge = 0;
    m_taskbarComposition = QStringLiteral("compact");
    m_taskbarEdge = QStringLiteral("bottom");
    m_taskbarSizing = QStringLiteral("manual");
    m_appearanceMode = QStringLiteral("dark");
    m_effectsLevel = QStringLiteral("subtle");
    m_glowIntensity = 0.55;
    m_reactiveIllumination = true;
    m_materialisation = true;
    m_stackTransitions = true;
    m_motionIntensity = 1.0;
    m_showWindowTitles = true;
    m_bladeTitles = QStringLiteral("interaction");
    m_bladeTitleSharpness = true;
    m_taskbarVisibility = QStringLiteral("screen_edge");
    m_bladeBackplate = true;
    m_retractedExposure = 64;
    m_revealDelayMs = 1000;
    m_retractDelayMs = 500;
}

bool DesktopConfig::reload()
{
    m_error.clear();
    m_apps.clear();
    m_presentationExtra.clear();
    m_wallpaperExtra.clear();
    m_appearanceExtra.clear();
    m_taskbarExtra.clear();
    m_unknown.clear();
    m_version = CurrentVersion;
    m_defaultPresentation = QStringLiteral("preview");
    resetAppearance();
    QFile file(m_path);
    if (!file.exists()) {
        m_loaded = true;
        emit changed();
        return true;
    }
    if (!file.open(QIODevice::ReadOnly | QIODevice::Text)) {
        m_loaded = false;
        m_error = QStringLiteral("unreadable");
        emit changed();
        return false;
    }
    const bool ok = parse(QString::fromUtf8(file.readAll()));
    m_loaded = ok;
    if (!ok && m_error.isEmpty())
        m_error = QStringLiteral("invalid");
    emit changed();
    return ok;
}

bool DesktopConfig::parse(const QString &text)
{
    QString section;
    QString appId;
    bool compositionSeen = false;
    bool floatingSeen = false;
    bool bladeTitlesSeen = false;
    bool legacyTitlesSeen = false;
    bool visibilitySeen = false;
    m_bladeTitles = QStringLiteral("interaction");
    m_bladeTitleSharpness = true;
    m_taskbarVisibility = QStringLiteral("screen_edge");
    m_bladeBackplate = true;
    m_retractedExposure = 64;
    m_revealDelayMs = 1000;
    m_retractDelayMs = 500;
    m_showWindowTitles = true;
    const QStringList lines = text.split(QLatin1Char('\n'));
    auto extraFor = [&](const QString &raw) {
        if (section == QLatin1String("presentation"))
            m_presentationExtra << raw;
        else if (section == QLatin1String("wallpaper"))
            m_wallpaperExtra << raw;
        else if (section == QLatin1String("appearance"))
            m_appearanceExtra << raw;
        else if (section == QLatin1String("taskbar"))
            m_taskbarExtra << raw;
        else if (!appId.isEmpty())
            m_apps[appId].extra << raw;
        else if (section == QLatin1String("unknown") || !section.isEmpty())
            m_unknown << raw;
    };

    for (QString line : lines) {
        const QString raw = line;
        line = line.trimmed();
        if (line.isEmpty() || line.startsWith(QLatin1Char('#'))) {
            extraFor(raw);
            continue;
        }
        if (line.startsWith(QLatin1Char('[')) && line.endsWith(QLatin1Char(']'))) {
            section = line.mid(1, line.size() - 2).trimmed();
            appId.clear();
            if (section.startsWith(QLatin1String("apps."))) {
                appId = applicationId(unquote(section.mid(5)));
                if (appId.isEmpty())
                    return false;
            } else if (section != QLatin1String("presentation") && section != QLatin1String("wallpaper")
                       && section != QLatin1String("appearance") && section != QLatin1String("taskbar")) {
                m_unknown << raw;
                section = QStringLiteral("unknown");
            }
            continue;
        }
        const int eq = line.indexOf(QLatin1Char('='));
        if (eq <= 0)
            return false;
        const QString key = line.left(eq).trimmed();
        const QString value = unquote(line.mid(eq + 1));
        if (section.isEmpty() && key == QLatin1String("version")) {
            bool ok = false;
            m_version = value.toInt(&ok);
            if (!ok || m_version < 1)
                return false;
            if (m_version > CurrentVersion) {
                m_error = QStringLiteral("unsupported");
                return false;
            }
            continue;
        }
        if (section == QLatin1String("presentation") && key == QLatin1String("default")) {
            const QString name = normalizePresentation(value);
            if (name.isEmpty())
                return false;
            m_defaultPresentation = name;
            continue;
        }
        if (section == QLatin1String("wallpaper")) {
            if (key == QLatin1String("image")) {
                m_wallpaperImage = value;
                continue;
            }
            if (key == QLatin1String("mode")) {
                const QString name = normalizeWallpaperMode(value);
                if (name.isEmpty())
                    return false;
                m_wallpaperMode = name;
                continue;
            }
            if (key == QLatin1String("color")) {
                m_backgroundColor = value;
                continue;
            }
            m_wallpaperExtra << raw;
            continue;
        }
        if (section == QLatin1String("appearance")) {
            if (key == QLatin1String("treatment")) {
                const QString name = normalizeTreatment(value);
                if (name.isEmpty())
                    return false;
                m_treatment = name;
                continue;
            }
            if (key == QLatin1String("animations")) {
                bool ok = false;
                m_animations = parseBool(value, &ok);
                if (!ok)
                    return false;
                continue;
            }
            if (key == QLatin1String("mode")) {
                const QString name = normalizeAppearanceMode(value);
                m_appearanceMode = name.isEmpty() ? QStringLiteral("dark") : name;
                continue;
            }
            if (key == QLatin1String("effects")) {
                const QString name = normalizeEffectsLevel(value);
                m_effectsLevel = name.isEmpty() ? QStringLiteral("subtle") : name;
                continue;
            }
            if (key == QLatin1String("glow")) {
                bool ok = false;
                const qreal parsed = value.toDouble(&ok);
                if (!ok)
                    return false;
                m_glowIntensity = qBound(0.0, parsed, 1.0);
                continue;
            }
            if (key == QLatin1String("reactive")) {
                bool ok = false;
                m_reactiveIllumination = parseBool(value, &ok);
                if (!ok)
                    return false;
                continue;
            }
            if (key == QLatin1String("materialisation")) {
                bool ok = false;
                m_materialisation = parseBool(value, &ok);
                if (!ok)
                    return false;
                continue;
            }
            if (key == QLatin1String("stack_transitions")) {
                bool ok = false;
                m_stackTransitions = parseBool(value, &ok);
                if (!ok)
                    return false;
                continue;
            }
            if (key == QLatin1String("motion")) {
                bool ok = false;
                const qreal parsed = value.toDouble(&ok);
                if (!ok)
                    return false;
                m_motionIntensity = qBound(0.0, parsed, 1.5);
                continue;
            }
            m_appearanceExtra << raw;
            continue;
        }
        if (section == QLatin1String("taskbar")) {
            bool ok = true;
            if (key == QLatin1String("height")) {
                const int parsed = value.toInt(&ok);
                m_taskbarHeight = ok ? qBound(72, parsed, 220) : 136;
                ok = true;
            } else if (key == QLatin1String("radius"))
                m_taskbarRadius = qBound(0, value.toInt(&ok), 28);
            else if (key == QLatin1String("opacity"))
                m_taskbarOpacity = qBound(0.45, value.toDouble(&ok), 1.0);
            else if (key == QLatin1String("margin"))
                m_taskbarMargin = qBound(0, value.toInt(&ok), 32);
            else if (key == QLatin1String("floating")) {
                m_taskbarFloating = parseBool(value, &ok);
                floatingSeen = ok;
            }             else if (key == QLatin1String("composition")) {
                const QString name = normalizeTaskbarComposition(value);
                m_taskbarComposition = name.isEmpty() ? QStringLiteral("compact") : name;
                compositionSeen = true;
            }
            else if (key == QLatin1String("show_window_titles")) {
                bool ok = false;
                m_showWindowTitles = parseBool(value, &ok);
                if (!ok)
                    m_taskbarExtra << raw;
                else
                    legacyTitlesSeen = true;
            }
            else if (key == QLatin1String("blade_titles")) {
                const QString name = normalizeBladeTitles(unquote(value));
                if (name.isEmpty())
                    m_taskbarExtra << raw;
                else {
                    m_bladeTitles = name;
                    bladeTitlesSeen = true;
                }
            }
            else if (key == QLatin1String("taskbar_visibility")) {
                const QString name = normalizeTaskbarVisibility(unquote(value));
                if (name.isEmpty())
                    m_taskbarExtra << raw;
                else {
                    m_taskbarVisibility = name;
                    visibilitySeen = true;
                }
            }
            else if (key == QLatin1String("blade_backplate")) {
                bool parsedOk = false;
                const bool parsed = parseBool(value, &parsedOk);
                if (parsedOk)
                    m_bladeBackplate = parsed;
                else
                    m_taskbarExtra << raw;
            }
            else if (key == QLatin1String("retracted_exposure")) {
                const int parsed = value.toInt(&ok);
                if (ok)
                    m_retractedExposure = qBound(16, parsed, 96);
                else
                    m_taskbarExtra << raw;
            }
            else if (key == QLatin1String("reveal_delay_ms")) {
                const int parsed = value.toInt(&ok);
                if (ok)
                    m_revealDelayMs = qBound(0, parsed, 2000);
                else
                    m_taskbarExtra << raw;
            }
            else if (key == QLatin1String("retract_delay_ms")) {
                const int parsed = value.toInt(&ok);
                if (ok)
                    m_retractDelayMs = qBound(0, parsed, 2000);
                else
                    m_taskbarExtra << raw;
            }
            else if (key == QLatin1String("blade_title_sharpness")) {
                bool parsed = false;
                m_bladeTitleSharpness = parseBool(value, &parsed);
                if (!parsed)
                    m_taskbarExtra << raw;
            }
            else if (key == QLatin1String("edge")) {
                const QString name = normalizeTaskbarEdge(value);
                m_taskbarEdge = name.isEmpty() ? QStringLiteral("bottom") : name;
            }
            else if (key == QLatin1String("sizing")) {
                const QString name = normalizeTaskbarSizing(value);
                m_taskbarSizing = name.isEmpty() ? QStringLiteral("manual") : name;
            }
            else if (key == QLatin1String("thickness")) {
                const int parsed = value.toInt(&ok);
                if (ok)
                    m_taskbarHeight = qBound(72, parsed, 220);
                ok = true;
            }
            else if (key == QLatin1String("overlays"))
                m_overlayControls = parseBool(value, &ok);
            else if (key == QLatin1String("clock"))
                m_clockFormat = value;
            else if (key == QLatin1String("preview_padding"))
                m_previewPadding = qBound(0, value.toInt(&ok), 16);
            else if (key == QLatin1String("cell_spacing"))
                m_cellSpacing = qBound(0, value.toInt(&ok), 16);
            else if (key == QLatin1String("layout")) {
                const QString name = normalizeTaskbarLayout(value);
                m_taskbarLayout = name.isEmpty() ? QStringLiteral("flat") : name;
            } else if (key == QLatin1String("angled_style")) {
                const QString name = normalizeTaskbarAngledStyle(value);
                m_taskbarAngledStyle = name.isEmpty() ? QStringLiteral("isometric") : name;
            } else if (key == QLatin1String("angled_yaw"))
                m_taskbarAngledYaw = qBound(0.0, value.toDouble(&ok), 70.0);
            else if (key == QLatin1String("angled_pitch"))
                m_taskbarAngledPitch = qBound(0.0, value.toDouble(&ok), 30.0);
            else if (key == QLatin1String("angled_depth"))
                m_taskbarAngledDepth = qBound(0.0, value.toDouble(&ok), 2400.0);
            else if (key == QLatin1String("angled_hover"))
                m_taskbarAngledHover = parseBool(value, &ok);
            else if (key == QLatin1String("isometric_preset")) {
                const QString name = normalizeTaskbarIsometricPreset(value);
                m_taskbarIsometricPreset = name.isEmpty() ? QStringLiteral("taskbar") : name;
            } else if (key == QLatin1String("isometric_material")) {
                const QString name = normalizeTaskbarIsometricMaterial(value);
                m_taskbarIsometricMaterial = name.isEmpty() ? QStringLiteral("restrained") : name;
            } else if (key == QLatin1String("isometric_face"))
                m_taskbarIsometricFace = qBound(0.0, value.toDouble(&ok), 36.0);
            else if (key == QLatin1String("isometric_thickness"))
                m_taskbarIsometricThickness = qBound(0.0, value.toDouble(&ok), 8.0);
            else if (key == QLatin1String("isometric_depth"))
                m_taskbarIsometricDepth = qBound(0.0, value.toDouble(&ok), 48.0);
            else if (key == QLatin1String("isometric_rise"))
                m_taskbarIsometricRise = qBound(0.0, value.toDouble(&ok), 24.0);
            else if (key == QLatin1String("isometric_overlap"))
                m_taskbarIsometricOverlap = qBound(0.0, value.toDouble(&ok), 0.62);
            else if (key == QLatin1String("isometric_hover_lift"))
                m_taskbarIsometricHoverLift = qBound(0.0, value.toDouble(&ok), 24.0);
            else if (key == QLatin1String("isometric_hover_forward"))
                m_taskbarIsometricHoverForward = qBound(0.0, value.toDouble(&ok), 20.0);
            else if (key == QLatin1String("isometric_edge"))
                m_taskbarIsometricEdge = qBound(0.0, value.toDouble(&ok), 1.0);
            else
                m_taskbarExtra << raw;
            if (!ok)
                return false;
            continue;
        }
        if (section == QLatin1String("presentation")) {
            m_presentationExtra << raw;
            continue;
        }
        if (!appId.isEmpty() && key == QLatin1String("presentation")) {
            const QString name = normalizePresentation(value);
            if (name.isEmpty())
                return false;
            m_apps[appId].presentation = name;
            continue;
        }
        if (!appId.isEmpty() && key == QLatin1String("preview")) {
            const QString name = normalizePreview(value);
            if (name.isEmpty())
                return false;
            m_apps[appId].preview = name;
            continue;
        }
        if (!appId.isEmpty()) {
            m_apps[appId].extra << raw;
            continue;
        }
        m_unknown << raw;
    }
    if (compositionSeen) {
        m_taskbarFloating = m_taskbarComposition != QLatin1String("full-width");
    } else if (floatingSeen && !m_taskbarFloating) {
        m_taskbarComposition = QStringLiteral("full-width");
    }
    if (!bladeTitlesSeen) {
        if (legacyTitlesSeen)
            m_bladeTitles = m_showWindowTitles ? QStringLiteral("always") : QStringLiteral("never");
        else
            m_bladeTitles = QStringLiteral("interaction");
    }
    m_showWindowTitles = m_bladeTitles != QLatin1String("never");
    if (!visibilitySeen)
        m_taskbarVisibility = QStringLiteral("screen_edge");
    return true;
}

QString DesktopConfig::serialize() const
{
    QString text;
    QTextStream out(&text);
    out << "version = " << CurrentVersion << "\n\n";
    out << "[presentation]\n";
    out << "default = " << quote(m_defaultPresentation) << "\n";
    for (const QString &extra : m_presentationExtra)
        out << extra << "\n";
    out << "\n[wallpaper]\n";
    out << "image = " << quote(m_wallpaperImage) << "\n";
    out << "mode = " << quote(m_wallpaperMode) << "\n";
    out << "color = " << quote(m_backgroundColor) << "\n";
    for (const QString &extra : m_wallpaperExtra)
        out << extra << "\n";
    out << "\n[appearance]\n";
    out << "treatment = " << quote(m_treatment) << "\n";
    out << "animations = " << (m_animations ? "true" : "false") << "\n";
    out << "mode = " << quote(m_appearanceMode) << "\n";
    out << "effects = " << quote(m_effectsLevel) << "\n";
    out << "glow = " << m_glowIntensity << "\n";
    out << "reactive = " << (m_reactiveIllumination ? "true" : "false") << "\n";
    out << "materialisation = " << (m_materialisation ? "true" : "false") << "\n";
    out << "stack_transitions = " << (m_stackTransitions ? "true" : "false") << "\n";
    out << "motion = " << m_motionIntensity << "\n";
    for (const QString &extra : m_appearanceExtra)
        out << extra << "\n";
    out << "\n[taskbar]\n";
    out << "height = " << m_taskbarHeight << "\n";
    out << "edge = " << quote(m_taskbarEdge) << "\n";
    out << "sizing = " << quote(m_taskbarSizing) << "\n";

    out << "radius = " << m_taskbarRadius << "\n";
    out << "opacity = " << m_taskbarOpacity << "\n";
    out << "margin = " << m_taskbarMargin << "\n";
    out << "floating = " << (m_taskbarFloating ? "true" : "false") << "\n";
    out << "overlays = " << (m_overlayControls ? "true" : "false") << "\n";
    out << "clock = " << quote(m_clockFormat) << "\n";
    out << "preview_padding = " << m_previewPadding << "\n";
    out << "cell_spacing = " << m_cellSpacing << "\n";
    out << "layout = " << quote(m_taskbarLayout) << "\n";
    out << "angled_style = " << quote(m_taskbarAngledStyle) << "\n";
    if (m_taskbarAngledYaw > 0)
        out << "angled_yaw = " << m_taskbarAngledYaw << "\n";
    if (m_taskbarAngledPitch > 0)
        out << "angled_pitch = " << m_taskbarAngledPitch << "\n";
    if (m_taskbarAngledDepth > 0)
        out << "angled_depth = " << m_taskbarAngledDepth << "\n";
    out << "angled_hover = " << (m_taskbarAngledHover ? "true" : "false") << "\n";
    out << "isometric_preset = " << quote(m_taskbarIsometricPreset) << "\n";
    out << "isometric_material = " << quote(m_taskbarIsometricMaterial) << "\n";
    if (m_taskbarIsometricFace > 0)
        out << "isometric_face = " << m_taskbarIsometricFace << "\n";
    if (m_taskbarIsometricThickness > 0)
        out << "isometric_thickness = " << m_taskbarIsometricThickness << "\n";
    if (m_taskbarIsometricDepth > 0)
        out << "isometric_depth = " << m_taskbarIsometricDepth << "\n";
    if (m_taskbarIsometricRise > 0)
        out << "isometric_rise = " << m_taskbarIsometricRise << "\n";
    if (m_taskbarIsometricOverlap > 0)
        out << "isometric_overlap = " << m_taskbarIsometricOverlap << "\n";
    if (m_taskbarIsometricHoverLift > 0)
        out << "isometric_hover_lift = " << m_taskbarIsometricHoverLift << "\n";
    if (m_taskbarIsometricHoverForward > 0)
        out << "isometric_hover_forward = " << m_taskbarIsometricHoverForward << "\n";
    if (m_taskbarIsometricEdge > 0)
        out << "isometric_edge = " << m_taskbarIsometricEdge << "\n";
    out << "composition = " << quote(m_taskbarComposition) << "\n";
    out << "show_window_titles = " << (m_showWindowTitles ? "true" : "false") << "\n";
    out << "blade_titles = " << quote(m_bladeTitles) << "\n";
    out << "blade_title_sharpness = " << (m_bladeTitleSharpness ? "true" : "false") << "\n";
    out << "taskbar_visibility = " << quote(m_taskbarVisibility) << "\n";
    out << "blade_backplate = " << (m_bladeBackplate ? "true" : "false") << "\n";
    out << "retracted_exposure = " << m_retractedExposure << "\n";
    out << "reveal_delay_ms = " << m_revealDelayMs << "\n";
    out << "retract_delay_ms = " << m_retractDelayMs << "\n";
    for (const QString &extra : m_taskbarExtra)
        out << extra << "\n";
    QStringList ids = m_apps.keys();
    ids.sort();
    for (const QString &id : ids) {
        const AppPrefs prefs = m_apps.value(id);
        out << "\n[apps." << quote(id) << "]\n";
        if (!prefs.presentation.isEmpty())
            out << "presentation = " << quote(prefs.presentation) << "\n";
        if (!prefs.preview.isEmpty())
            out << "preview = " << quote(prefs.preview) << "\n";
        for (const QString &extra : prefs.extra)
            out << extra << "\n";
    }
    if (!m_unknown.isEmpty()) {
        out << "\n";
        for (const QString &line : m_unknown)
            out << line << "\n";
    }
    return text;
}

QString DesktopConfig::describe() const
{
    return serialize();
}

QStringList DesktopConfig::applications() const
{
    QStringList ids = m_apps.keys();
    ids.sort();
    return ids;
}

void DesktopConfig::clearApplication(const QString &appId)
{
    const QString id = applicationId(appId);
    if (id.isEmpty() || !m_apps.contains(id))
        return;
    m_apps.remove(id);
    save();
    emit changed();
}

void DesktopConfig::restoreDefaults()
{
    m_defaultPresentation = QStringLiteral("preview");
    m_apps.clear();
    m_showWindowTitles = true;
    resetAppearance();
    save();
    emit changed();
}

void DesktopConfig::restoreAppearance()
{
    resetAppearance();
    save();
    emit changed();
}

bool DesktopConfig::save()
{
    if (!m_loaded)
        return false;
    QDir().mkpath(QFileInfo(m_path).absolutePath());
    QSaveFile file(m_path);
    if (!file.open(QIODevice::WriteOnly | QIODevice::Text)) {
        m_error = QStringLiteral("unwritable");
        emit changed();
        return false;
    }
    file.write(serialize().toUtf8());
    if (!file.commit()) {
        m_error = QStringLiteral("unwritable");
        emit changed();
        return false;
    }
    m_error.clear();
    return true;
}
