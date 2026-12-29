// QML types the shell provides as BlackSwan.Capture.
#pragma once

#include "harness.h"
#include "pipewirebridge.h"
#include "runtime.h"
#include "../services/catalog.h"
#include "../services/launcher.h"
#include "../presentation/controller.h"
#include "../theme/themesession.h"

#include <QtQml/QQmlEngine>
#include <QtQml/qqml.h>

inline void registerCaptureTypes()
{
    qmlRegisterType<CaptureRuntime>("BlackSwan.Capture", 1, 0, "CaptureRuntime");
    qmlRegisterType<PreviewCapture>("BlackSwan.Capture", 1, 0, "PreviewCapture");
    qmlRegisterType<PipeWireBridge>("BlackSwan.Capture", 1, 0, "PipeWireBridge");
    qmlRegisterType<ScheduledHarness>("BlackSwan.Capture", 1, 0, "ScheduledHarness");
    qmlRegisterType<ApplicationCatalog>("BlackSwan.Services", 1, 0, "ApplicationCatalog");
    qmlRegisterType<ApplicationLauncher>("BlackSwan.Services", 1, 0, "ApplicationLauncher");
    qmlRegisterType<PresentationController>("BlackSwan.Presentation", 1, 0, "PresentationController");
    qmlRegisterType<PresentationWindow>("BlackSwan.Presentation", 1, 0, "PresentationWindow");
    qmlRegisterSingletonType<ThemeSession>("BlackSwan.Theme", 1, 0, "ThemeSession", [](QQmlEngine *, QJSEngine *) -> QObject * {
        ThemeSession *session = ThemeSession::instance();
        QQmlEngine::setObjectOwnership(session, QQmlEngine::CppOwnership);
        return session;
    });
}
