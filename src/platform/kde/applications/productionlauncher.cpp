#include "productionlauncher.h"

#include "kiolaunchbackend.h"
#include "kpreferredapplications.h"

ProductionLauncher::ProductionLauncher(QObject *parent)
    : ApplicationLauncher(parent)
{
    setBackend(new KioLaunchBackend(this));
    setPreferred(new KPreferredApplications(this));
}
