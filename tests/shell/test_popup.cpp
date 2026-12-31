#include "popupplacement.h"

#include <QTest>

class TestPopup : public QObject
{
    Q_OBJECT

private Q_SLOTS:
    void opensUpwardFromTheTaskbar()
    {
        PopupPlacement place;
        const QVariantMap r = place.place(100, 680, 160, 240, 1280, 720, 8, true, false);
        QCOMPARE(r.value(QStringLiteral("x")).toDouble(), 100.0);
        QCOMPARE(r.value(QStringLiteral("y")).toDouble(), 436.0);
        QVERIFY(r.value(QStringLiteral("y")).toDouble() + r.value(QStringLiteral("height")).toDouble() <= 676);
        QVERIFY(!r.value(QStringLiteral("scroll")).toBool());
    }

    void shiftsAwayFromTheRightEdge()
    {
        PopupPlacement place;
        const QVariantMap r = place.place(1200, 680, 160, 240, 1280, 720, 8, true, false);
        QCOMPARE(r.value(QStringLiteral("x")).toDouble(), 1040.0);
        QVERIFY(r.value(QStringLiteral("x")).toDouble() + 160 <= 1272);
    }

    void shiftsAwayFromTheLeftEdge()
    {
        PopupPlacement place;
        const QVariantMap r = place.place(4, 680, 160, 240, 1280, 720, 8, true, false);
        QCOMPARE(r.value(QStringLiteral("x")).toDouble(), 8.0);
    }

    void opensDownwardNearTheTop()
    {
        PopupPlacement place;
        const QVariantMap r = place.place(40, 12, 160, 200, 1280, 720, 8, false, false);
        QCOMPARE(r.value(QStringLiteral("y")).toDouble(), 16.0);
    }

    void constrainsAndRequestsScrollWhenTooTall()
    {
        PopupPlacement place;
        const QVariantMap r = place.place(40, 560, 180, 800, 1024, 600, 8, true, false);
        QCOMPARE(r.value(QStringLiteral("height")).toDouble(), 584.0);
        QCOMPARE(r.value(QStringLiteral("y")).toDouble(), 8.0);
        QVERIFY(r.value(QStringLiteral("scroll")).toBool());
    }

    void containKeepsARectangleOnTheOutput()
    {
        PopupPlacement place;
        const QVariantMap r = place.contain(980, 560, 196, 220, 1024, 600, 8);
        QVERIFY(r.value(QStringLiteral("x")).toDouble() >= 8);
        QVERIFY(r.value(QStringLiteral("y")).toDouble() >= 8);
        QVERIFY(r.value(QStringLiteral("x")).toDouble() + r.value(QStringLiteral("width")).toDouble() <= 1016);
        QVERIFY(r.value(QStringLiteral("y")).toDouble() + r.value(QStringLiteral("height")).toDouble() <= 592);
    }

    void rtlPrefersOpeningLeftFromTheAnchor()
    {
        PopupPlacement place;
        const QVariantMap r = place.place(400, 680, 160, 200, 1280, 720, 8, true, true);
        QCOMPARE(r.value(QStringLiteral("x")).toDouble(), 240.0);
    }
};

QTEST_MAIN(TestPopup)
#include "test_popup.moc"
