// Test-only instrumentation for the native-qml probe, loaded inside KWin.
//
// It serves the M3 control channel. An update is counted when a WindowThumbnail
// syncs its texture after its window has reported damage.
#include "window.h"

#include <QCoreApplication>
#include <QDateTime>
#include <QDir>
#include <QFile>
#include <QHash>
#include <QIcon>
#include <QJsonArray>
#include <QJsonDocument>
#include <QJsonObject>
#include <QMouseEvent>
#include <QPointer>
#include <QQmlExtensionPlugin>
#include <QQuickItem>
#include <QQuickWindow>
#include <QSGTextureProvider>
#include <QSaveFile>
#include <QTimer>

namespace {

double wall()
{
    return QDateTime::currentMSecsSinceEpoch() / 1000.0;
}

struct Sample {
    int r = 0, g = 0, b = 0;
    quint32 hash = 2166136261u;
};

Sample sampleImage(const QImage &image, const QRectF &area)
{
    Sample s;
    QRect r = area.toAlignedRect().intersected(image.rect());
    if (r.isEmpty())
        r = image.rect();
    long sum[3] = {0, 0, 0};
    for (int i = 0; i < 4; ++i)
        for (int j = 0; j < 4; ++j) {
            QRgb p = image.pixel(r.x() + r.width() * (2 * j + 1) / 8, r.y() + r.height() * (2 * i + 1) / 8);
            sum[0] += qRed(p);
            sum[1] += qGreen(p);
            sum[2] += qBlue(p);
        }
    for (int i = 0; i < 16; ++i)
        for (int j = 0; j < 16; ++j)
            s.hash = (s.hash ^ (image.pixel(r.x() + r.width() * j / 16, r.y() + r.height() * i / 16) & 0xffffff)) * 16777619u;
    s.r = sum[0] / 16;
    s.g = sum[1] / 16;
    s.b = sum[2] / 16;
    return s;
}

} // namespace

class NativeHarness : public QObject
{
    Q_OBJECT
    Q_PROPERTY(QQuickItem *bar MEMBER m_bar NOTIFY barChanged)

public:
    explicit NativeHarness(QObject *parent = nullptr)
        : QObject(parent)
    {
        m_dir = qEnvironmentVariable("BLACKSWAN_RUN") + QStringLiteral("/m3");
        QDir().mkpath(m_dir);
        m_events.setFileName(m_dir + QStringLiteral("/events.jsonl"));
        (void)m_events.open(QIODevice::WriteOnly | QIODevice::Append);
        connect(&m_timer, &QTimer::timeout, this, &NativeHarness::poll);
        m_timer.start(20);
    }

Q_SIGNALS:
    void barChanged();

private:
    QJsonObject command(const QString &verb, const QString &id = {}, const QString &arg = {})
    {
        QVariant result;
        QMetaObject::invokeMethod(m_bar, "command", Q_RETURN_ARG(QVariant, result), Q_ARG(QVariant, verb), Q_ARG(QVariant, id),
                                  Q_ARG(QVariant, arg));
        return QJsonDocument::fromJson(result.toString().toUtf8()).object();
    }

    QQuickItem *previewOf(const QString &id)
    {
        QVariant result;
        QMetaObject::invokeMethod(m_bar, "previewOf", Q_RETURN_ARG(QVariant, result), Q_ARG(QVariant, id));
        return qobject_cast<QQuickItem *>(result.value<QObject *>());
    }

    QQuickWindow *window() const
    {
        return m_bar ? m_bar->window() : nullptr;
    }

    void refreshTargets(const QJsonArray &windows)
    {
        QList<QPair<QString, QPointer<QQuickItem>>> targets;
        for (const auto &w : windows) {
            const QString id = w.toObject().value(QStringLiteral("id")).toString();
            if (auto *p = previewOf(id))
                if (auto *t = p->findChild<QQuickItem *>(QStringLiteral("nativeThumbnail")))
                    targets.append({id, t});
        }
        if (auto *twin = window()->findChild<QQuickItem *>(QStringLiteral("nativeTwin")))
            if (auto *t = twin->findChild<QQuickItem *>(QStringLiteral("nativeThumbnail")))
                targets.append({QStringLiteral("twin"), t});
        m_targets = targets;
    }

    void hookTargets()
    {
        for (const auto &target : std::as_const(m_targets)) {
            QQuickItem *item = target.second;
            if (!item || !item->property("client").value<QObject *>())
                continue;
            QSGTextureProvider *provider = item->textureProvider();
            if (!provider || m_hooked.contains(provider))
                continue;
            m_hooked.insert(provider);
            const QString id = target.first;
            auto *client = qobject_cast<KWin::Window *>(item->property("client").value<QObject *>());
            if (!client)
                continue;
            auto dirty = std::make_shared<bool>(true);
            connect(client, &KWin::Window::damaged, provider, [dirty] { *dirty = true; });
            connect(provider, &QSGTextureProvider::textureChanged, this, [this, id, dirty] {
                if (*dirty) {
                    *dirty = false;
                    m_frames[id]++;
                }
            }, Qt::DirectConnection);
            connect(provider, &QObject::destroyed, this, [this, provider] { m_hooked.remove(provider); });
        }
    }

    void reply(const QString &seq, const QJsonObject &obj)
    {
        QSaveFile f(m_dir + QStringLiteral("/reply-") + seq + QStringLiteral(".json"));
        if (f.open(QIODevice::WriteOnly)) {
            f.write(QJsonDocument(obj).toJson(QJsonDocument::Compact));
            f.commit();
        }
        m_busy = false;
    }

    Sample samplePreview(const QImage &shot, QQuickItem *preview)
    {
        const qreal dpr = window()->effectiveDevicePixelRatio();
        const QRectF r = preview->mapRectToScene(preview->property("drawnRect").toRectF());
        return sampleImage(shot, QRectF(r.topLeft() * dpr, r.size() * dpr));
    }

    void poll()
    {
        if (!m_bar || !window())
            return;
        hookWindow();
        if (++m_ticks % 10 == 1)
            refreshTargets(command(QStringLiteral("list")).value(QStringLiteral("windows")).toArray());
        if (m_busy)
            return;
        QFile f(m_dir + QStringLiteral("/command"));
        if (!f.open(QIODevice::ReadOnly))
            return;
        const QString line = QString::fromUtf8(f.readAll()).trimmed();
        f.close();
        f.remove();
        const QString seq = line.section(QLatin1Char(' '), 0, 0);
        const QString verb = line.section(QLatin1Char(' '), 1, 1);
        const QString id = line.section(QLatin1Char(' '), 2, 2);
        const QString rest = line.section(QLatin1Char(' '), 3);
        m_busy = true;

        QJsonObject ok{{QStringLiteral("ok"), true}};
        if (verb == QLatin1String("list")) {
            QJsonObject state = command(verb);
            QJsonArray windows = state.value(QStringLiteral("windows")).toArray();
            refreshTargets(windows);
            const QImage shot = id == QLatin1String("pixels") ? window()->grabWindow() : QImage();
            for (int i = 0; i < windows.size(); ++i) {
                QJsonObject w = windows[i].toObject();
                const QString wid = w.value(QStringLiteral("id")).toString();
                QJsonObject p = w.value(QStringLiteral("preview")).toObject();
                p[QStringLiteral("updates")] = double(m_frames.value(wid));
                auto *preview = previewOf(wid);
                if (preview && !shot.isNull() && p.value(QStringLiteral("ready")).toBool()) {
                    Sample s = samplePreview(shot, preview);
                    p[QStringLiteral("rgb")] = QJsonArray{s.r, s.g, s.b};
                    p[QStringLiteral("hash")] = double(s.hash);
                }
                w[QStringLiteral("preview")] = p;
                if (preview)
                    if (auto *handle = preview->property("handle").value<QObject *>())
                        w[QStringLiteral("icon")] = handle->property("icon").value<QIcon>().isNull() ? QString() : QStringLiteral("window");
                windows[i] = w;
            }
            state[QStringLiteral("windows")] = windows;
            state[QStringLiteral("window_frames")] = double(m_windowFrames);
            return reply(seq, state);
        }
        if (verb == QLatin1String("click")) {
            for (const auto &v : command(QStringLiteral("list")).value(QStringLiteral("windows")).toArray()) {
                const QJsonObject w = v.toObject();
                if (w.value(QStringLiteral("id")).toString() != id)
                    continue;
                const QJsonArray c = w.value(QStringLiteral("cell")).toArray();
                const QPointF at(c[0].toDouble() + c[2].toDouble() / 2, c[1].toDouble() + c[3].toDouble() / 2);
                const Qt::MouseButton button = rest == QLatin1String("3") ? Qt::RightButton : rest == QLatin1String("2") ? Qt::MiddleButton : Qt::LeftButton;
                QMouseEvent press(QEvent::MouseButtonPress, at, window()->mapToGlobal(at), button, button, Qt::NoModifier);
                QMouseEvent release(QEvent::MouseButtonRelease, at, window()->mapToGlobal(at), button, Qt::NoButton, Qt::NoModifier);
                QCoreApplication::sendEvent(window(), &press);
                QCoreApplication::sendEvent(window(), &release);
                return reply(seq, ok);
            }
            return reply(seq, {{QStringLiteral("ok"), false}});
        }
        if (verb == QLatin1String("sampling")) {
            m_sampling = id == QLatin1String("1");
            m_events.flush();
            return reply(seq, ok);
        }
        if (verb == QLatin1String("duplicate")) {
            window()->setProperty("duplicateId", id);
            return reply(seq, ok);
        }
        if (verb == QLatin1String("twin")) {
            auto *twin = window()->findChild<QQuickItem *>(QStringLiteral("nativeTwin"));
            ok[QStringLiteral("found")] = twin != nullptr;
            ok[QStringLiteral("ready")] = twin && twin->property("ready").toBool();
            ok[QStringLiteral("updates")] = double(m_frames.value(QStringLiteral("twin")));
            if (twin && id == QLatin1String("pixels")) {
                Sample s = samplePreview(window()->grabWindow(), twin);
                ok[QStringLiteral("rgb")] = QJsonArray{s.r, s.g, s.b};
                ok[QStringLiteral("hash")] = double(s.hash);
            }
            return reply(seq, ok);
        }
        if (verb == QLatin1String("host")) {
            const QRect g = window()->geometry();
            ok[QStringLiteral("geometry")] = QJsonArray{g.x(), g.y(), g.width(), g.height()};
            ok[QStringLiteral("exposed")] = window()->isExposed();
            return reply(seq, ok);
        }
        if (verb == QLatin1String("menu")) {
            command(verb, id);
            QTimer::singleShot(300, this, [this, seq, verb, id] {
                reply(seq, command(verb, id));
            });
            return;
        }
        reply(seq, command(verb, id, rest));
    }

    void hookWindow()
    {
        if (m_windowHooked)
            return;
        m_windowHooked = true;
        connect(window(), &QQuickWindow::afterSynchronizing, this, [this] { hookTargets(); }, Qt::DirectConnection);
        connect(window(), &QQuickWindow::frameSwapped, this, [this] {
            m_windowFrames++;
            if (m_sampling && !m_grabbing) {
                m_grabbing = true;
                QMetaObject::invokeMethod(this, [this] {
                    if (!window())
                        return;
                    const QImage shot = window()->grabWindow();
                    const double now = wall();
                    for (const auto &v : command(QStringLiteral("list")).value(QStringLiteral("windows")).toArray()) {
                        const QString id = v.toObject().value(QStringLiteral("id")).toString();
                        auto *preview = previewOf(id);
                        if (!preview || !preview->property("ready").toBool())
                            continue;
                        Sample s = samplePreview(shot, preview);
                        const int level = (s.r + s.g + s.b) / 3 > 128;
                        m_events.write(QStringLiteral("{\"event\":\"sample\",\"id\":\"%1\",\"wall\":%2,\"level\":%3,\"updates\":%4}\n")
                                           .arg(id)
                                           .arg(now, 0, 'f', 4)
                                           .arg(level)
                                           .arg(m_frames.value(id))
                                           .toUtf8());
                    }
                    m_grabbing = false;
                }, Qt::QueuedConnection);
            }
        });
    }

    QQuickItem *m_bar = nullptr;
    QString m_dir;
    QTimer m_timer;
    QFile m_events;
    QList<QPair<QString, QPointer<QQuickItem>>> m_targets;
    QSet<QObject *> m_hooked;
    QHash<QString, quint64> m_frames;
    quint64 m_ticks = 0;
    quint64 m_windowFrames = 0;
    bool m_busy = false;
    bool m_windowHooked = false;
    bool m_sampling = false;
    bool m_grabbing = false;
};

class NativeHarnessPlugin : public QQmlExtensionPlugin
{
    Q_OBJECT
    Q_PLUGIN_METADATA(IID QQmlExtensionInterface_iid)

public:
    void registerTypes(const char *uri) override
    {
        qmlRegisterType<NativeHarness>(uri, 1, 0, "NativeHarness");
    }
};

#include "nativeharness.moc"
