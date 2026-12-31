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

    void angledUsesRestrainedYaw()
    {
        TaskbarLayout layout;
        const QVariantList placed = layout.place(QStringLiteral("angled"), {100, 100, 100}, 4, 800, 1);
        QCOMPARE(placed[1].toMap().value(QStringLiteral("yaw")).toDouble(), 0.0);
        QVERIFY(placed[0].toMap().value(QStringLiteral("yaw")).toDouble() < 0);
        QVERIFY(placed[2].toMap().value(QStringLiteral("yaw")).toDouble() > 0);
        QVERIFY(qAbs(placed[0].toMap().value(QStringLiteral("yaw")).toDouble()) <= 18.0);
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
