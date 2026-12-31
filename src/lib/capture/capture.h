// Capture lifecycle for one preview.
//
// A Capture executes a scheduling policy for one window, subject to
// eligibility. It drives a Backend and receives events tagged with the
// generation of the stream that produced them.
#pragma once

#include "lockstate.h"
#include "scheduler.h"

#include <cstdint>
#include <string>

namespace blackswan {

using Generation = std::uint64_t;
using SnapshotId = std::uint64_t;

// Whether capture is permitted at all. Scheduling never changes this.
struct Eligibility {
    bool windowExists = true;
    bool excluded = false;
    LockState lock = LockState::Unlocked;

    bool allowed() const { return windowExists && !excluded && lock == LockState::Unlocked; }
    const char *denial() const;
};

// Resuming is a retained stream that was reactivated and has not yet delivered
// the frame KWin sends on resume.
enum class State { Idle, Requesting, Negotiating, Streaming, Resuming, Paused, Cached, Failed, Closed };
const char *stateName(State state);

// What the preview currently displays.
enum class Content { None, Live, Intermittent, Cached, Stale };
const char *contentName(Content content);

class Backend
{
public:
    virtual ~Backend() = default;
    // Create a capture stream. The backend answers with negotiated(), frame() or failed().
    virtual void open(Generation g, const std::string &window, int fps) = 0;
    virtual void close(Generation g) = 0;
    virtual void setActive(Generation g, bool active) = 0;
    virtual void setRate(Generation g, int fps) = 0;
    // Store the stream's current frame as the cached image and answer with
    // snapshotted() or snapshotFailed() for the same request.
    virtual void snapshot(Generation g, SnapshotId s) = 0;
    virtual void dropCache() = 0;
};

struct CaptureConfig {
    int attempts = 4;
    Millis retryDelay = 250;
    Millis requestTimeout = 1600; // covers four 250 ms screencast lookups
    Millis negotiationTimeout = 3000;
    Millis resumeTimeout = 3000;  // longest wait for a resumed stream to confirm
    Millis refreshTimeout = 400;  // longest wait for a new frame during an intermittent refresh
    Millis snapshotTimeout = 500;
    bool retainStream = true;     // pause instead of destroying an inactive stream
};

struct CaptureStats {
    std::uint64_t captured = 0;
    std::uint64_t shown = 0;
    std::uint64_t streams = 0;
    std::uint64_t refreshes = 0;
    std::uint64_t staleRefreshes = 0;
    std::uint64_t failures = 0;
    std::uint64_t discarded = 0; // events from obsolete streams
    Millis negotiation = -1;
    Millis wakeup = -1;
    Millis lastShown = -1;
    bool lastShownEstimated = false; // lastShown is the frame current when a snapshot was requested
};

class Capture
{
public:
    Capture(Backend &backend, const CaptureConfig &config = {});

    // Bind this capture to a window. A different identity discards everything held.
    void bind(const std::string &window, Millis now);
    void setEligibility(const Eligibility &e, Millis now);
    void setPolicy(const Policy &p, Millis now);
    void retry(Millis now);
    void close();

    void negotiated(Generation g, Millis now);
    void frame(Generation g, Millis now);
    void snapshotted(Generation g, SnapshotId s, Millis now);
    void snapshotFailed(Generation g, SnapshotId s, const std::string &error, Millis now);
    // The snapshot request still awaited, or 0.
    SnapshotId pendingSnapshot() const { return m_refresh == Refresh::Saving ? m_snapshot : 0; }
    void failed(Generation g, const std::string &error, Millis now);

    // Advance time-based transitions.
    void tick(Millis now);
    Millis deadline() const;

    const std::string &window() const { return m_window; }
    State state() const { return m_state; }
    Content content() const { return m_content; }
    const Policy &policy() const { return m_policy; }
    const Eligibility &eligibility() const { return m_eligibility; }
    const CaptureStats &stats() const { return m_stats; }
    const std::string &error() const { return m_error; }
    Generation generation() const { return m_generation; }
    bool hasStream() const { return m_stream; }
    bool hasCache() const { return m_cache; }
    bool streamActive() const { return m_stream && m_active; }
    int attempts() const { return m_attempt; }
    void setRetainStream(bool retain) { m_config.retainStream = retain; }
    void setPreviewVisible(bool visible, Millis now);
    void setDeferred(bool deferred, Millis now);
    bool deferred() const { return m_deferred; }
    bool wantsStream() const;
    // Apply a policy. When a bounded refresh ends, the frame it leaves is
    // stored without renegotiating the stream rate first.
    void setPolicy(const Policy &p, Millis now, bool refreshing);

private:
    enum class Refresh { None, Waiting, Saving };

    bool current(Generation g);
    bool currentSnapshot(Generation g, SnapshotId s);
    void succeed();
    void resume(Millis now);
    void apply(Millis now);
    void openStream(Millis now);
    void closeStream();
    void release();
    void dropAll();
    void wake(Millis now);
    void save(Millis now, bool fresh);
    void finishSave(Millis now);
    void fail(const std::string &error, Millis now);
    int rate() const;
    bool continuous() const { return m_policy.mode == Mode::Live || m_policy.mode == Mode::Limited; }

    Backend &m_backend;
    CaptureConfig m_config;
    std::string m_window;
    Eligibility m_eligibility;
    Policy m_policy;
    State m_state = State::Idle;
    Content m_content = Content::None;
    CaptureStats m_stats;
    std::string m_error;

    Generation m_generation = 0;
    bool m_stream = false;
    bool m_active = false;
    bool m_cache = false;
    bool m_haveFrame = false; // the current stream has delivered a frame
    bool m_succeeded = false; // the current stream has completed what its policy needed
    int m_rate = 0;
    int m_attempt = 0;
    Millis m_opened = 0;
    Millis m_timeout = -1;
    Millis m_retryAt = -1;
    Millis m_nextRefresh = -1;

    Refresh m_refresh = Refresh::None;
    bool m_refreshing = false;
    bool m_previewVisible = true;
    bool m_deferred = false;
    bool m_storeAsIs = false;
    int m_refreshFrames = 0;
    Millis m_refreshStart = 0;
    bool m_savingFresh = false;
    Millis m_frameAt = -1;
    SnapshotId m_snapshot = 0;
    Millis m_snapshotFrameAt = -1; // frame current when the snapshot was requested
};

} // namespace blackswan
