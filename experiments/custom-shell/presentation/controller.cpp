#include "controller.h"

#include <algorithm>
#include <cmath>
#include <KConfigGroup>
#include <QDBusConnection>
#include <QDateTime>
#include <QDBusMessage>
#include <QDBusPendingCallWatcher>
#include <QDBusPendingReply>
#include <QDBusVariant>
#include <QJsonArray>

using namespace blackswan::presentation;

namespace {
const QString Effect = QStringLiteral("blackswan-flight");
constexpr int WakeTimeout = 1500;
constexpr int ReplyTimeout = 2500;
constexpr int RefreshTimeout = 600;
constexpr int ContentTimeout = 400;
constexpr int ReleaseCheck = 30;
constexpr int ReleaseLimit = 400;

Rect toRect(const QJsonValue &v)
{
    const QJsonArray a = v.toArray();
    if (a.size() != 4) return {};
    return {a[0].toDouble(), a[1].toDouble(), a[2].toDouble(), a[3].toDouble()};
}

Size toSize(const QJsonValue &v)
{
    const QJsonArray a = v.toArray();
    if (a.size() != 2) return {};
    Size s{a[0].toDouble(), a[1].toDouble()};
    // KWin reports an unbounded maximum as a very large number.
    if (s.width > 100000) s.width = 0;
    if (s.height > 100000) s.height = 0;
    return s;
}

QVariantList list(const Rect &r) { return {r.x, r.y, r.width, r.height}; }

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

PresentationWindow::PresentationWindow(QObject *parent)
    : QObject(parent)
{
    m_facts.eligible = false;
    m_flight.setSingleShot(true);
    connect(&m_flight, &QTimer::timeout, this, &PresentationWindow::endFlight);
    m_guard.setSingleShot(true);
    connect(&m_guard, &QTimer::timeout, this, [this] {
        switch (m_step) {
        case Step::WakeReflow:
            // Without a running capture the client may ignore the resize.
            m_facts.failure = "capture did not wake";
            finish();
            reevaluate();
            break;
        case Step::WakeRestore:
            proceed();
            break;
        case Step::Refreshing:
            m_refreshed = QStringLiteral("timeout");
            m_refreshMs = int(m_refreshClock.elapsed());
            finish();
            reevaluate();
            break;
        case Step::Showing:
            m_step = Step::Idle;
            setWake(false);
            reevaluate();
            break;
        case Step::Reflowing:
            m_facts.failure = "resize timed out";
            m_reflowed = true;
            finish();
            reevaluate();
            break;
        case Step::Inspecting:
            m_inspected = true;
            finish();
            reevaluate();
            break;
        case Step::Restoring:
            m_reflowed = false;
            m_facts.failure = "restore timed out";
            ++m_seq;
            finish();
            reevaluate();
            break;
        default:
            break;
        }
    });
}

PresentationWindow::~PresentationWindow()
{
    if (m_controller) m_controller->remove(this);
}

void PresentationWindow::setController(PresentationController *c)
{
    if (m_controller == c) return;
    if (m_controller) m_controller->remove(this);
    m_controller = c;
    if (m_controller && !m_id.isEmpty()) m_controller->add(this);
    reevaluate();
}

void PresentationWindow::setWindowId(const QString &id)
{
    if (m_id == id) return;
    if (m_controller) m_controller->remove(this);
    m_id = id;
    if (m_controller && !m_id.isEmpty()) m_controller->add(this);
    reevaluate();
}

void PresentationWindow::setMinimized(bool v)
{
    if (m_minimized == v) return;
    if (!m_observed) {
        m_minimized = v;
        reevaluate();
        return;
    }
    m_minimized = v;
    m_inspected = false;
    if (!v) {
        m_showAfter = false;
        if (m_step == Step::Landing || m_step == Step::Inspecting || m_step == Step::WakeReflow || m_step == Step::Showing
            || m_step == Step::Refreshing) {
            m_step = Step::Idle;
            m_guard.stop();
            setWake(false);
        }
    }
    beginFlight();
    reevaluate();
}

void PresentationWindow::setEligible(bool v)
{
    if (m_facts.eligible == v) return;
    m_facts.eligible = v;
    if (!v) {
        dropFlight();
        if (m_step == Step::Refreshing) {
            m_refreshed = QStringLiteral("cancelled");
            finish();
        } else if (m_step == Step::Landing || m_step == Step::Inspecting || m_step == Step::WakeReflow) {
            m_step = Step::Idle;
            m_guard.stop();
            setWake(false);
        }
    }
    reevaluate();
}

void PresentationWindow::setStreaming(bool v)
{
    m_streaming = v;
    if (!v) m_frameValid = false;
    if (v && m_frameValid && (m_step == Step::WakeReflow || m_step == Step::WakeRestore) && matches(m_before))
        proceed();
}

bool PresentationWindow::matches(const Size &want) const
{
    // KWin captures a window at its output's scale.
    const double scale = m_captureScale > 0 ? m_captureScale : 1.0;
    return std::abs(m_frame.width - want.width * scale) <= 2 && std::abs(m_frame.height - want.height * scale) <= 2;
}

void PresentationWindow::setAvailable(bool v)
{
    if (m_available == v) return;
    m_available = v;
    if (!v) {
        dropFlight();
        if (m_step == Step::Refreshing) {
            m_refreshed = QStringLiteral("cancelled");
            finish();
            reevaluate();
        } else if (m_step == Step::Landing) {
            m_step = Step::Idle;
            reevaluate();
        }
    }
    updatePublishes();
}

void PresentationWindow::setHasContent(bool v)
{
    if (m_hasContent == v) return;
    m_hasContent = v;
    if (v && m_awaitingContent) endFlight();
    // A flight already under way keeps its landing place.
    if (!m_inFlight) updatePublishes();
}

QString PresentationWindow::choice() const { return QString::fromLatin1(choiceName(m_choice)); }

void PresentationWindow::setChoice(const QString &name)
{
    Choice c;
    if (!parseChoice(name.toStdString(), c) || c == m_choice) return;
    m_choice = c;
    // Choosing again retries a window that failed before.
    m_facts.failure.clear();
    Q_EMIT choiceChanged();
    reevaluate();
}

QString PresentationWindow::mode() const { return QString::fromLatin1(modeName(m_decision.mode)); }
QString PresentationWindow::reason() const { return QString::fromStdString(m_decision.reason); }

void PresentationWindow::updatePublishes()
{
    const bool v = m_controller && m_controller->flightDuration() > 0 && m_facts.eligible && m_available
        && (m_hasContent || m_inFlight);
    if (v == m_publishes) return;
    m_publishes = v;
    Q_EMIT publishesChanged();
}

void PresentationWindow::setInFlight(bool v)
{
    if (v == m_inFlight) return;
    m_inFlight = v;
    (v ? m_hiddenAt : m_shownAt) = QDateTime::currentMSecsSinceEpoch();
    Q_EMIT flightChanged();
}

void PresentationWindow::dropFlight()
{
    ++m_flightId;
    m_flight.stop();
    m_awaitingContent = false;
    setInFlight(false);
}

void PresentationWindow::beginFlight()
{
    if (!m_publishes) {
        dropFlight();
        return;
    }
    const int d = m_controller->flightDuration();
    ++m_flightId;
    m_awaitingContent = false;
    if (m_inFlight && m_flightClock.isValid()) {
        // Follows the flight effect's reversal.
        const double t = std::clamp(double(m_flightClock.elapsed()) / std::max(1, m_flightSpan), 0.0, 1.0);
        const double covered = m_covered + t * (1 - m_covered);
        m_covered = 1 - covered;
        m_flightSpan = std::max(1, int(std::lround(d * covered)));
    } else {
        m_covered = 0;
        m_flightSpan = d;
    }
    m_flightClock.start();
    setInFlight(true);
    // The compositor holds a landed window over the preview for Handover ms,
    // so revealing at the expected landing time is covered by the window.
    m_flight.start(m_flightSpan);
}

void PresentationWindow::endFlight()
{
    if (!m_hasContent && !m_awaitingContent) {
        m_awaitingContent = true;
        m_flight.start(ContentTimeout);
        return;
    }
    m_awaitingContent = false;
    m_flight.stop();
    setInFlight(false);
    updatePublishes();
    if (m_step == Step::Landing) awaitRelease(-1);
}

// Resize only after the compositor has let go of the window.
void PresentationWindow::awaitRelease(int waited)
{
    const int id = m_flightId;
    QTimer::singleShot(waited < 0 ? PresentationController::Handover : ReleaseCheck, this, [this, id, waited] {
        if (id != m_flightId || m_step != Step::Landing) return;
        m_controller->animating(this, [this, id, waited](bool busy) {
            if (id != m_flightId || m_step != Step::Landing) return;
            const int spent = std::max(0, waited);
            if (busy && spent < ReleaseLimit) {
                awaitRelease(spent + ReleaseCheck);
                return;
            }
            m_step = Step::Idle;
            reevaluate();
        });
    });
}

void PresentationWindow::setWake(bool v)
{
    if (m_wake == v) return;
    m_wake = v;
    if (v) {
        m_frame = {};
        m_frameValid = false;
        m_before = m_facts.geometry.size();
    }
    Q_EMIT wakeChanged();
}

void PresentationWindow::frame(int width, int height)
{
    if (!m_wake || width <= 0 || height <= 0) return;
    m_frame = {double(width), double(height)};
    m_frameValid = true;
    if (m_step == Step::WakeReflow || m_step == Step::WakeRestore) {
        // A stream still at an earlier size renegotiates first, and that
        // renegotiation would interrupt the resize.
        if (m_streaming && matches(m_before)) proceed();
        return;
    }
    if (m_step != Step::Refreshing) return;
    if (matches(m_facts.geometry.size())) {
        m_refreshed = QStringLiteral("frame");
        m_refreshMs = int(m_refreshClock.elapsed());
        finish();
        reevaluate();
    }
}

void PresentationWindow::refreshContent()
{
    if (!m_wake || !m_facts.eligible || !m_available || !m_minimized) {
        finish();
        return;
    }
    m_step = Step::Refreshing;
    m_refreshed.clear();
    m_refreshClock.start();
    m_guard.start(RefreshTimeout);
    // The frame may already have arrived before the geometry reply.
    const Size want = m_facts.geometry.size();
    const bool resized = std::abs(want.width - m_before.width) > 1 || std::abs(want.height - m_before.height) > 1;
    if (resized && m_frameValid)
        frame(int(m_frame.width), int(m_frame.height));
}

void PresentationWindow::reevaluate()
{
    if (!m_controller) return;
    updatePublishes();
    WindowFacts facts = m_facts;
    if (m_reflowed) facts.geometry = m_original;
    m_decision = decide(m_choice, m_controller->mode(), facts, m_controller->config());

    const bool want = m_minimized && m_decision.mode == Mode::Reflow && !m_showAfter;
    const bool asks = m_minimized && requested(m_choice, m_controller->mode()) == Mode::Reflow
        && m_facts.eligible && m_facts.known && !m_showAfter;
    if (m_step == Step::Idle) {
        if (m_reflowed && !want && m_minimized) {
            startRestore();
        } else if (!m_reflowed && asks && (want || !m_inspected)) {
            if (m_inFlight) {
                m_step = Step::Landing;
            } else if (!m_inspected) {
                // Geometry may have changed since the last report.
                m_step = Step::Inspecting;
                m_guard.start(ReplyTimeout);
                m_controller->send({{QStringLiteral("op"), QStringLiteral("inspect")}, {QStringLiteral("id"), m_id}});
            } else {
                startReflow();
            }
        }
    } else if ((m_step == Step::Landing || m_step == Step::Inspecting) && !asks) {
        m_step = Step::Idle;
        m_guard.stop();
    } else if (m_step == Step::WakeReflow && !want) {
        m_step = Step::Idle;
        m_guard.stop();
        setWake(false);
    }
    Q_EMIT changed();
}

void PresentationWindow::settingsChanged()
{
    updatePublishes();
    if (!m_publishes) {
        dropFlight();
        if (m_step == Step::Landing) m_step = Step::Idle;
    }
    reevaluate();
}

void PresentationWindow::startReflow()
{
    m_original = m_facts.geometry;
    m_requested = m_decision.size;
    m_step = Step::WakeReflow;
    m_guard.start(WakeTimeout);
    setWake(true);
}

void PresentationWindow::startRestore()
{
    m_step = Step::WakeRestore;
    m_guard.start(m_facts.eligible ? WakeTimeout : 0);
    setWake(m_facts.eligible);
}

void PresentationWindow::proceed()
{
    if (m_step == Step::WakeReflow) {
        m_step = Step::Reflowing;
        sendCommand(QStringLiteral("reflow"));
    } else if (m_step == Step::WakeRestore) {
        m_step = Step::Restoring;
        sendCommand(QStringLiteral("restore"));
    }
}

void PresentationWindow::sendCommand(const QString &op)
{
    QJsonObject c{{QStringLiteral("op"), op}, {QStringLiteral("id"), m_id}, {QStringLiteral("seq"), ++m_seq}};
    if (op == QLatin1String("reflow")) {
        c[QStringLiteral("width")] = m_requested.width;
        c[QStringLiteral("height")] = m_requested.height;
    }
    m_guard.start(ReplyTimeout);
    m_controller->send(c);
}

void PresentationWindow::finish()
{
    m_step = Step::Idle;
    m_guard.stop();
    if (m_showAfter && !m_reflowed) {
        // The refresh lasts until the window is shown, so that capture
        // continues under the policy for a visible window.
        m_showAfter = false;
        m_step = Step::Showing;
        m_guard.start(WakeTimeout);
        Q_EMIT restoreReady();
        return;
    }
    setWake(false);
}

bool PresentationWindow::requestShow()
{
    if (!m_minimized || m_step == Step::Showing) return true;
    if (m_step == Step::Landing || m_step == Step::Inspecting || m_step == Step::WakeReflow) {
        m_step = Step::Idle;
        m_guard.stop();
        setWake(false);
    }
    if (m_step == Step::Refreshing && !m_reflowed) {
        m_refreshed = QStringLiteral("cancelled");
        finish();
    }
    if (!m_reflowed && m_step == Step::Idle) return true;
    m_showAfter = true;
    if (m_step == Step::Idle) startRestore();
    return false;
}

void PresentationWindow::cancelShow()
{
    m_showAfter = false;
    reevaluate();
}

void PresentationWindow::handle(const QJsonObject &e)
{
    const QString type = e.value(QStringLiteral("type")).toString();
    const int seq = e.value(QStringLiteral("seq")).toInt();
    const Rect geometry = toRect(e.value(QStringLiteral("geometry")));
    if (type == QLatin1String("info")) {
        m_facts.known = true;
        m_facts.geometry = geometry;
        m_facts.minimum = toSize(e.value(QStringLiteral("min")));
        m_facts.maximum = toSize(e.value(QStringLiteral("max")));
        m_facts.resizable = e.value(QStringLiteral("resizable")).toBool();
        m_facts.maximized = e.value(QStringLiteral("maximized")).toBool();
        m_facts.fullscreen = e.value(QStringLiteral("fullscreen")).toBool();
        m_facts.tiled = e.value(QStringLiteral("tiled")).toBool();
        const QJsonValue saved = e.value(QStringLiteral("saved"));
        // Geometry left behind by an earlier shell is put back.
        if (saved.isArray() && !m_reflowed && m_step == Step::Idle && !m_adopted) {
            m_adopted = true;
            m_original = toRect(saved);
            m_reflowed = true;
            startRestore();
            Q_EMIT changed();
            return;
        }
        if (m_step == Step::Inspecting) {
            m_inspected = true;
            m_step = Step::Idle;
            m_guard.stop();
        }
        reevaluate();
        return;
    }
    if (type == QLatin1String("reflowed") && seq == m_seq && m_step == Step::Reflowing) {
        m_facts.geometry = geometry;
        m_settleMs = e.value(QStringLiteral("ms")).toInt();
        m_accepted = geometry;
        if (e.value(QStringLiteral("ok")).toBool()) {
            m_original = toRect(e.value(QStringLiteral("saved")));
            m_reflowed = true;
            if (!accepted(m_requested, geometry.size(), m_original.size(), m_controller->config()))
                m_facts.failure = "resize refused";
        } else if (m_minimized) {
            m_facts.failure = "resize refused";
        }
        if (!m_minimized) {
            // Shown while resizing; the script has already put it back.
            m_reflowed = false;
        }
        if (m_reflowed && m_facts.failure.empty() && !m_showAfter) refreshContent();
        else finish();
        reevaluate();
        return;
    }
    if (type == QLatin1String("restored") && (seq == 0 || (seq == m_seq && m_step == Step::Restoring))) {
        m_facts.geometry = geometry;
        const QJsonValue saved = e.value(QStringLiteral("saved"));
        if (saved.isArray()) {
            m_original = toRect(saved);
            m_restoredTo = geometry;
            m_restoreMs = e.value(QStringLiteral("ms")).toInt();
            if (!restored(m_original, geometry, m_controller->config()) && (seq == 0 || !m_minimized || m_streaming))
                m_facts.failure = "restore inaccurate";
        }
        m_reflowed = false;
        if (m_step == Step::Restoring && !m_showAfter && m_facts.failure.empty())
            refreshContent();
        else if (m_step == Step::Restoring || m_step == Step::WakeRestore || m_step == Step::Idle)
            finish();
        reevaluate();
    }
}

QVariantMap PresentationWindow::report() const
{
    return {
        {QStringLiteral("choice"), choice()},
        {QStringLiteral("mode"), mode()},
        {QStringLiteral("reason"), reason()},
        {QStringLiteral("fallback"), fallback()},
        {QStringLiteral("reflowed"), m_reflowed},
        {QStringLiteral("wake"), m_wake},
        {QStringLiteral("in_flight"), m_inFlight},
        {QStringLiteral("hidden_at"), m_hiddenAt},
        {QStringLiteral("shown_at"), m_shownAt},
        {QStringLiteral("publishes"), publishesGeometry()},
        {QStringLiteral("busy"), m_step != Step::Idle},
        {QStringLiteral("known"), m_facts.known},
        {QStringLiteral("min"), QVariantList{m_facts.minimum.width, m_facts.minimum.height}},
        {QStringLiteral("max"), QVariantList{m_facts.maximum.width, m_facts.maximum.height}},
        {QStringLiteral("resizable"), m_facts.resizable},
        {QStringLiteral("target"), QVariantList{m_decision.size.width, m_decision.size.height}},
        {QStringLiteral("requested"), QVariantList{m_requested.width, m_requested.height}},
        {QStringLiteral("original"), list(m_original)},
        {QStringLiteral("accepted"), list(m_accepted)},
        {QStringLiteral("restored"), list(m_restoredTo)},
        {QStringLiteral("settle_ms"), m_settleMs},
        {QStringLiteral("restore_ms"), m_restoreMs},
        {QStringLiteral("refresh"), m_refreshed},
        {QStringLiteral("refresh_ms"), m_refreshMs},
        {QStringLiteral("frame"), QVariantList{m_frame.width, m_frame.height}},
    };
}

PresentationController::PresentationController(QObject *parent)
    : QObject(parent)
{
    m_debug = qEnvironmentVariableIntValue("BLACKSWAN_DEBUG") == 1;
    m_animations = qEnvironmentVariable("BLACKSWAN_ANIMATIONS") != QLatin1String("0");
    m_globals = KSharedConfig::openConfig(QStringLiteral("kdeglobals"), KConfig::NoGlobals);
    m_watcher = KConfigWatcher::create(m_globals);
    connect(m_watcher.data(), &KConfigWatcher::configChanged, this, [this](const KConfigGroup &group, const QByteArrayList &names) {
        if (group.name() == QLatin1String("KDE") && names.contains("AnimationDurationFactor")) {
            readFactor();
            applyEffect();
            notifyAll();
        }
    });
    readFactor();
    connect(&m_bridge, &GeometryBridge::connectedChanged, this, &PresentationController::changed);
    connect(&m_bridge, &GeometryBridge::event, this, [this](const QJsonObject &e) {
        const QString id = e.value(QStringLiteral("id")).toString();
        const QString type = e.value(QStringLiteral("type")).toString();
        if (type == QLatin1String("removed")) {
            m_facts.remove(id);
            return;
        }
        if (type == QLatin1String("info")) {
            m_facts.insert(id, e);
        } else if (m_facts.contains(id)) {
            QJsonObject &f = m_facts[id];
            f[QStringLiteral("geometry")] = e.value(QStringLiteral("geometry"));
            f[QStringLiteral("saved")] = type == QLatin1String("reflowed") ? e.value(QStringLiteral("saved")) : QJsonValue();
        }
        if (auto *w = m_windows.value(id)) w->handle(e);
    });
}

PresentationController::~PresentationController() = default;

void PresentationController::start(const QString &script)
{
    if (m_started) return;
    m_started = true;
    m_bridge.start(script);
    applyEffect();
}

QString PresentationController::defaultMode() const { return QString::fromLatin1(modeName(m_default)); }

void PresentationController::setDefaultMode(const QString &name)
{
    Mode m;
    if (!parseMode(name.toStdString(), m) || m == m_default) return;
    m_default = m;
    notifyAll();
}

void PresentationController::setAnimations(bool v)
{
    if (m_animations == v) return;
    m_animations = v;
    applyEffect();
    notifyAll();
}

void PresentationController::setDuration(int ms)
{
    ms = std::clamp(ms, 0, 5000);
    if (ms == m_duration) return;
    m_duration = ms;
    applyEffect();
    notifyAll();
}

void PresentationController::readFactor()
{
    m_globals->reparseConfiguration();
    m_factor = m_globals->group(QStringLiteral("KDE")).readEntry("AnimationDurationFactor", 1.0);
}

int PresentationController::wanted() const
{
    if (!m_animations || m_factor <= 0 || m_duration <= 0) return 0;
    return std::max(1, int(m_duration * m_factor));
}

int PresentationController::flightDuration() const
{
    return m_effectLoaded ? wanted() : 0;
}

void PresentationController::setEffectLoaded(bool v)
{
    if (v == m_effectLoaded) return;
    m_effectLoaded = v;
    notifyAll();
}

void PresentationController::applyEffect()
{
    if (!m_started) return;
    const int request = ++m_effectRequest;
    // The stock minimize effects would otherwise animate instead.
    effectCall(QStringLiteral("unloadEffect"), QStringLiteral("squash"));
    effectCall(QStringLiteral("unloadEffect"), QStringLiteral("magiclamp"));
    if (wanted() <= 0) {
        // Let the effect release any elevated window before it is unloaded.
        writeDuration(0);
        effectCall(QStringLiteral("reconfigureEffect"), Effect);
        effectCall(QStringLiteral("unloadEffect"), Effect);
        setEffectLoaded(false);
        return;
    }
    writeDuration(m_duration);
    effectQuery(this, QStringLiteral("isEffectLoaded"), [this, request](bool loaded) {
        if (request != m_effectRequest) return;
        auto ready = [this, request](bool ok) {
            if (request != m_effectRequest) return;
            if (ok) effectCall(QStringLiteral("reconfigureEffect"), Effect);
            setEffectLoaded(ok);
        };
        if (loaded) ready(true);
        else effectQuery(this, QStringLiteral("loadEffect"), ready);
    });
}

void PresentationController::animating(QObject *context, std::function<void(bool)> done)
{
    auto m = QDBusMessage::createMethodCall(QStringLiteral("org.kde.KWin"), QStringLiteral("/Effects"),
                                            QStringLiteral("org.freedesktop.DBus.Properties"), QStringLiteral("Get"));
    m << QStringLiteral("org.kde.kwin.Effects") << QStringLiteral("activeEffects");
    auto *w = new QDBusPendingCallWatcher(QDBusConnection::sessionBus().asyncCall(m, ReleaseLimit), context);
    connect(w, &QDBusPendingCallWatcher::finished, context, [done](QDBusPendingCallWatcher *w) {
        w->deleteLater();
        QDBusPendingReply<QDBusVariant> reply = *w;
        done(!reply.isError() && reply.value().variant().toStringList().contains(Effect));
    });
}

void PresentationController::setTarget(double width, double height)
{
    m_config.target = {width, height};
    notifyAll();
}

void PresentationController::notifyAll()
{
    for (auto *w : std::as_const(m_windows)) w->settingsChanged();
    Q_EMIT changed();
}

void PresentationController::add(PresentationWindow *w)
{
    m_windows.insert(w->windowId(), w);
    const QJsonObject known = m_facts.value(w->windowId());
    if (!known.isEmpty()) w->handle(known);
    if (m_started)
        m_bridge.send({{QStringLiteral("op"), QStringLiteral("inspect")}, {QStringLiteral("id"), w->windowId()}});
}

void PresentationController::remove(PresentationWindow *w)
{
    if (m_windows.value(w->windowId()) == w) m_windows.remove(w->windowId());
}

QVariantMap PresentationController::describe() const
{
    return {
        {QStringLiteral("default"), defaultMode()},
        {QStringLiteral("animations"), m_animations},
        {QStringLiteral("duration"), m_duration},
        {QStringLiteral("flight"), flightDuration()},
        {QStringLiteral("debug"), m_debug},
        {QStringLiteral("connected"), connected()},
        {QStringLiteral("effect"), m_effectLoaded},
        {QStringLiteral("factor"), m_factor},
        {QStringLiteral("target"), QVariantList{m_config.target.width, m_config.target.height}},
    };
}
