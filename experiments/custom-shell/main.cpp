// Dedicated launcher for the standalone Qt 6 shell experiment.
// Usage: blackswan-shell [Shell.qml]
#include <QGuiApplication>
#include <QIcon>
#include <QQmlApplicationEngine>

#include "capture/harness.h"
#include "capture/pipewirebridge.h"
#include "capture/runtime.h"

int main(int argc, char **argv)
{
    QGuiApplication app(argc, argv);
    QGuiApplication::setApplicationName(QStringLiteral("blackswan-shell"));
    QGuiApplication::setDesktopFileName(QStringLiteral("com.openstudiosco.blackswan.shell"));
    if (QIcon::themeName().isEmpty() || QIcon::themeName() == QLatin1String("hicolor"))
        QIcon::setThemeName(QStringLiteral("breeze"));

    qmlRegisterType<CaptureRuntime>("BlackSwan.Capture", 1, 0, "CaptureRuntime");
    qmlRegisterType<PreviewCapture>("BlackSwan.Capture", 1, 0, "PreviewCapture");
    qmlRegisterType<PipeWireBridge>("BlackSwan.Capture", 1, 0, "PipeWireBridge");
    qmlRegisterType<ScheduledHarness>("BlackSwan.Capture", 1, 0, "ScheduledHarness");

    QQmlApplicationEngine engine;
    if (argc < 2) {
        qCritical("usage: blackswan-shell Shell.qml");
        return 2;
    }
    engine.setInitialProperties({{QStringLiteral("testHarness"), qEnvironmentVariable("BLACKSWAN_TEST_HARNESS")}});
    engine.load(QUrl::fromLocalFile(QString::fromLocal8Bit(argv[1])));
    if (engine.rootObjects().isEmpty())
        return 1;
    return app.exec();
}
