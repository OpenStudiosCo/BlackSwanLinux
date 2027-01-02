#include "taskbarlayout.h"

#include <QTest>
#include <QtMath>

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
        QCOMPARE(TaskbarLayout::normalizePreset(QStringLiteral("reference")), QStringLiteral("reference"));
        QVERIFY(TaskbarLayout::normalizePreset(QStringLiteral("spiral")).isEmpty());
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

    void verticalPlacesAlongHeight()
    {
        TaskbarLayout layout;
        layout.setOrientation(QStringLiteral("vertical"));
        QVariantList heights{80, 80, 80};
        const QVariantList placed = layout.placeCards(QStringLiteral("flat"), QStringLiteral("isometric"),
                                                      {120, 120, 120}, heights, 4, 800, -1, -1);
        QCOMPARE(placed.size(), 3);
        QCOMPARE(placed[0].toMap().value(QStringLiteral("along")).toDouble(), 0.0);
        QCOMPARE(placed[1].toMap().value(QStringLiteral("along")).toDouble(), 84.0);
        QVERIFY(placed[2].toMap().value(QStringLiteral("y")).toDouble()
                > placed[1].toMap().value(QStringLiteral("y")).toDouble());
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
        QCOMPARE(placed[0].toMap().value(QStringLiteral("face")).toDouble(),
                 placed[2].toMap().value(QStringLiteral("face")).toDouble());
        QCOMPARE(placed[0].toMap().value(QStringLiteral("yaw")).toDouble(), 0.0);
        QVERIFY(placed[0].toMap().value(QStringLiteral("face")).toDouble() >= 28);
        QVERIFY(placed[0].toMap().value(QStringLiteral("projectedWidth")).toDouble() > 0);
        QVERIFY(placed[0].toMap().value(QStringLiteral("projectedHeight")).toDouble()
                > placed[0].toMap().value(QStringLiteral("cardHeight")).toDouble());
        QCOMPARE(placed[1].toMap().value(QStringLiteral("y")).toDouble(),
                 placed[0].toMap().value(QStringLiteral("y")).toDouble());
        QCOMPARE(placed[2].toMap().value(QStringLiteral("y")).toDouble(),
                 placed[0].toMap().value(QStringLiteral("y")).toDouble());
        TaskbarLayout reference;
        reference.applyIsometricPreset(QStringLiteral("reference"));
        const QVariantList risen = reference.placeCards(QStringLiteral("angled"), QStringLiteral("isometric"),
                                                        {100, 100, 100}, {72, 72, 72}, 4, 800, -1, -1);
        QVERIFY(risen[1].toMap().value(QStringLiteral("y")).toDouble()
                < risen[0].toMap().value(QStringLiteral("y")).toDouble());
        QVERIFY(placed[0].toMap().value(QStringLiteral("z")).toDouble()
                > placed[2].toMap().value(QStringLiteral("z")).toDouble()
                || placed[1].toMap().value(QStringLiteral("raised")).toBool());
    }

    void verticalIsometricKeepsTitleStripInFront()
    {
        TaskbarLayout layout;
        layout.setOrientation(QStringLiteral("vertical"));
        const QVariantList placed = layout.placeCards(QStringLiteral("angled"), QStringLiteral("isometric"),
                                                      {100, 100, 100}, {72, 72, 72}, 4, 800, -1, -1);
        QCOMPARE(placed.size(), 3);
        QVERIFY(placed[2].toMap().value(QStringLiteral("z")).toDouble()
                > placed[0].toMap().value(QStringLiteral("z")).toDouble());
    }

    void isometricBasisKeepsVerticalEdges()
    {
        const QVariantMap projected = TaskbarLayout::projectIsometric(160, 90, 30, 3);
        const QVariantList polygon = projected.value(QStringLiteral("polygon")).toList();
        QCOMPARE(polygon.size(), 4);
        const QVariantList tl = polygon[0].toList();
        const QVariantList tr = polygon[1].toList();
        const QVariantList br = polygon[2].toList();
        const QVariantList bl = polygon[3].toList();
        QCOMPARE(tl[0].toDouble(), bl[0].toDouble());
        QCOMPARE(tr[0].toDouble(), br[0].toDouble());
        const qreal topSlope = (tr[1].toDouble() - tl[1].toDouble()) / (tr[0].toDouble() - tl[0].toDouble());
        const qreal bottomSlope = (br[1].toDouble() - bl[1].toDouble()) / (br[0].toDouble() - bl[0].toDouble());
        QVERIFY(qAbs(qRadiansToDegrees(qAtan(topSlope)) - 30.0) < 1.0);
        QVERIFY(qAbs(topSlope - bottomSlope) < 0.02);
        QVERIFY(projected.value(QStringLiteral("width")).toDouble() > 1);
        QVERIFY(projected.value(QStringLiteral("height")).toDouble() > 90);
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
        const QVariantMap iso = TaskbarLayout::projectIsometric(0, 0, 90, 20);
        QVERIFY(iso.value(QStringLiteral("width")).toDouble() >= 1);
        QVERIFY(iso.value(QStringLiteral("height")).toDouble() >= 1);
    }

    void hitTestingPrefersRaisedOverlap()
    {
        TaskbarLayout layout;
        const QVariantList placed = layout.placeCards(QStringLiteral("angled"), QStringLiteral("isometric"),
                                                      {120, 120, 120}, {80, 80, 80}, 4, 800, 1, -1);
        const QVariantMap first = placed[0].toMap();
        const QVariantMap second = placed[1].toMap();
        const QVariantList firstPoly = first.value(QStringLiteral("hitPolygon")).toList();
        QVERIFY(firstPoly.size() == 4);
        const QVariantList firstCentre = firstPoly[0].toList();
        const qreal cx = first.value(QStringLiteral("hitX")).toDouble()
            + first.value(QStringLiteral("hitWidth")).toDouble() / 2;
        const qreal cy = first.value(QStringLiteral("hitY")).toDouble()
            + first.value(QStringLiteral("hitHeight")).toDouble() / 2;
        QVERIFY(layout.containsPoint(first, cx, cy) || layout.hitCard(placed, cx, cy) >= 0);
        QCOMPARE(layout.hitCard(placed, second.value(QStringLiteral("hitX")).toDouble()
                                        + second.value(QStringLiteral("hitWidth")).toDouble() / 2,
                                second.value(QStringLiteral("hitY")).toDouble()
                                        + second.value(QStringLiteral("hitHeight")).toDouble() / 2), 1);
        QCOMPARE(layout.hitCard(placed, -20, -20), -1);
        const qreal outsideX = first.value(QStringLiteral("hitX")).toDouble() + 1;
        const qreal outsideY = first.value(QStringLiteral("hitY")).toDouble()
            + first.value(QStringLiteral("hitHeight")).toDouble() - 1;
        if (!layout.containsPoint(first, outsideX, outsideY))
            QVERIFY(layout.hitCard(placed, outsideX, outsideY) != 0 || layout.containsPoint(second, outsideX, outsideY));
        Q_UNUSED(firstCentre);
    }

    void hoverRaisesWithoutChangingFace()
    {
        TaskbarLayout layout;
        const QVariantList rest = layout.placeCards(QStringLiteral("angled"), QStringLiteral("isometric"),
                                                    {100, 100}, {72, 72}, 4, 800, -1, -1);
        const QVariantList hover = layout.placeCards(QStringLiteral("angled"), QStringLiteral("isometric"),
                                                     {100, 100}, {72, 72}, 4, 800, -1, 1);
        QCOMPARE(rest[0].toMap().value(QStringLiteral("face")).toDouble(),
                 hover[0].toMap().value(QStringLiteral("face")).toDouble());
        QVERIFY(hover[1].toMap().value(QStringLiteral("z")).toDouble()
                > rest[1].toMap().value(QStringLiteral("z")).toDouble());
    }

    void invalidGeometryFallsBack()
    {
        TaskbarLayout layout;
        layout.setIsometricFace(90);
        QCOMPARE(layout.isometricFace(), 36.0);
        layout.setIsometricThickness(-4);
        QCOMPARE(layout.isometricThickness(), 1.0);
        layout.applyIsometricPreset(QStringLiteral("spiral"));
        QCOMPARE(layout.isometricPreset(), QStringLiteral("taskbar"));
        layout.applyIsometricPreset(QStringLiteral("reference"));
        QCOMPARE(layout.isometricPreset(), QStringLiteral("reference"));
        QCOMPARE(layout.isometricFace(), 30.0);
        layout.applyIsometricPreset(QStringLiteral("taskbar"));
        QCOMPARE(layout.isometricRiseCap(), 3);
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
