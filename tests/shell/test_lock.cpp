// Tests for session lock tracking. The D-Bus cases run on a private bus.
#include "lockwatcher.h"
#include "runtime.h"

#include <QDBusConnection>
#include <QDBusMessage>
#include <QDBusVirtualObject>
#include <QFile>
#include <QProcess>
#include <QTemporaryDir>
#include <QTest>

using namespace blackswan;

namespace {

const QString Service = QStringLiteral("org.freedesktop.ScreenSaver");
const QString Path = QStringLiteral("/ScreenSaver");

// Start a private bus that cannot activate any service.
QString startBus(QProcess &daemon, QTemporaryDir &dir)
{
    QFile config(dir.filePath(QStringLiteral("bus.conf")));
    if (!config.open(QIODevice::WriteOnly))
        return {};
    config.write(QStringLiteral("<busconfig><type>session</type><listen>unix:path=%1</listen>"
                                "<policy context=\"default\"><allow send_destination=\"*\" eavesdrop=\"true\"/>"
                                "<allow eavesdrop=\"true\"/><allow own=\"*\"/></policy></busconfig>")
                     .arg(dir.filePath(QStringLiteral("bus")))
                     .toUtf8());
    config.close();
    daemon.start(QStringLiteral("dbus-daemon"), {QStringLiteral("--nofork"), QStringLiteral("--print-address"),
                                                 QStringLiteral("--config-file=") + config.fileName()});
    if (!daemon.waitForReadyRead(5000))
        return {};
    return QString::fromUtf8(daemon.readLine()).trimmed();
}

class FakeLocker : public QDBusVirtualObject
{
public:
    explicit FakeLocker(const QString &address)
        : m_name(QStringLiteral("locker%1").arg(++s_count))
        , m_bus(QDBusConnection::connectToBus(address, m_name))
    {
    }
    ~FakeLocker() override
    {
        stop();
        QDBusConnection::disconnectFromBus(m_name);
    }

    bool active = false;
    bool fail = false;
    bool hold = false;
    QList<QDBusMessage> held;

    void start()
    {
        QVERIFY(m_bus.registerVirtualObject(Path, this));
        QVERIFY(m_bus.registerService(Service));
    }
    void claim() { QVERIFY(m_bus.registerService(Service)); }
    void publish() { QVERIFY(m_bus.registerVirtualObject(Path, this)); }
    void stop()
    {
        m_bus.unregisterService(Service);
        m_bus.unregisterObject(Path);
    }
    void set(bool value)
    {
        active = value;
        QDBusMessage s = QDBusMessage::createSignal(Path, Service, QStringLiteral("ActiveChanged"));
        s << value;
        m_bus.send(s);
    }
    void answer(bool value)
    {
        m_bus.send(held.takeFirst().createReply(value));
    }

    QString introspect(const QString &) const override { return {}; }
    bool handleMessage(const QDBusMessage &m, const QDBusConnection &c) override
    {
        if (m.member() != QLatin1String("GetActive"))
            return false;
        if (fail)
            c.send(m.createErrorReply(QDBusError::Failed, QStringLiteral("unavailable")));
        else if (hold) {
            m.setDelayedReply(true);
            held.append(m);
        }
        else
            c.send(m.createReply(active));
        return true;
    }

private:
    static inline int s_count = 0;
    QString m_name;
    QDBusConnection m_bus;
};

} // namespace

class TestLock : public QObject
{
    Q_OBJECT

    QTemporaryDir m_dir;
    QProcess m_daemon;
    QString m_address;
    QDBusConnection m_bus{QString()};

private Q_SLOTS:
    void initTestCase()
    {
        m_address = startBus(m_daemon, m_dir);
        QVERIFY(!m_address.isEmpty());
        m_bus = QDBusConnection::connectToBus(m_address, QStringLiteral("client"));
        QVERIFY(m_bus.isConnected());
    }

    void cleanupTestCase()
    {
        QDBusConnection::disconnectFromBus(QStringLiteral("client"));
        m_daemon.kill();
        m_daemon.waitForFinished();
    }

    void trackerIgnoresObsoleteAnswers()
    {
        LockTracker t;
        QCOMPARE(t.state(), LockState::Unknown);
        auto first = t.serviceAppeared();
        t.notified(true);
        t.answered(first, false);
        QCOMPARE(t.state(), LockState::Locked);
        t.queryFailed(first);
        QCOMPARE(t.state(), LockState::Locked);

        auto second = t.serviceAppeared();
        QCOMPARE(t.state(), LockState::Unknown);
        t.serviceGone();
        t.answered(second, false);
        t.notified(false);
        QCOMPARE(t.state(), LockState::Unknown);

        auto third = t.serviceAppeared();
        t.queryFailed(third);
        QCOMPARE(t.state(), LockState::Unknown);
        t.notified(false);
        QCOMPARE(t.state(), LockState::Unlocked);
        t.busLost();
        QCOMPARE(t.state(), LockState::Unknown);
    }

    void sandboxFallbackOnlyWhenAbsent()
    {
        LockTracker t(true);
        QCOMPARE(t.state(), LockState::Unknown);
        t.serviceGone();
        QCOMPARE(t.state(), LockState::Unlocked);
        auto token = t.serviceAppeared();
        QCOMPARE(t.state(), LockState::Unknown);
        t.queryFailed(token);
        QCOMPARE(t.state(), LockState::Unknown);
        t.notified(true);
        QCOMPARE(t.state(), LockState::Locked);
        t.busLost();
        QCOMPARE(t.state(), LockState::Unknown);
    }

    void sandboxFlagNeedsSandbox()
    {
        const QByteArray home = qgetenv("HOME");
        qputenv("BLACKSWAN_SANDBOX_LOCK", "absent");
        qputenv("HOME", "/home/someone");
        const bool requested = LockWatcher::sandboxRequested();
        qputenv("HOME", home);
        qunsetenv("BLACKSWAN_SANDBOX_LOCK");
        QVERIFY(!requested);
    }

    void noBusStaysUnknown()
    {
        CaptureRuntime r(QDBusConnection(QStringLiteral("none")), false);
        PreviewCapture p;
        p.setRuntime(&r);
        p.setWindowId(QStringLiteral("a"));
        QCOMPARE(r.lock(), LockState::Unknown);
        QVERIFY(!p.eligible());
        QCOMPARE(p.generation(), 0);
    }

    void serviceLifecycle()
    {
        CaptureRuntime r(m_bus, false);
        PreviewCapture p;
        p.setRuntime(&r);
        p.setWindowId(QStringLiteral("a"));
        QVERIFY(r.setOverride(QStringLiteral("live")));
        QTest::qWait(100);
        QCOMPARE(r.lock(), LockState::Unknown);
        QCOMPARE(p.generation(), 0);

        FakeLocker locker(m_address);
        locker.start();
        QTRY_COMPARE(r.lock(), LockState::Unlocked);
        QTRY_VERIFY(p.generation() != 0);

        locker.set(true);
        QTRY_COMPARE(r.lock(), LockState::Locked);
        QCOMPARE(p.generation(), 0);
        locker.set(false);
        QTRY_COMPARE(r.lock(), LockState::Unlocked);
        QTRY_VERIFY(p.generation() != 0);

        locker.stop();
        QTRY_COMPARE(r.lock(), LockState::Unknown);
        QCOMPARE(p.generation(), 0);

        locker.active = true;
        locker.start();
        QTRY_COMPARE(r.lock(), LockState::Locked);
        QCOMPARE(p.generation(), 0);
    }

    void serviceClaimedBeforeObjectIsRegistered()
    {
        CaptureRuntime r(m_bus, false);
        FakeLocker locker(m_address);
        locker.claim();
        QTest::qWait(50);
        QCOMPARE(r.lock(), LockState::Unknown);
        locker.publish();
        QTRY_COMPARE(r.lock(), LockState::Unlocked);
    }

    void failedQueryStaysUnknown()
    {
        FakeLocker locker(m_address);
        locker.fail = true;
        locker.start();
        CaptureRuntime r(m_bus, false);
        QTest::qWait(150);
        QCOMPARE(r.lock(), LockState::Unknown);
        locker.set(false);
        QTRY_COMPARE(r.lock(), LockState::Unlocked);
    }

    void delayedAnswerDoesNotOverrideNotification()
    {
        FakeLocker locker(m_address);
        locker.hold = true;
        locker.start();
        CaptureRuntime r(m_bus, false);
        QTRY_COMPARE(locker.held.size(), 1);
        QCOMPARE(r.lock(), LockState::Unknown);
        locker.set(true);
        QTRY_COMPARE(r.lock(), LockState::Locked);
        locker.answer(false);
        QTest::qWait(100);
        QCOMPARE(r.lock(), LockState::Locked);
    }

    void answerFromPreviousServiceIsIgnored()
    {
        FakeLocker old(m_address);
        old.hold = true;
        old.start();
        CaptureRuntime r(m_bus, false);
        QTRY_COMPARE(old.held.size(), 1);
        old.stop();
        FakeLocker next(m_address);
        next.hold = true;
        next.start();
        QTRY_COMPARE(next.held.size(), 1);
        old.answer(false);
        old.set(false);
        QTest::qWait(100);
        QCOMPARE(r.lock(), LockState::Unknown);
        next.answer(true);
        QTRY_COMPARE(r.lock(), LockState::Locked);
    }

    void restartWhileLocked()
    {
        FakeLocker locker(m_address);
        locker.active = true;
        locker.start();
        for (int i = 0; i < 2; ++i) {
            CaptureRuntime r(m_bus, false);
            PreviewCapture p;
            p.setRuntime(&r);
            p.setWindowId(QStringLiteral("a"));
            QVERIFY(r.setOverride(QStringLiteral("live")));
            QTRY_COMPARE(r.lock(), LockState::Locked);
            QTest::qWait(50);
            QCOMPARE(p.generation(), 0);
        }
    }

    void lostBusBecomesUnknown()
    {
        QTemporaryDir dir;
        QProcess daemon;
        const QString address = startBus(daemon, dir);
        QVERIFY(!address.isEmpty());
        QDBusConnection bus = QDBusConnection::connectToBus(address, QStringLiteral("lost"));
        CaptureRuntime r(bus, true);
        QTRY_COMPARE(r.lock(), LockState::Unlocked);
        daemon.kill();
        daemon.waitForFinished();
        QTRY_COMPARE(r.lock(), LockState::Unknown);
        QDBusConnection::disconnectFromBus(QStringLiteral("lost"));
    }

    void refreshWaitsForCurrentFormat()
    {
        CaptureRuntime r(m_bus, true);
        QTRY_COMPARE(r.lock(), LockState::Unlocked);
        PreviewCapture p;
        p.setRuntime(&r);
        p.setWindowId(QStringLiteral("a"));
        QTRY_VERIFY(p.generation() != 0);
        const int g = p.generation();
        p.negotiated(g);
        p.formatChanged(g);
        p.frame(g, 800, 500);
        QCOMPARE(p.streamFps(), 10);
        QList<int> widths;
        connect(&p, &PreviewCapture::refreshFrame, this, [&](int w, int) { widths << w; });
        p.setRefresh(true);
        QTRY_COMPARE(p.streamFps(), 15);
        p.frame(g, 800, 500);
        QVERIFY(!p.refreshReady());
        p.formatChanged(g);
        QVERIFY(!p.refreshReady());
        p.frame(g, 800, 500);
        QVERIFY(p.refreshReady());
        p.frame(g, 480, 300);
        QCOMPARE(widths, (QList<int>{800, 480}));
        p.setRefresh(false);
        QTRY_COMPARE(p.reason(), QStringLiteral("visible"));
        QVERIFY(!p.refreshReady());
    }

    void sandboxWithoutService()
    {
        CaptureRuntime r(m_bus, true);
        QTRY_COMPARE(r.lock(), LockState::Unlocked);
        FakeLocker locker(m_address);
        locker.active = true;
        locker.start();
        QTRY_COMPARE(r.lock(), LockState::Locked);
    }
};

QTEST_GUILESS_MAIN(TestLock)
#include "test_lock.moc"
