// Unit tests for capture lifecycle and preview scheduling with a fake backend
// and an explicit clock.
#include "capture.h"

#include <QTest>

using namespace blackswan;

namespace {

struct Fake : Backend {
    std::vector<std::string> log;
    Generation open_g = 0;
    std::string window;
    bool active = false;
    bool cache = false;
    int fps = 0;
    int snapshots = 0;

    void open(Generation g, const std::string &w, int f) override
    {
        open_g = g;
        window = w;
        active = true;
        fps = f;
        log.push_back("open");
    }
    void close(Generation g) override
    {
        if (g == open_g)
            open_g = 0;
        active = false;
        log.push_back("close");
    }
    void setActive(Generation, bool a) override { active = a; }
    void setRate(Generation, int f) override { fps = f; }
    SnapshotId snap = 0;
    void snapshot(Generation, SnapshotId s) override
    {
        snap = s;
        snapshots++;
        cache = true;
    }
    void dropCache() override { cache = false; }
};

Policy live() { return {Mode::Live, 0, 0, "test"}; }
Policy cached() { return {Mode::Cached, 0, 0, "test"}; }
Policy intermittent(Millis p = 1000) { return {Mode::Intermittent, 0, p, "test"}; }

void stream(Capture &c, Fake &f, Millis t)
{
    c.negotiated(f.open_g, t);
    c.frame(f.open_g, t + 10);
}

// Deliver frames on every new stream until capture fails. Returns the final time.
Millis failSnapshots(Capture &c, Fake &f, bool immediate, Millis t = 0)
{
    for (int i = 0; i < 20 && c.state() != State::Failed; ++i) {
        if (c.state() == State::Requesting) {
            stream(c, f, t);
            if (c.pendingSnapshot() == 0)
                c.frame(f.open_g, t + 20);
            if (immediate)
                c.snapshotFailed(f.open_g, f.snap, "no image", t + 30);
        }
        if (c.deadline() < 0)
            break;
        t = c.deadline();
        c.tick(t);
    }
    return t;
}

void cache(Capture &c, Fake &f, Millis t)
{
    c.setPolicy(cached(), t);
    stream(c, f, t);
    c.snapshotted(f.open_g, f.snap, t + 20);
}

WindowState win(const std::string &id)
{
    WindowState w;
    w.id = id;
    return w;
}

} // namespace

class TestCapture : public QObject
{
    Q_OBJECT
private Q_SLOTS:
    void lifecycle()
    {
        Fake f;
        Capture c(f);
        c.bind("a", 0);
        QCOMPARE(c.state(), State::Idle);
        c.setPolicy(live(), 0);
        QCOMPARE(c.state(), State::Requesting);
        c.negotiated(f.open_g, 5);
        QCOMPARE(c.state(), State::Negotiating);
        c.frame(f.open_g, 20);
        QCOMPARE(c.state(), State::Streaming);
        QCOMPARE(c.content(), Content::Live);
        QCOMPARE(c.stats().negotiation, Millis(20));
        c.setPolicy({Mode::Limited, 10, 0, "test"}, 30);
        QCOMPARE(f.fps, 10);
        QCOMPARE(c.stats().streams, std::uint64_t(1));
        c.setPolicy({Mode::Suspended, 0, 0, "test"}, 40);
        QCOMPARE(c.state(), State::Idle);
        QCOMPARE(f.open_g, Generation(0));
    }

    void deferredStartDoesNotOpen()
    {
        Fake f;
        Capture c(f);
        c.bind("a", 0);
        c.setDeferred(true, 0);
        c.setPolicy(live(), 0);
        QCOMPARE(f.open_g, Generation(0));
        QCOMPARE(c.state(), State::Idle);
        QVERIFY(c.wantsStream());
        c.setDeferred(false, 10);
        QVERIFY(f.open_g != 0);
        QCOMPARE(c.state(), State::Requesting);
    }

    void eligibilityOverridesPolicy()
    {
        Fake f;
        Capture c(f);
        c.bind("a", 0);
        Eligibility e;
        e.excluded = true;
        c.setEligibility(e, 0);
        c.setPolicy(live(), 0);
        QCOMPARE(f.open_g, Generation(0));
        c.setEligibility({}, 10);
        QVERIFY(f.open_g != 0);
        stream(c, f, 10);
        Eligibility locked;
        locked.lock = LockState::Locked;
        c.setEligibility(locked, 30);
        QCOMPARE(f.open_g, Generation(0));
        QCOMPARE(c.content(), Content::None);
    }

    void exclusionWhileStreaming()
    {
        Fake f;
        Capture c(f);
        c.bind("a", 0);
        c.setPolicy(live(), 0);
        stream(c, f, 0);
        const Generation g = f.open_g;
        Eligibility e;
        e.excluded = true;
        c.setEligibility(e, 20);
        c.frame(g, 25);
        QCOMPARE(c.stats().captured, std::uint64_t(1));
        QCOMPARE(c.stats().discarded, std::uint64_t(1));
        c.setPolicy({Mode::Limited, 5, 0, "x"}, 30);
        QCOMPARE(f.open_g, Generation(0));
    }

    void exclusionWhileCached()
    {
        Fake f;
        Capture c(f);
        c.bind("a", 0);
        c.setPolicy(cached(), 0);
        stream(c, f, 0);
        c.snapshotted(f.open_g, f.snap, 20);
        QCOMPARE(c.content(), Content::Cached);
        QVERIFY(f.cache);
        Eligibility e;
        e.excluded = true;
        c.setEligibility(e, 30);
        QVERIFY(!f.cache);
        QVERIFY(!c.hasCache());
        QCOMPARE(c.content(), Content::None);
        QCOMPARE(f.open_g, Generation(0));
    }

    void identityReplacement()
    {
        Fake f;
        Capture c(f);
        c.bind("a", 0);
        c.setPolicy(live(), 0);
        stream(c, f, 0);
        const Generation old = f.open_g;
        c.bind("b", 20);
        QCOMPARE(f.window, std::string("b"));
        QVERIFY(f.open_g != old);
        QCOMPARE(c.content(), Content::None);
        c.frame(old, 25);
        QCOMPARE(c.state(), State::Requesting);
        stream(c, f, 30);
        c.setPolicy(cached(), 50);
        c.snapshotted(f.open_g, f.snap, 60);
        QVERIFY(f.cache);
        c.bind("c", 70);
        QVERIFY(!f.cache);
        QCOMPARE(c.content(), Content::None);
    }

    void closedWithPendingOperations()
    {
        Fake f;
        Capture c(f);
        c.bind("a", 0);
        c.setPolicy(intermittent(), 0);
        const Generation g = f.open_g;
        c.close();
        QCOMPARE(c.state(), State::Closed);
        QCOMPARE(c.deadline(), Millis(-1));
        c.negotiated(g, 10);
        c.frame(g, 20);
        c.failed(g, "late", 30);
        c.tick(5000);
        c.setPolicy(live(), 5000);
        QCOMPARE(c.state(), State::Closed);
        QCOMPARE(f.open_g, Generation(0));
    }

    void failureAndRecovery()
    {
        Fake f;
        CaptureConfig cfg;
        Capture c(f, cfg);
        c.bind("a", 0);
        c.setPolicy(live(), 0);
        Millis t = 0;
        for (int i = 0; i < 20 && c.state() != State::Failed; ++i) {
            t = c.deadline();
            QVERIFY(t >= 0);
            c.tick(t);
        }
        QCOMPARE(c.state(), State::Failed);
        QCOMPARE(c.stats().streams, std::uint64_t(cfg.attempts));
        QCOMPARE(c.stats().failures, std::uint64_t(1));
        QCOMPARE(c.deadline(), Millis(-1));
        c.retry(t);
        stream(c, f, t);
        QCOMPARE(c.state(), State::Streaming);
        c.failed(f.open_g, "lost", t + 100);
        QCOMPARE(c.state(), State::Idle);
        c.tick(c.deadline());
        QCOMPARE(c.state(), State::Requesting);
    }

    void snapshotFailuresAreBounded_data()
    {
        QTest::addColumn<bool>("immediate");
        QTest::addColumn<bool>("periodic");
        QTest::newRow("timeout cached") << false << false;
        QTest::newRow("immediate cached") << true << false;
        QTest::newRow("timeout intermittent") << false << true;
        QTest::newRow("immediate intermittent") << true << true;
    }

    void snapshotFailuresAreBounded()
    {
        QFETCH(bool, immediate);
        QFETCH(bool, periodic);
        Fake f;
        CaptureConfig cfg;
        Capture c(f, cfg);
        c.bind("a", 0);
        c.setPolicy(periodic ? intermittent() : cached(), 0);
        const Millis t = failSnapshots(c, f, immediate);
        QCOMPARE(c.state(), State::Failed);
        QCOMPARE(c.stats().streams, std::uint64_t(cfg.attempts));
        QCOMPARE(f.snapshots, cfg.attempts);
        QCOMPARE(c.stats().failures, std::uint64_t(1));
        QCOMPARE(c.deadline(), Millis(-1));
        c.tick(t + 60000);
        QCOMPARE(c.state(), State::Failed);
        QCOMPARE(c.stats().streams, std::uint64_t(cfg.attempts));
    }

    void snapshotFailureAfterLiveFrames()
    {
        Fake f;
        CaptureConfig cfg;
        Capture c(f, cfg);
        c.bind("a", 0);
        c.setPolicy(live(), 0);
        stream(c, f, 0);
        c.frame(f.open_g, 20);
        c.setPolicy(cached(), 30);
        c.failed(f.open_g, "snapshot lost", 40);
        QCOMPARE(c.attempts(), 1);
        c.tick(c.deadline());
        failSnapshots(c, f, true, 1000);
        QCOMPARE(c.state(), State::Failed);
        QCOMPARE(c.stats().streams, std::uint64_t(cfg.attempts));
    }

    void recoveryAfterSnapshotExhaustion()
    {
        Fake f;
        Capture c(f);
        c.bind("a", 0);
        c.setPolicy(cached(), 0);
        Millis t = failSnapshots(c, f, true);
        QCOMPARE(c.state(), State::Failed);
        c.retry(t);
        stream(c, f, t);
        c.snapshotted(f.open_g, f.snap, t + 20);
        QCOMPARE(c.state(), State::Paused);
        QCOMPARE(c.content(), Content::Cached);
        QCOMPARE(c.attempts(), 0);
    }

    void suspendingFailedCaptureReleasesContent()
    {
        Fake f;
        CaptureConfig cfg;
        Capture c(f, cfg);
        c.bind("a", 0);
        cache(c, f, 0);
        QCOMPARE(c.content(), Content::Cached);

        c.setPolicy(intermittent(), 100);
        c.frame(f.open_g, 110);
        c.frame(f.open_g, 120);
        c.snapshotFailed(f.open_g, f.snap, "no image", 130);
        Millis t = failSnapshots(c, f, true, 130);
        QCOMPARE(c.state(), State::Failed);
        QVERIFY(c.hasCache());
        QCOMPARE(c.content(), Content::Stale);
        const auto streams = c.stats().streams;
        const auto error = c.error();

        c.setPolicy({Mode::Suspended, 0, 0, "test"}, t);
        QVERIFY(!c.hasStream());
        QVERIFY(!c.hasCache());
        QVERIFY(!f.cache);
        QCOMPARE(c.content(), Content::None);
        QCOMPARE(c.state(), State::Failed);
        QCOMPARE(c.attempts(), cfg.attempts);
        QCOMPARE(c.error(), error);

        c.setPolicy(live(), t + 10);
        c.tick(t + 60000);
        QCOMPARE(c.state(), State::Failed);
        QCOMPARE(c.stats().streams, streams);
        QCOMPARE(c.deadline(), Millis(-1));

        c.retry(t + 60000);
        stream(c, f, t + 60000);
        QCOMPARE(c.state(), State::Streaming);
        QCOMPARE(c.content(), Content::Live);
        QCOMPARE(c.attempts(), 0);
    }

    void successfulSnapshotResetsAttempts()
    {
        Fake f;
        CaptureConfig cfg;
        Capture c(f, cfg);
        c.bind("a", 0);
        c.setPolicy(intermittent(), 0);
        Millis t = 0;
        for (int i = 1; i < cfg.attempts; ++i) {
            stream(c, f, t);
            c.frame(f.open_g, t + 20);
            QCOMPARE(c.attempts(), i);
            c.snapshotFailed(f.open_g, f.snap, "no image", t + 30);
            t = c.deadline();
            c.tick(t);
        }
        stream(c, f, t);
        c.frame(f.open_g, t + 20);
        QCOMPARE(c.attempts(), cfg.attempts);
        c.snapshotted(f.open_g, f.snap, t + 30);
        QCOMPARE(c.attempts(), 0);
        QVERIFY(c.error().empty());
        t = c.deadline();
        c.tick(t);
        c.frame(f.open_g, t + 10);
        c.frame(f.open_g, t + 20);
        c.snapshotFailed(f.open_g, f.snap, "no image", t + 30);
        QCOMPARE(c.state(), State::Cached);
        QCOMPARE(c.attempts(), 1);
    }

    void unknownLockDeniesCapture()
    {
        Fake f;
        Capture c(f);
        c.bind("a", 0);
        Eligibility e;
        e.lock = LockState::Unknown;
        c.setEligibility(e, 0);
        c.setPolicy(live(), 0);
        QCOMPARE(f.open_g, Generation(0));
        QCOMPARE(QByteArray(c.eligibility().denial()), QByteArray("lock state unknown"));
    }

    void lockDuringSnapshotAndIntermittent()
    {
        for (bool pending : {true, false}) {
            Fake f;
            Capture c(f);
            c.bind("a", 0);
            c.setPolicy(intermittent(), 0);
            stream(c, f, 0);
            c.frame(f.open_g, 20);
            c.snapshotted(f.open_g, f.snap, 30);
            c.tick(1000);
            c.frame(f.open_g, 1010);
            if (pending)
                c.frame(f.open_g, 1020);
            const Generation g = f.open_g;
            const SnapshotId s = f.snap;
            Eligibility e;
            e.lock = LockState::Locked;
            c.setEligibility(e, 1030);
            c.snapshotted(g, s, 1040);
            c.frame(g, 1050);
            QVERIFY(!f.cache);
            QVERIFY(!c.hasCache());
            QCOMPARE(c.content(), Content::None);
            QCOMPARE(c.deadline(), Millis(-1));
            QCOMPARE(f.open_g, Generation(0));
        }
    }

    void resumeAwaitsConfirmation()
    {
        Fake f;
        Capture c(f);
        c.bind("a", 0);
        cache(c, f, 0);
        QCOMPARE(c.state(), State::Paused);
        QCOMPARE(c.deadline(), Millis(-1));
        c.setPolicy(live(), 100);
        QCOMPARE(c.state(), State::Resuming);
        QCOMPARE(c.content(), Content::Cached);
        QCOMPARE(c.deadline(), Millis(100 + CaptureConfig{}.resumeTimeout));
        c.setPolicy({Mode::Limited, 10, 0, "test"}, 200);
        QCOMPARE(c.state(), State::Resuming);
        QCOMPARE(c.content(), Content::Cached);
        QCOMPARE(c.deadline(), Millis(100 + CaptureConfig{}.resumeTimeout));
        c.frame(f.open_g, 300);
        QCOMPARE(c.state(), State::Streaming);
        QCOMPARE(c.content(), Content::Live);
        QCOMPARE(c.stats().wakeup, Millis(200));
        QVERIFY(!f.cache);
    }

    void unchangedSourceIsLeftAlone()
    {
        Fake f;
        Capture c(f);
        c.bind("a", 0);
        cache(c, f, 0);
        c.setPolicy(live(), 100);
        c.frame(f.open_g, 110);
        QCOMPARE(c.deadline(), Millis(-1));
        c.tick(60000);
        QCOMPARE(c.state(), State::Streaming);
        QCOMPARE(c.content(), Content::Live);
        QCOMPARE(c.stats().streams, std::uint64_t(1));
    }

    void stalledResumeIsRecreated()
    {
        Fake f;
        CaptureConfig cfg;
        Capture c(f, cfg);
        c.bind("a", 0);
        cache(c, f, 0);
        const Generation old = f.open_g;
        c.setPolicy(live(), 100);
        Millis t = c.deadline();
        c.tick(t);
        QCOMPARE(c.state(), State::Cached);
        QCOMPARE(c.content(), Content::Cached);
        QCOMPARE(f.open_g, Generation(0));
        c.frame(old, t + 1);
        QCOMPARE(c.content(), Content::Cached);
        t = c.deadline();
        c.tick(t);
        stream(c, f, t);
        QCOMPARE(c.content(), Content::Live);
        QCOMPARE(c.stats().streams, std::uint64_t(2));
        QCOMPARE(c.attempts(), 0);
    }

    void stalledResumeExhaustsRetries()
    {
        Fake f;
        CaptureConfig cfg;
        Capture c(f, cfg);
        c.bind("a", 0);
        cache(c, f, 0);
        c.setPolicy(live(), 100);
        for (int i = 0; i < 20 && c.deadline() >= 0; ++i)
            c.tick(c.deadline());
        QCOMPARE(c.state(), State::Failed);
        QCOMPARE(c.content(), Content::Stale);
        QCOMPARE(c.stats().streams, std::uint64_t(cfg.attempts));
    }

    void resumeAbandonedOrRedirected()
    {
        Fake f;
        Capture c(f);
        c.bind("a", 0);
        cache(c, f, 0);
        c.setPolicy(live(), 100);
        c.setPolicy(cached(), 110);
        QCOMPARE(c.state(), State::Paused);
        QCOMPARE(c.deadline(), Millis(-1));
        c.setPolicy(live(), 120);
        c.setPolicy(intermittent(), 130);
        QCOMPARE(c.state(), State::Resuming);
        QCOMPARE(f.snapshots, 1);
        c.frame(f.open_g, 140);
        QCOMPARE(c.state(), State::Streaming);
        QCOMPARE(f.snapshots, 1);
        c.frame(f.open_g, 150);
        QCOMPARE(f.snapshots, 2);
    }

    void intermittentResumeWithoutAnswerFails()
    {
        Fake f;
        Capture c(f);
        c.bind("a", 0);
        c.setPolicy(intermittent(), 0);
        stream(c, f, 0);
        c.frame(f.open_g, 20);
        c.snapshotted(f.open_g, f.snap, 30);
        c.tick(1000);
        QCOMPARE(c.state(), State::Resuming);
        c.tick(c.deadline());
        QCOMPARE(c.state(), State::Cached);
        QCOMPARE(c.attempts(), 1);
        QCOMPARE(c.stats().staleRefreshes, std::uint64_t(0));
    }

    void snapshotKeepsRequestedFrameTime()
    {
        Fake f;
        Capture c(f);
        c.bind("a", 0);
        c.setPolicy(cached(), 0);
        c.negotiated(f.open_g, 5);
        c.frame(f.open_g, 10);
        c.frame(f.open_g, 20);
        c.snapshotted(f.open_g, f.snap, 30);
        QCOMPARE(c.stats().lastShown, Millis(10));
        QVERIFY(c.stats().lastShownEstimated);
        c.setPolicy(live(), 40);
        c.frame(f.open_g, 50);
        QCOMPARE(c.stats().lastShown, Millis(50));
        QVERIFY(!c.stats().lastShownEstimated);
    }

    void lateSnapshotCannotAnswerNewerRequest()
    {
        Fake f;
        Capture c(f);
        c.bind("a", 0);
        c.setPolicy(live(), 0);
        stream(c, f, 0);
        const Generation g = f.open_g;
        c.setPolicy(cached(), 20);
        const SnapshotId first = f.snap;
        c.setPolicy(live(), 30);
        c.snapshotted(g, first, 35);
        QVERIFY(!c.hasCache());
        c.setPolicy(cached(), 40);
        const SnapshotId second = f.snap;
        QCOMPARE(f.open_g, g);
        QVERIFY(second != first);
        c.snapshotted(g, first, 50);
        c.snapshotFailed(g, first, "late", 55);
        QCOMPARE(c.pendingSnapshot(), second);
        QVERIFY(!c.hasCache());
        QCOMPARE(f.open_g, g);
        c.snapshotted(g, second, 60);
        QVERIFY(c.hasCache());
        QCOMPARE(c.pendingSnapshot(), SnapshotId(0));
    }

    void intermittentWaitsForNewFrame()
    {
        Fake f;
        Capture c(f);
        c.bind("a", 0);
        c.setPolicy(intermittent(1000), 0);
        stream(c, f, 0);
        QCOMPARE(f.snapshots, 0);
        c.frame(f.open_g, 30);
        QCOMPARE(f.snapshots, 1);
        c.snapshotted(f.open_g, f.snap, 40);
        QCOMPARE(c.state(), State::Paused);
        QCOMPARE(c.content(), Content::Intermittent);
        QVERIFY(!f.active);
        QCOMPARE(c.stats().wakeup, Millis(40));
        QCOMPARE(c.deadline(), Millis(1000));
        c.tick(1000);
        QVERIFY(f.active);
        c.frame(f.open_g, 1010);
        c.tick(c.deadline());
        QCOMPARE(c.content(), Content::Stale);
        QCOMPARE(f.snapshots, 1);
        QCOMPARE(c.stats().staleRefreshes, std::uint64_t(1));
        QCOMPARE(c.stats().shown, std::uint64_t(1));
        QCOMPARE(c.stats().lastShown, Millis(30));
    }

    void staticWindowGetsStaleInitialFrame()
    {
        Fake f;
        Capture c(f);
        c.bind("a", 0);
        c.setPolicy(intermittent(1000), 0);
        stream(c, f, 0);
        c.tick(c.deadline());
        c.snapshotted(f.open_g, f.snap, 500);
        QCOMPARE(c.content(), Content::Stale);
        QCOMPARE(c.stats().shown, std::uint64_t(0));
    }

    void destroyInsteadOfPause()
    {
        Fake f;
        CaptureConfig cfg;
        cfg.retainStream = false;
        Capture c(f, cfg);
        c.bind("a", 0);
        c.setPolicy(cached(), 0);
        stream(c, f, 0);
        c.snapshotted(f.open_g, f.snap, 20);
        QCOMPARE(c.state(), State::Cached);
        QCOMPARE(f.open_g, Generation(0));
    }

    void offscreenCachedDestroysRetainedStream()
    {
        Fake f;
        Capture c(f);
        c.bind("a", 0);
        cache(c, f, 0);
        QCOMPARE(c.state(), State::Paused);
        QVERIFY(c.hasStream());
        c.setPreviewVisible(false, 40);
        QVERIFY(!c.hasStream());
        QCOMPARE(c.state(), State::Cached);
        QVERIFY(c.hasCache());
        QVERIFY(!c.wantsStream());
        c.setPreviewVisible(true, 50);
        QVERIFY(c.hasStream());
        QCOMPARE(c.state(), State::Requesting);
        stream(c, f, 50);
        c.snapshotted(f.open_g, f.snap, 70);
        QCOMPARE(c.state(), State::Paused);
        QVERIFY(c.hasStream());
        QVERIFY(f.active == false);
    }

    void repeatedSuspendResume()
    {
        Fake f;
        Capture c(f);
        c.bind("a", 0);
        for (int i = 0; i < 50; ++i) {
            c.setPolicy(live(), i * 100);
            stream(c, f, i * 100);
            QCOMPARE(c.content(), Content::Live);
            c.setPolicy(cached(), i * 100 + 20);
            c.snapshotted(f.open_g, f.snap, i * 100 + 30);
            QCOMPARE(c.state(), State::Paused);
            c.setPolicy({Mode::Suspended, 0, 0, ""}, i * 100 + 40);
            QCOMPARE(c.state(), State::Idle);
            QVERIFY(!f.cache);
        }
        QCOMPARE(c.stats().streams, std::uint64_t(50));
    }

    void schedulerTransitions()
    {
        SchedulerConfig cfg;
        WindowState w = win("a");
        w.focused = true;
        auto s = schedule({w}, {}, cfg, {}, 0);
        QCOMPARE(s.decisions["a"].policy.mode, Mode::Limited);
        QCOMPARE(s.decisions["a"].policy.fps, cfg.perWindowLimit);
        w.focused = false;
        w.lastActivity = 2000;
        s = schedule({w}, {}, cfg, s.decisions, 2000);
        QCOMPARE(s.decisions["a"].policy.fps, 15);
        QCOMPARE(s.nextDeadline, Millis(7000));
        s = schedule({w}, {}, cfg, s.decisions, 7000);
        QCOMPARE(s.decisions["a"].policy.fps, 10);
        w.minimized = true;
        s = schedule({w}, {}, cfg, s.decisions, 9000);
        QCOMPARE(s.decisions["a"].policy.mode, Mode::Intermittent);
        w.hovered = true;
        s = schedule({w}, {}, cfg, s.decisions, 9100);
        QCOMPARE(s.decisions["a"].policy.fps, cfg.perWindowLimit);
        w.hovered = false;
        w.previewVisible = false;
        s = schedule({w}, {}, cfg, s.decisions, 9110);
        QCOMPARE(s.decisions["a"].policy.mode, Mode::Cached);
        w.previewVisible = true;
        s = schedule({w}, {}, cfg, s.decisions, 9120);
        QCOMPARE(s.decisions["a"].policy.mode, Mode::Intermittent);
        w.available = false;
        s = schedule({w}, {}, cfg, s.decisions, 12100);
        QCOMPARE(s.decisions["a"].policy.mode, Mode::Suspended);
    }

    void schedulerHoldsAgainstOscillation()
    {
        SchedulerConfig cfg;
        WindowState w = win("a");
        auto s = schedule({w}, {}, cfg, {}, 0);
        w.minimized = true;
        auto held = schedule({w}, {}, cfg, s.decisions, 100);
        QCOMPARE(held.decisions["a"].policy.mode, Mode::Limited);
        QCOMPARE(held.nextDeadline, cfg.holdFor);
        auto later = schedule({w}, {}, cfg, held.decisions, cfg.holdFor);
        QCOMPARE(later.decisions["a"].policy.mode, Mode::Intermittent);
    }

    void refreshIsReleasedAtOnce()
    {
        SchedulerConfig cfg;
        WindowState w = win("a");
        w.minimized = true;
        auto s = schedule({w}, {}, cfg, {}, 0);
        w.refresh = true;
        s = schedule({w}, {}, cfg, s.decisions, 10);
        QCOMPARE(s.decisions["a"].policy.mode, Mode::Limited);
        QCOMPARE(s.decisions["a"].policy.reason, std::string("refresh"));
        w.refresh = false;
        s = schedule({w}, {}, cfg, s.decisions, 20);
        QCOMPARE(s.decisions["a"].policy.mode, Mode::Intermittent);
        QCOMPARE(s.nextDeadline, Millis(-1));

        w.refresh = true;
        w.eligible = false;
        QCOMPARE(schedule({w}, {}, cfg, {}, 0).decisions["a"].policy.mode, Mode::Suspended);
        w.eligible = true;
        w.available = false;
        QCOMPARE(schedule({w}, {}, cfg, {}, 0).decisions["a"].policy.mode, Mode::Suspended);
        w.available = true;
        WindowState full = win("b");
        full.fullscreen = true;
        QCOMPARE(schedule({w, full}, {}, cfg, {}, 0).decisions["a"].policy.mode, Mode::Suspended);
        cfg.budget = 10;
        s = schedule({w}, {}, cfg, {}, 0);
        QVERIFY(s.allocated <= 10);
    }

    void runningRefreshKeepsItsRate()
    {
        SchedulerConfig cfg;
        std::vector<WindowState> ws;
        for (int i = 0; i < 12; ++i) {
            ws.push_back(win(std::to_string(i)));
            ws.back().minimized = true;
        }
        ws[0].refresh = true;
        auto s = schedule(ws, {}, cfg, {}, 0);
        const int fps = s.decisions["0"].policy.fps;
        QCOMPARE(fps, 15);
        for (auto &w : ws)
            w.refresh = true;
        s = schedule(ws, {}, cfg, s.decisions, 10);
        QCOMPARE(s.decisions["0"].policy.fps, fps);
        QVERIFY(s.allocated <= cfg.budget + 1e-6);
    }

    void refreshIsStoredWithoutRenegotiating()
    {
        Fake f;
        Capture c(f);
        c.bind("a", 0);
        c.setPolicy({Mode::Limited, 15, 0, "refresh"}, 0, true);
        stream(c, f, 0);
        c.setPolicy(intermittent(), 50, false);
        QCOMPARE(f.snapshots, 1);
        QCOMPARE(f.fps, 15);
        c.snapshotted(f.open_g, f.snap, 60);
        QCOMPARE(c.content(), Content::Intermittent);
        c.tick(c.deadline());
        QCOMPARE(f.fps, 0);
    }

    void fullscreenAndTaskbar()
    {
        SchedulerConfig cfg;
        WindowState a = win("a"), b = win("b");
        auto s = schedule({a, b}, {}, cfg, {}, 0);
        a.fullscreen = true;
        s = schedule({a, b}, {}, cfg, s.decisions, 10);
        QCOMPARE(s.decisions["b"].policy.mode, Mode::Suspended);
        a.fullscreen = false;
        s = schedule({a, b}, {}, cfg, s.decisions, 20);
        QCOMPARE(s.decisions["b"].policy.mode, Mode::Limited);
        SessionState hidden;
        hidden.taskbarVisible = false;
        s = schedule({a, b}, hidden, cfg, s.decisions, 30);
        QCOMPARE(s.decisions["a"].policy.mode, Mode::Suspended);
        s = schedule({a, b}, {}, cfg, s.decisions, 40);
        QCOMPARE(s.decisions["a"].policy.mode, Mode::Limited);
        // A fullscreen window on another output only suspends that output's windows.
        a.fullscreen = true;
        a.output = 1;
        s = schedule({a, b}, {}, cfg, s.decisions, 50);
        QCOMPARE(s.decisions["a"].policy.mode, Mode::Suspended);
        QCOMPARE(s.decisions["b"].policy.mode, Mode::Limited);
    }

    void boundedBudget()
    {
        SchedulerConfig cfg;
        cfg.budget = 60;
        std::vector<WindowState> ws;
        for (int i = 0; i < 20; ++i) {
            WindowState w = win(std::to_string(i));
            w.minimized = i % 3 == 0;
            ws.push_back(w);
        }
        ws[7].hovered = true;
        auto s = schedule(ws, {}, cfg, {}, 0);
        QVERIFY(s.allocated <= 60);
        QCOMPARE(s.decisions["7"].policy.fps, 30);
        SessionState saving;
        saving.batterySaving = true;
        saving.pressure = 1.0;
        auto t = schedule(ws, saving, cfg, s.decisions, 10);
        QCOMPARE(t.budget, 15.0);
        QVERIFY(t.allocated <= 15.0);
        cfg.budget = 0;
        auto none = schedule(ws, {}, cfg, {}, 0);
        QCOMPARE(none.allocated, 0.0);
    }

    void budgetIsSharedWithinPriority()
    {
        SchedulerConfig cfg;
        std::vector<WindowState> ws;
        for (int i = 0; i < 20; ++i) {
            WindowState w = win(std::to_string(i));
            w.focused = i == 0;
            w.minimized = i > 11;
            ws.push_back(w);
        }
        auto s = schedule(ws, {}, cfg, {}, 0);
        QVERIFY(s.allocated <= cfg.budget);
        for (int i = 1; i <= 11; ++i)
            QCOMPARE(s.decisions[std::to_string(i)].policy.fps, 5);
        for (int i = 12; i < 20; ++i)
            QCOMPARE(s.decisions[std::to_string(i)].policy.mode, Mode::Intermittent);
    }

    void ineligibleWindowsUseNoBudget()
    {
        WindowState w = win("a");
        w.eligible = false;
        w.hovered = true;
        auto s = schedule({w}, {}, {}, {}, 0);
        QCOMPARE(s.decisions["a"].policy.mode, Mode::Suspended);
        QCOMPARE(s.allocated, 0.0);
    }
};

QTEST_APPLESS_MAIN(TestCapture)
#include "test_capture.moc"
