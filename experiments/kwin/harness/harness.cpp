// Test-only instrumentation for the QML preview taskbar.
//
// Serves the file-based M3 control channel and observes the previews. It is
// loaded only when BLACKSWAN_M3_TEST is set and is not part of the taskbar.
//
// Frame counts come from the PipeWireSourceStream that PipeWireSourceItem
// creates as a child object. That is an internal detail, which is why it is
// confined to this test plugin.
#include <QDateTime>
#include <QDir>
#include <QElapsedTimer>
#include <QFile>
#include <QHash>
#include <QJsonArray>
#include <QJsonDocument>
#include <QJsonObject>
#include <QMouseEvent>
#include <QQmlExtensionPlugin>
#include <QQuickItem>
#include <QQuickWindow>
#include <QSGRendererInterface>
#include <QSaveFile>
#include <QSet>
#include <QTimer>

#include <pipewiresourceitem.h>
#include <pipewiresourcestream.h>
#include <kpipewire_version.h>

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

class Harness : public QObject
{
    Q_OBJECT
    Q_PROPERTY(QQuickItem *bar MEMBER m_bar NOTIFY barChanged)

public:
    explicit Harness(QObject *parent = nullptr)
        : QObject(parent)
    {
        m_clock.start();
        m_dir = qEnvironmentVariable("BLACKSWAN_RUN") + QStringLiteral("/m3");
        QDir().mkpath(m_dir);
        m_events.setFileName(m_dir + QStringLiteral("/events.jsonl"));
        (void)m_events.open(QIODevice::WriteOnly | QIODevice::Append);
        connect(&m_timer, &QTimer::timeout, this, &Harness::poll);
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

    PipeWireSourceItem *sourceOf(const QString &id)
    {
        QVariant result;
        QMetaObject::invokeMethod(m_bar, "previewOf", Q_RETURN_ARG(QVariant, result), Q_ARG(QVariant, id));
        auto *item = result.value<QObject *>();
        return item ? item->findChild<PipeWireSourceItem *>() : nullptr;
    }

    QQuickWindow *window() const
    {
        return m_bar ? m_bar->window() : nullptr;
    }

    void watch(const QJsonArray &windows)
    {
        for (const auto &w : windows) {
            const QString id = w.toObject().value(QStringLiteral("id")).toString();
            auto *source = sourceOf(id);
            if (!source)
                continue;
            auto *stream = source->findChild<PipeWireSourceStream *>();
            if (!stream || stream->property("blackswanWatched").toBool())
                continue;
            stream->setProperty("blackswanWatched", true);
            if (m_maxFps > 0)
                stream->setMaxFramerate(Fraction{quint32(m_maxFps), 1});
            connect(stream, &PipeWireSourceStream::frameReceived, this, [this, id](const PipeWireFrame &) {
                m_frames[id]++;
                m_lastFrame[id] = m_clock.elapsed();
                m_pending.insert(id);
            });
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

    Sample sampleWindow(const QImage &shot, PipeWireSourceItem *source)
    {
        const qreal dpr = window()->effectiveDevicePixelRatio();
        const QRectF r = source->mapRectToScene(source->paintedRect());
        return sampleImage(shot, QRectF(r.topLeft() * dpr, r.size() * dpr));
    }

    void poll()
    {
        if (!m_bar || !window())
            return;
        if (++m_ticks % 10 == 0)
            watch(command(QStringLiteral("list")).value(QStringLiteral("windows")).toArray());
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
            watch(windows);
            const QImage shot = id == QLatin1String("pixels") ? window()->grabWindow() : QImage();
            for (int i = 0; i < windows.size(); ++i) {
                QJsonObject w = windows[i].toObject();
                const QString wid = w.value(QStringLiteral("id")).toString();
                QJsonObject p = w.value(QStringLiteral("preview")).toObject();
                p[QStringLiteral("updates")] = double(m_frames.value(wid));
                // A preview update is a captured frame followed by a swap of the shell window.
                p[QStringLiteral("shown")] = double(m_shown.value(wid));
                if (m_lastFrame.contains(wid))
                    p[QStringLiteral("age_ms")] = double(m_clock.elapsed() - m_lastFrame.value(wid));
                if (auto *source = sourceOf(wid)) {
                    p[QStringLiteral("stream_state")] = int(source->state());
                    if (!shot.isNull() && p.value(QStringLiteral("ready")).toBool()) {
                        Sample s = sampleWindow(shot, source);
                        p[QStringLiteral("rgb")] = QJsonArray{s.r, s.g, s.b};
                        p[QStringLiteral("hash")] = double(s.hash);
                    }
                }
                w[QStringLiteral("preview")] = p;
                windows[i] = w;
            }
            state[QStringLiteral("windows")] = windows;
            state[QStringLiteral("window_frames")] = double(m_windowFrames);
            const auto api = window()->rendererInterface()->graphicsApi();
            state[QStringLiteral("graphics_api")] = api == QSGRendererInterface::OpenGL ? QStringLiteral("opengl")
                : api == QSGRendererInterface::Vulkan ? QStringLiteral("vulkan")
                : api == QSGRendererInterface::Software ? QStringLiteral("software") : QStringLiteral("other");
            hookWindow();
            return reply(seq, state);
        }
        if (verb == QLatin1String("click")) {
            const QJsonArray windows = command(QStringLiteral("list")).value(QStringLiteral("windows")).toArray();
            for (const auto &v : windows) {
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
            setSampling(id == QLatin1String("1"));
            return reply(seq, ok);
        }
        if (verb == QLatin1String("maxfps")) {
            m_maxFps = id.toInt();
            for (const auto &w : command(QStringLiteral("list")).value(QStringLiteral("windows")).toArray()) {
                auto *source = sourceOf(w.toObject().value(QStringLiteral("id")).toString());
                auto *stream = source ? source->findChild<PipeWireSourceStream *>() : nullptr;
                if (stream)
                    stream->setMaxFramerate(m_maxFps > 0 ? Fraction{quint32(m_maxFps), 1} : Fraction{});
            }
            return reply(seq, ok);
        }
        if (verb == QLatin1String("requestsize")) {
#if KPIPEWIRE_VERSION >= QT_VERSION_CHECK(6, 8, 0)
            for (const auto &w : command(QStringLiteral("list")).value(QStringLiteral("windows")).toArray()) {
                auto *source = sourceOf(w.toObject().value(QStringLiteral("id")).toString());
                auto *stream = source ? source->findChild<PipeWireSourceStream *>() : nullptr;
                if (stream)
                    stream->setRequestedSize(QSize(id.toInt(), rest.toInt()));
            }
            return reply(seq, ok);
#else
            return reply(seq, {{QStringLiteral("ok"), false}, {QStringLiteral("error"), QStringLiteral("unavailable")}});
#endif
        }
        if (verb == QLatin1String("screenshot")) {
            ok[QStringLiteral("ok")] = window()->grabWindow().save(id);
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
        if (m_hooked || !window())
            return;
        m_hooked = true;
        connect(window(), &QQuickWindow::frameSwapped, this, [this] {
            for (const QString &id : std::as_const(m_pending))
                m_shown[id]++;
            m_pending.clear();
        }, Qt::QueuedConnection);
        connect(window(), &QQuickWindow::frameSwapped, this, [this] {
            m_windowFrames++;
            if (m_sampling && !m_grabbing) {
                m_grabbing = true;
                QMetaObject::invokeMethod(this, [this] {
                    const QImage shot = window()->grabWindow();
                    const double now = wall();
                    for (const auto &v : command(QStringLiteral("list")).value(QStringLiteral("windows")).toArray()) {
                        const QString id = v.toObject().value(QStringLiteral("id")).toString();
                        auto *source = sourceOf(id);
                        if (!source || !source->isReady())
                            continue;
                        Sample s = sampleWindow(shot, source);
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

    void setSampling(bool on)
    {
        hookWindow();
        m_sampling = on;
        m_events.flush();
    }

    QQuickItem *m_bar = nullptr;
    QString m_dir;
    QTimer m_timer;
    QFile m_events;
    QHash<QString, quint64> m_frames;
    QHash<QString, quint64> m_shown;
    QHash<QString, qint64> m_lastFrame;
    QSet<QString> m_pending;
    QElapsedTimer m_clock;
    quint64 m_ticks = 0;
    quint64 m_windowFrames = 0;
    int m_maxFps = 0;
    bool m_busy = false;
    bool m_hooked = false;
    bool m_sampling = false;
    bool m_grabbing = false;
};

class HarnessPlugin : public QQmlExtensionPlugin
{
    Q_OBJECT
    Q_PLUGIN_METADATA(IID QQmlExtensionInterface_iid)

public:
    void registerTypes(const char *uri) override
    {
        qmlRegisterType<Harness>(uri, 1, 0, "Harness");
    }
};

#include "harness.moc"
