// Dedicated launcher for the standalone Qt 6 shell experiment.
// Usage: blackswan-shell [Shell.qml]
#include <QCoreApplication>
#include <QDir>
#include <QFontDatabase>
#include <QGuiApplication>
#include <QIcon>
#include <QQmlApplicationEngine>
#include <QStringList>

#include "qmltypes.h"

namespace {

void loadBundledFonts()
{
    QStringList roots;
    const QString repo = qEnvironmentVariable("BLACKSWAN_REPO");
    if (!repo.isEmpty())
        roots << repo + QStringLiteral("/src/platform/fonts");
    roots << QDir(QCoreApplication::applicationDirPath()).absoluteFilePath(QStringLiteral("../../src/platform/fonts"));
    roots << QStringLiteral("/usr/share/blackswan/fonts");
    const QStringList files = {
        QStringLiteral("DMSans.ttf"),
        QStringLiteral("BodoniModa-Italic.ttf"),
        QStringLiteral("DMMono-Regular.ttf"),
    };
    for (const QString &root : roots) {
        if (!QDir(root).exists())
            continue;
        for (const QString &file : files)
            QFontDatabase::addApplicationFont(QDir(root).filePath(file));
        break;
    }
}

} // namespace

int main(int argc, char **argv)
{
    QGuiApplication app(argc, argv);
    QGuiApplication::setApplicationName(QStringLiteral("blackswan-shell"));
    QGuiApplication::setDesktopFileName(QStringLiteral("com.openstudiosco.blackswan.shell"));
    if (QIcon::themeName().isEmpty() || QIcon::themeName() == QLatin1String("hicolor"))
        QIcon::setThemeName(QStringLiteral("breeze"));
    loadBundledFonts();

    registerCaptureTypes();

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
