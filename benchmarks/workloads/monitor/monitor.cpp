// Benchmark instrument that observes KWin's client windows without affecting
// composition. It reports each window's state and how many times the window
// damaged its contents, which approximates the frames the client presented.
#include "core/output.h"
#include "effect/effect.h"
#include "effect/effecthandler.h"
#include "effect/effectwindow.h"
#include "scene/windowitem.h"
#include "scene/workspacescene.h"
#include "virtualdesktops.h"
#include "window.h"
#include "workspace.h"

#include <QDBusConnection>
#include <QDateTime>
#include <QElapsedTimer>
#include <QHash>
#include <QJsonArray>
#include <QJsonDocument>
#include <QJsonObject>

namespace KWin
{

namespace
{
int desktopIndex(const QList<VirtualDesktop *> &desktops)
{
    return desktops.isEmpty() ? 0 : int(VirtualDesktopManager::self()->desktops().indexOf(desktops.first()));
}

// KWin 6.6 has one current desktop; later versions have one per output.
template<typename Manager>
VirtualDesktop *currentDesktop(Manager *manager, LogicalOutput *output)
{
    if constexpr (requires { manager->currentDesktop(output); })
        return manager->currentDesktop(output);
    else
        return manager->currentDesktop();
}

QJsonArray rect(const QRectF &r)
{
    return {r.x(), r.y(), r.width(), r.height()};
}
} // namespace

class Monitor : public Effect
{
    Q_OBJECT
    Q_CLASSINFO("D-Bus Interface", "org.blackswan.Monitor")

public:
    Monitor()
    {
        m_clock.start();
        connect(effects, &EffectsHandler::windowAdded, this, &Monitor::track);
        connect(effects, &EffectsHandler::windowClosed, this, [this](EffectWindow *w) {
            m_damage.remove(w);
            disconnect(w, nullptr, this, nullptr);
        });
        for (Window *w : workspace()->windows())
            if (w->effectWindow())
                track(w->effectWindow());
        QDBusConnection::sessionBus().registerObject(QStringLiteral("/BlackSwanMonitor"), this, QDBusConnection::ExportAllSlots);
    }

    ~Monitor() override
    {
        QDBusConnection::sessionBus().unregisterObject(QStringLiteral("/BlackSwanMonitor"));
    }

    bool isActive() const override
    {
        return false;
    }

public Q_SLOTS:
    QString windows() const
    {
        QJsonArray list;
        for (Window *w : workspace()->stackingOrder()) {
            EffectWindow *e = w->effectWindow();
            if (!e || !m_damage.contains(e))
                continue;
            list.append(QJsonObject{
                {QStringLiteral("pid"), int(w->pid())},
                {QStringLiteral("id"), w->internalId().toString()},
                {QStringLiteral("title"), w->caption()},
                {QStringLiteral("geometry"), rect(QRectF(w->frameGeometry()))},
                {QStringLiteral("client"), rect(QRectF(w->clientGeometry()))},
                {QStringLiteral("icon"), rect(QRectF(w->iconGeometry()))},
                {QStringLiteral("minimized"), w->isMinimized()},
                {QStringLiteral("fullscreen"), w->isFullScreen()},
                {QStringLiteral("active"), w->isActive()},
                {QStringLiteral("workspace"), desktopIndex(w->desktops())},
                {QStringLiteral("offscreen"), w->isOffscreenRendering()},
                // WindowItem::elevate raises the scene item above its stacking order.
                {QStringLiteral("elevated"), w->windowItem()->z() != w->stackingOrder()},
                // Whether the scene still paints the window, including during effects.
                {QStringLiteral("painted"), w->windowItem()->isVisible()},
                {QStringLiteral("damage"), double(m_damage.value(e))},
            });
        }
        LogicalOutput *out = effects->screens().value(0);
        const QRect screen = effects->virtualScreenGeometry();
        QJsonObject o{
            {QStringLiteral("clock"), m_clock.nsecsElapsed() / 1e9},
            {QStringLiteral("screen"), QJsonArray{screen.width(), screen.height()}},
            {QStringLiteral("outputs"), int(effects->screens().size())},
            {QStringLiteral("refresh_hz"), out ? out->refreshRate() / 1000.0 : 0.0},
            {QStringLiteral("scale"), out ? out->scale() : 0.0},
            {QStringLiteral("compositing"), effects->compositingType() == OpenGLCompositing ? QStringLiteral("opengl")
                                                                                           : QStringLiteral("other")},
            {QStringLiteral("workspace"), desktopIndex({currentDesktop(VirtualDesktopManager::self(), out)})},
            {QStringLiteral("windows"), list},
        };
        return QString::fromUtf8(QJsonDocument(o).toJson(QJsonDocument::Compact));
    }

    // Record intervals between composited frames while enabled.
    QString pacing(bool on)
    {
        QJsonArray out;
        if (on) {
            m_intervals.clear();
            m_lastFrame = -1;
            m_pacing = connect(effects->scene(), &WorkspaceScene::frameRendered, this, [this] {
                const qint64 now = m_clock.nsecsElapsed();
                if (m_lastFrame >= 0)
                    m_intervals.append((now - m_lastFrame) / 1e6);
                m_lastFrame = now;
            });
        } else {
            disconnect(m_pacing);
            for (double v : std::as_const(m_intervals))
                out.append(v);
        }
        return QString::fromUtf8(QJsonDocument(out).toJson(QJsonDocument::Compact));
    }

    // Record when one window's minimize, elevation and painting state change.
    QString trace(const QString &id)
    {
        if (!id.isEmpty()) {
            disconnect(m_trace);
            m_events = QJsonArray();
            m_traced = id;
            m_last = QString();
            m_trace = connect(effects->scene(), &WorkspaceScene::frameRendered, this, &Monitor::sample);
            sample();
            return QStringLiteral("[]");
        }
        sample();
        disconnect(m_trace);
        return QString::fromUtf8(QJsonDocument(m_events).toJson(QJsonDocument::Compact));
    }

private:
    void sample()
    {
        for (auto it = m_damage.cbegin(); it != m_damage.cend(); ++it) {
            Window *w = it.key()->window();
            if (w->internalId().toString() != m_traced)
                continue;
            const bool elevated = w->windowItem()->z() != w->stackingOrder();
            const bool painted = w->windowItem()->isVisible();
            const QString key = QStringLiteral("%1%2%3").arg(w->isMinimized()).arg(elevated).arg(painted);
            if (key == m_last)
                return;
            m_last = key;
            m_events.append(QJsonObject{{QStringLiteral("ms"), m_clock.nsecsElapsed() / 1e6},
                                        {QStringLiteral("wall"), double(QDateTime::currentMSecsSinceEpoch())},
                                        {QStringLiteral("minimized"), w->isMinimized()},
                                        {QStringLiteral("elevated"), elevated},
                                        {QStringLiteral("painted"), painted}});
            return;
        }
    }

    void track(EffectWindow *e)
    {
        Window *w = e->window();
        if (!w || !w->isClient() || !w->isNormalWindow() || w->skipTaskbar() || w->pid() <= 0 || m_damage.contains(e))
            return;
        m_damage.insert(e, 0);
        connect(e, &EffectWindow::windowDamaged, this, [this, e] { ++m_damage[e]; });
    }

    QElapsedTimer m_clock;
    QHash<EffectWindow *, quint64> m_damage;
    QMetaObject::Connection m_pacing;
    QList<double> m_intervals;
    qint64 m_lastFrame = -1;
    QMetaObject::Connection m_trace;
    QString m_traced;
    QString m_last;
    QJsonArray m_events;
};

KWIN_EFFECT_FACTORY_ENABLED(Monitor, "monitor.json", return false;)

} // namespace KWin

#include "monitor.moc"
