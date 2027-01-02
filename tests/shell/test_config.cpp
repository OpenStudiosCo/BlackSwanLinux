// Checks the versioned desktop preference store without a compositor.
#include "desktopconfig.h"

#include <QDir>
#include <QFile>
#include <QFileInfo>
#include <QTemporaryDir>
#include <QTest>

class TestConfig : public QObject
{
    Q_OBJECT

    QTemporaryDir m_dir;

    QString path() const { return m_dir.filePath(QStringLiteral("blackswan/desktop.toml")); }

    void write(const QString &text)
    {
        QDir().mkpath(QFileInfo(path()).absolutePath());
        QFile file(path());
        QVERIFY(file.open(QIODevice::WriteOnly | QIODevice::Text));
        file.write(text.toUtf8());
    }

private Q_SLOTS:
    void initTestCase()
    {
        QVERIFY(m_dir.isValid());
    }

    void missingFileUsesDefaults()
    {
        DesktopConfig config;
        config.setPath(path());
        QVERIFY(config.loaded());
        QCOMPARE(config.defaultPresentation(), QStringLiteral("preview"));
        QCOMPARE(config.presentation(QStringLiteral("org.kde.konsole.desktop")), QStringLiteral("preview"));
        QCOMPARE(config.applicationId(QStringLiteral("org.kde.konsole.desktop")), QStringLiteral("org.kde.konsole"));
        QCOMPARE(config.taskbarLayout(), QStringLiteral("flat"));
        QCOMPARE(config.taskbarAngledStyle(), QStringLiteral("isometric"));
        QVERIFY(config.showWindowTitles());
        QCOMPARE(config.bladeTitles(), QStringLiteral("interaction"));
        QCOMPARE(config.taskbarVisibility(), QStringLiteral("screen_edge"));
        QVERIFY(config.bladeBackplate());
        QCOMPARE(config.retractedExposure(), 64);
        QCOMPARE(config.revealDelayMs(), 1000);
        QCOMPARE(config.retractDelayMs(), 500);
    }

    void persistsApplicationPreferences()
    {
        DesktopConfig config;
        config.setPath(path());
        config.setPresentation(QStringLiteral("org.kde.konsole.desktop"), QStringLiteral("icon"));
        config.setPreview(QStringLiteral("org.kde.konsole"), QStringLiteral("reflow"));
        QVERIFY(QFile::exists(path()));

        DesktopConfig again;
        again.setPath(path());
        QCOMPARE(again.presentation(QStringLiteral("org.kde.konsole")), QStringLiteral("icon"));
        QCOMPARE(again.preview(QStringLiteral("org.kde.konsole.desktop")), QStringLiteral("reflow"));
        QVERIFY(!again.describe().contains(QStringLiteral("pid")));
    }

    void ignoresWindowIdentifiersAsKeys()
    {
        DesktopConfig config;
        config.setPath(path());
        config.setPresentation(QString(), QStringLiteral("hidden"));
        QCOMPARE(config.presentation(QString()), QStringLiteral("preview"));
        QVERIFY(!QFile::exists(path()) || !config.describe().contains(QStringLiteral("[apps.\"\"]")));
    }

    void invalidFileKeepsDefaultsAndDoesNotRewrite()
    {
        write(QStringLiteral("version = 1\n[presentation]\ndefault = \"broken\"\n"));
        DesktopConfig config;
        config.setPath(path());
        QVERIFY(!config.loaded());
        QCOMPARE(config.presentation(QStringLiteral("org.kde.kate")), QStringLiteral("preview"));
        QVERIFY(!config.save());
        QFile file(path());
        QVERIFY(file.open(QIODevice::ReadOnly | QIODevice::Text));
        QCOMPARE(QString::fromUtf8(file.readAll()), QStringLiteral("version = 1\n[presentation]\ndefault = \"broken\"\n"));
    }

    void preservesUnknownKeys()
    {
        write(QStringLiteral("version = 1\n\n[presentation]\ndefault = \"preview\"\n\n"
                             "[apps.\"org.kde.kate\"]\npresentation = \"hidden\"\nnote = \"keep\"\n\n"
                             "[future]\nflag = true\n"));
        DesktopConfig config;
        config.setPath(path());
        QVERIFY(config.loaded());
        QCOMPARE(config.presentation(QStringLiteral("org.kde.kate")), QStringLiteral("hidden"));
        config.setPreview(QStringLiteral("org.kde.kate"), QStringLiteral("scale"));
        const QString text = config.describe();
        QVERIFY(text.contains(QStringLiteral("note = \"keep\"")));
        QVERIFY(text.contains(QStringLiteral("[future]")));
        QVERIFY(text.contains(QStringLiteral("flag = true")));
        const int presentation = text.indexOf(QStringLiteral("[presentation]"));
        const int apps = text.indexOf(QStringLiteral("[apps."));
        const int note = text.indexOf(QStringLiteral("note = \"keep\""));
        QVERIFY(presentation >= 0 && apps > presentation && note > apps);
    }

    void preservesUnknownKeysInTheirOriginalSections()
    {
        write(QStringLiteral("version = 1\n\n[presentation]\ndefault = \"icon\"\nfuture = \"keep\"\n\n"
                             "[apps.\"org.kde.kate\"]\npresentation = \"hidden\"\nnote = \"keep\"\n"));
        DesktopConfig config;
        config.setPath(path());
        QVERIFY(config.loaded());
        config.setDefaultPresentation(QStringLiteral("preview"));
        const QString text = config.describe();
        const int presentation = text.indexOf(QStringLiteral("[presentation]"));
        const int future = text.indexOf(QStringLiteral("future = \"keep\""));
        const int apps = text.indexOf(QStringLiteral("[apps."));
        QVERIFY(presentation >= 0 && future > presentation && (apps < 0 || future < apps));
        QVERIFY(text.contains(QStringLiteral("note = \"keep\"")));
    }

    void rejectsUnsupportedSchemaVersions()
    {
        write(QStringLiteral("version = 2\n\n[presentation]\ndefault = \"preview\"\n"));
        DesktopConfig config;
        config.setPath(path());
        QVERIFY(!config.loaded());
        QCOMPARE(config.error(), QStringLiteral("unsupported"));
        QVERIFY(!config.save());
        QFile file(path());
        QVERIFY(file.open(QIODevice::ReadOnly | QIODevice::Text));
        QCOMPARE(QString::fromUtf8(file.readAll()), QStringLiteral("version = 2\n\n[presentation]\ndefault = \"preview\"\n"));
    }

    void roundTripKeepsKnownSettings()
    {
        QFile::remove(path());
        DesktopConfig config;
        config.setPath(path());
        config.setDefaultPresentation(QStringLiteral("icon"));
        config.setPresentation(QStringLiteral("org.kde.konsole"), QStringLiteral("hidden"));
        config.setPreview(QStringLiteral("org.kde.konsole"), QStringLiteral("scale"));
        DesktopConfig again;
        again.setPath(path());
        QVERIFY(again.loaded());
        QCOMPARE(again.defaultPresentation(), QStringLiteral("icon"));
        QCOMPARE(again.presentation(QStringLiteral("org.kde.konsole")), QStringLiteral("hidden"));
        QCOMPARE(again.preview(QStringLiteral("org.kde.konsole")), QStringLiteral("scale"));
        again.restoreDefaults();
        QCOMPARE(again.defaultPresentation(), QStringLiteral("preview"));
        QCOMPARE(again.presentation(QStringLiteral("org.kde.konsole")), QStringLiteral("preview"));
    }

    void persistsWallpaperAndTaskbarPreferences()
    {
        QFile::remove(path());
        DesktopConfig config;
        config.setPath(path());
        config.setWallpaperImage(QStringLiteral("DSC_0080.JPG"));
        config.setWallpaperMode(QStringLiteral("fit"));
        config.setBackgroundColor(QStringLiteral("#112233"));
        config.setTreatment(QStringLiteral("glass"));
        config.setTaskbarHeight(148);
        config.setAnimations(false);

        DesktopConfig again;
        again.setPath(path());
        QVERIFY(again.loaded());
        QCOMPARE(again.wallpaperImage(), QStringLiteral("DSC_0080.JPG"));
        QCOMPARE(again.wallpaperMode(), QStringLiteral("fit"));
        QCOMPARE(again.backgroundColor(), QStringLiteral("#112233"));
        QCOMPARE(again.treatment(), QStringLiteral("glass"));
        QCOMPARE(again.taskbarHeight(), 148);
        QVERIFY(!again.animations());
        again.restoreAppearance();
        QCOMPARE(again.wallpaperMode(), QStringLiteral("fill"));
        QCOMPARE(again.taskbarHeight(), 136);
        QCOMPARE(again.treatment(), QStringLiteral("swan"));
        QCOMPARE(again.taskbarEdge(), QStringLiteral("bottom"));
        QCOMPARE(again.taskbarSizing(), QStringLiteral("manual"));
        QCOMPARE(again.appearanceMode(), QStringLiteral("dark"));
    }

    void persistsPlacementAppearanceAndEffects()
    {
        QFile::remove(path());
        DesktopConfig config;
        config.setPath(path());
        config.setTaskbarEdge(QStringLiteral("left"));
        config.setTaskbarSizing(QStringLiteral("adaptive"));
        config.setAppearanceMode(QStringLiteral("neon"));
        config.setEffectsLevel(QStringLiteral("cinematic"));
        config.setGlowIntensity(0.8);
        config.setReactiveIllumination(false);
        DesktopConfig again;
        again.setPath(path());
        QVERIFY(again.loaded());
        QCOMPARE(again.taskbarEdge(), QStringLiteral("left"));
        QCOMPARE(again.taskbarSizing(), QStringLiteral("adaptive"));
        QCOMPARE(again.appearanceMode(), QStringLiteral("neon"));
        QCOMPARE(again.effectsLevel(), QStringLiteral("cinematic"));
        QCOMPARE(again.glowIntensity(), 0.8);
        QVERIFY(!again.reactiveIllumination());
        write(QStringLiteral("version = 1\n\n[taskbar]\nheight = 136\n"));
        DesktopConfig legacy;
        legacy.setPath(path());
        QVERIFY(legacy.loaded());
        QCOMPARE(legacy.taskbarEdge(), QStringLiteral("bottom"));
        QCOMPARE(legacy.appearanceMode(), QStringLiteral("dark"));
        QCOMPARE(legacy.taskbarHeight(), 136);
        QVERIFY(legacy.showWindowTitles());
        QCOMPARE(legacy.bladeTitles(), QStringLiteral("interaction"));
        QVERIFY(legacy.bladeTitleSharpness());
        QCOMPARE(legacy.taskbarVisibility(), QStringLiteral("screen_edge"));
        write(QStringLiteral("version = 1\n\n[taskbar]\nshow_window_titles = false\n"));
        DesktopConfig hidden;
        hidden.setPath(path());
        QVERIFY(hidden.loaded());
        QCOMPARE(hidden.bladeTitles(), QStringLiteral("never"));
        QVERIFY(!hidden.showWindowTitles());
        write(QStringLiteral("version = 1\n\n[taskbar]\nshow_window_titles = true\n"));
        DesktopConfig shown;
        shown.setPath(path());
        QVERIFY(shown.loaded());
        QCOMPARE(shown.bladeTitles(), QStringLiteral("always"));
        QVERIFY(shown.showWindowTitles());
        config.setShowWindowTitles(false);
        DesktopConfig titled;
        titled.setPath(path());
        QVERIFY(titled.loaded());
        QVERIFY(!titled.showWindowTitles());
        QCOMPARE(titled.bladeTitles(), QStringLiteral("never"));
        config.setBladeTitles(QStringLiteral("interaction"));
        config.setTaskbarVisibility(QStringLiteral("always"));
        config.setBladeTitleSharpness(false);
        config.setRetractedExposure(48);
        config.setRevealDelayMs(800);
        config.setRetractDelayMs(400);
        config.setBladeBackplate(false);
        DesktopConfig later;
        later.setPath(path());
        QVERIFY(later.loaded());
        QCOMPARE(later.bladeTitles(), QStringLiteral("interaction"));
        QCOMPARE(later.taskbarVisibility(), QStringLiteral("always"));
        QCOMPARE(later.retractedExposure(), 48);
        QCOMPARE(later.revealDelayMs(), 800);
        QCOMPARE(later.retractDelayMs(), 400);
        QVERIFY(!later.bladeBackplate());
        QVERIFY(!later.bladeTitleSharpness());
        QVERIFY(later.describe().contains(QStringLiteral("blade_titles")));
        QVERIFY(later.describe().contains(QStringLiteral("blade_title_sharpness")));
        QVERIFY(later.describe().contains(QStringLiteral("taskbar_visibility")));
        QVERIFY(later.describe().contains(QStringLiteral("retracted_exposure")));
        QVERIFY(later.describe().contains(QStringLiteral("blade_backplate")));
        write(QStringLiteral("version = 1\n\n[taskbar]\ntaskbar_visibility = \"retractable\"\n"));
        DesktopConfig migrated;
        migrated.setPath(path());
        QVERIFY(migrated.loaded());
        QCOMPARE(migrated.taskbarVisibility(), QStringLiteral("screen_edge"));
        write(QStringLiteral("version = 1\n\n[taskbar]\ntaskbar_visibility = \"always\"\n"));
        DesktopConfig kept;
        kept.setPath(path());
        QVERIFY(kept.loaded());
        QCOMPARE(kept.taskbarVisibility(), QStringLiteral("always"));
    }

    void persistsTaskbarLayoutAndFallsBackFromInvalidValues()
    {
        QFile::remove(path());
        DesktopConfig config;
        config.setPath(path());
        config.setTaskbarLayout(QStringLiteral("stacked"));
        DesktopConfig again;
        again.setPath(path());
        QVERIFY(again.loaded());
        QCOMPARE(again.taskbarLayout(), QStringLiteral("stacked"));
        write(QStringLiteral("version = 1\n\n[taskbar]\nlayout = \"spiral\"\n"));
        DesktopConfig fallback;
        fallback.setPath(path());
        QVERIFY(fallback.loaded());
        QCOMPARE(fallback.taskbarLayout(), QStringLiteral("flat"));
        fallback.restoreDefaults();
        QCOMPARE(fallback.taskbarLayout(), QStringLiteral("flat"));
    }

    void persistsCompositionAndFallsBackFromInvalidValues()
    {
        QFile::remove(path());
        DesktopConfig config;
        config.setPath(path());
        config.setTaskbarComposition(QStringLiteral("floating-islands"));
        config.setTaskbarHeight(104);
        DesktopConfig again;
        again.setPath(path());
        QVERIFY(again.loaded());
        QCOMPARE(again.taskbarComposition(), QStringLiteral("floating-islands"));
        QCOMPARE(again.taskbarHeight(), 104);
        QCOMPARE(again.taskbarLayout(), QStringLiteral("flat"));
        write(QStringLiteral("version = 1\n\n[taskbar]\ncomposition = \"dock\"\nheight = 80\nlayout = \"angled\"\n"));
        DesktopConfig fallback;
        fallback.setPath(path());
        QVERIFY(fallback.loaded());
        QCOMPARE(fallback.taskbarComposition(), QStringLiteral("compact"));
        QCOMPARE(fallback.taskbarHeight(), 80);
        QCOMPARE(fallback.taskbarLayout(), QStringLiteral("angled"));
        write(QStringLiteral("version = 1\n\n[taskbar]\nfloating = false\nheight = 136\n"));
        DesktopConfig legacy;
        legacy.setPath(path());
        QVERIFY(legacy.loaded());
        QCOMPARE(legacy.taskbarComposition(), QStringLiteral("full-width"));
        fallback.restoreDefaults();
        QCOMPARE(fallback.taskbarComposition(), QStringLiteral("compact"));
        QCOMPARE(fallback.taskbarHeight(), 136);
    }

    void persistsAngledStyleWithoutClearingLayout()
    {
        QFile::remove(path());
        DesktopConfig config;
        config.setPath(path());
        config.setTaskbarLayout(QStringLiteral("angled"));
        config.setTaskbarAngledStyle(QStringLiteral("perspective"));
        DesktopConfig again;
        again.setPath(path());
        QVERIFY(again.loaded());
        QCOMPARE(again.taskbarLayout(), QStringLiteral("angled"));
        QCOMPARE(again.taskbarAngledStyle(), QStringLiteral("perspective"));
        write(QStringLiteral("version = 1\n\n[taskbar]\nlayout = \"angled\"\nangled_style = \"spiral\"\n"));
        DesktopConfig fallback;
        fallback.setPath(path());
        QVERIFY(fallback.loaded());
        QCOMPARE(fallback.taskbarLayout(), QStringLiteral("angled"));
        QCOMPARE(fallback.taskbarAngledStyle(), QStringLiteral("isometric"));
        fallback.setTaskbarAngledStyle(QStringLiteral("perspective"));
        fallback.setTaskbarLayout(QStringLiteral("stacked"));
        QCOMPARE(fallback.taskbarAngledStyle(), QStringLiteral("perspective"));
        fallback.restoreDefaults();
        QCOMPARE(fallback.taskbarAngledStyle(), QStringLiteral("isometric"));
        QCOMPARE(fallback.taskbarLayout(), QStringLiteral("flat"));
    }

    void persistsIsometricGeometryAndRejectsInvalidPreset()
    {
        QFile::remove(path());
        DesktopConfig config;
        config.setPath(path());
        config.setTaskbarLayout(QStringLiteral("angled"));
        config.applyIsometricPreset(QStringLiteral("reference"));
        config.setTaskbarIsometricMaterial(QStringLiteral("illuminated"));
        config.setTaskbarIsometricFace(28);
        DesktopConfig again;
        again.setPath(path());
        QVERIFY(again.loaded());
        QCOMPARE(again.taskbarIsometricPreset(), QStringLiteral("reference"));
        QCOMPARE(again.taskbarIsometricMaterial(), QStringLiteral("illuminated"));
        QCOMPARE(again.taskbarIsometricFace(), 28.0);
        write(QStringLiteral("version = 1\n\n[taskbar]\nlayout = \"angled\"\nisometric_preset = \"spiral\"\nisometric_face = 90\n"));
        DesktopConfig fallback;
        fallback.setPath(path());
        QVERIFY(fallback.loaded());
        QCOMPARE(fallback.taskbarIsometricPreset(), QStringLiteral("taskbar"));
        QCOMPARE(fallback.taskbarIsometricFace(), 36.0);
        fallback.restoreIsometricDefaults();
        QCOMPARE(fallback.taskbarIsometricPreset(), QStringLiteral("taskbar"));
        QCOMPARE(fallback.taskbarIsometricMaterial(), QStringLiteral("restrained"));
        QCOMPARE(fallback.taskbarIsometricFace(), 0.0);
    }
};

QTEST_GUILESS_MAIN(TestConfig)
#include "test_config.moc"
