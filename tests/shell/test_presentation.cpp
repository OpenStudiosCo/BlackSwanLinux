#include "policy.h"

#include <QTest>

using namespace blackswan::presentation;

namespace {
WindowFacts window()
{
    WindowFacts f;
    f.known = true;
    f.geometry = {100, 50, 960, 640};
    f.minimum = {200, 150};
    return f;
}
}

class TestPresentation : public QObject
{
    Q_OBJECT

private Q_SLOTS:
    void scaleIsDefault()
    {
        const auto d = decide(Choice::Default, Mode::Scale, window(), {});
        QVERIFY(d.mode == Mode::Scale);
        QVERIFY(!d.fallback);
        QCOMPARE(d.size.width, 960.0);
    }

    void overrideWins()
    {
        QVERIFY(decide(Choice::Reflow, Mode::Scale, window(), {}).mode == Mode::Reflow);
        QVERIFY(decide(Choice::Scale, Mode::Reflow, window(), {}).mode == Mode::Scale);
        QVERIFY(decide(Choice::Default, Mode::Reflow, window(), {}).mode == Mode::Reflow);
    }

    void keepsAspectRatio()
    {
        const auto d = decide(Choice::Reflow, Mode::Scale, window(), {});
        QCOMPARE(d.size.width, 480.0);
        QCOMPARE(d.size.height, 320.0);
    }

    void respectsMinimum()
    {
        auto f = window();
        f.minimum = {600, 150};
        const auto d = decide(Choice::Reflow, Mode::Scale, f, {});
        QVERIFY(d.mode == Mode::Reflow);
        QCOMPARE(d.size.width, 600.0);
        QCOMPARE(d.size.height, 400.0);
    }

    void fallsBack_data()
    {
        QTest::addColumn<int>("kind");
        QTest::addColumn<QString>("reason");
        QTest::newRow("ineligible") << 0 << "capture ineligible";
        QTest::newRow("unknown") << 1 << "geometry unavailable";
        QTest::newRow("fullscreen") << 2 << "fullscreen";
        QTest::newRow("maximized") << 3 << "maximized";
        QTest::newRow("tiled") << 4 << "tiled";
        QTest::newRow("fixed") << 5 << "fixed size";
        QTest::newRow("locked") << 6 << "fixed size";
        QTest::newRow("failed") << 7 << "resize refused";
        QTest::newRow("room") << 8 << "too little room to shrink";
    }

    void fallsBack()
    {
        QFETCH(int, kind);
        QFETCH(QString, reason);
        auto f = window();
        switch (kind) {
        case 0: f.eligible = false; break;
        case 1: f.known = false; break;
        case 2: f.fullscreen = true; break;
        case 3: f.maximized = true; break;
        case 4: f.tiled = true; break;
        case 5: f.resizable = false; break;
        case 6: f.maximum = f.minimum; break;
        case 7: f.failure = "resize refused"; break;
        case 8: f.minimum = {900, 600}; break;
        }
        const auto d = decide(Choice::Reflow, Mode::Scale, f, {});
        QVERIFY(d.mode == Mode::Scale);
        QVERIFY(d.fallback);
        QCOMPARE(QString::fromStdString(d.reason), reason);
    }

    void checksResults()
    {
        Config c;
        QVERIFY(accepted({480, 320}, {484, 322}, {960, 640}, c));
        QVERIFY(!accepted({480, 320}, {960, 640}, {960, 640}, c));
        QVERIFY(restored({0, 0, 800, 600}, {1, 0, 800, 601}, c));
        QVERIFY(!restored({0, 0, 800, 600}, {0, 0, 700, 600}, c));
    }
};

QTEST_GUILESS_MAIN(TestPresentation)
#include "test_presentation.moc"
