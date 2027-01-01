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

QString DesktopConfig::normalizeTaskbarComposition(const QString &value)
{
    const QString name = value.trimmed().toLower();
    if (name == QLatin1String("compact") || name == QLatin1String("full-width")
        || name == QLatin1String("floating-islands"))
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
    m_taskbarComposition = QStringLiteral("compact");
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
            } else if (key == QLatin1String("composition")) {
                const QString name = normalizeTaskbarComposition(value);
                m_taskbarComposition = name.isEmpty() ? QStringLiteral("compact") : name;
                compositionSeen = true;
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
    for (const QString &extra : m_appearanceExtra)
        out << extra << "\n";
    out << "\n[taskbar]\n";
    out << "height = " << m_taskbarHeight << "\n";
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
    out << "composition = " << quote(m_taskbarComposition) << "\n";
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
