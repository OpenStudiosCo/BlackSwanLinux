// M3.1 measurement instrument. Counts glFinish() calls inside the sandbox KWin
// and samples the scene's layer-candidate decision. It draws nothing.
#include "compositor.h"
#include "core/backendoutput.h"
#include "core/graphicsbuffer.h"
#include "core/output.h"
#include "core/outputlayer.h"
#include "core/renderbackend.h"
#include "effect/effect.h"
#include "effect/effecthandler.h"
#include "scene/item.h"
#include "scene/surfaceitem.h"
#include "scene/workspacescene.h"

#include <QDBusConnection>
#include <QJsonArray>
#include <QJsonDocument>
#include <QJsonObject>

#include <dlfcn.h>
#include <epoxy/gl.h>

#include <chrono>
#include <map>

namespace KWin
{

namespace
{
using FinishFn = void (*)();
FinishFn s_realFinish = nullptr;
qint64 s_finishCount = 0;
qint64 s_finishNs = 0;
std::map<QString, qint64> s_callers;
bool s_flushInstead = false;

void countedFinish()
{
    Dl_info info{};
    QString caller = QStringLiteral("unknown");
    if (dladdr(__builtin_return_address(0), &info) && info.dli_fname) {
        caller = QString::fromLocal8Bit(info.dli_fname).section(QLatin1Char('/'), -1);
    }
    ++s_callers[caller];
    const auto start = std::chrono::steady_clock::now();
    if (s_flushInstead && caller == QLatin1String("screencast.so")) {
        glFlush();
    } else {
        s_realFinish();
    }
    s_finishNs += std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now() - start).count();
    ++s_finishCount;
}

QString describe(Item *item)
{
    WorkspaceScene *scene = effects->scene();
    if (item == scene->containerItem()) {
        return QStringLiteral("composited-scene");
    }
    if (item == scene->cursorItem()) {
        return QStringLiteral("cursor");
    }
    if (auto *surface = qobject_cast<SurfaceItem *>(item)) {
        const bool dma = surface->buffer() && surface->buffer()->dmabufAttributes();
        return QStringLiteral("%1(%2x%3,%4)").arg(QString::fromLatin1(item->metaObject()->className()))
            .arg(item->size().width()).arg(item->size().height())
            .arg(dma ? QStringLiteral("dmabuf") : QStringLiteral("other"));
    }
    return QString::fromLatin1(item->metaObject()->className());
}
} // namespace

class Observer : public Effect
{
    Q_OBJECT
    Q_CLASSINFO("D-Bus Interface", "org.blackswan.Observer")

public:
    Observer()
    {
        // Resolve epoxy's lazy dispatch before replacing the pointer.
        effects->makeOpenGLContextCurrent();
        epoxy_glFinish();
        s_realFinish = epoxy_glFinish;
        epoxy_glFinish = countedFinish;
        reset();
        QDBusConnection::sessionBus().registerObject(QStringLiteral("/BlackSwanObserver"), this, QDBusConnection::ExportAllSlots);
    }

    ~Observer() override
    {
        QDBusConnection::sessionBus().unregisterObject(QStringLiteral("/BlackSwanObserver"));
        epoxy_glFinish = s_realFinish;
        s_flushInstead = false;
    }

    bool isActive() const override
    {
        return true;
    }

    bool blocksDirectScanout() const override
    {
        return false;
    }

    void prePaintScreen(ScreenPrePaintData &data) override
    {
        effects->prePaintScreen(data);
        BackendOutput *output = data.screen->backendOutput();
        const auto layers = Compositor::self()->backend()->compatibleOutputLayers(output);
        m_last = QJsonObject{
            {QStringLiteral("blocksDirectScanout"), effects->blocksDirectScanout()},
            {QStringLiteral("activeEffects"), QJsonArray::fromStringList(effects->activeEffects())},
            {QStringLiteral("backendLayers"), int(layers.size())},
            {QStringLiteral("recommendsOverlayUse"), output->recommendsOverlayUse()},
            {QStringLiteral("candidatesActual"), candidates(layers.size())},
            {QStringLiteral("candidatesSingle"), candidates(1)},
            {QStringLiteral("candidatesAssumedOverlays"), candidates(4)},
            {QStringLiteral("transformed"), bool(data.mask & PAINT_SCREEN_TRANSFORMED)},
        };
        QJsonArray kinds;
        for (OutputLayer *layer : layers) {
            kinds.append(QStringLiteral("%1 scanoutDevice=%2").arg(QString::fromLatin1(layer->metaObject()->className()))
                             .arg(layer->scanoutDevice() ? QStringLiteral("yes") : QStringLiteral("no")));
        }
        m_last[QStringLiteral("layers")] = kinds;
        m_layers = layers;
        ++m_frames;
    }

    void postPaintScreen() override
    {
        bool direct = false;
        for (OutputLayer *layer : std::as_const(m_layers)) {
            if (layer->presentedDirectScanoutItem()) {
                direct = true;
            }
        }
        m_last[QStringLiteral("presentedDirectScanout")] = direct;
        effects->postPaintScreen();
    }

    bool paintScreen(const RenderTarget &renderTarget, const RenderViewport &viewport, int mask, const Region &deviceRegion,
                     LogicalOutput *screen) override
    {
        ++m_composited;
        return effects->paintScreen(renderTarget, viewport, mask, deviceRegion, screen);
    }

public Q_SLOTS:
    void reset()
    {
        s_finishCount = 0;
        s_finishNs = 0;
        s_callers.clear();
        m_frames = 0;
        m_composited = 0;
    }

    // Ablation: replace screencast glFinish() with glFlush(). Frames may be torn.
    void setFlushInstead(bool on)
    {
        s_flushInstead = on;
    }

    QString status() const
    {
        QJsonObject callers;
        for (const auto &[name, count] : s_callers) {
            callers[name] = count;
        }
        QJsonObject out = m_last;
        out[QStringLiteral("glFinishCalls")] = s_finishCount;
        out[QStringLiteral("glFinishMs")] = s_finishNs / 1e6;
        out[QStringLiteral("glFinishCallers")] = callers;
        out[QStringLiteral("frames")] = m_frames;
        out[QStringLiteral("compositedFrames")] = m_composited;
        return QString::fromUtf8(QJsonDocument(out).toJson(QJsonDocument::Compact));
    }

private:
    static QJsonArray candidates(ssize_t max)
    {
        QJsonArray result;
        const auto items = effects->scene()->layerCandidates(max);
        for (Item *item : items) {
            result.append(describe(item));
        }
        return result;
    }

    QJsonObject m_last;
    qint64 m_frames = 0;
    qint64 m_composited = 0;
    QList<OutputLayer *> m_layers;
};

KWIN_EFFECT_FACTORY_ENABLED(Observer, "observe.json", return false;)

} // namespace KWin

#include "observe.moc"
