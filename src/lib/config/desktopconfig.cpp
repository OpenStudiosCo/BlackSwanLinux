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

bool DesktopConfig::reload()
{
    m_error.clear();
    m_apps.clear();
    m_presentationExtra.clear();
    m_unknown.clear();
    m_version = CurrentVersion;
    m_defaultPresentation = QStringLiteral("preview");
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
    const QStringList lines = text.split(QLatin1Char('\n'));
    for (QString line : lines) {
        const QString raw = line;
        line = line.trimmed();
        if (line.isEmpty() || line.startsWith(QLatin1Char('#'))) {
            if (section == QLatin1String("presentation"))
                m_presentationExtra << raw;
            else if (!appId.isEmpty())
                m_apps[appId].extra << raw;
            else if (section == QLatin1String("unknown") || (!section.isEmpty() && section != QLatin1String("presentation")
                                                             && !section.startsWith(QLatin1String("apps."))))
                m_unknown << raw;
            continue;
        }
        if (line.startsWith(QLatin1Char('[')) && line.endsWith(QLatin1Char(']'))) {
            section = line.mid(1, line.size() - 2).trimmed();
            appId.clear();
            if (section.startsWith(QLatin1String("apps."))) {
                appId = applicationId(unquote(section.mid(5)));
                if (appId.isEmpty())
                    return false;
            } else if (section != QLatin1String("presentation")) {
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
