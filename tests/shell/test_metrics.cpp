#include "taskbarmetrics.h"

#include <QTest>
#include <QVariantMap>

class TestMetrics : public QObject
{
    Q_OBJECT

private Q_SLOTS:
    void compactStaysWithinScreen()
    {
        TaskbarMetrics metrics;
        QVariantMap input;
        input.insert(QStringLiteral("composition"), QStringLiteral("compact"));
        input.insert(QStringLiteral("height"), 104);
        input.insert(QStringLiteral("screenWidth"), 1280);
        input.insert(QStringLiteral("screenHeight"), 720);
        input.insert(QStringLiteral("tasksImplicit"), 240);
        input.insert(QStringLiteral("taskCount"), 2);
        input.insert(QStringLiteral("systemImplicit"), 220);
        const QVariantMap layout = metrics.compute(input);
        QVERIFY(layout.value(QStringLiteral("chromeWidth")).toDouble()
                <= layout.value(QStringLiteral("surfaceWidth")).toDouble());
        QVERIFY(layout.value(QStringLiteral("chromeX")).toDouble() >= 0);
        QCOMPARE(layout.value(QStringLiteral("surfaceWidth")).toDouble(), 1256.0);
        QVERIFY(layout.value(QStringLiteral("floating")).toBool());
    }

    void compactHonoursMinimumAndMaximum()
    {
        TaskbarMetrics metrics;
        QVariantMap empty;
        empty.insert(QStringLiteral("composition"), QStringLiteral("compact"));
        empty.insert(QStringLiteral("height"), 136);
        empty.insert(QStringLiteral("screenWidth"), 1920);
        empty.insert(QStringLiteral("taskCount"), 0);
        empty.insert(QStringLiteral("systemImplicit"), 240);
        const QVariantMap idle = metrics.compute(empty);
        QVERIFY(idle.value(QStringLiteral("chromeWidth")).toDouble() >= 200);

        QVariantMap many = empty;
        many.insert(QStringLiteral("taskCount"), 20);
        many.insert(QStringLiteral("tasksImplicit"), 4000);
        const QVariantMap crowded = metrics.compute(many);
        QCOMPARE(crowded.value(QStringLiteral("chromeWidth")).toDouble(),
                 crowded.value(QStringLiteral("surfaceWidth")).toDouble());
    }

    void fullWidthUsesOutputWidth()
    {
        TaskbarMetrics metrics;
        QVariantMap input;
        input.insert(QStringLiteral("composition"), QStringLiteral("full-width"));
        input.insert(QStringLiteral("height"), 136);
        input.insert(QStringLiteral("screenWidth"), 1920);
        input.insert(QStringLiteral("screenHeight"), 1200);
        const QVariantMap layout = metrics.compute(input);
        QCOMPARE(layout.value(QStringLiteral("surfaceWidth")).toDouble(), 1920.0);
        QCOMPARE(layout.value(QStringLiteral("chromeWidth")).toDouble(), 1920.0);
        QCOMPARE(layout.value(QStringLiteral("chromeX")).toDouble(), 0.0);
        QVERIFY(!layout.value(QStringLiteral("floating")).toBool());
        QCOMPARE(layout.value(QStringLiteral("workAreaHeight")).toDouble(), 1064.0);
    }

    void islandsAnchorAndSeparate()
    {
        TaskbarMetrics metrics;
        const QVariantMap placed = metrics.placeIslands(1920, 120, 400, 260, 12, 12);
        QCOMPARE(placed.value(QStringLiteral("leftX")).toDouble(), 12.0);
        QCOMPARE(placed.value(QStringLiteral("rightX")).toDouble(), 1920 - 12 - 260);
        const qreal centreX = placed.value(QStringLiteral("centreX")).toDouble();
        const qreal centreW = placed.value(QStringLiteral("centreWidth")).toDouble();
        QVERIFY(qAbs(centreX + centreW / 2.0 - 960.0) <= 1.0);
        QVERIFY(centreX >= 12 + 120 + 12);
        QVERIFY(centreX + centreW <= placed.value(QStringLiteral("rightX")).toDouble() - 12);
        QVERIFY(!placed.value(QStringLiteral("shifted")).toBool());
    }

    void islandsShiftWhenSidesAreAsymmetric()
    {
        TaskbarMetrics metrics;
        const QVariantMap placed = metrics.placeIslands(1280, 140, 900, 320, 12, 12);
        const qreal centreX = placed.value(QStringLiteral("centreX")).toDouble();
        const qreal centreW = placed.value(QStringLiteral("centreWidth")).toDouble();
        QVERIFY(placed.value(QStringLiteral("shifted")).toBool() || centreW < 900);
        QVERIFY(centreX >= 12 + 140 + 12 - 0.5);
        QVERIFY(centreX + centreW <= placed.value(QStringLiteral("rightX")).toDouble() - 12 + 0.5);
        QVERIFY(placed.value(QStringLiteral("leftX")).toDouble() >= 0);
        QVERIFY(placed.value(QStringLiteral("rightX")).toDouble() + 320 <= 1280.5);
    }

    void emptyCentreIslandIsHidden()
    {
        TaskbarMetrics metrics;
        QVariantMap input;
        input.insert(QStringLiteral("composition"), QStringLiteral("floating-islands"));
        input.insert(QStringLiteral("height"), 104);
        input.insert(QStringLiteral("screenWidth"), 1280);
        input.insert(QStringLiteral("taskCount"), 0);
        input.insert(QStringLiteral("tasksImplicit"), 0);
        input.insert(QStringLiteral("systemImplicit"), 240);
        const QVariantMap layout = metrics.compute(input);
        QVERIFY(!layout.value(QStringLiteral("centreVisible")).toBool());
        QCOMPARE(layout.value(QStringLiteral("surfaceWidth")).toDouble(), 1280.0);
    }

    void heightPresetsDriveControlSizes()
    {
        TaskbarMetrics metrics;
        QVariantMap small;
        small.insert(QStringLiteral("height"), 80);
        small.insert(QStringLiteral("screenWidth"), 1280);
        QVariantMap spacious = small;
        spacious.insert(QStringLiteral("height"), 168);
        const QVariantMap a = metrics.compute(small);
        const QVariantMap b = metrics.compute(spacious);
        QVERIFY(b.value(QStringLiteral("launcher")).toInt() > a.value(QStringLiteral("launcher")).toInt());
        QVERIFY(b.value(QStringLiteral("clockPx")).toInt() > a.value(QStringLiteral("clockPx")).toInt());
        QVERIFY(b.value(QStringLiteral("trayIcon")).toInt() > a.value(QStringLiteral("trayIcon")).toInt());
        QCOMPARE(TaskbarMetrics::presetHeight(QStringLiteral("medium")), 104);
        QCOMPARE(TaskbarMetrics::heightPreset(136), QStringLiteral("large"));
    }

    void aspectRatioDoesNotInventHeight()
    {
        TaskbarMetrics metrics;
        QVariantMap wide;
        wide.insert(QStringLiteral("composition"), QStringLiteral("compact"));
        wide.insert(QStringLiteral("height"), 136);
        wide.insert(QStringLiteral("screenWidth"), 1920);
        wide.insert(QStringLiteral("screenHeight"), 1080);
        QVariantMap tall = wide;
        tall.insert(QStringLiteral("screenHeight"), 1200);
        const QVariantMap a = metrics.compute(wide);
        const QVariantMap b = metrics.compute(tall);
        QCOMPARE(a.value(QStringLiteral("surfaceWidth")).toDouble(), b.value(QStringLiteral("surfaceWidth")).toDouble());
        QCOMPARE(a.value(QStringLiteral("chromeHeight")).toInt(), b.value(QStringLiteral("chromeHeight")).toInt());
        QVERIFY(b.value(QStringLiteral("workAreaHeight")).toDouble() > a.value(QStringLiteral("workAreaHeight")).toDouble());
    }

    void invalidCompositionNormalizesEmpty()
    {
        QCOMPARE(TaskbarMetrics::normalizeComposition(QStringLiteral("dock")), QString());
        QCOMPARE(TaskbarMetrics::normalizeComposition(QStringLiteral("Floating-Islands")),
                 QStringLiteral("floating-islands"));
    }

    void edgeDerivesOrientation()
    {
        QCOMPARE(TaskbarMetrics::normalizeEdge(QStringLiteral("Left")), QStringLiteral("left"));
        QVERIFY(TaskbarMetrics::verticalEdge(QStringLiteral("right")));
        QVERIFY(!TaskbarMetrics::verticalEdge(QStringLiteral("top")));
        TaskbarMetrics metrics;
        QVariantMap input;
        input.insert(QStringLiteral("composition"), QStringLiteral("compact"));
        input.insert(QStringLiteral("height"), 136);
        input.insert(QStringLiteral("screenWidth"), 1920);
        input.insert(QStringLiteral("screenHeight"), 1080);
        input.insert(QStringLiteral("edge"), QStringLiteral("left"));
        const QVariantMap layout = metrics.compute(input);
        QVERIFY(layout.value(QStringLiteral("vertical")).toBool());
        QCOMPARE(layout.value(QStringLiteral("orientation")).toString(), QStringLiteral("vertical"));
        QCOMPARE(layout.value(QStringLiteral("thickness")).toInt(), 136);
        QCOMPARE(layout.value(QStringLiteral("workAreaWidth")).toDouble(), 1784.0);
        QCOMPARE(layout.value(QStringLiteral("workAreaHeight")).toDouble(), 1080.0);
    }

    void adaptiveThicknessFollowsLogicalSize()
    {
        QCOMPARE(TaskbarMetrics::adaptiveThickness(1280, 720, false), 80);
        QVERIFY(TaskbarMetrics::adaptiveThickness(1920, 1080, false) >= 100);
        QVERIFY(TaskbarMetrics::adaptiveThickness(1920, 1080, false) <= 112);
        QCOMPARE(TaskbarMetrics::adaptiveThickness(1920, 1200, false), 120);
        QVERIFY(TaskbarMetrics::adaptiveThickness(3840, 2160, false) >= 200);
        QVERIFY(TaskbarMetrics::adaptiveThickness(1920, 1200, true)
                < TaskbarMetrics::adaptiveThickness(1920, 2160, true));
        QVERIFY(TaskbarMetrics::adaptiveThickness(1920, 1080, true)
                > TaskbarMetrics::adaptiveThickness(1920, 1080, false));
        TaskbarMetrics metrics;
        QVariantMap input;
        input.insert(QStringLiteral("height"), 136);
        input.insert(QStringLiteral("screenWidth"), 3840);
        input.insert(QStringLiteral("screenHeight"), 2160);
        input.insert(QStringLiteral("sizing"), QStringLiteral("adaptive"));
        const QVariantMap layout = metrics.compute(input);
        QVERIFY(layout.value(QStringLiteral("adaptive")).toBool());
        QVERIFY(layout.value(QStringLiteral("thickness")).toInt() > 136);
        input.insert(QStringLiteral("sizing"), QStringLiteral("manual"));
        const QVariantMap manual = metrics.compute(input);
        QCOMPARE(manual.value(QStringLiteral("thickness")).toInt(), 136);
    }
};

QTEST_MAIN(TestMetrics)
#include "test_metrics.moc"
