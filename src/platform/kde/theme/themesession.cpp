#include "themesession.h"

#include <KConfig>
#include <KConfigGroup>
#include <QDBusConnection>
#include <QDBusMessage>
#include <QDir>
#include <QEvent>
#include <QFile>
#include <QFileInfo>
#include <QFont>
#include <QFontDatabase>
#include <QGuiApplication>
#include <QIcon>
#include <QMap>
#include <QStandardPaths>
#include <QTimer>

namespace {

QMap<QString, QString> entries(const QString &dir, const QString &pattern)
{
    QMap<QString, QString> found;
    for (const QString &base : QStandardPaths::locateAll(QStandardPaths::GenericDataLocation, dir, QStandardPaths::LocateDirectory)) {
        for (const QFileInfo &file : QDir(base).entryInfoList({pattern}, QDir::Files | QDir::Dirs | QDir::NoDotAndDotDot)) {
            const QString id = file.isDir() ? file.fileName() : file.completeBaseName();
            if (!found.contains(id))
                found.insert(id, file.absoluteFilePath());
        }
    }
    return found;
}

QVariantMap entry(const QString &id, const QString &name)
{
    return {{QStringLiteral("id"), id}, {QStringLiteral("name"), name}};
}

// KConfig writes pending entries when it goes out of scope.
void store(const QString &group, const char *key, const QString &value)
{
    KConfig globals(QStringLiteral("kdeglobals"), KConfig::NoGlobals);
    globals.group(group).writeEntry(key, value);
}

} // namespace

ThemeSession *ThemeSession::instance()
{
    static ThemeSession *session = new ThemeSession(qApp);
    return session;
}

ThemeSession::ThemeSession(QObject *parent)
    : QObject(parent)
{
    m_globals = KSharedConfig::openConfig(QStringLiteral("kdeglobals"), KConfig::NoGlobals);
    m_watcher = KConfigWatcher::create(m_globals);
    connect(m_watcher.data(), &KConfigWatcher::configChanged, this, &ThemeSession::read);
    connect(&m_apply, &QProcess::stateChanged, this, &ThemeSession::applyingChanged);
    connect(&m_apply, &QProcess::finished, this, &ThemeSession::read);
    m_apply.setStandardOutputFile(QProcess::nullDevice());
    m_apply.setProcessChannelMode(QProcess::ForwardedErrorChannel);
    QDBusConnection::sessionBus().connect(QString(), QStringLiteral("/KIconLoader"), QStringLiteral("org.kde.KIconLoader"),
                                          QStringLiteral("iconChanged"), this, SLOT(iconChanged(int)));
    qApp->installEventFilter(this);
    read();
}

bool ThemeSession::eventFilter(QObject *watched, QEvent *event)
{
    if (watched == qApp && event->type() == QEvent::ApplicationPaletteChange)
        QTimer::singleShot(0, this, &ThemeSession::read);
    return QObject::eventFilter(watched, event);
}

void ThemeSession::read()
{
    m_globals->reparseConfiguration();
    const QString scheme = m_globals->group(QStringLiteral("General")).readEntry("ColorScheme", QString());
    const QString icons = m_globals->group(QStringLiteral("Icons")).readEntry("Theme", QStringLiteral("breeze"));
    if (scheme != m_scheme) {
        m_scheme = scheme;
        emit changed();
    }
    if (icons != m_icons) {
        m_icons = icons;
        ++m_revision;
        emit iconsChanged();
    }
}

void ThemeSession::iconChanged(int)
{
    // One signal arrives for each icon group, and KIconLoader reloads on the same signal.
    if (m_pending)
        return;
    m_pending = true;
    QTimer::singleShot(50, this, [this] {
        m_pending = false;
        m_globals->reparseConfiguration();
        m_icons = m_globals->group(QStringLiteral("Icons")).readEntry("Theme", QStringLiteral("breeze"));
        ++m_revision;
        emit iconsChanged();
    });
}

QVariantList ThemeSession::colorSchemes() const
{
    QVariantList first, rest;
    const auto found = entries(QStringLiteral("color-schemes"), QStringLiteral("*.colors"));
    for (auto it = found.cbegin(); it != found.cend(); ++it) {
        KConfig config(it.value(), KConfig::SimpleConfig);
        const QVariantMap item = entry(it.key(), config.group(QStringLiteral("General")).readEntry("Name", it.key()));
        (it.key().startsWith(QLatin1String("BlackSwan")) ? first : rest) << item;
    }
    return first + rest;
}

QVariantList ThemeSession::iconThemes() const
{
    QVariantList out;
    const auto found = entries(QStringLiteral("icons"), QStringLiteral("*"));
    for (auto it = found.cbegin(); it != found.cend(); ++it) {
        const QString index = it.value() + QStringLiteral("/index.theme");
        if (it.key() == QLatin1String("hicolor") || it.key() == QLatin1String("default") || !QFileInfo::exists(index))
            continue;
        KConfig config(index, KConfig::SimpleConfig);
        const KConfigGroup theme = config.group(QStringLiteral("Icon Theme"));
        // Cursor themes have no icon directories.
        if (theme.readEntry("Hidden", false) || theme.readEntry("Directories", QString()).isEmpty())
            continue;
        out << entry(it.key(), theme.readEntry("Name", it.key()));
    }
    return out;
}

QStringList ThemeSession::fonts() const
{
    QStringList out;
    for (const QString &family : QFontDatabase::families()) {
        if (!QFontDatabase::isPrivateFamily(family) && !QFontDatabase::isFixedPitch(family))
            out << family;
    }
    return out;
}

bool ThemeSession::applyColorScheme(const QString &id)
{
    const QString tool = QStandardPaths::findExecutable(QStringLiteral("plasma-apply-colorscheme"));
    if (applying() || tool.isEmpty()
        || QStandardPaths::locate(QStandardPaths::GenericDataLocation, QStringLiteral("color-schemes/%1.colors").arg(id)).isEmpty())
        return false;
    m_apply.start(tool, {id});
    return true;
}

bool ThemeSession::applyIconTheme(const QString &id)
{
    if (QStandardPaths::locate(QStandardPaths::GenericDataLocation, QStringLiteral("icons/%1/index.theme").arg(id)).isEmpty())
        return false;
    store(QStringLiteral("Icons"), "Theme", id);
    const QString cache = QStandardPaths::writableLocation(QStandardPaths::GenericCacheLocation);
    QFile::remove(cache + QStringLiteral("/icon-cache.kcache"));
    for (int group = 0; group < 6; ++group) {
        QDBusMessage message = QDBusMessage::createSignal(QStringLiteral("/KIconLoader"), QStringLiteral("org.kde.KIconLoader"),
                                                          QStringLiteral("iconChanged"));
        message << group;
        QDBusConnection::sessionBus().send(message);
    }
    return true;
}

bool ThemeSession::applyFont(const QString &family, int points)
{
    if (!QFontDatabase::hasFamily(family) || points < 6 || points > 32)
        return false;
    QFont font(family, points);
    store(QStringLiteral("General"), "font", font.toString());
    QDBusConnection::sessionBus().send(QDBusMessage::createSignal(QStringLiteral("/KDEPlatformTheme"),
                                                                  QStringLiteral("org.kde.KDEPlatformTheme"),
                                                                  QStringLiteral("refreshFonts")));
    return true;
}

QString ThemeSession::accentColor() const
{
    return m_globals->group(QStringLiteral("General")).readEntry("AccentColor", QString());
}

bool ThemeSession::applyAccentColor(const QString &color)
{
    if (color.isEmpty())
        return false;
    store(QStringLiteral("General"), "AccentColor", color);
    const QString scheme = m_scheme.isEmpty() ? QStringLiteral("BlackSwanDark") : m_scheme;
    return applyColorScheme(scheme);
}

QString ThemeSession::symbolicIcon(const QString &name, int) const
{
    if (name.isEmpty() || name.endsWith(QLatin1String("-symbolic")) || QDir::isAbsolutePath(name))
        return name;
    const QString symbolic = name + QStringLiteral("-symbolic");
    return QIcon::hasThemeIcon(symbolic) ? symbolic : name;
}
