// Composition helper that supplies the production KDE launch adapters.
#pragma once

#include "launcher.h"

class ProductionLauncher : public ApplicationLauncher
{
    Q_OBJECT

public:
    explicit ProductionLauncher(QObject *parent = nullptr);
};
