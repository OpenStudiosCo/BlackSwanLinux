// Checks desktop-entry discovery and launching through the Black Swan catalogue.
#include "catalog.h"
#include "desktopfile.h"
#include "fixturecatalogue.h"
#include "kservicecatalogue.h"
#include "launcher.h"

#include <QDir>
#include <QFile>
#include <QGuiApplication>
#include <QTemporaryDir>
#include <QTest>

class TestServices : public QObject
{
    Q_OBJECT

    QTemporaryDir m_data;

    QString writeEntry(const QString &id, const QString &body)
    {
        const QString dir = m_data.filePath(QStringLiteral("applications"));
        QDir().mkpath(dir);
        const QString path = dir + QLatin1Char('/') + id + QStringLiteral(".desktop");
        QFile file(path);
        if (!file.open(QIODevice::WriteOnly | QIODevice::Text))
            return {};
        file.write(body.toUtf8());
        return path;
    }

private Q_SLOTS:
    void initTestCase()
    {
        QVERIFY(m_data.isValid());
        QDir().mkpath(m_data.filePath(QStringLiteral("applications")));
        QDir().mkpath(m_data.filePath(QStringLiteral("cache")));
        qputenv("XDG_CURRENT_DESKTOP", "BlackSwan:KDE");
        qputenv("PATH", QByteArray("/usr/bin:/bin"));
        qputenv("XDG_DATA_HOME", m_data.path().toUtf8());
        qputenv("XDG_DATA_DIRS", m_data.path().toUtf8());
        qputenv("XDG_CACHE_HOME", m_data.filePath(QStringLiteral("cache")).toUtf8());
    }

    void parsesExecFieldCodes()
    {
        QCOMPARE(desktopExecCommand(QStringLiteral("kate -b %U")), QStringList({QStringLiteral("kate"), QStringLiteral("-b")}));
        QCOMPARE(desktopExecCommand(QStringLiteral("firefox %u")), QStringList({QStringLiteral("firefox")}));
        QCOMPARE(desktopExecCommand(QStringLiteral("mpv --player-operation-mode=pseudo-gui -- %U")),
                 QStringList({QStringLiteral("mpv"), QStringLiteral("--player-operation-mode=pseudo-gui"), QStringLiteral("--")}));
    }

    void listsAvailableAndOmitsMissing()
    {
        QVERIFY(!writeEntry(QStringLiteral("org.kde.konsole"),
                            QStringLiteral("[Desktop Entry]\nType=Application\nName=Konsole\nExec=/bin/sh\nIcon=utilities-terminal\n"))
                     .isEmpty());
        writeEntry(QStringLiteral("org.kde.dolphin"),
                   QStringLiteral("[Desktop Entry]\nType=Application\nName=Dolphin\nExec=/no/such/dolphin\n"));
        writeEntry(QStringLiteral("firefox"),
                   QStringLiteral("[Desktop Entry]\nType=Application\nName=Firefox\nHidden=true\nExec=/bin/sh\n"));
        writeEntry(QStringLiteral("systemsettings"),
                   QStringLiteral("[Desktop Entry]\nType=Application\nName=System Settings\nExec=/bin/sh\nOnlyShowIn=KDE;\n"));
        writeEntry(QStringLiteral("org.kde.kwrite"),
                   QStringLiteral("[Desktop Entry]\nType=Application\nName=KWrite\nExec=/bin/sh\nIcon=kwrite\n"));
        writeEntry(QStringLiteral("hidden-display"),
                   QStringLiteral("[Desktop Entry]\nType=Application\nName=HiddenDisplay\nExec=/bin/sh\nNoDisplay=true\n"));
        QDir().mkpath(m_data.filePath(QStringLiteral("applications/kde")));
        QFile nested(m_data.filePath(QStringLiteral("applications/kde/org.example.nested.desktop")));
        QVERIFY(nested.open(QIODevice::WriteOnly | QIODevice::Text));
        nested.write("[Desktop Entry]\nType=Application\nName=Nested\nExec=/bin/sh\n");
        nested.close();

        KServiceCatalogue catalogue;
        catalogue.setSearchPaths({m_data.filePath(QStringLiteral("applications"))});
        QVERIFY(catalogue.available());
        QVERIFY(!catalogue.application(QStringLiteral("org.kde.konsole")).isEmpty());
        QVERIFY(catalogue.application(QStringLiteral("org.kde.dolphin")).isEmpty());
        QVERIFY(catalogue.application(QStringLiteral("firefox")).isEmpty());
        QVERIFY(catalogue.application(QStringLiteral("hidden-display")).isEmpty());
        QVERIFY(!catalogue.application(QStringLiteral("org.example.nested")).isEmpty()
                || !catalogue.application(QStringLiteral("kde-org.example.nested")).isEmpty());
        QVERIFY(!catalogue.application(QStringLiteral("org.kde.konsole")).contains(QStringLiteral("path")));
        QVERIFY(!catalogue.application(QStringLiteral("org.kde.konsole")).contains(QStringLiteral("exec")));

        ApplicationCatalog catalog;
        catalog.setCatalogue(&catalogue);
        catalog.setWorkloadBinary(QStringLiteral("/no/such/glwork"));

        QStringList ids;
        for (const QVariant &value : catalog.applications())
            ids << value.toMap().value(QStringLiteral("id")).toString();
        QCOMPARE(ids, QStringList({QStringLiteral("konsole"), QStringLiteral("systemsettings"), QStringLiteral("kate")}));
        QCOMPARE(catalog.application(QStringLiteral("konsole")).value(QStringLiteral("name")).toString(), QStringLiteral("Konsole"));
        QCOMPARE(catalog.application(QStringLiteral("kate")).value(QStringLiteral("name")).toString(), QStringLiteral("KWrite"));
        QVERIFY(catalog.application(QStringLiteral("dolphin")).isEmpty());
        QVERIFY(catalog.application(QStringLiteral("firefox")).isEmpty());
        QVERIFY(catalog.application(QStringLiteral("mpv")).isEmpty());
        QVERIFY(catalog.application(QStringLiteral("gl-cube")).isEmpty());
        QVERIFY(!catalog.application(QStringLiteral("konsole")).contains(QStringLiteral("exec")));
    }

    void readsNewWindowActions()
    {
        writeEntry(QStringLiteral("org.kde.konsole"),
                   QStringLiteral("[Desktop Entry]\nType=Application\nName=Konsole\n"
                                  "Exec=/bin/sh\nActions=NewWindow;NewTab;\n\n"
                                  "[Desktop Action NewWindow]\nName=Open a New Window\n"
                                  "Exec=/bin/sh\n\n"
                                  "[Desktop Action NewTab]\nName=New Tab\nExec=/bin/true\n"));
        writeEntry(QStringLiteral("org.example.single"),
                   QStringLiteral("[Desktop Entry]\nType=Application\nName=Single\n"
                                  "Exec=/bin/sh\nSingleMainWindow=true\n"));

        KServiceCatalogue catalogue;
        catalogue.setSearchPaths({m_data.filePath(QStringLiteral("applications"))});
        ApplicationLauncher launcher;
        launcher.setCatalogue(&catalogue);
        QVERIFY(launcher.canOpenNewWindow(QStringLiteral("org.kde.konsole")));
        QVERIFY(!launcher.canOpenNewWindow(QStringLiteral("org.example.single")));
    }

    void launchRejectsUnknownIds()
    {
        writeEntry(QStringLiteral("org.kde.konsole"),
                   QStringLiteral("[Desktop Entry]\nType=Application\nName=Konsole\nExec=/bin/sh\n"));
        KServiceCatalogue catalogue;
        catalogue.setSearchPaths({m_data.filePath(QStringLiteral("applications"))});
        ApplicationCatalog catalog;
        catalog.setCatalogue(&catalogue);
        catalog.setWorkloadBinary(QStringLiteral("/no/such/glwork"));
        ApplicationLauncher launcher;
        launcher.setCatalog(&catalog);
        launcher.setCatalogue(&catalogue);
        QVERIFY(!launcher.launch(QStringLiteral("firefox")));
        QVERIFY(launcher.launch(QStringLiteral("konsole")));
        QVERIFY(launcher.launchApplication(QStringLiteral("org.kde.konsole")));
    }

    void fixtureCatalogueCanReplaceProductionAdapter()
    {
        FixtureCatalogue fixture;
        fixture.setEntries({QVariantMap{{QStringLiteral("id"), QStringLiteral("org.example.fixture")},
                                        {QStringLiteral("name"), QStringLiteral("Fixture")},
                                        {QStringLiteral("comment"), QString()},
                                        {QStringLiteral("icon"), QStringLiteral("application-x-executable")},
                                        {QStringLiteral("kind"), QStringLiteral("graphical")}}},
                           {{QStringLiteral("org.example.fixture"),
                             QVariantMap{{QStringLiteral("kind"), QStringLiteral("desktop")},
                                         {QStringLiteral("exec"), QStringLiteral("/bin/true")},
                                         {QStringLiteral("terminal"), false}}}});
        ApplicationCatalog catalog;
        catalog.setCatalogue(&fixture);
        catalog.setWorkloadBinary(QStringLiteral("/no/such/glwork"));
        QCOMPARE(fixture.search(QStringLiteral("fix")).size(), 1);
        ApplicationLauncher launcher;
        launcher.setCatalogue(&fixture);
        QVERIFY(launcher.launchApplication(QStringLiteral("org.example.fixture")));
        fixture.setUnavailable(QStringLiteral("fixture failed"));
        QVERIFY(!fixture.available());
        QVERIFY(!launcher.launchApplication(QStringLiteral("org.example.fixture")));
    }
};

int main(int argc, char **argv)
{
    qputenv("QT_QPA_PLATFORM", "offscreen");
    QGuiApplication app(argc, argv);
    TestServices test;
    return QTest::qExec(&test, argc, argv);
}

#include "test_services.moc"
