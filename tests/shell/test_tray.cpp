// Checks isolated tray providers without touching host audio, network or power.
#include "faketray.h"

#include <QTest>

class TestTray : public QObject
{
    Q_OBJECT

private Q_SLOTS:
    void fakeAudioChangesStayLocal()
    {
        FakeAudio audio;
        QVERIFY(audio.available());
        audio.setVolume(0.25);
        audio.setMuted(true);
        audio.setDevice(QStringLiteral("fake-headphones"));
        QCOMPARE(audio.volume(), 0.25);
        QVERIFY(audio.muted());
        QCOMPARE(audio.deviceId(), QStringLiteral("fake-headphones"));
        audio.setAvailable(false);
        QVERIFY(!audio.available());
        audio.restart();
        QVERIFY(audio.available());
        QCOMPARE(audio.deviceId(), QStringLiteral("fake-output"));
    }

    void fakeNetworkAndPowerReportMissingProviders()
    {
        FakeNetwork network;
        network.setAvailable(false);
        QVERIFY(!network.available());
        QVERIFY(!network.connected());
        network.restart();
        QVERIFY(network.connected());
        network.setState(false, QStringLiteral("ethernet"), QStringLiteral("Wired"), -1);
        QVERIFY(!network.connected());
        QCOMPARE(network.kind(), QStringLiteral("ethernet"));

        FakePower power;
        power.setState(false, false, -1, -1);
        QVERIFY(!power.present());
        QVERIFY(!power.low());
        power.setState(true, false, 9, 600);
        QVERIFY(power.low());
        power.setAvailable(false);
        QVERIFY(!power.available());
        QVERIFY(!power.present());
    }

    void fakeTrayCapsVisibleItems()
    {
        FakeStatusNotifier tray;
        for (int i = 0; i < 6; ++i)
            tray.addItem(QStringLiteral("item-%1").arg(i), QStringLiteral("Item"), QStringLiteral("Active"));
        tray.addItem(QStringLiteral("passive"), QStringLiteral("Hidden"), QStringLiteral("Passive"));
        QCOMPARE(tray.items().size(), 6);
        QCOMPARE(tray.overflowCount(), 2);
        tray.activate(QStringLiteral("item-1"));
        QCOMPARE(tray.lastAction(), QStringLiteral("activate:item-1"));
        tray.removeItem(QStringLiteral("item-0"));
        QCOMPARE(tray.items().size(), 5);
        tray.restart();
        QCOMPARE(tray.items().size(), 0);
    }
};

QTEST_GUILESS_MAIN(TestTray)
#include "test_tray.moc"
