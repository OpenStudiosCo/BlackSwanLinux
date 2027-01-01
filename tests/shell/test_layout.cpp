#include "taskbarlayout.h"

#include <QTest>

class TestLayout : public QObject
{
    Q_OBJECT

private Q_SLOTS:
    void unknownLayoutFallsBack()
    {
        QCOMPARE(TaskbarLayout::normalize(QStringLiteral("stacked")), QStringLiteral("stacked"));
        QVERIFY(TaskbarLayout::normalize(QStringLiteral("coverflow")).isEmpty());
        QCOMPARE(TaskbarLayout::normalizeStyle(QStringLiteral("perspective")), QStringLiteral("perspective"));
        QVERIFY(TaskbarLayout::normalizeStyle(QStringLiteral("coverflow")).isEmpty());
    }

    void flatKeepsIndependentCells()
    {
        TaskbarLayout layout;
        const QVariantList placed = layout.place(QStringLiteral("flat"), {120, 80, 100}, 4, 800, -1);
        QCOMPARE(placed.size(), 3);
        QCOMPARE(placed[0].toMap().value(QStringLiteral("x")).toDouble(), 0.0);
        QCOMPARE(placed[1].toMap().value(QStringLiteral("x")).toDouble(), 124.0);
        QCOMPARE(placed[2].toMap().value(QStringLiteral("x")).toDouble(), 208.0);
        QCOMPARE(placed[1].toMap().value(QStringLiteral("yaw")).toDouble(), 0.0);
        QCOMPARE(placed[1].toMap().value(QStringLiteral("pitch")).toDouble(), 0.0);
    }

    void stackedOverlapsAndRaisesFocus()
    {
        TaskbarLayout layout;
        const QVariantList placed = layout.place(QStringLiteral("stacked"), {120, 120, 120, 120}, 4, 800, 1);
        QCOMPARE(placed.size(), 4);
        QVERIFY(placed[1].toMap().value(QStringLiteral("x")).toDouble()
                < placed[0].toMap().value(QStringLiteral("x")).toDouble() + 120);
        QVERIFY(placed[1].toMap().value(QStringLiteral("raised")).toBool());
        QVERIFY(placed[1].toMap().value(QStringLiteral("z")).toDouble()
                > placed[0].toMap().value(QStringLiteral("z")).toDouble());
        QVERIFY(placed[2].toMap().value(QStringLiteral("x")).toDouble()
                > placed[1].toMap().value(QStringLiteral("x")).toDouble() + 36);
    }

    void isometricUsesSharedOrientation()
    {
        TaskbarLayout layout;
        const QVariantList placed = layout.placeCards(QStringLiteral("angled"), QStringLiteral("isometric"),
                                                      {100, 100, 100}, {72, 72, 72}, 4, 800, 1, -1);
        QCOMPARE(placed.size(), 3);
        QCOMPARE(placed[0].toMap().value(QStringLiteral("yaw")).toDouble(),
                 placed[2].toMap().value(QStringLiteral("yaw")).toDouble());
        QVERIFY(placed[0].toMap().value(QStringLiteral("yaw")).toDouble() < 0);
        QVERIFY(placed[0].toMap().value(QStringLiteral("pitch")).toDouble() > 0);
        QVERIFY(placed[0].toMap().value(QStringLiteral("projectedWidth")).toDouble() > 0);
        QVERIFY(placed[0].toMap().value(QStringLiteral("projectedWidth")).toDouble()
                < placed[0].toMap().value(QStringLiteral("cardWidth")).toDouble() + 72);
    }

    void perspectiveTurnsTowardFocus()
    {
        TaskbarLayout layout;
        const QVariantList placed = layout.placeCards(QStringLiteral("angled"), QStringLiteral("perspective"),
                                                      {100, 100, 100}, {72, 72, 72}, 4, 800, 1, -1);
        QVERIFY(placed[0].toMap().value(QStringLiteral("yaw")).toDouble() < 0);
        QVERIFY(placed[2].toMap().value(QStringLiteral("yaw")).toDouble() > 0);
        QVERIFY(qAbs(placed[1].toMap().value(QStringLiteral("yaw")).toDouble())
                < qAbs(placed[0].toMap().value(QStringLiteral("yaw")).toDouble()));
        QVERIFY(qAbs(placed[0].toMap().value(QStringLiteral("yaw")).toDouble()) <= 50.0);
    }

    void projectedBoundsKeepAspectAndContainment()
    {
        const QRectF bounds = TaskbarLayout::projectBounds(160, 90, -38, 12, 0, false, 520);
        QVERIFY(bounds.width() > 1);
        QVERIFY(bounds.height() > 1);
        QVERIFY(bounds.width() < 160 + 90);
        const QRectF invalid = TaskbarLayout::projectBounds(0, 0, 90, 90, 0, true, 10);
        QVERIFY(invalid.width() >= 1);
        QVERIFY(invalid.height() >= 1);
    }

    void hitTestingPrefersRaisedOverlap()
    {
        TaskbarLayout layout;
        const QVariantList placed = layout.placeCards(QStringLiteral("angled"), QStringLiteral("isometric"),
                                                      {120, 120, 120}, {80, 80, 80}, 4, 800, 1, -1);
        const QVariantMap first = placed[0].toMap();
        const QVariantMap second = placed[1].toMap();
        const qreal overlapX = qMax(first.value(QStringLiteral("hitX")).toDouble(),
                                    second.value(QStringLiteral("hitX")).toDouble()) + 4;
        const int hit = layout.hitCard(placed, overlapX, 10);
        QVERIFY(hit == 0 || hit == 1);
        if (first.value(QStringLiteral("hitX")).toDouble() + first.value(QStringLiteral("hitWidth")).toDouble()
            > second.value(QStringLiteral("hitX")).toDouble())
            QCOMPARE(hit, 1);
        QCOMPARE(layout.hitCard(placed, second.value(QStringLiteral("hitX")).toDouble()
                                        + second.value(QStringLiteral("hitWidth")).toDouble() / 2, 8), 1);
        QCOMPARE(layout.hitCard(placed, -20, -20), -1);
    }

    void invalidModePlacesAsFlat()
    {
        TaskbarLayout layout;
        const QVariantList placed = layout.place(QStringLiteral("unknown"), {90, 90}, 4, 400, -1);
        QCOMPARE(placed[1].toMap().value(QStringLiteral("x")).toDouble(), 94.0);
    }
};

QTEST_MAIN(TestLayout)
#include "test_layout.moc"
