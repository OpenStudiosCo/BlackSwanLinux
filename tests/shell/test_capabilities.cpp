// Checks capability identity, substitutability and missing-provider states.
#include "applicationidentity.h"
#include "desktopconfig.h"
#include "fakesystemmonitor.h"
#include "fixturecatalogue.h"
#include "fixturelaunchbackend.h"
#include "fixturepreferredapplications.h"
#include "applicationlaunchbackend.h"
#include "launcher.h"
#include "systemmonitor.h"
#include "themesession.h"

#include <QGuiApplication>
#include <QSignalSpy>
#include <QTemporaryDir>
#include <QTest>

class TestCapabilities : public QObject
{
    Q_OBJECT

private Q_SLOTS:
    void desktopEntryIdentityIsDistinctFromHandlesAndShortcuts()
    {
        QCOMPARE(applicationIdentity(QStringLiteral("org.kde.konsole.desktop")), QStringLiteral("org.kde.konsole"));
        QVERIFY(isDesktopEntryIdentity(QStringLiteral("org.kde.konsole")));
        QVERIFY(isCompositorHandle(QStringLiteral("550e8400-e29b-41d4-a716-446655440000")));
        QVERIFY(!isDesktopEntryIdentity(QStringLiteral("550e8400-e29b-41d4-a716-446655440000")));
        QCOMPARE(applicationIdentity(QStringLiteral("konsole")), QStringLiteral("konsole"));
    }

    void fixtureCatalogueReportsUnavailableRatherThanEmpty()
    {
        FixtureCatalogue catalogue;
        catalogue.setEntries({QVariantMap{{QStringLiteral("id"), QStringLiteral("org.example.app")},
                                          {QStringLiteral("name"), QStringLiteral("Example")},
                                          {QStringLiteral("kind"), QStringLiteral("graphical")}}});
        QVERIFY(catalogue.available());
        QCOMPARE(catalogue.programs().size(), 1);
        catalogue.setUnavailable(QStringLiteral("cache failed"));
        QVERIFY(!catalogue.available());
        QCOMPARE(catalogue.error(), QStringLiteral("cache failed"));
        QCOMPARE(catalogue.programs().size(), 1);
    }

    void fakeSystemMonitorKeepsMissingProvidersDistinct()
    {
        FakeSystemMonitor monitor;
        QVERIFY(!monitor.sampling());
        monitor.setSampling(true);
        QVERIFY(monitor.sampling());
        monitor.setSystemdAvailable(false);
        QVERIFY(!monitor.systemdAvailable());
        QVERIFY(monitor.units().isEmpty());
        monitor.setProcessesAvailable(false);
        QVERIFY(!monitor.processesAvailable());
        QVERIFY(monitor.processes().isEmpty());
    }

    void productionMonitorDoesNotSampleUntilAsked()
    {
        SystemMonitor monitor;
        QVERIFY(!monitor.sampling());
        QVERIFY(monitor.processes().isEmpty());
        monitor.refresh();
        QVERIFY(monitor.processesAvailable());
        QVERIFY(monitor.resourcesAvailable());
        QVERIFY(monitor.processes().size() > 0);
    }

    void configurationOwnershipStaysSplit()
    {
        QTemporaryDir dir;
        QVERIFY(dir.isValid());
        DesktopConfig config;
        config.setPath(dir.filePath(QStringLiteral("desktop.toml")));
        QVERIFY(config.loaded());
        QCOMPARE(config.applicationId(QStringLiteral("org.kde.kate.desktop")), QStringLiteral("org.kde.kate"));
        QVERIFY(config.animations());
        ThemeSession session;
        QVERIFY(session.animationDurationFactor() >= 0);
        QCOMPARE(session.reducedMotion(), session.animationDurationFactor() <= 0);
    }

    void catalogueAndLauncherStayReplaceable()
    {
        FixtureCatalogue first;
        first.setEntries({QVariantMap{{QStringLiteral("id"), QStringLiteral("org.example.one")},
                                      {QStringLiteral("name"), QStringLiteral("One")},
                                      {QStringLiteral("kind"), QStringLiteral("graphical")}}});
        FixtureCatalogue second;
        second.setEntries({QVariantMap{{QStringLiteral("id"), QStringLiteral("org.example.one")},
                                       {QStringLiteral("name"), QStringLiteral("One")},
                                       {QStringLiteral("kind"), QStringLiteral("graphical")}}});
        FixtureLaunchBackend backend;
        backend.setLaunchable({QStringLiteral("org.example.one")});
        ApplicationLauncher launcher;
        launcher.setBackend(&backend);
        launcher.setCatalogue(&first);
        QVERIFY(launcher.launchApplication(QStringLiteral("org.example.one")));
        launcher.setCatalogue(&second);
        QVERIFY(launcher.launchApplication(QStringLiteral("org.example.one")));
        QCOMPARE(first.application(QStringLiteral("org.example.one")).value(QStringLiteral("id")).toString(),
                 QStringLiteral("org.example.one"));
        QVERIFY(!first.application(QStringLiteral("org.example.one")).contains(QStringLiteral("exec")));
    }

    void missingPreferredProviderIsNotAnEmptyRole()
    {
        FixturePreferredApplications preferred;
        preferred.setUnavailable(QStringLiteral("preferences failed"));
        QVERIFY(!preferred.available());
        QCOMPARE(preferred.error(), QStringLiteral("preferences failed"));
        QCOMPARE(preferred.application(QStringLiteral("terminal")), QString());
        preferred.setApplication(QStringLiteral("terminal"), QString());
        QVERIFY(preferred.available());
        QCOMPARE(preferred.application(QStringLiteral("terminal")), QString());
    }

    void delayedLaunchReportsStaleAndCurrentResults()
    {
        FixtureLaunchBackend backend;
        backend.setLaunchable({QStringLiteral("org.example.one")});
        backend.setDelayMs(30);
        QSignalSpy started(&backend, &ApplicationLaunchBackend::started);
        QSignalSpy failed(&backend, &ApplicationLaunchBackend::failed);
        QVERIFY(backend.launchApplication(QStringLiteral("org.example.one")));
        QVERIFY(backend.launchApplication(QStringLiteral("org.example.one")));
        QTRY_VERIFY(started.size() + failed.size() >= 1);
        QVERIFY(started.size() >= 1);
    }
};

int main(int argc, char **argv)
{
    QTemporaryDir home;
    qputenv("HOME", home.path().toLocal8Bit());
    qputenv("XDG_CONFIG_HOME", home.filePath(QStringLiteral("config")).toLocal8Bit());
    qputenv("XDG_DATA_HOME", home.filePath(QStringLiteral("data")).toLocal8Bit());
    qputenv("XDG_CACHE_HOME", home.filePath(QStringLiteral("cache")).toLocal8Bit());
    qputenv("QT_QPA_PLATFORM", "offscreen");
    QGuiApplication app(argc, argv);
    TestCapabilities test;
    return QTest::qExec(&test, argc, argv);
}

#include "test_capabilities.moc"
