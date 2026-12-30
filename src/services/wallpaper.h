// Resolves wallpaper files from the repository collection and the filesystem.
#pragma once

#include <QObject>
#include <QString>
#include <QVariantList>

class WallpaperLibrary : public QObject
{
    Q_OBJECT

public:
    explicit WallpaperLibrary(QObject *parent = nullptr);

    Q_INVOKABLE QVariantList collection() const;
    Q_INVOKABLE QString resolve(const QString &path) const;
    Q_INVOKABLE bool exists(const QString &path) const;
    Q_INVOKABLE QString recommended() const;
    Q_INVOKABLE QString defaultImage() const;
};
