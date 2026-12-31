#include "capture.h"

#include <algorithm>

namespace blackswan {

const char *Eligibility::denial() const
{
    if (!windowExists)
        return "window closed";
    if (excluded)
        return "excluded from capture";
    if (lock == LockState::Locked)
        return "session locked";
    if (lock == LockState::Unknown)
        return "lock state unknown";
    return "";
}

const char *stateName(State state)
{
    switch (state) {
    case State::Idle: return "idle";
    case State::Requesting: return "requesting";
    case State::Negotiating: return "negotiating";
    case State::Streaming: return "streaming";
    case State::Resuming: return "resuming";
    case State::Paused: return "paused";
    case State::Cached: return "cached";
    case State::Failed: return "failed";
    case State::Closed: return "closed";
    }
    return "unknown";
}

const char *contentName(Content content)
{
    switch (content) {
    case Content::None: return "none";
    case Content::Live: return "live";
    case Content::Intermittent: return "intermittent";
    case Content::Cached: return "cached";
    case Content::Stale: return "stale";
    }
    return "unknown";
}

Capture::Capture(Backend &backend, const CaptureConfig &config)
    : m_backend(backend)
    , m_config(config)
{
}

bool Capture::current(Generation g)
{
    if (m_stream && g == m_generation)
        return true;
    m_stats.discarded++;
    return false;
}

bool Capture::currentSnapshot(Generation g, SnapshotId s)
{
    if (!current(g))
        return false;
    if (s != 0 && s == pendingSnapshot())
        return true;
    m_stats.discarded++;
    return false;
}

void Capture::succeed()
{
    m_succeeded = true;
    m_attempt = 0;
    m_error.clear();
}

int Capture::rate() const
{
    // Intermittent refreshes use the full rate so that the wait for a new frame is short.
    return continuous() ? m_policy.fps : 0;
}

void Capture::bind(const std::string &window, Millis now)
{
    if (m_state == State::Closed || window == m_window)
        return;
    dropAll();
    m_window = window;
    m_attempt = 0;
    m_error.clear();
    m_stats.lastShown = -1;
    m_state = State::Idle;
    apply(now);
}

void Capture::setEligibility(const Eligibility &e, Millis now)
{
    if (m_state == State::Closed)
        return;
    const bool was = m_eligibility.allowed();
    m_eligibility = e;
    if (!e.allowed()) {
        dropAll();
        m_state = State::Idle;
        m_attempt = 0;
        m_error.clear();
    } else if (!was) {
        apply(now);
    }
}

void Capture::setPolicy(const Policy &p, Millis now, bool refreshing)
{
    if (m_state == State::Closed)
        return;
    m_storeAsIs = m_refreshing && !refreshing;
    m_refreshing = refreshing;
    setPolicy(p, now);
    m_storeAsIs = false;
}

void Capture::setPolicy(const Policy &p, Millis now)
{
    if (m_state == State::Closed)
        return;
    const bool changed = !p.sameAction(m_policy);
    const Mode before = m_policy.mode;
    m_policy = p;
    if (!changed)
        return;
    m_stats.wakeup = -1;
    if (before != p.mode) {
        m_refresh = Refresh::None;
        m_nextRefresh = -1;
        if (m_state == State::Streaming || m_state == State::Paused || m_state == State::Cached)
            m_timeout = -1;
    }
    apply(now);
}

void Capture::retry(Millis now)
{
    if (m_state != State::Failed)
        return;
    m_attempt = 0;
    m_error.clear();
    m_state = State::Idle;
    apply(now);
}

void Capture::close()
{
    dropAll();
    m_eligibility.windowExists = false;
    m_state = State::Closed;
}

void Capture::openStream(Millis now)
{
    m_generation++;
    m_stream = true;
    m_active = true;
    m_haveFrame = false;
    m_succeeded = false;
    m_rate = rate();
    m_attempt++;
    m_opened = now;
    m_state = State::Requesting;
    m_timeout = now + m_config.requestTimeout;
    m_stats.streams++;
    m_backend.open(m_generation, m_window, m_rate);
}

void Capture::closeStream()
{
    if (!m_stream)
        return;
    const Generation g = m_generation;
    m_stream = false;
    m_active = false;
    m_haveFrame = false;
    m_generation++; // anything still in flight from g is now obsolete
    m_timeout = -1;
    m_backend.close(g);
}

void Capture::release()
{
    m_timeout = -1;
    // Off-screen overflow cells can number in the dozens. Keeping every paused
    // stream holds GPU buffers and has produced EGL_BAD_ALLOC under overflow.
    if (m_stream && m_config.retainStream && m_haveFrame && m_previewVisible) {
        if (m_active) {
            m_active = false;
            m_backend.setActive(m_generation, false);
        }
        m_state = State::Paused;
    } else {
        closeStream();
        m_state = m_cache ? State::Cached : State::Idle;
    }
}

void Capture::dropAll()
{
    closeStream();
    if (m_cache) {
        m_cache = false;
        m_backend.dropCache();
    }
    m_content = Content::None;
    m_refresh = Refresh::None;
    m_timeout = m_retryAt = m_nextRefresh = -1;
}

void Capture::apply(Millis now)
{
    if (m_state == State::Closed)
        return;
    if (m_state == State::Failed) {
        // Suspension still releases content, but only retry() or a new window
        // leaves the failed state.
        if (m_policy.mode == Mode::Suspended)
            dropAll();
        return;
    }
    if (m_window.empty() || !m_eligibility.allowed())
        return;
    if (m_policy.mode == Mode::Suspended) {
        dropAll();
        m_state = State::Idle;
        m_attempt = 0;
        return;
    }
    if (m_retryAt >= 0)
        return;
    if (m_deferred && !m_stream)
        return;

    if (continuous()) {
        if (!m_stream) {
            openStream(now);
            return;
        }
        if (m_rate != rate()) {
            m_rate = rate();
            m_backend.setRate(m_generation, m_rate);
        }
        if (!m_active) {
            resume(now);
        } else if (m_state == State::Streaming && m_content != Content::Live) {
            succeed();
            m_content = Content::Live;
            if (m_cache) {
                m_cache = false;
                m_backend.dropCache();
            }
        }
        return;
    }

    // Cached or intermittent.
    if (m_refresh != Refresh::None)
        return;
    if (m_policy.mode == Mode::Cached && m_cache) {
        m_content = Content::Cached;
        // Visible cached previews keep a paused stream. Off-screen cells
        // destroy it, including when the policy stays cached while scrolling.
        if (!m_stream && m_previewVisible && m_config.retainStream) {
            if (m_deferred)
                return;
            wake(now);
            return;
        }
        release();
        return;
    }
    if (m_policy.mode == Mode::Intermittent && m_cache && m_nextRefresh > now) {
        if (m_content != Content::Stale)
            m_content = Content::Intermittent;
        release();
        return;
    }
    wake(now);
}

void Capture::resume(Millis now)
{
    m_active = true;
    m_refreshStart = now;
    m_state = State::Resuming;
    m_timeout = now + m_config.resumeTimeout;
    m_backend.setActive(m_generation, true);
}

void Capture::wake(Millis now)
{
    m_refresh = Refresh::Waiting;
    m_refreshFrames = 0;
    m_refreshStart = now;
    m_nextRefresh = -1;
    if (!m_stream) {
        openStream(now);
        return;
    }
    // Renegotiating a running stream can invalidate the frame being stored.
    if (m_rate != rate() && !(m_storeAsIs && m_active && m_state == State::Streaming)) {
        m_rate = rate();
        m_backend.setRate(m_generation, m_rate);
    }
    if (!m_active) {
        resume(now);
    } else if (m_state == State::Streaming) {
        // Already streaming: the frame on screen is current.
        save(now, true);
    }
    // A stream that is still starting or resuming continues from its next frame.
}

void Capture::save(Millis now, bool fresh)
{
    m_refresh = Refresh::Saving;
    m_savingFresh = fresh;
    m_snapshot++;
    m_snapshotFrameAt = m_frameAt;
    m_timeout = now + m_config.snapshotTimeout;
    m_backend.snapshot(m_generation, m_snapshot);
}

void Capture::finishSave(Millis now)
{
    m_refresh = Refresh::None;
    m_cache = true;
    succeed();
    // The backend may store a frame that arrived after the request, so the
    // frame current at request time is an estimate.
    m_stats.lastShown = m_snapshotFrameAt;
    m_stats.lastShownEstimated = true;
    if (m_policy.mode == Mode::Intermittent) {
        if (m_savingFresh) {
            m_stats.refreshes++;
            m_stats.shown++;
            m_stats.wakeup = now - m_refreshStart;
            m_content = Content::Intermittent;
        } else {
            m_stats.staleRefreshes++;
            m_content = Content::Stale;
        }
        m_nextRefresh = std::max(now, m_refreshStart + m_policy.period);
    } else {
        m_stats.shown++;
        m_content = Content::Cached;
    }
    release();
}

void Capture::negotiated(Generation g, Millis now)
{
    if (!current(g) || m_state != State::Requesting)
        return;
    m_state = State::Negotiating;
    m_timeout = now + m_config.negotiationTimeout;
}

void Capture::frame(Generation g, Millis now)
{
    if (!current(g) || !m_active)
        return;
    m_stats.captured++;
    m_frameAt = now;
    if (!m_haveFrame) {
        m_haveFrame = true;
        m_stats.negotiation = now - m_opened;
        m_state = State::Streaming;
        m_timeout = m_refresh == Refresh::Waiting ? now + m_config.refreshTimeout : -1;
    } else if (m_state == State::Resuming) {
        m_state = State::Streaming;
        m_timeout = m_refresh == Refresh::Waiting ? now + m_config.refreshTimeout : -1;
        if (continuous())
            m_stats.wakeup = now - m_refreshStart;
    }
    if (continuous()) {
        if (!m_succeeded)
            succeed();
        if (m_content != Content::Live) {
            m_content = Content::Live;
            if (m_cache) {
                m_cache = false;
                m_backend.dropCache();
            }
        }
        m_stats.shown++;
        m_stats.lastShown = now;
        m_stats.lastShownEstimated = false;
        return;
    }
    if (m_refresh != Refresh::Waiting)
        return;
    m_refreshFrames++;
    if (m_policy.mode == Mode::Cached) {
        save(now, true);
        return;
    }
    // KWin resends the current contents when a stream starts or resumes, so
    // only a later frame is taken as new.
    if (m_refreshFrames >= 2)
        save(now, true);
}

void Capture::snapshotted(Generation g, SnapshotId s, Millis now)
{
    if (!currentSnapshot(g, s))
        return;
    finishSave(now);
}

void Capture::snapshotFailed(Generation g, SnapshotId s, const std::string &error, Millis now)
{
    if (!currentSnapshot(g, s))
        return;
    fail(error, now);
}

void Capture::failed(Generation g, const std::string &error, Millis now)
{
    if (!current(g))
        return;
    fail(error, now);
}

void Capture::fail(const std::string &error, Millis now)
{
    const bool wasHealthy = m_succeeded;
    closeStream();
    m_succeeded = false;
    m_refresh = Refresh::None;
    m_nextRefresh = -1;
    m_error = error;
    // Failures are counted until a stream completes what its policy needs.
    if (wasHealthy)
        m_attempt = 1;
    if (m_content == Content::Live)
        m_content = Content::None;
    if (m_attempt >= m_config.attempts) {
        m_stats.failures++;
        m_state = State::Failed;
        if (m_cache)
            m_content = Content::Stale;
        return;
    }
    m_state = m_cache ? State::Cached : State::Idle;
    m_retryAt = now + m_config.retryDelay * m_attempt;
}

void Capture::tick(Millis now)
{
    if (m_state == State::Closed || m_state == State::Failed)
        return;
    if (m_retryAt >= 0 && now >= m_retryAt) {
        m_retryAt = -1;
        apply(now);
        return;
    }
    if (m_timeout >= 0 && now >= m_timeout) {
        m_timeout = -1;
        if (m_state == State::Requesting) {
            fail("no capture stream was offered", now);
        } else if (m_state == State::Negotiating) {
            fail("capture stream delivered no frame", now);
        } else if (m_state == State::Resuming) {
            fail("resumed capture stream delivered no frame", now);
        } else if (m_refresh == Refresh::Waiting) {
            if (!m_cache && m_haveFrame) {
                // Nothing is shown yet, so the resent frame is kept and labelled stale.
                save(now, false);
            } else {
                // The stream answered, so the source is taken to be unchanged.
                succeed();
                m_refresh = Refresh::None;
                m_stats.staleRefreshes++;
                m_content = Content::Stale;
                m_nextRefresh = std::max(now, m_refreshStart + m_policy.period);
                release();
            }
        } else if (m_refresh == Refresh::Saving) {
            fail("could not store a cached frame", now);
        }
        return;
    }
    if (m_nextRefresh >= 0 && now >= m_nextRefresh && m_policy.mode == Mode::Intermittent && m_refresh == Refresh::None)
        wake(now);
}

void Capture::setPreviewVisible(bool visible, Millis now)
{
    if (m_previewVisible == visible)
        return;
    m_previewVisible = visible;
    apply(now);
}

void Capture::setDeferred(bool deferred, Millis now)
{
    if (m_deferred == deferred)
        return;
    m_deferred = deferred;
    if (!m_deferred)
        apply(now);
}

bool Capture::wantsStream() const
{
    if (m_state == State::Closed || m_state == State::Failed || m_stream)
        return false;
    if (m_window.empty() || !m_eligibility.allowed() || m_policy.mode == Mode::Suspended)
        return false;
    // An off-screen cached preview keeps its image and does not reopen a stream.
    if (m_policy.mode == Mode::Cached && m_cache && !m_previewVisible)
        return false;
    return true;
}

Millis Capture::deadline() const
{
    if (m_state == State::Closed || m_state == State::Failed)
        return -1;
    Millis d = -1;
    for (Millis t : {m_timeout, m_retryAt, m_nextRefresh})
        if (t >= 0 && (d < 0 || t < d))
            d = t;
    return d;
}

} // namespace blackswan
