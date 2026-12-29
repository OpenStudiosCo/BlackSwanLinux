#include "controller.h"

#include <algorithm>
#include <QDBusConnection>
#include <QDBusMessage>
#include <QDBusPendingCall>
#include <QFile>
#include <QJsonArray>
#include <QRegularExpression>
#include <QSaveFile>
#include <QSettings>
#include <QStandardPaths>

using namespace blackswan::presentation;

namespace {
const QString Effect = QStringLiteral("blackswan-flight");
constexpr int WakeTimeout = 1500;
constexpr int ReplyTimeout = 2500;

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

void effectCall(const QString &method, const QString &name)
{
    auto m = QDBusMessage::createMethodCall(QStringLiteral("org.kde.KWin"), QStringLiteral("/Effects"),
                                            QStringLiteral("org.kde.kwin.Effects"), method);
    m << name;
    QDBusConnection::sessionBus().asyncCall(m);
}

// Store the flight duration where the scripted effect reads it.
void writeDuration(int ms)
{
    const QString path = QStandardPaths::writableLocation(QStandardPaths::GenericConfigLocation) + QStringLiteral("/kwinrc");
    QString text;
    QFile in(path);
    if (in.open(QIODevice::ReadOnly)) text = QString::fromUtf8(in.readAll());
    in.close();
    const QString group = QStringLiteral("[Effect-%1]").arg(Effect);
    const QString line = QStringLiteral("Duration=%1").arg(ms);
    const int at = text.indexOf(group);
    if (at < 0) {
        if (!text.isEmpty() && !text.endsWith(QLatin1Char('\n'))) text += QLatin1Char('\n');
        text += QStringLiteral("\n%1\n%2\n").arg(group, line);
    } else {
        int end = text.indexOf(QStringLiteral("\n["), at + group.size());
        if (end < 0) end = text.size();
        QString body = text.mid(at, end - at);
        static const QRegularExpression re(QStringLiteral("Duration=\\d+"));
        if (body.contains(re)) body.replace(re, line);
        else body.insert(group.size(), QLatin1Char('\n') + line);
        text.replace(at, end - at, body);
    }
    QSaveFile out(path);
    if (out.open(QIODevice::WriteOnly)) {
        out.write(text.toUtf8());
        out.commit();
    }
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
        case Step::Showing:
            m_step = Step::Idle;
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
        if (m_step == Step::Landing || m_step == Step::Inspecting || m_step == Step::WakeReflow || m_step == Step::Showing) {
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
        m_flight.stop();
        m_inFlight = false;
        if (m_step == Step::Landing || m_step == Step::Inspecting || m_step == Step::WakeReflow) {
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
    if (v && (m_step == Step::WakeReflow || m_step == Step::WakeRestore))
        proceed();
}

void PresentationWindow::setAvailable(bool v)
{
    if (m_available == v) return;
    m_available = v;
    if (!v) {
        m_flight.stop();
        m_inFlight = false;
    }
    Q_EMIT changed();
}

QString PresentationWindow::choice() const { return QString::fromLatin1(choiceName(m_choice)); }

void PresentationWindow::setChoice(const QString &name)
{
    Choice c;
    if (!parseChoice(name.toStdString(), c) || c == m_choice) return;
    m_choice = c;
    // Choosing again retries a window that failed before.
    m_facts.failure.clear();
    reevaluate();
}

QString PresentationWindow::mode() const { return QString::fromLatin1(modeName(m_decision.mode)); }
QString PresentationWindow::reason() const { return QString::fromStdString(m_decision.reason); }

bool PresentationWindow::publishesGeometry() const
{
    return m_controller && m_controller->flightDuration() > 0 && m_facts.eligible && m_available;
}

void PresentationWindow::beginFlight()
{
    if (!publishesGeometry()) {
        m_flight.stop();
        m_inFlight = false;
        return;
    }
    m_inFlight = true;
    // Reveal the preview just before landing; the elevated window still
    // covers it, which hides the gap between the two processes.
    const int d = m_controller->flightDuration();
    m_flight.start(m_minimized ? std::max(1, d - 34) : d);
}

void PresentationWindow::endFlight()
{
    m_inFlight = false;
    if (m_step == Step::Landing) {
        m_step = Step::Idle;
        // Let the flight finish before the window changes size.
        QTimer::singleShot(60, this, &PresentationWindow::reevaluate);
    }
    Q_EMIT changed();
}

void PresentationWindow::setWake(bool v)
{
    if (m_wake == v) return;
    m_wake = v;
    Q_EMIT changed();
}

void PresentationWindow::reevaluate()
{
    if (!m_controller) return;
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
    if (!publishesGeometry()) {
        m_flight.stop();
        m_inFlight = false;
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
    if (m_streaming && m_step == Step::WakeReflow) proceed();
}

void PresentationWindow::startRestore()
{
    m_step = Step::WakeRestore;
    m_guard.start(m_facts.eligible ? WakeTimeout : 0);
    setWake(m_facts.eligible);
    if (m_streaming && m_step == Step::WakeRestore) proceed();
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
    setWake(false);
    if (m_showAfter && !m_reflowed) {
        m_showAfter = false;
        m_step = Step::Showing;
        m_guard.start(WakeTimeout);
        Q_EMIT restoreReady();
    }
}

bool PresentationWindow::requestShow()
{
    if (!m_minimized || m_step == Step::Showing) return true;
    if (m_step == Step::Landing || m_step == Step::Inspecting || m_step == Step::WakeReflow) {
        m_step = Step::Idle;
        m_guard.stop();
        setWake(false);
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
        finish();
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
        if (m_step == Step::Restoring || m_step == Step::WakeRestore || m_step == Step::Idle)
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
    };
}

PresentationController::PresentationController(QObject *parent)
    : QObject(parent)
{
    m_debug = qEnvironmentVariableIntValue("BLACKSWAN_DEBUG") == 1;
    m_animations = qEnvironmentVariable("BLACKSWAN_ANIMATIONS") != QLatin1String("0");
    QSettings globals(QStandardPaths::writableLocation(QStandardPaths::GenericConfigLocation) + QStringLiteral("/kdeglobals"),
                      QSettings::IniFormat);
    m_factor = globals.value(QStringLiteral("KDE/AnimationDurationFactor"), 1.0).toDouble();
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

int PresentationController::flightDuration() const
{
    if (!m_animations || m_factor <= 0) return 0;
    return int(m_duration * m_factor);
}

void PresentationController::applyEffect()
{
    if (!m_started) return;
    // The stock minimize effects would otherwise animate instead.
    effectCall(QStringLiteral("unloadEffect"), QStringLiteral("squash"));
    effectCall(QStringLiteral("unloadEffect"), QStringLiteral("magiclamp"));
    if (flightDuration() > 0) {
        writeDuration(m_duration);
        if (!m_effectLoaded)
            effectCall(QStringLiteral("loadEffect"), Effect);
        effectCall(QStringLiteral("reconfigureEffect"), Effect);
        m_effectLoaded = true;
    } else {
        effectCall(QStringLiteral("unloadEffect"), Effect);
        m_effectLoaded = false;
    }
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
        {QStringLiteral("target"), QVariantList{m_config.target.width, m_config.target.height}},
    };
}
