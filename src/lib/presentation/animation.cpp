#include "animation.h"

#include <KConfigGroup>
#include <QDBusConnection>
#include <QDBusMessage>
#include <QDBusPendingCallWatcher>
#include <QDBusPendingReply>
#include <QDBusVariant>

namespace {
const QString Effect = QStringLiteral("blackswan-flight");

QDBusPendingCall effectCall(const QString &method, const QString &name)
{
    auto m = QDBusMessage::createMethodCall(QStringLiteral("org.kde.KWin"), QStringLiteral("/Effects"),
                                            QStringLiteral("org.kde.kwin.Effects"), method);
    m << name;
    return QDBusConnection::sessionBus().asyncCall(m);
}

void effectQuery(QObject *context, const QString &method, std::function<void(bool)> done)
{
    auto *w = new QDBusPendingCallWatcher(effectCall(method, Effect), context);
    QObject::connect(w, &QDBusPendingCallWatcher::finished, context, [done](QDBusPendingCallWatcher *w) {
        w->deleteLater();
        QDBusPendingReply<bool> reply = *w;
        done(!reply.isError() && reply.value());
    });
}

// Store the flight duration where the scripted effect reads it.
void writeDuration(int ms)
{
    KSharedConfigPtr kwin = KSharedConfig::openConfig(QStringLiteral("kwinrc"), KConfig::NoGlobals);
    kwin->reparseConfiguration();
    KConfigGroup group = kwin->group(QStringLiteral("Effect-%1").arg(Effect));
    if (group.readEntry("Duration", 280) == ms) return;
    group.writeEntry("Duration", ms);
    // Writes the pending change on every supported KConfig version.
    kwin->reparseConfiguration();
}
} // namespace

CompositorAnimation::CompositorAnimation(QObject *parent)
    : QObject(parent)
{
    m_globals = KSharedConfig::openConfig(QStringLiteral("kdeglobals"), KConfig::NoGlobals);
    m_watcher = KConfigWatcher::create(m_globals);
    connect(m_watcher.data(), &KConfigWatcher::configChanged, this, [this](const KConfigGroup &group, const QByteArrayList &names) {
        if (group.name() == QLatin1String("KDE") && names.contains("AnimationDurationFactor")) {
            readFactor();
            Q_EMIT factorChanged();
        }
    });
    readFactor();
}

void CompositorAnimation::readFactor()
{
    m_globals->reparseConfiguration();
    m_factor = m_globals->group(QStringLiteral("KDE")).readEntry("AnimationDurationFactor", 1.0);
}

void CompositorAnimation::setLoaded(bool v)
{
    if (v == m_loaded) return;
    m_loaded = v;
    Q_EMIT loadedChanged();
}

void CompositorAnimation::apply(int duration)
{
    const int request = ++m_request;
    // The stock minimize effects would otherwise animate instead.
    effectCall(QStringLiteral("unloadEffect"), QStringLiteral("squash"));
    effectCall(QStringLiteral("unloadEffect"), QStringLiteral("magiclamp"));
    if (duration <= 0) {
        // Let the effect release any elevated window before it is unloaded.
        writeDuration(0);
        effectCall(QStringLiteral("reconfigureEffect"), Effect);
        effectCall(QStringLiteral("unloadEffect"), Effect);
        setLoaded(false);
        return;
    }
    writeDuration(duration);
    effectQuery(this, QStringLiteral("isEffectLoaded"), [this, request](bool loaded) {
        if (request != m_request) return;
        auto ready = [this, request](bool ok) {
            if (request != m_request) return;
            if (ok) effectCall(QStringLiteral("reconfigureEffect"), Effect);
            setLoaded(ok);
        };
        if (loaded) ready(true);
        else effectQuery(this, QStringLiteral("loadEffect"), ready);
    });
}

void CompositorAnimation::verify()
{
    if (!m_loaded) return;
    const int request = m_request;
    effectQuery(this, QStringLiteral("isEffectLoaded"), [this, request](bool loaded) {
        if (request == m_request && !loaded) setLoaded(false);
    });
}

void CompositorAnimation::animating(QObject *context, int timeout, std::function<void(bool)> done)
{
    auto m = QDBusMessage::createMethodCall(QStringLiteral("org.kde.KWin"), QStringLiteral("/Effects"),
                                            QStringLiteral("org.freedesktop.DBus.Properties"), QStringLiteral("Get"));
    m << QStringLiteral("org.kde.kwin.Effects") << QStringLiteral("activeEffects");
    auto *w = new QDBusPendingCallWatcher(QDBusConnection::sessionBus().asyncCall(m, timeout), context);
    connect(w, &QDBusPendingCallWatcher::finished, context, [done](QDBusPendingCallWatcher *w) {
        w->deleteLater();
        QDBusPendingReply<QDBusVariant> reply = *w;
        done(!reply.isError() && reply.value().variant().toStringList().contains(Effect));
    });
}
