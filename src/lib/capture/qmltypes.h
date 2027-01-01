// QML types the shell provides as BlackSwan.Capture.
#pragma once

#include "harness.h"
#include "pipewirebridge.h"
#include "runtime.h"
#include "catalog.h"
#include "kpreferredapplications.h"
#include "kservicecatalogue.h"
#include "productionlauncher.h"
#include "systemmonitor.h"
#include "wallpaper.h"
#include "controller.h"
#include "desktopconfig.h"
#include "relationships.h"
#include "taskbarlayout.h"
#include "popupplacement.h"
#include "taskbarmetrics.h"
#include "taskbarorganisation.h"
#include "showdesktop.h"
#include "themesession.h"
#include "audioprovider.h"
#include "networkprovider.h"
#include "powerprovider.h"
#include "statusnotifierhost.h"
#include "desktopsession.h"

#include <QtQml/QQmlEngine>
#include <QtQml/qqml.h>

inline void registerCaptureTypes()
{
    qmlRegisterType<CaptureRuntime>("BlackSwan.Capture", 1, 0, "CaptureRuntime");
    qmlRegisterType<PreviewCapture>("BlackSwan.Capture", 1, 0, "PreviewCapture");
    qmlRegisterType<PipeWireBridge>("BlackSwan.Capture", 1, 0, "PipeWireBridge");
    qmlRegisterType<ScheduledHarness>("BlackSwan.Capture", 1, 0, "ScheduledHarness");
    qmlRegisterType<ApplicationCatalog>("BlackSwan.Services", 1, 0, "ApplicationCatalog");
    qmlRegisterType<KServiceCatalogue>("BlackSwan.Services", 1, 0, "ApplicationCatalogue");
    qmlRegisterType<KServiceCatalogue>("BlackSwan.Services", 1, 0, "ApplicationInventory");
    qmlRegisterType<ProductionLauncher>("BlackSwan.Services", 1, 0, "ApplicationLauncher");
    qmlRegisterType<KPreferredApplications>("BlackSwan.Services", 1, 0, "PreferredApplications");
    qmlRegisterType<SystemMonitor>("BlackSwan.Services", 1, 0, "SystemMonitor");
    qmlRegisterType<WallpaperLibrary>("BlackSwan.Services", 1, 0, "WallpaperLibrary");
    qmlRegisterType<PresentationController>("BlackSwan.Presentation", 1, 0, "PresentationController");
    qmlRegisterType<PresentationWindow>("BlackSwan.Presentation", 1, 0, "PresentationWindow");
    qmlRegisterType<TaskbarLayout>("BlackSwan.Presentation", 1, 0, "TaskbarLayout");
    qmlRegisterType<PopupPlacement>("BlackSwan.Presentation", 1, 0, "PopupPlacement");
    qmlRegisterType<TaskbarMetrics>("BlackSwan.Presentation", 1, 0, "TaskbarMetrics");
    qmlRegisterType<TaskbarOrganisation>("BlackSwan.Presentation", 1, 0, "TaskbarOrganisation");
    qmlRegisterType<ShowDesktop>("BlackSwan.Session", 1, 0, "ShowDesktop");
    qmlRegisterType<RelationModel>("BlackSwan.Services", 1, 0, "RelationModel");
    qmlRegisterSingletonType<DesktopConfig>("BlackSwan.Config", 1, 0, "DesktopConfig", [](QQmlEngine *, QJSEngine *) -> QObject * {
        auto *config = new DesktopConfig;
        QQmlEngine::setObjectOwnership(config, QQmlEngine::CppOwnership);
        return config;
    });
    qmlRegisterSingletonType<ThemeSession>("BlackSwan.Theme", 1, 0, "ThemeSession", [](QQmlEngine *, QJSEngine *) -> QObject * {
        ThemeSession *session = ThemeSession::instance();
        QQmlEngine::setObjectOwnership(session, QQmlEngine::CppOwnership);
        return session;
    });
    qmlRegisterUncreatableType<AudioProvider>("BlackSwan.Session", 1, 0, "AudioProvider", QStringLiteral("Audio state"));
    qmlRegisterUncreatableType<NetworkProvider>("BlackSwan.Session", 1, 0, "NetworkProvider", QStringLiteral("Network state"));
    qmlRegisterUncreatableType<PowerProvider>("BlackSwan.Session", 1, 0, "PowerProvider", QStringLiteral("Power state"));
    qmlRegisterUncreatableType<StatusNotifierHost>("BlackSwan.Session", 1, 0, "StatusNotifierHost", QStringLiteral("Tray items"));
    qmlRegisterSingletonType<DesktopSession>("BlackSwan.Session", 1, 0, "DesktopSession", [](QQmlEngine *, QJSEngine *) -> QObject * {
        DesktopSession *session = DesktopSession::instance();
        QQmlEngine::setObjectOwnership(session, QQmlEngine::CppOwnership);
        return session;
    });
}
