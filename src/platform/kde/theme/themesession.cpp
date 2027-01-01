#include "themesession.h"

#include <KColorScheme>
#include <KConfig>
#include <KConfigGroup>
#include <QDBusConnection>
#include <QDBusConnectionInterface>
#include <QDBusInterface>
#include <QDBusMessage>
#include <QRegularExpression>
#include <QDir>
#include <QEvent>
#include <QFile>
#include <QFileInfo>
#include <QFont>
#include <QFontDatabase>
#include <QColor>
#include <QPalette>
#include <QGuiApplication>
#include <QIcon>
#include <QMap>
#include <QStandardPaths>
#include <QTextStream>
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
    connect(&m_apply, &QProcess::finished, this, [this] {
        // Accent-only applies keep the same scheme name. Notify the platform
        // theme so Kirigami reloads highlight and focus colours.
        m_globals->reparseConfiguration();
        QDBusMessage message = QDBusMessage::createSignal(QStringLiteral("/KGlobalSettings"),
                                                          QStringLiteral("org.kde.KGlobalSettings"),
                                                          QStringLiteral("notifyChange"));
        message << 0 << 0;
        QDBusConnection::sessionBus().send(message);
        QTimer::singleShot(0, this, &ThemeSession::read);
    });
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

QString ThemeSession::resolvedColorScheme() const
{
    const QString stored = m_globals->group(QStringLiteral("General")).readEntry("ColorScheme", QString());
    if (!stored.isEmpty())
        return stored;
    // plasma-apply-colorscheme omits ColorScheme when the selection is the
    // platform default, which is Breeze Light on this KDE install.
    const QString window = m_globals->group(QStringLiteral("Colors:Window")).readEntry("BackgroundNormal", QString());
    const QString text = m_globals->group(QStringLiteral("Colors:Window")).readEntry("ForegroundNormal", QString());
    if (window.isEmpty() || text.isEmpty())
        return stored;
    QString match;
    const auto found = entries(QStringLiteral("color-schemes"), QStringLiteral("*.colors"));
    for (auto it = found.cbegin(); it != found.cend(); ++it) {
        KConfig config(it.value(), KConfig::SimpleConfig);
        const KConfigGroup colors = config.group(QStringLiteral("Colors:Window"));
        if (colors.readEntry("BackgroundNormal", QString()) == window
            && colors.readEntry("ForegroundNormal", QString()) == text) {
            if (it.key() == QLatin1String("BreezeLight"))
                return it.key();
            if (match.isEmpty())
                match = it.key();
        }
    }
    return match;
}

void ThemeSession::read()
{
    m_globals->reparseConfiguration();
    const QString scheme = resolvedColorScheme();
    const QString icons = m_globals->group(QStringLiteral("Icons")).readEntry("Theme", QStringLiteral("breeze"));
    if (scheme != m_scheme) {
        m_scheme = scheme;
        syncKonsoleProfile();
        emit changed();
    }
    if (icons != m_icons) {
        m_icons = icons;
        ++m_revision;
        emit iconsChanged();
    }
    const KColorScheme window(QPalette::Active, KColorScheme::Window);
    const KColorScheme disabled(QPalette::Disabled, KColorScheme::Window);
    const QColor inactive = window.foreground(KColorScheme::InactiveText).color();
    const QColor disabledText = disabled.foreground(KColorScheme::NormalText).color();
    const QColor link = window.foreground(KColorScheme::LinkText).color();
    const QColor visited = window.foreground(KColorScheme::VisitedText).color();
    if (inactive != m_inactiveText || disabledText != m_disabledText || link != m_linkText || visited != m_visitedLinkText) {
        m_inactiveText = inactive;
        m_disabledText = disabledText;
        m_linkText = link;
        m_visitedLinkText = visited;
        emit changed();
    }
    const qreal factor = m_globals->group(QStringLiteral("KDE")).readEntry("AnimationDurationFactor", 1.0);
    const bool reduced = factor <= 0;
    if (factor != m_animationDurationFactor || reduced != m_reducedMotion) {
        m_animationDurationFactor = factor;
        m_reducedMotion = reduced;
        emit changed();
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

QStringList ThemeSession::fixedFonts() const
{
    QStringList out;
    for (const QString &family : QFontDatabase::families()) {
        if (!QFontDatabase::isPrivateFamily(family) && QFontDatabase::isFixedPitch(family))
            out << family;
    }
    return out;
}

QString ThemeSession::fixedFont() const
{
    const QString stored = m_globals->group(QStringLiteral("General")).readEntry("fixed", QString());
    return stored.section(QLatin1Char(','), 0, 0);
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
    m_globals->reparseConfiguration();
    QDBusConnection::sessionBus().send(QDBusMessage::createSignal(QStringLiteral("/KDEPlatformTheme"),
                                                                  QStringLiteral("org.kde.KDEPlatformTheme"),
                                                                  QStringLiteral("refreshFonts")));
    return true;
}

bool ThemeSession::applyFixedFont(const QString &family, int points)
{
    if (!QFontDatabase::hasFamily(family) || points < 6 || points > 32)
        return false;
    QFont font(family, points);
    font.setFixedPitch(true);
    store(QStringLiteral("General"), "fixed", font.toString());
    m_globals->reparseConfiguration();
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
    QColor parsed(color);
    if (!parsed.isValid() && color.contains(QLatin1Char(','))) {
        const QStringList parts = color.split(QLatin1Char(','));
        if (parts.size() >= 3)
            parsed = QColor(parts.at(0).trimmed().toInt(), parts.at(1).trimmed().toInt(), parts.at(2).trimmed().toInt());
    }
    if (!parsed.isValid())
        return false;
    // KDE stores AccentColor as an RGB triplet, not as a CSS hex string.
    store(QStringLiteral("General"), "AccentColor",
          QStringLiteral("%1,%2,%3").arg(parsed.red()).arg(parsed.green()).arg(parsed.blue()));
    m_globals->reparseConfiguration();
    const QString scheme = resolvedColorScheme().isEmpty() ? QStringLiteral("BlackSwanDark") : resolvedColorScheme();
    const QString tool = QStandardPaths::findExecutable(QStringLiteral("plasma-apply-colorscheme"));
    if (applying() || tool.isEmpty()
        || QStandardPaths::locate(QStandardPaths::GenericDataLocation, QStringLiteral("color-schemes/%1.colors").arg(scheme)).isEmpty())
        return false;
    // plasma-apply-colorscheme ignores a scheme that is already selected, so the
    // accent has to be passed explicitly when only the accent changes.
    m_apply.start(tool, {QStringLiteral("--accent-color"), parsed.name(QColor::HexRgb), scheme});
    return true;
}

void ThemeSession::syncKonsoleProfile()
{
    KConfig konsolerc(QStringLiteral("konsolerc"), KConfig::SimpleConfig);
    const QString profile = konsolerc.group(QStringLiteral("Desktop Entry")).readEntry("DefaultProfile", QString());
    if (profile != QLatin1String("BlackSwan.profile"))
        return;

    const QString scheme = m_scheme.contains(QLatin1String("Light"), Qt::CaseInsensitive)
        ? QStringLiteral("BlackSwanLight")
        : m_scheme.contains(QLatin1String("Neon"), Qt::CaseInsensitive)
            ? QStringLiteral("BlackSwanNeon")
            : QStringLiteral("BlackSwanDark");
    const QString path = QStandardPaths::writableLocation(QStandardPaths::GenericDataLocation)
        + QStringLiteral("/konsole/BlackSwan.profile");
    QDir().mkpath(QFileInfo(path).absolutePath());

    QString existing;
    QFile in(path);
    if (in.open(QIODevice::ReadOnly | QIODevice::Text))
        existing = QString::fromUtf8(in.readAll());
    in.close();
    if (!existing.isEmpty()) {
        const QRegularExpression colour(QStringLiteral("^ColorScheme=(.*)$"), QRegularExpression::MultilineOption);
        const QRegularExpressionMatch match = colour.match(existing);
        if (match.hasMatch()) {
            const QString current = match.captured(1).trimmed();
            if (current != QLatin1String("BlackSwanDark") && current != QLatin1String("BlackSwanLight")
                && current != QLatin1String("BlackSwanNeon") && current != scheme)
                return;
        }
    }

    QFile out(path);
    if (!out.open(QIODevice::WriteOnly | QIODevice::Text | QIODevice::Truncate))
        return;
    QTextStream stream(&out);
    stream << "[Appearance]\n"
           << "ColorScheme=" << scheme << "\n"
           << "Font=DM Mono,10,-1,5,50,0,0,0,0,0\n\n"
           << "[General]\n"
           << "Name=BlackSwan\n"
           << "Parent=FALLBACK/\n";
    out.close();

    const QStringList services = QDBusConnection::sessionBus().interface()
        ? QDBusConnection::sessionBus().interface()->registeredServiceNames().value()
        : QStringList{};
    for (const QString &service : services) {
        if (!service.startsWith(QLatin1String("org.kde.konsole")))
            continue;
        QDBusInterface iface(service, QStringLiteral("/Sessions/1"), QStringLiteral("org.kde.konsole.Session"),
                             QDBusConnection::sessionBus());
        if (iface.isValid())
            iface.call(QStringLiteral("setProfile"), QStringLiteral("BlackSwan"));
    }
}

QString ThemeSession::symbolicIcon(const QString &name, int) const
{
    if (name.isEmpty() || name.endsWith(QLatin1String("-symbolic")) || QDir::isAbsolutePath(name))
        return name;
    const QString symbolic = name + QStringLiteral("-symbolic");
    return QIcon::hasThemeIcon(symbolic) ? symbolic : name;
}
