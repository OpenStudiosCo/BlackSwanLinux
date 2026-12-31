#include "shortcuts.h"

QList<ShortcutCandidate> shortcutCandidates()
{
    return {
        {QStringLiteral("konsole"), {QStringLiteral("org.kde.konsole"), QStringLiteral("konsole")}},
        {QStringLiteral("dolphin"), {QStringLiteral("org.kde.dolphin"), QStringLiteral("dolphin")}},
        {QStringLiteral("firefox"), {QStringLiteral("firefox"), QStringLiteral("firefox-esr")}},
        {QStringLiteral("systemsettings"), {QStringLiteral("systemsettings"), QStringLiteral("kdesystemsettings")}},
        {QStringLiteral("kate"),
         {QStringLiteral("org.kde.kate"), QStringLiteral("kate"), QStringLiteral("org.kde.kwrite"), QStringLiteral("kwrite")}},
        {QStringLiteral("mpv"), {QStringLiteral("mpv")}},
    };
}
