// Applies appearance settings through the KDE System Settings modules.
//
//   kcm_apply colors <scheme> [accent]
//   kcm_apply icons <theme>
//   kcm_apply fonts <family> <points> [fixed family]
//   kcm_apply animations <factor>
//
// Each module is loaded as System Settings loads it, changed through the
// properties its page binds to, and saved with the call Apply makes.
#include <KPluginMetaData>
#include <KQuickConfigModule>
#include <KQuickConfigModuleLoader>
#include <QApplication>
#include <QColor>
#include <QFont>
#include <QMetaObject>
#include <QQmlEngine>
#include <QTimer>

#include <memory>

namespace {

QObject *child(QObject *owner, const char *name)
{
    return owner->property(name).value<QObject *>();
}

bool set(QObject *owner, const char *name, const QVariant &value)
{
    if (!owner || !owner->setProperty(name, value)) {
        qCritical("cannot set %s", name);
        return false;
    }
    return true;
}

} // namespace

int main(int argc, char **argv)
{
    QApplication app(argc, argv);
    const QStringList args = app.arguments().mid(1);
    if (args.size() < 2) {
        qCritical("usage: kcm_apply colors|icons|fonts value...");
        return 2;
    }
    const QString kind = args[0];
    const KPluginMetaData data(QStringLiteral("plasma/kcms/systemsettings/kcm_") + kind);
    auto engine = std::make_shared<QQmlEngine>();
    auto loaded = KQuickConfigModuleLoader::loadModule(data, nullptr, {}, engine);
    std::unique_ptr<KQuickConfigModule> kcm(loaded.plugin);
    if (!kcm) {
        qCritical("cannot load kcm_%s: %s", qPrintable(kind), qPrintable(loaded.errorString));
        return 1;
    }
    // The page and the settings objects are set up once the module's UI exists.
    if (!kcm->mainUi()) {
        qCritical("cannot create kcm_%s: %s", qPrintable(kind), qPrintable(kcm->errorString()));
        return 1;
    }
    app.processEvents();
    QMetaObject::invokeMethod(kcm.get(), "load");
    app.processEvents();

    bool ok = false;
    if (kind == QLatin1String("colors")) {
        ok = set(child(kcm.get(), "model"), "selectedScheme", args[1]);
        if (ok && args.size() > 2) {
            // The page restores the last custom colour when it switches to a custom accent.
            const QColor accent(args[2]);
            ok = set(kcm.get(), "lastUsedCustomAccentColor", accent) && set(kcm.get(), "accentColor", accent);
        }
    } else if (kind == QLatin1String("icons")) {
        ok = set(child(kcm.get(), "iconsSettings"), "theme", args[1]);
    } else if (kind == QLatin1String("animations")) {
        ok = set(child(kcm.get(), "globalsSettings"), "animationDurationFactor", args[1].toDouble());
    } else if (kind == QLatin1String("fonts") && args.size() > 2) {
        QObject *fonts = child(kcm.get(), "fontsSettings");
        const int points = args[2].toInt();
        ok = set(fonts, "font", QFont(args[1], points))
            && set(fonts, "smallestReadableFont", QFont(args[1], qMax(4, points - 2)));
        if (ok && args.size() > 3)
            ok = set(fonts, "fixed", QFont(args[3], points));
    }
    if (!ok)
        return 1;
    app.processEvents();
    if (!kcm->needsSave()) {
        qCritical("kcm_%s has nothing to apply", qPrintable(kind));
        return 1;
    }
    QMetaObject::invokeMethod(kcm.get(), "save");
    // Let deferred writes and signals leave before the module is destroyed.
    QTimer::singleShot(500, &app, &QCoreApplication::quit);
    app.exec();
    kcm.reset();
    return 0;
}
