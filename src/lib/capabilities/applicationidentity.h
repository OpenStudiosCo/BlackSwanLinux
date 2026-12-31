// Black Swan application identity.
//
// Presentation preferences and the installed-application catalogue use the
// desktop-entry ID. Curated shortcut IDs and compositor window handles are
// separate and must not be stored as application identity.
#pragma once

#include <QString>

QString applicationIdentity(const QString &id);
bool isDesktopEntryIdentity(const QString &id);
bool isCompositorHandle(const QString &id);
