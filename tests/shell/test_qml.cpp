// Loads the scheduled shell's QML components on the offscreen platform.
// This checks imports, properties and roles. It is not a Wayland session test.
#include "qmltypes.h"
#include "catalog.h"
#include "launcher.h"

#include <QGuiApplication>
#include <QJsonArray>
#include <QJsonDocument>
#include <QJsonObject>
#include <QQmlComponent>
#include <QQuickItem>
#include <QQuickWindow>
#include <QQmlEngine>
#include <QTemporaryDir>
#include <QTest>

#include <memory>

namespace {
const QString Shell = QStringLiteral(BLACKSWAN_SOURCE "/src/shell");
const QString Theme = QStringLiteral(BLACKSWAN_SOURCE "/src/platform/kde/theme");
const QString Adapter = QStringLiteral(BLACKSWAN_SOURCE "/src/platform/kwin/qml");
const QString FakeAdapter = QStringLiteral(BLACKSWAN_SOURCE "/tests/shell/FakeAdapter.qml");

QUrl file(const QString &path)
{
    return QUrl::fromLocalFile(path);
}
} // namespace

class TestQml : public QObject
{
    Q_OBJECT

    QQmlEngine m_engine;

    std::unique_ptr<QObject> create(const QString &path, const QVariantMap &properties = {})
    {
        QQmlComponent component(&m_engine, file(path));
        if (!component.isReady()) {
            qWarning().noquote() << component.errorString();
            return nullptr;
        }
        std::unique_ptr<QObject> object(component.createWithInitialProperties(properties));
        if (!object)
            qWarning().noquote() << component.errorString();
        return object;
    }

private Q_SLOTS:
    void initTestCase()
    {
        registerCaptureTypes();
        m_engine.addImportPath(Adapter);
    }

    void loadsComponents_data()
    {
        QTest::addColumn<QString>("path");
        for (const char *name : {"ScheduledShell.qml", "qml/ScheduledBar.qml", "qml/ScheduledCell.qml",
                                 "qml/CaptureView.qml", "qml/StreamGraveyard.qml", "qml/TestChannel.qml",
                                 "qml/ServicesButton.qml", "qml/ServicesDrawer.qml", "PresentationShell.qml",
                                 "qml/PresentationBar.qml", "qml/PresentationCell.qml", "qml/PreviewContent.qml",
                                 "qml/PresentationControls.qml", "qml/WindowControl.qml",
                                 "qml/SystemTray.qml", "qml/QuickSettings.qml", "qml/TaskbarConfig.qml",
                                 "qml/SwanSurface.qml", "qml/Look.qml"})
            QTest::newRow(name) << Shell + QLatin1Char('/') + QLatin1String(name);
        for (const char *name : {"ThemeIcon.qml", "ThemeMenu.qml", "ThemeReview.qml"})
            QTest::newRow(name) << Theme + QLatin1Char('/') + QLatin1String(name);
        for (const char *name : {"KWinAdapter.qml", "KWinWindow.qml", "KWinPreview.qml", "CaptureStream.qml"})
            QTest::newRow(name) << Adapter + QStringLiteral("/BlackSwan/") + QLatin1String(name);
    }

    void loadsComponents()
    {
        QFETCH(QString, path);
        QQmlComponent component(&m_engine, file(path));
        QVERIFY2(component.isReady(), qPrintable(component.errorString()));
    }

    void createsShell()
    {
        auto shell = create(Shell + QStringLiteral("/ScheduledShell.qml"));
        QVERIFY(shell);
        auto *runtime = shell->findChild<CaptureRuntime *>();
        QVERIFY(runtime);
        // Without a lock service capture stays refused.
        QCOMPARE(runtime->lockState(), QStringLiteral("unknown"));
        auto *catalog = shell->findChild<ApplicationCatalog *>();
        QVERIFY(catalog);
        auto *launcher = shell->findChild<ApplicationLauncher *>();
        QVERIFY(launcher);
        QCOMPARE(launcher->catalog(), catalog);
    }

    void createsPresentationShell()
    {
        auto shell = create(Shell + QStringLiteral("/PresentationShell.qml"));
        QVERIFY(shell);
        auto *controller = shell->findChild<PresentationController *>();
        QVERIFY(controller);
        QCOMPARE(controller->defaultMode(), QStringLiteral("scale"));
        QVERIFY(!controller->debug());
        QVERIFY(shell->findChild<ApplicationLauncher *>());
    }

    void presentationRunsWithFixtureAdapter()
    {
        auto adapter = create(FakeAdapter);
        QVERIFY(adapter);
        auto shell = create(Shell + QStringLiteral("/PresentationShell.qml"),
                            {{QStringLiteral("adapter"), QVariant::fromValue(adapter.get())}});
        QVERIFY(shell);
        QCOMPARE(shell->property("adapter").value<QObject *>(), adapter.get());
        QVERIFY(shell->findChild<ApplicationLauncher *>());
        QVERIFY(shell->findChild<PresentationController *>());
    }

    void createsThemeReview()
    {
        auto review = create(Theme + QStringLiteral("/ThemeReview.qml"));
        QVERIFY(review);
        QVERIFY(!ThemeSession::instance()->applyColorScheme(QStringLiteral("BlackSwanMissing")));
        QVERIFY(!ThemeSession::instance()->applyIconTheme(QStringLiteral("blackswan-missing")));
        QVERIFY(!ThemeSession::instance()->applyFont(QStringLiteral("BlackSwan Missing"), 10));
        QVERIFY(!ThemeSession::instance()->applyFixedFont(QStringLiteral("BlackSwan Missing"), 10));
    }

    void createsCaptureStream()
    {
        PreviewCapture capture;
        auto stream = create(Adapter + QStringLiteral("/BlackSwan/CaptureStream.qml"),
                             {{QStringLiteral("capture"), QVariant::fromValue(&capture)},
                              {QStringLiteral("generation"), 1},
                              {QStringLiteral("windowId"), QString()}});
        QVERIFY(stream);
        auto *source = stream->property("source").value<QQuickItem *>();
        QVERIFY(source);
        QVERIFY(source->metaObject()->indexOfProperty("ready") >= 0);
        QVERIFY(source->metaObject()->indexOfProperty("usingDmaBuf") >= 0);
    }

    // Desktop behaviour against a stand-in window adapter, without KWin.
    void taskbarFollowsFakeAdapter()
    {
        auto adapter = create(FakeAdapter);
        QVERIFY(adapter);
        QQuickWindow window;
        window.resize(1280, 136);
        auto bar = create(Shell + QStringLiteral("/qml/PresentationBar.qml"),
                          {{QStringLiteral("adapter"), QVariant::fromValue(adapter.get())}});
        QVERIFY(bar);
        auto *item = qobject_cast<QQuickItem *>(bar.get());
        item->setParentItem(window.contentItem());
        item->setWidth(1000);
        window.show();

        auto call = [&](const char *method, const QString &id) {
            QVERIFY(QMetaObject::invokeMethod(adapter.get(), method, Q_ARG(QVariant, id)));
        };
        auto command = [&](const QString &verb, const QString &id = QString()) {
            QVariant out;
            QMetaObject::invokeMethod(bar.get(), "command", Q_RETURN_ARG(QVariant, out), Q_ARG(QVariant, verb),
                                      Q_ARG(QVariant, id), Q_ARG(QVariant, QString()));
            return QJsonDocument::fromJson(out.toString().toUtf8()).object();
        };
        auto windows = [&] { return command(QStringLiteral("list")).value(QStringLiteral("windows")).toArray(); };
        auto actions = [&] { return adapter->property("actions").toStringList(); };

        call("add", QStringLiteral("one"));
        call("add", QStringLiteral("two"));
        QCOMPARE(windows().size(), 2);
        QCOMPARE(windows()[0].toObject().value(QStringLiteral("id")).toString(), QStringLiteral("one"));

        QVERIFY(command(QStringLiteral("activate"), QStringLiteral("one")).value(QStringLiteral("ok")).toBool());
        QVERIFY(windows()[0].toObject().value(QStringLiteral("active")).toBool());
        QVERIFY(command(QStringLiteral("minimize"), QStringLiteral("one")).value(QStringLiteral("ok")).toBool());
        QVERIFY(windows()[0].toObject().value(QStringLiteral("minimized")).toBool());
        QVERIFY(command(QStringLiteral("restore"), QStringLiteral("one")).value(QStringLiteral("ok")).toBool());
        QVERIFY(!windows()[0].toObject().value(QStringLiteral("minimized")).toBool());
        QVERIFY(command(QStringLiteral("exclude"), QStringLiteral("two")).value(QStringLiteral("ok")).toBool());
        QVERIFY(command(QStringLiteral("close"), QStringLiteral("two")).value(QStringLiteral("ok")).toBool());
        QCOMPARE(windows().size(), 1);
        QCOMPARE(actions(), QStringList({"activate:one", "minimize:one", "activate:one", "close:two"}));
        call("remove", QStringLiteral("one"));
        QCOMPARE(windows().size(), 0);
        item->setParentItem(nullptr);
    }

    void taskModelProvidesUsedMembers()
    {
        auto adapter = create(Adapter + QStringLiteral("/BlackSwan/KWinAdapter.qml"));
        QVERIFY(adapter);
        auto *tasks = adapter->property("tasks").value<QObject *>();
        QVERIFY(tasks);
        // TasksModel lists its roles only with a window backend, so the
        // enumeration they come from is inspected instead.
        QQmlComponent probe(&m_engine);
        probe.setData("import QtQml\nimport org.kde.taskmanager as TaskManager\n"
                      "QtObject { function has(role) { return TaskManager.AbstractTasksModel[role] !== undefined } }",
                      QUrl());
        std::unique_ptr<QObject> roles(probe.create());
        QVERIFY2(roles, qPrintable(probe.errorString()));
        for (const char *role : {"WinIdList", "AppId", "AppName", "AppPid", "IsActive", "IsMinimized",
                                 "IsMaximized", "IsWindow", "IsExcludedFromCapture", "Geometry", "VirtualDesktops",
                                 "IsOnAllVirtualDesktops", "IsVirtualDesktopsChangeable", "IsFullScreen",
                                 "ScreenGeometry", "CanLaunchNewInstance"}) {
            QVariant found;
            QMetaObject::invokeMethod(roles.get(), "has", Q_RETURN_ARG(QVariant, found),
                                      Q_ARG(QVariant, QString::fromLatin1(role)));
            QVERIFY2(found.toBool(), role);
        }
        QStringList methods;
        for (int i = 0; i < tasks->metaObject()->methodCount(); ++i)
            methods << QString::fromLatin1(tasks->metaObject()->method(i).name());
        for (const char *method : {"makeModelIndex", "requestActivate", "requestToggleMinimized",
                                   "requestToggleMaximized", "requestClose", "requestNewInstance", "requestVirtualDesktops",
                                   "requestNewVirtualDesktop", "requestToggleExcludeFromCapture",
                                   "requestPublishDelegateGeometry"})
            QVERIFY2(methods.contains(QLatin1String(method)), method);
        auto *desktops = adapter->property("desktops").value<QObject *>();
        QVERIFY(desktops);
        QVERIFY(desktops->metaObject()->indexOfProperty("desktopIds") >= 0);
        QVERIFY(desktops->metaObject()->indexOfProperty("currentDesktop") >= 0);
    }
};

int main(int argc, char **argv)
{
    // Keep the check away from the user's session and configuration.
    QTemporaryDir home;
    qputenv("HOME", home.path().toLocal8Bit());
    qputenv("XDG_CONFIG_HOME", home.filePath(QStringLiteral("config")).toLocal8Bit());
    qputenv("XDG_DATA_HOME", home.filePath(QStringLiteral("data")).toLocal8Bit());
    qputenv("XDG_CACHE_HOME", home.filePath(QStringLiteral("cache")).toLocal8Bit());
    qputenv("XDG_STATE_HOME", home.filePath(QStringLiteral("state")).toLocal8Bit());
    qputenv("DBUS_SESSION_BUS_ADDRESS", "unix:path=/nonexistent");
    qunsetenv("BLACKSWAN_SANDBOX_LOCK");
    QGuiApplication app(argc, argv);
    TestQml test;
    return QTest::qExec(&test, argc, argv);
}

#include "test_qml.moc"
