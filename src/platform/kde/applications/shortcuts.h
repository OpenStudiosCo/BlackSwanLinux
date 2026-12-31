// Curated Black Swan shortcuts mapped onto desktop-entry IDs.
#pragma once

#include <QList>
#include <QString>
#include <QStringList>

struct ShortcutCandidate {
    QString id;
    QStringList desktopIds;
};

QList<ShortcutCandidate> shortcutCandidates();
