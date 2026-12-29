// QML types the shell provides as BlackSwan.Capture.
#pragma once

#include "harness.h"
#include "pipewirebridge.h"
#include "runtime.h"

#include <QtQml/qqml.h>

inline void registerCaptureTypes()
{
    qmlRegisterType<CaptureRuntime>("BlackSwan.Capture", 1, 0, "CaptureRuntime");
    qmlRegisterType<PreviewCapture>("BlackSwan.Capture", 1, 0, "PreviewCapture");
    qmlRegisterType<PipeWireBridge>("BlackSwan.Capture", 1, 0, "PipeWireBridge");
    qmlRegisterType<ScheduledHarness>("BlackSwan.Capture", 1, 0, "ScheduledHarness");
}
