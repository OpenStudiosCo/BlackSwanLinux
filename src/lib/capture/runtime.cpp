#include "runtime.h"

#include "lockwatcher.h"

#include <QDateTime>
#include <QDir>
#include <QFile>
#include <QJsonArray>
#include <QJsonDocument>
#include <QJsonObject>
#include <QSaveFile>

#include <algorithm>
#include <cmath>

using namespace blackswan;

namespace {

QVariantMap describePolicy(const Policy &p)
{
    QVariantMap m{{QStringLiteral("mode"), QString::fromLatin1(modeName(p.mode))}};
    if (p.fps)
        m[QStringLiteral("fps")] = p.fps;
    if (p.period)
        m[QStringLiteral("period_ms")] = qint64(p.period);
    return m;
}

bool makePolicy(const QString &mode, double value, Policy &p)
{
    if (!parseMode(mode.toStdString(), p.mode))
        return false;
    p.fps = 0;
    p.period = 0;
    if (p.mode == Mode::Limited) {
        if (value < 1)
            return false;
        p.fps = int(std::lround(value));
    } else if (p.mode == Mode::Intermittent) {
        if (value <= 0)
            return false;
        p.period = std::max<Millis>(100, Millis(std::lround(1000.0 / value)));
    }
    return true;
}

} // namespace

PreviewCapture::PreviewCapture(QObject *parent)
    : QObject(parent)
    , m_capture(*this)
{
    Eligibility e;
    e.lock = LockState::Unknown;
    m_capture.setEligibility(e, 0);
}

PreviewCapture::~PreviewCapture()
{
    if (m_runtime)
        m_runtime->remove(this);
}

Millis PreviewCapture::now() const
{
    return m_runtime ? m_runtime->now() : 0;
}

void PreviewCapture::setRuntime(CaptureRuntime *runtime)
{
    if (runtime == m_runtime)
        return;
    if (m_runtime)
        m_runtime->remove(this);
    m_runtime = runtime;
    if (m_runtime) {
        m_capture.setRetainStream(m_runtime->retainStream());
        m_runtime->add(this);
        updateEligibility();
    }
}

QString PreviewCapture::windowId() const
{
    return QString::fromStdString(m_capture.window());
}

void PreviewCapture::setWindowId(const QString &id)
{
    if (id == windowId())
        return;
    m_capture.bind(id.toStdString(), now());
    if (m_runtime)
        m_runtime->invalidate();
    settle();
    Q_EMIT changed();
}

void PreviewCapture::setExcluded(bool excluded)
{
    if (excluded == m_excluded)
        return;
    m_excluded = excluded;
    updateEligibility();
}

void PreviewCapture::updateEligibility()
{
    Eligibility e;
    e.excluded = m_excluded;
    e.lock = m_runtime ? m_runtime->lock() : LockState::Unknown;
    m_capture.setEligibility(e, now());
    if (m_runtime)
        m_runtime->invalidate();
    settle();
    Q_EMIT changed();
}

void PreviewCapture::observe(bool &field, bool v)
{
    if (field == v)
        return;
    field = v;
    if (m_runtime)
        m_runtime->invalidate();
}

void PreviewCapture::setPreviewVisible(bool v)
{
    if (m_previewVisible == v)
        return;
    m_previewVisible = v;
    m_capture.setPreviewVisible(v, now());
    if (m_runtime)
        m_runtime->invalidate();
}

void PreviewCapture::setHovered(bool v)
{
    if (m_hovered && !v)
        m_lastActivity = now();
    observe(m_hovered, v);
}

void PreviewCapture::setRefresh(bool v)
{
    if (v == m_refresh)
        return;
    m_refresh = v;
    m_refreshUntil = v ? now() + RefreshLimit : -1;
    if (m_runtime)
        m_runtime->invalidate();
}

void PreviewCapture::expireRefresh(Millis t)
{
    if (m_refreshUntil < 0 || t < m_refreshUntil)
        return;
    m_refreshUntil = -1;
    if (m_runtime)
        m_runtime->invalidate();
}

void PreviewCapture::setFocused(bool v)
{
    if (v != m_focused)
        m_lastActivity = now();
    observe(m_focused, v);
}

void PreviewCapture::setOutput(int v)
{
    if (v == m_output)
        return;
    m_output = v;
    if (m_runtime)
        m_runtime->invalidate();
}

WindowState PreviewCapture::observed() const
{
    WindowState w;
    w.id = m_capture.window();
    w.eligible = m_capture.eligibility().allowed();
    w.available = m_capture.state() != State::Failed;
    w.hovered = m_hovered;
    w.refresh = m_refreshUntil >= 0;
    w.focused = m_focused;
    w.minimized = m_minimized;
    w.otherWorkspace = m_otherWorkspace;
    w.previewVisible = m_previewVisible;
    w.fullscreen = m_fullscreen;
    w.output = m_output;
    w.lastActivity = m_lastActivity;
    return w;
}

QString PreviewCapture::state() const
{
    return QString::fromLatin1(stateName(m_capture.state()));
}

QString PreviewCapture::content() const
{
    return QString::fromLatin1(contentName(m_capture.content()));
}

QString PreviewCapture::mode() const
{
    return QString::fromLatin1(modeName(eligible() ? m_capture.policy().mode : Mode::Suspended));
}

QString PreviewCapture::reason() const
{
    if (!eligible())
        return QString::fromLatin1(m_capture.eligibility().denial());
    if (m_capture.state() == State::Failed)
        return QStringLiteral("capture failed: ") + QString::fromStdString(m_capture.error());
    return QString::fromStdString(m_capture.policy().reason);
}

void PreviewCapture::open(Generation g, const std::string &window, int fps)
{
    m_streamGen = int(g);
    m_streamWindow = QString::fromStdString(window);
    m_streamActive = true;
    m_streamFps = fps;
    m_awaitingFormat = m_formatFrame = false;
    Q_EMIT streamChanged();
}

void PreviewCapture::close(Generation)
{
    m_streamGen = 0;
    m_streamWindow.clear();
    m_streamActive = false;
    Q_EMIT streamChanged();
}

void PreviewCapture::setActive(Generation, bool active)
{
    m_streamActive = active;
    Q_EMIT streamChanged();
}

void PreviewCapture::setRate(Generation, int fps)
{
    m_streamFps = fps;
    m_awaitingFormat = true;
    m_formatFrame = false;
    Q_EMIT streamChanged();
}

void PreviewCapture::snapshot(Generation g, SnapshotId s)
{
    Q_EMIT snapshotRequested(int(g), int(s));
}

void PreviewCapture::dropCache()
{
    m_cached = false;
    Q_EMIT cacheDropped();
    Q_EMIT streamChanged();
}

void PreviewCapture::negotiated(int generation)
{
    m_capture.negotiated(Generation(generation), now());
    settle();
}

void PreviewCapture::frame(int generation, int width, int height)
{
    const auto before = m_capture.stats().captured;
    m_capture.frame(Generation(generation), now());
    const bool counted = m_capture.stats().captured != before;
    if (counted && !m_awaitingFormat) {
        m_formatFrame = true;
        m_frameWidth = width;
        m_frameHeight = height;
    }
    const bool was = m_lastReady;
    settle();
    if (counted && was && refreshReady())
        Q_EMIT refreshFrame(width, height);
}

void PreviewCapture::formatChanged(int generation)
{
    if (generation == 0 || generation != m_streamGen)
        return;
    m_awaitingFormat = false;
    m_formatFrame = false;
    settle();
}

bool PreviewCapture::refreshReady() const
{
    return m_refreshUntil >= 0 && m_granted && m_formatFrame && m_capture.streamActive()
        && m_capture.state() == State::Streaming && m_capture.content() == Content::Live;
}

bool PreviewCapture::awaitsSnapshot(int generation, int snapshot) const
{
    return generation != 0 && generation == m_streamGen && snapshot != 0
        && m_capture.pendingSnapshot() == SnapshotId(snapshot);
}

void PreviewCapture::snapshotted(int generation, int snapshot)
{
    if (awaitsSnapshot(generation, snapshot)) {
        m_cached = true;
        Q_EMIT streamChanged();
    }
    m_capture.snapshotted(Generation(generation), SnapshotId(snapshot), now());
    if (m_cached && !m_capture.hasCache())
        dropCache();
    settle();
}

void PreviewCapture::snapshotFailed(int generation, int snapshot, const QString &error)
{
    QMetaObject::invokeMethod(this, [this, generation, snapshot, error] {
        m_capture.snapshotFailed(Generation(generation), SnapshotId(snapshot), error.toStdString(), now());
        settle();
    }, Qt::QueuedConnection);
}

void PreviewCapture::failed(int generation, const QString &error)
{
    // Deferred so that the stream is not destroyed from inside its own signal.
    QMetaObject::invokeMethod(this, [this, generation, error] {
        m_capture.failed(Generation(generation), error.toStdString(), now());
        settle();
    }, Qt::QueuedConnection);
}

void PreviewCapture::retry()
{
    m_capture.retry(now());
    if (m_runtime)
        m_runtime->invalidate();
    settle();
}

void PreviewCapture::close()
{
    m_capture.close();
    if (m_runtime) {
        m_runtime->remove(this);
        m_runtime = nullptr;
    }
    settle();
}

void PreviewCapture::settle()
{
    const QString r = reason();
    const bool ready = refreshReady();
    if (m_capture.state() != m_lastState || m_capture.content() != m_lastContent || r != m_lastReason || ready != m_lastReady) {
        const bool became = ready && !m_lastReady;
        m_lastReady = ready;
        if (m_capture.state() == State::Failed && m_lastState != State::Failed && m_runtime) {
            m_runtime->invalidate();
            m_runtime->note(QStringLiteral("capture-failed"), this);
        }
        m_lastState = m_capture.state();
        m_lastContent = m_capture.content();
        m_lastReason = r;
        Q_EMIT changed();
        // An already running stream may not send another frame.
        if (became && refreshReady())
            Q_EMIT refreshFrame(m_frameWidth, m_frameHeight);
    }
    if (m_runtime)
        m_runtime->arm();
}

void PreviewCapture::swapped()
{
    const auto shown = m_capture.stats().shown;
    if (shown != m_seenShown) {
        m_seenShown = shown;
        m_presented++;
    }
}

QVariantMap PreviewCapture::report() const
{
    const CaptureStats &s = m_capture.stats();
    const Policy &p = m_capture.policy();
    QVariantMap m{
        {QStringLiteral("state"), state()},
        {QStringLiteral("content"), content()},
        {QStringLiteral("mode"), mode()},
        {QStringLiteral("reason"), reason()},
        {QStringLiteral("eligible"), eligible()},
        {QStringLiteral("fps"), p.fps},
        {QStringLiteral("period_ms"), qint64(p.period)},
        {QStringLiteral("generation"), qint64(m_capture.generation())},
        {QStringLiteral("stream"), m_capture.hasStream()},
        {QStringLiteral("stream_active"), m_capture.streamActive()},
        {QStringLiteral("refreshing"), m_refreshUntil >= 0},
        {QStringLiteral("cached"), m_capture.hasCache()},
        {QStringLiteral("captured"), qint64(s.captured)},
        {QStringLiteral("shown"), qint64(m_presented)},
        {QStringLiteral("streams"), qint64(s.streams)},
        {QStringLiteral("refreshes"), qint64(s.refreshes)},
        {QStringLiteral("stale_refreshes"), qint64(s.staleRefreshes)},
        {QStringLiteral("failures"), qint64(s.failures)},
        {QStringLiteral("discarded"), qint64(s.discarded)},
        {QStringLiteral("negotiation_ms"), qint64(s.negotiation)},
        {QStringLiteral("wakeup_ms"), qint64(s.wakeup)},
    };
    if (s.lastShown >= 0 && m_capture.content() != Content::None) {
        m[QStringLiteral("age_ms")] = qint64(now() - s.lastShown);
        m[QStringLiteral("age_kind")] = s.lastShownEstimated ? QStringLiteral("estimated") : QStringLiteral("measured");
    }
    if (!m_capture.error().empty())
        m[QStringLiteral("error")] = QString::fromStdString(m_capture.error());
    return m;
}

CaptureRuntime::CaptureRuntime(QObject *parent)
    : CaptureRuntime(QDBusConnection::sessionBus(), LockWatcher::sandboxRequested(), parent)
{
}

CaptureRuntime::CaptureRuntime(const QDBusConnection &bus, bool sandbox, QObject *parent)
    : QObject(parent)
    , m_lock(sandbox)
{
    m_clock.start();
    m_timer.setSingleShot(true);
    connect(&m_timer, &QTimer::timeout, this, &CaptureRuntime::run);
    m_diagnostics = qEnvironmentVariableIsSet("BLACKSWAN_CAPTURE_DIAG");
    m_publish.setInterval(1000);
    connect(&m_publish, &QTimer::timeout, this, &CaptureRuntime::publishRuntime);
    if (!qEnvironmentVariable("BLACKSWAN_RUN").isEmpty())
        m_publish.start();
    new LockWatcher(bus, m_lock, [this] { lockChanged(); }, this);
    note(QStringLiteral("runtime-start"));
}

CaptureRuntime::~CaptureRuntime()
{
    const auto previews = m_previews;
    for (PreviewCapture *p : previews)
        p->setRuntime(nullptr);
}

void CaptureRuntime::add(PreviewCapture *p)
{
    m_previews.append(p);
    note(QStringLiteral("preview-add"), p);
    invalidate();
}

void CaptureRuntime::remove(PreviewCapture *p)
{
    m_previews.removeAll(p);
    invalidate();
}

void CaptureRuntime::invalidate()
{
    m_dirty = true;
    m_timer.start(0);
}

void CaptureRuntime::arm()
{
    if (m_dirty)
        return;
    Millis next = m_override ? -1 : m_schedule.nextDeadline;
    bool deferred = false;
    for (PreviewCapture *p : std::as_const(m_previews)) {
        if (p->capture().deferred())
            deferred = true;
        for (Millis d : {p->capture().deadline(), p->refreshDeadline()})
            if (d >= 0 && (next < 0 || d < next))
                next = d;
    }
    if (deferred) {
        const Millis wake = now() + 40;
        if (next < 0 || wake < next)
            next = wake;
    }
    if (next < 0) {
        m_timer.stop();
        return;
    }
    const int wait = int(std::max<Millis>(0, next - now()));
    if (!m_timer.isActive() || std::abs(m_timer.remainingTime() - wait) > 1)
        m_timer.start(wait);
}

void CaptureRuntime::run()
{
    const Millis t = now();
    for (PreviewCapture *p : std::as_const(m_previews))
        p->expireRefresh(t);
    if (m_dirty || (!m_override && m_schedule.nextDeadline >= 0 && t >= m_schedule.nextDeadline))
        reschedule();
    else
        paceStarts();
    const auto previews = m_previews;
    for (PreviewCapture *p : previews) {
        p->capture().tick(t);
        p->settle();
    }
    arm();
    publishRuntime();
}

void CaptureRuntime::reschedule()
{
    m_dirty = false;
    const Millis t = now();
    if (m_override) {
        int started = 0;
        constexpr int kStarts = 3;
        for (PreviewCapture *p : std::as_const(m_previews)) {
            const bool needs = !p->capture().hasStream() && p->eligible()
                               && m_override->mode != blackswan::Mode::Suspended
                               && p->capture().state() != blackswan::State::Failed;
            p->capture().setDeferred(needs && started >= kStarts, t);
            if (needs && started < kStarts)
                started++;
            p->setGranted(true);
            p->capture().setPolicy(*m_override, t, false);
        }
        return;
    }
    std::vector<WindowState> windows;
    for (PreviewCapture *p : std::as_const(m_previews))
        if (!p->capture().window().empty())
            windows.push_back(p->observed());
    SessionState session;
    session.taskbarVisible = m_taskbarVisible;
    session.taskbarOutput = m_taskbarOutput;
    session.batterySaving = m_batterySaving;
    session.pressure = m_pressure;
    m_schedule = schedule(windows, session, m_config, m_schedule.decisions, t);
    // Defer new streams before setPolicy so a burst of overflow windows cannot
    // open every PipeWire capture at once.
    int started = 0;
    constexpr int kStarts = 3;
    for (PreviewCapture *p : std::as_const(m_previews)) {
        auto it = m_schedule.decisions.find(p->capture().window());
        if (it == m_schedule.decisions.end())
            continue;
        const bool needs = !p->capture().hasStream() && p->eligible()
                           && it->second.policy.mode != blackswan::Mode::Suspended
                           && p->capture().state() != blackswan::State::Failed;
        p->capture().setDeferred(needs && started >= kStarts, t);
        if (needs && started < kStarts)
            started++;
        p->setGranted(it->second.refresh);
        p->capture().setPolicy(it->second.policy, t, it->second.refresh);
    }
}

void CaptureRuntime::paceStarts()
{
    constexpr int kStarts = 3;
    const Millis t = now();
    int released = 0;
    for (PreviewCapture *p : std::as_const(m_previews)) {
        if (!p->capture().deferred())
            continue;
        if (p->capture().hasStream() || !p->capture().wantsStream()) {
            p->capture().setDeferred(false, t);
            continue;
        }
        if (released < kStarts) {
            p->capture().setDeferred(false, t);
            released++;
        }
    }
}

void CaptureRuntime::setTaskbarVisible(bool v)
{
    if (v == m_taskbarVisible)
        return;
    m_taskbarVisible = v;
    invalidate();
    Q_EMIT sessionChanged();
}

void CaptureRuntime::setTaskbarOutput(int v)
{
    m_taskbarOutput = v;
    invalidate();
}

void CaptureRuntime::setBatterySaving(bool v)
{
    m_batterySaving = v;
    invalidate();
}

void CaptureRuntime::setPressure(double v)
{
    m_pressure = v;
    invalidate();
}

QString CaptureRuntime::lockState() const
{
    return QString::fromLatin1(lockStateName(m_lock.state()));
}

void CaptureRuntime::lockChanged()
{
    for (PreviewCapture *p : std::as_const(m_previews))
        p->updateEligibility();
    invalidate();
    note(QStringLiteral("lock"));
    Q_EMIT sessionChanged();
}

QVariantMap CaptureRuntime::snapshot() const
{
    QVariantMap m = describe();
    m[QStringLiteral("taskbar_visible")] = m_taskbarVisible;
    m[QStringLiteral("preview_count")] = m_previews.size();
    int streams = 0;
    int failed = 0;
    QVariantList previews;
    for (PreviewCapture *p : m_previews) {
        const QVariantMap report = p->report();
        if (report.value(QStringLiteral("stream")).toBool())
            streams++;
        if (report.value(QStringLiteral("state")).toString() == QLatin1String("failed"))
            failed++;
        QVariantMap row = report;
        row[QStringLiteral("window")] = p->windowId();
        previews.append(row);
    }
    m[QStringLiteral("streams")] = streams;
    m[QStringLiteral("failed")] = failed;
    m[QStringLiteral("previews")] = previews;
    m[QStringLiteral("wall_ms")] = QDateTime::currentMSecsSinceEpoch();
    return m;
}

void CaptureRuntime::publishRuntime()
{
    const QString run = qEnvironmentVariable("BLACKSWAN_RUN");
    if (run.isEmpty())
        return;
    const Millis t = now();
    if (m_published >= 0 && t - m_published < 200)
        return;
    m_published = t;
    QDir().mkpath(run);
    QSaveFile file(run + QStringLiteral("/runtime.json"));
    if (!file.open(QIODevice::WriteOnly))
        return;
    file.write(QJsonDocument::fromVariant(snapshot()).toJson(QJsonDocument::Compact));
    file.commit();
}

void CaptureRuntime::note(const QString &event, PreviewCapture *preview)
{
    if (!m_diagnostics)
        return;
    const QString run = qEnvironmentVariable("BLACKSWAN_RUN");
    if (run.isEmpty())
        return;
    QDir().mkpath(run);
    QFile file(run + QStringLiteral("/capture-diag.jsonl"));
    if (!file.open(QIODevice::WriteOnly | QIODevice::Append))
        return;
    QJsonObject row{{QStringLiteral("wall_ms"), QDateTime::currentMSecsSinceEpoch()},
                    {QStringLiteral("t_ms"), qint64(now())},
                    {QStringLiteral("event"), event},
                    {QStringLiteral("lock"), lockState()},
                    {QStringLiteral("taskbar_visible"), m_taskbarVisible}};
    if (preview) {
        row[QStringLiteral("window")] = preview->windowId();
        row[QStringLiteral("preview")] = QJsonObject::fromVariantMap(preview->report());
    }
    file.write(QJsonDocument(row).toJson(QJsonDocument::Compact));
    file.write("\n");
}

void CaptureRuntime::setRetainStream(bool v)
{
    m_retain = v;
    for (PreviewCapture *p : std::as_const(m_previews))
        p->capture().setRetainStream(v);
}

void CaptureRuntime::setBudget(double v)
{
    m_config.budget = std::max(0.0, v);
    invalidate();
}

bool CaptureRuntime::setOverride(const QString &mode, double value)
{
    if (mode.isEmpty()) {
        m_override.reset();
        m_schedule = {};
        invalidate();
        return true;
    }
    Policy p;
    if (!makePolicy(mode, value, p))
        return false;
    p.reason = "fixed policy";
    m_override = p;
    invalidate();
    return true;
}

bool CaptureRuntime::configure(const QString &key, const QVariant &value)
{
    const std::map<QString, Policy *> policies{
        {QStringLiteral("priority"), &m_config.priority}, {QStringLiteral("recent"), &m_config.recent},
        {QStringLiteral("visible"), &m_config.visible}, {QStringLiteral("hidden"), &m_config.hidden},
        {QStringLiteral("offscreen"), &m_config.offscreen}, {QStringLiteral("fullscreen"), &m_config.fullscreen},
        {QStringLiteral("barHidden"), &m_config.barHidden},
    };
    if (auto it = policies.find(key); it != policies.end()) {
        // "limited:10", "intermittent:0.5" or "cached"
        const QStringList parts = value.toString().split(QLatin1Char(':'));
        Policy p;
        if (!makePolicy(parts.value(0), parts.value(1).toDouble(), p))
            return false;
        *it->second = p;
    } else if (key == QLatin1String("budget")) {
        m_config.budget = std::max(0.0, value.toDouble());
    } else if (key == QLatin1String("perWindowLimit")) {
        m_config.perWindowLimit = std::max(0, value.toInt());
    } else if (key == QLatin1String("recentFor")) {
        m_config.recentFor = value.toLongLong();
    } else if (key == QLatin1String("holdFor")) {
        m_config.holdFor = value.toLongLong();
    } else {
        return false;
    }
    m_schedule.decisions.clear();
    invalidate();
    return true;
}

void CaptureRuntime::swapped()
{
    for (PreviewCapture *p : std::as_const(m_previews))
        p->swapped();
}

QVariantMap CaptureRuntime::describe() const
{
    QVariantMap m{{QStringLiteral("retain_stream"), m_retain}, {QStringLiteral("lock_state"), lockState()}};
    if (m_override) {
        m[QStringLiteral("override")] = describePolicy(*m_override);
        return m;
    }
    m[QStringLiteral("budget")] = m_config.budget;
    m[QStringLiteral("per_window_limit")] = m_config.perWindowLimit;
    m[QStringLiteral("recent_for_ms")] = qint64(m_config.recentFor);
    m[QStringLiteral("hold_for_ms")] = qint64(m_config.holdFor);
    m[QStringLiteral("priority")] = describePolicy(m_config.priority);
    m[QStringLiteral("recent")] = describePolicy(m_config.recent);
    m[QStringLiteral("visible")] = describePolicy(m_config.visible);
    m[QStringLiteral("hidden")] = describePolicy(m_config.hidden);
    m[QStringLiteral("offscreen")] = describePolicy(m_config.offscreen);
    m[QStringLiteral("fullscreen")] = describePolicy(m_config.fullscreen);
    m[QStringLiteral("bar_hidden")] = describePolicy(m_config.barHidden);
    return m;
}
