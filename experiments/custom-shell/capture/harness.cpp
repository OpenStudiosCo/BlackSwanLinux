#include "harness.h"

#include <QDateTime>
#include <QDir>
#include <QImage>
#include <QJsonArray>
#include <QJsonDocument>
#include <QQuickWindow>
#include <QSGRendererInterface>
#include <QSaveFile>

namespace {

struct Sample {
    int r = 0, g = 0, b = 0;
    quint32 hash = 2166136261u;
};

Sample sampleImage(const QImage &image, const QJsonArray &drawn, qreal dpr)
{
    Sample s;
    QRect r = QRectF(drawn[0].toDouble() * dpr, drawn[1].toDouble() * dpr, drawn[2].toDouble() * dpr,
                     drawn[3].toDouble() * dpr).toAlignedRect().intersected(image.rect());
    if (r.isEmpty())
        return s;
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

ScheduledHarness::ScheduledHarness(QObject *parent)
    : QObject(parent)
{
    m_dir = qEnvironmentVariable("BLACKSWAN_RUN") + QStringLiteral("/m3");
    QDir().mkpath(m_dir);
    m_events.setFileName(m_dir + QStringLiteral("/events.jsonl"));
    (void)m_events.open(QIODevice::WriteOnly | QIODevice::Append);
    connect(&m_timer, &QTimer::timeout, this, &ScheduledHarness::poll);
    m_timer.start(20);
}

QJsonObject ScheduledHarness::command(const QString &verb, const QString &id, const QString &arg)
{
    QVariant result;
    QMetaObject::invokeMethod(m_bar, "command", Q_RETURN_ARG(QVariant, result), Q_ARG(QVariant, verb), Q_ARG(QVariant, id),
                              Q_ARG(QVariant, arg));
    return QJsonDocument::fromJson(result.toString().toUtf8()).object();
}

void ScheduledHarness::reply(const QString &seq, const QJsonObject &obj)
{
    QSaveFile f(m_dir + QStringLiteral("/reply-") + seq + QStringLiteral(".json"));
    if (f.open(QIODevice::WriteOnly)) {
        f.write(QJsonDocument(obj).toJson(QJsonDocument::Compact));
        f.commit();
    }
}

void ScheduledHarness::poll()
{
    if (!m_bar || !m_bar->window())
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
    QQuickWindow *window = m_bar->window();

    if (verb == QLatin1String("list")) {
        QJsonObject state = command(verb);
        if (id == QLatin1String("pixels")) {
            const QImage shot = window->grabWindow();
            QJsonArray windows = state.value(QStringLiteral("windows")).toArray();
            for (int i = 0; i < windows.size(); ++i) {
                QJsonObject w = windows[i].toObject();
                QJsonObject p = w.value(QStringLiteral("preview")).toObject();
                Sample s = sampleImage(shot, p.value(QStringLiteral("drawn")).toArray(), window->effectiveDevicePixelRatio());
                p[QStringLiteral("rgb")] = QJsonArray{s.r, s.g, s.b};
                p[QStringLiteral("hash")] = double(s.hash);
                w[QStringLiteral("preview")] = p;
                windows[i] = w;
            }
            state[QStringLiteral("windows")] = windows;
        }
        const auto api = window->rendererInterface()->graphicsApi();
        state[QStringLiteral("graphics_api")] = api == QSGRendererInterface::OpenGL ? QStringLiteral("opengl")
            : api == QSGRendererInterface::Vulkan ? QStringLiteral("vulkan")
            : api == QSGRendererInterface::Software ? QStringLiteral("software") : QStringLiteral("other");
        return reply(seq, state);
    }
    if (verb == QLatin1String("sampling")) {
        hook();
        m_sampling = id == QLatin1String("1");
        m_events.flush();
        return reply(seq, {{QStringLiteral("ok"), true}});
    }
    if (verb == QLatin1String("screenshot"))
        return reply(seq, {{QStringLiteral("ok"), window->grabWindow().save(id)}});
    reply(seq, command(verb, id, rest));
}

void ScheduledHarness::hook()
{
    if (m_hooked)
        return;
    m_hooked = true;
    connect(m_bar->window(), &QQuickWindow::frameSwapped, this, [this] {
        if (!m_sampling || m_grabbing)
            return;
        m_grabbing = true;
        QQuickWindow *window = m_bar->window();
        const QImage shot = window->grabWindow();
        const double now = QDateTime::currentMSecsSinceEpoch() / 1000.0;
        for (const auto &v : command(QStringLiteral("list")).value(QStringLiteral("windows")).toArray()) {
            const QJsonObject w = v.toObject();
            const QJsonObject p = w.value(QStringLiteral("preview")).toObject();
            if (p.value(QStringLiteral("content")).toString() == QLatin1String("none"))
                continue;
            Sample s = sampleImage(shot, p.value(QStringLiteral("drawn")).toArray(), window->effectiveDevicePixelRatio());
            m_events.write(QStringLiteral("{\"event\":\"sample\",\"id\":\"%1\",\"wall\":%2,\"level\":%3,\"updates\":%4}\n")
                               .arg(w.value(QStringLiteral("id")).toString())
                               .arg(now, 0, 'f', 4)
                               .arg((s.r + s.g + s.b) / 3 > 128 ? 1 : 0)
                               .arg(p.value(QStringLiteral("shown")).toDouble())
                               .toUtf8());
        }
        m_grabbing = false;
    }, Qt::QueuedConnection);
}
