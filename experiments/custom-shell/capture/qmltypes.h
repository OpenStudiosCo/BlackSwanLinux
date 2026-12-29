// QML types the shell provides as BlackSwan.Capture.
#pragma once

#include "harness.h"
#include "pipewirebridge.h"
#include "runtime.h"
#include "../services/catalog.h"
#include "../services/launcher.h"

#include <QtQml/qqml.h>

inline void registerCaptureTypes()
{
    qmlRegisterType<CaptureRuntime>("BlackSwan.Capture", 1, 0, "CaptureRuntime");
    qmlRegisterType<PreviewCapture>("BlackSwan.Capture", 1, 0, "PreviewCapture");
    qmlRegisterType<PipeWireBridge>("BlackSwan.Capture", 1, 0, "PipeWireBridge");
    qmlRegisterType<ScheduledHarness>("BlackSwan.Capture", 1, 0, "ScheduledHarness");
    qmlRegisterType<ApplicationCatalog>("BlackSwan.Services", 1, 0, "ApplicationCatalog");
    qmlRegisterType<ApplicationLauncher>("BlackSwan.Services", 1, 0, "ApplicationLauncher");
}
