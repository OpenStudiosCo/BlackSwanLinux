// Checks desktop-entry discovery and command parsing without a compositor.
#include "catalog.h"
#include "desktopfile.h"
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
        qputenv("XDG_CURRENT_DESKTOP", "BlackSwan:KDE");
        qputenv("PATH", QByteArray("/usr/bin:/bin"));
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

        ApplicationCatalog catalog;
        catalog.setSearchPaths({m_data.filePath(QStringLiteral("applications"))});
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
    }

    void readsNewWindowActions()
    {
        const QString path = writeEntry(QStringLiteral("org.kde.konsole"),
                                        QStringLiteral("[Desktop Entry]\nType=Application\nName=Konsole\n"
                                                       "Exec=/bin/sh\nActions=NewWindow;NewTab;\n\n"
                                                       "[Desktop Action NewWindow]\nName=Open a New Window\n"
                                                       "Exec=/bin/sh\n\n"
                                                       "[Desktop Action NewTab]\nName=New Tab\nExec=/bin/true\n"));
        const DesktopEntry entry = readDesktopEntry(path);
        QCOMPARE(entry.actions, QStringList({QStringLiteral("NewWindow"), QStringLiteral("NewTab")}));
        QCOMPARE(desktopNewWindowExec(entry), QStringLiteral("/bin/sh"));
        QVERIFY(desktopCanOpenNewWindow(entry));

        const QString single = writeEntry(QStringLiteral("org.example.single"),
                                          QStringLiteral("[Desktop Entry]\nType=Application\nName=Single\n"
                                                         "Exec=/bin/sh\nSingleMainWindow=true\n"));
        QVERIFY(!desktopCanOpenNewWindow(readDesktopEntry(single)));
    }

    void launchRejectsUnknownIds()
    {
        ApplicationCatalog catalog;
        catalog.setSearchPaths({m_data.filePath(QStringLiteral("applications"))});
        catalog.setWorkloadBinary(QStringLiteral("/no/such/glwork"));
        ApplicationLauncher launcher;
        launcher.setCatalog(&catalog);
        QVERIFY(!launcher.launch(QStringLiteral("firefox")));
        QVERIFY(launcher.launch(QStringLiteral("konsole")));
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
