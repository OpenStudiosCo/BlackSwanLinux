#include "wallpaper.h"

#include <QDir>
#include <QFileInfo>
#include <QUrl>

namespace {

QStringList searchRoots()
{
    QStringList roots;
    const QString repo = qEnvironmentVariable("BLACKSWAN_REPO");
    if (!repo.isEmpty())
        roots << repo + QStringLiteral("/wallpapers");
    roots << QStringLiteral("/home/repo/wallpapers");
    roots << QDir::homePath() + QStringLiteral("/BlackSwanLinux/wallpapers");
    roots << QStringLiteral("/usr/share/blackswan/wallpapers");
    roots.removeDuplicates();
    return roots;
}

QString collectionDir()
{
    for (const QString &root : searchRoots()) {
        if (QDir(root).exists())
            return root;
    }
    return {};
}

} // namespace

WallpaperLibrary::WallpaperLibrary(QObject *parent)
    : QObject(parent)
{
}

QVariantList WallpaperLibrary::collection() const
{
    QVariantList items;
    const QString dir = collectionDir();
    if (dir.isEmpty())
        return items;
    const QFileInfoList files = QDir(dir).entryInfoList(
        {QStringLiteral("*.jpg"), QStringLiteral("*.jpeg"), QStringLiteral("*.png"), QStringLiteral("*.JPG"),
         QStringLiteral("*.JPEG"), QStringLiteral("*.PNG")},
        QDir::Files, QDir::Name);
    for (const QFileInfo &file : files) {
        items << QVariantMap{
            {QStringLiteral("id"), file.fileName()},
            {QStringLiteral("name"), file.completeBaseName()},
            {QStringLiteral("path"), file.absoluteFilePath()},
            {QStringLiteral("url"), QUrl::fromLocalFile(file.absoluteFilePath()).toString()},
        };
    }
    return items;
}

QString WallpaperLibrary::resolve(const QString &path) const
{
    if (path.isEmpty())
        return {};
    QString local = path;
    if (local.startsWith(QLatin1String("file:")))
        local = QUrl(local).toLocalFile();
    const QFileInfo direct(local);
    if (direct.isAbsolute() && direct.exists())
        return direct.absoluteFilePath();
    for (const QString &root : searchRoots()) {
        const QFileInfo nested(root + QLatin1Char('/') + local);
        if (nested.exists())
            return nested.absoluteFilePath();
        const QFileInfo named(root + QLatin1Char('/') + QFileInfo(local).fileName());
        if (named.exists())
            return named.absoluteFilePath();
    }
    return {};
}

bool WallpaperLibrary::exists(const QString &path) const
{
    return !resolve(path).isEmpty();
}

QString WallpaperLibrary::recommended() const
{
    return resolve(QStringLiteral("DSC_0080.JPG"));
}

QString WallpaperLibrary::defaultImage() const
{
    const QString recommendedPath = recommended();
    if (!recommendedPath.isEmpty())
        return recommendedPath;
    const QVariantList items = collection();
    return items.isEmpty() ? QString() : items.constFirst().toMap().value(QStringLiteral("path")).toString();
}
