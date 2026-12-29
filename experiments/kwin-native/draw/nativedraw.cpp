// M3.1 probe: previews that redraw each window's existing compositor content
// directly into the screen framebuffer, without an intermediate texture.
//
// Measurement only. It has no chrome and no input handling, and it answers the
// M3 control channel so the shared test helpers can drive it.
#include "core/output.h"
#include "core/rendertarget.h"
#include "core/renderviewport.h"
#include "effect/effect.h"
#include "effect/effecthandler.h"
#include "opengl/glframebuffer.h"
#include "virtualdesktops.h"
#include "window.h"
#include "workspace.h"

#include <QDateTime>
#include <QDir>
#include <QFile>
#include <QImage>
#include <QJsonArray>
#include <QJsonDocument>
#include <QJsonObject>
#include <QSaveFile>
#include <QTimer>

#include <algorithm>
#include <cmath>
#include <vector>

using namespace KWin;

namespace {

double wall()
{
    return QDateTime::currentMSecsSinceEpoch() / 1000.0;
}

struct Sample {
    int r = 0, g = 0, b = 0;
    quint32 hash = 2166136261u;
    bool valid = false;
};

Sample sampleImage(const QImage &image)
{
    Sample s;
    if (image.isNull() || image.width() < 1 || image.height() < 1)
        return s;
    long sum[3] = {0, 0, 0};
    for (int i = 0; i < 4; ++i)
        for (int j = 0; j < 4; ++j) {
            QRgb p = image.pixel(image.width() * (2 * j + 1) / 8, image.height() * (2 * i + 1) / 8);
            sum[0] += qRed(p);
            sum[1] += qGreen(p);
            sum[2] += qBlue(p);
        }
    for (int i = 0; i < 16; ++i)
        for (int j = 0; j < 16; ++j)
            s.hash = (s.hash ^ (image.pixel(image.width() * j / 16, image.height() * i / 16) & 0xffffff)) * 16777619u;
    s.r = sum[0] / 16;
    s.g = sum[1] / 16;
    s.b = sum[2] / 16;
    s.valid = true;
    return s;
}

QJsonArray rectJson(const QRectF &r)
{
    return {r.x(), r.y(), r.width(), r.height()};
}

int desktopIndex(const QList<VirtualDesktop *> &desktops)
{
    if (desktops.isEmpty())
        return 0;
    return std::max<qsizetype>(0, VirtualDesktopManager::self()->desktops().indexOf(desktops.first()));
}

} // namespace

class NativeDraw : public Effect
{
    Q_OBJECT

public:
    NativeDraw()
    {
        m_dir = qEnvironmentVariable("BLACKSWAN_RUN") + QStringLiteral("/m3");
        QDir().mkpath(m_dir);
        m_events.setFileName(m_dir + QStringLiteral("/events.jsonl"));
        if (qEnvironmentVariableIsSet("BLACKSWAN_M3_TEST")) {
            (void)m_events.open(QIODevice::WriteOnly | QIODevice::Append);
            connect(&m_timer, &QTimer::timeout, this, &NativeDraw::poll);
            m_timer.start(20);
        }

        connect(effects, &EffectsHandler::windowAdded, this, &NativeDraw::add);
        connect(effects, &EffectsHandler::windowClosed, this, &NativeDraw::remove);
        connect(effects, &EffectsHandler::windowActivated, this, &NativeDraw::refresh);
        connect(effects, &EffectsHandler::screenLockingChanged, this, &NativeDraw::refresh);
        const auto windows = workspace()->windows();
        for (Window *w : windows)
            if (w->effectWindow())
                add(w->effectWindow());
    }

    ~NativeDraw() override
    {
        for (Entry &e : m_entries)
            hold(e, false);
        effects->addRepaintFull();
    }

    bool isActive() const override
    {
        return !effects->isScreenLocked() && anyHeld();
    }

    bool blocksDirectScanout() const override
    {
        return m_scanout == QLatin1String("block");
    }

    bool paintScreen(const RenderTarget &target, const RenderViewport &viewport, int mask, const Region &deviceRegion,
                     LogicalOutput *screen) override
    {
        if (!effects->paintScreen(target, viewport, mask, deviceRegion, screen))
            return false;
        m_frames++;
        const bool sampling = !m_pendingPixels.isEmpty() || m_sampling;
        for (Entry &e : m_entries) {
            if (!e.held)
                continue;
            for (int copy = 0; copy < (e.id == m_twin ? 2 : 1); ++copy) {
                const Rect cell = copy ? m_twinRect : e.cell;
                WindowPaintData data;
                Rect drawn;
                setPositionTransformations(data, drawn, e.window, cell, Qt::KeepAspectRatio);
                const Rect device = viewport.mapToDeviceCoordinatesAligned(drawn);
                const Region clip = deviceRegion & device;
                if (clip.isEmpty())
                    continue;
                if (!effects->drawWindow(target, viewport, e.window,
                                         PAINT_WINDOW_OPAQUE | PAINT_WINDOW_TRANSLUCENT | PAINT_WINDOW_TRANSFORMED, clip, data))
                    return false;
                if (copy) {
                    if (m_twinDirty) {
                        m_twinUpdates++;
                        m_twinDirty = false;
                    }
                } else if (e.dirty) {
                    e.updates++;
                    e.dirty = false;
                }
                if (sampling) {
                    const Sample s = readBack(target, viewport, drawn);
                    (copy ? m_twinSample : e.sample) = s;
                    if (m_sampling && !copy && s.valid)
                        m_events.write(QStringLiteral("{\"event\":\"sample\",\"id\":\"%1\",\"wall\":%2,\"level\":%3,\"updates\":%4}\n")
                                           .arg(e.id)
                                           .arg(wall(), 0, 'f', 4)
                                           .arg((s.r + s.g + s.b) / 3 > 128 ? 1 : 0)
                                           .arg(e.updates)
                                           .toUtf8());
                }
            }
        }
        if (!m_pendingPixels.isEmpty()) {
            const QString seq = std::exchange(m_pendingPixels, QString());
            QMetaObject::invokeMethod(this, [this, seq] { reply(seq, list(true)); }, Qt::QueuedConnection);
        }
        return true;
    }

private:
    struct Entry {
        EffectWindow *window = nullptr;
        QString id;
        Rect cell;
        bool held = false;
        bool dirty = true;
        quint64 updates = 0;
        Sample sample;
    };

    static QString idOf(Window *w)
    {
        return w->internalId().toString();
    }

    bool anyHeld() const
    {
        return std::ranges::any_of(m_entries, [](const Entry &e) { return e.held; });
    }

    bool fullscreenActive() const
    {
        Window *w = workspace()->activeWindow();
        return w && w->isFullScreen();
    }

    Entry *find(const QString &id)
    {
        for (Entry &e : m_entries)
            if (e.id == id)
                return &e;
        return nullptr;
    }

    void add(EffectWindow *w)
    {
        Window *win = w->window();
        if (!win || !win->isClient() || !win->isNormalWindow() || win->skipTaskbar() || win->pid() <= 0)
            return;
        const QString id = idOf(win);
        if (find(id))
            return;
        Entry e;
        e.window = w;
        e.id = id;
        m_entries.push_back(e);
        connect(w, &EffectWindow::windowDamaged, this, [this, id] {
            Entry *e = find(id);
            if (!e || !e->held)
                return;
            if (!e->dirty) {
                e->dirty = true;
                effects->addRepaint(e->cell);
            }
            if (id == m_twin && !m_twinDirty) {
                m_twinDirty = true;
                effects->addRepaint(m_twinRect);
            }
        });
        connect(w, &EffectWindow::windowFrameGeometryChanged, this, [this](EffectWindow *w, const RectF &old) {
            if (w->frameGeometry().size() != old.size())
                arrange();
        });
        connect(win, &Window::excludeFromCaptureChanged, this, &NativeDraw::refresh);
        connect(win, &Window::fullScreenChanged, this, &NativeDraw::refresh);
        arrange();
        refresh();
    }

    void remove(EffectWindow *w)
    {
        for (auto it = m_entries.begin(); it != m_entries.end(); ++it) {
            if (it->window != w)
                continue;
            hold(*it, false);
            effects->addRepaint(it->cell);
            disconnect(w, nullptr, this, nullptr);
            disconnect(w->window(), nullptr, this, nullptr);
            if (it->id == m_twin)
                m_twin.clear();
            m_entries.erase(it);
            arrange();
            QMetaObject::invokeMethod(this, &NativeDraw::refresh, Qt::QueuedConnection);
            return;
        }
    }

    void hold(Entry &e, bool on)
    {
        if (e.held == on)
            return;
        e.held = on;
        Window *win = e.window->window();
        if (on) {
            win->refOffscreenRendering();
            e.dirty = true;
        } else {
            win->unrefOffscreenRendering();
        }
        effects->addRepaint(e.cell);
    }

    void refresh()
    {
        const bool hidden = m_suspended || effects->isScreenLocked()
            || (m_scanout == QLatin1String("fullscreen-aware") && fullscreenActive());
        for (Entry &e : m_entries)
            hold(e, !hidden && !e.window->window()->excludeFromCapture());
    }

    void arrange()
    {
        const QRect screen = effects->virtualScreenGeometry();
        const int count = std::max<int>(1, m_entries.size());
        const int barWidth = screen.width() - 32;
        const int innerHeight = 100;
        const double cellMax = std::max(8.0, std::min(double(innerHeight) * 2, double(barWidth - 8) / count - 12));
        int total = 0;
        std::vector<int> widths;
        for (Entry &e : m_entries) {
            effects->addRepaint(e.cell);
            const QSizeF size = e.window->size();
            const int w = std::max(28, int(std::min(cellMax, std::round(innerHeight * size.width() / std::max(1.0, size.height())))));
            widths.push_back(w);
            total += w + 12;
        }
        int x = screen.x() + (screen.width() - total) / 2 + 6;
        const int y = screen.bottom() + 1 - 136 + 12;
        for (size_t i = 0; i < m_entries.size(); ++i) {
            Entry &e = m_entries[i];
            e.cell = Rect(x, y, widths[i], innerHeight);
            e.dirty = true;
            effects->addRepaint(e.cell);
            x += widths[i] + 12;
        }
        effects->addRepaint(m_twinRect);
        m_twinRect = Rect(screen.x() + 12, screen.bottom() + 1 - 136 - 80, 96, 64);
        effects->addRepaint(m_twinRect);
    }

    Sample readBack(const RenderTarget &target, const RenderViewport &viewport, const Rect &logical)
    {
        GLFramebuffer *fbo = target.framebuffer();
        if (!fbo)
            return {};
        const QRect r = QRect(viewport.mapToRenderTargetTexture(logical)).intersected(QRect(QPoint(), fbo->size()));
        if (r.isEmpty())
            return {};
        QImage image(r.size(), QImage::Format_RGBA8888);
        GLint previous = 0;
        GLint alignment = 4;
        glGetIntegerv(GL_READ_FRAMEBUFFER_BINDING, &previous);
        glGetIntegerv(GL_PACK_ALIGNMENT, &alignment);
        glBindFramebuffer(GL_READ_FRAMEBUFFER, fbo->handle());
        glPixelStorei(GL_PACK_ALIGNMENT, 4);
        glReadPixels(r.x(), r.y(), r.width(), r.height(), GL_RGBA, GL_UNSIGNED_BYTE, image.bits());
        glPixelStorei(GL_PACK_ALIGNMENT, alignment);
        glBindFramebuffer(GL_READ_FRAMEBUFFER, previous);
        return sampleImage(image.convertToFormat(QImage::Format_ARGB32));
    }

    QJsonObject previewJson(const Entry &e, const Rect &cell, quint64 updates, const Sample &s, bool pixels)
    {
        WindowPaintData data;
        Rect drawn;
        setPositionTransformations(data, drawn, e.window, cell, Qt::KeepAspectRatio);
        QJsonObject p{
            {QStringLiteral("ready"), e.held},
            {QStringLiteral("source"), e.held ? QJsonArray{e.window->width(), e.window->height()} : QJsonArray{0, 0}},
            {QStringLiteral("drawn"), rectJson(QRect(drawn))},
            {QStringLiteral("path"), e.held ? QStringLiteral("kwin-drawwindow") : QStringLiteral("none")},
            {QStringLiteral("offscreen"), e.window->window()->isOffscreenRendering()},
            {QStringLiteral("updates"), double(updates)},
        };
        if (pixels && e.held && s.valid) {
            p[QStringLiteral("rgb")] = QJsonArray{s.r, s.g, s.b};
            p[QStringLiteral("hash")] = double(s.hash);
        }
        return p;
    }

    QJsonObject list(bool pixels)
    {
        QJsonArray windows;
        for (const Entry &e : std::as_const(m_entries)) {
            Window *w = e.window->window();
            windows.append(QJsonObject{
                {QStringLiteral("id"), e.id},
                {QStringLiteral("title"), w->caption()},
                {QStringLiteral("app_id"), w->desktopFileName().isEmpty() ? w->resourceClass() : w->desktopFileName()},
                {QStringLiteral("app_name"), w->resourceName()},
                {QStringLiteral("pid"), int(w->pid())},
                {QStringLiteral("active"), w->isActive()},
                {QStringLiteral("minimized"), w->isMinimized()},
                {QStringLiteral("maximized"), w->maximizeMode() == MaximizeFull},
                {QStringLiteral("workspace"), desktopIndex(w->desktops())},
                {QStringLiteral("geometry"), rectJson(QRectF(w->frameGeometry()))},
                {QStringLiteral("cell"), rectJson(QRect(e.cell))},
                {QStringLiteral("preview"), previewJson(e, e.cell, e.updates, e.sample, pixels)},
            });
        }
        LogicalOutput *out = effects->screens().value(0);
        return {
            {QStringLiteral("ok"), true},
            {QStringLiteral("suspended"), m_suspended},
            {QStringLiteral("workspace"), desktopIndex({VirtualDesktopManager::self()->currentDesktop(out)})},
            {QStringLiteral("windows"), windows},
            {QStringLiteral("window_frames"), double(m_frames)},
        };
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

    void poll()
    {
        if (m_scanout == QLatin1String("fullscreen-aware"))
            refresh();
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
        m_busy = true;
        QJsonObject ok{{QStringLiteral("ok"), true}};

        if (verb == QLatin1String("list")) {
            if (id == QLatin1String("pixels") && isActive()) {
                m_pendingPixels = seq;
                for (const Entry &e : std::as_const(m_entries))
                    if (e.held)
                        effects->addRepaint(e.cell);
                if (!m_twin.isEmpty())
                    effects->addRepaint(m_twinRect);
                QTimer::singleShot(1000, this, [this, seq] {
                    if (m_pendingPixels == seq) {
                        m_pendingPixels.clear();
                        reply(seq, list(false));
                    }
                });
                return;
            }
            return reply(seq, list(false));
        }
        if (verb == QLatin1String("suspend")) {
            m_suspended = id == QLatin1String("1");
            refresh();
            return reply(seq, ok);
        }
        if (verb == QLatin1String("sampling")) {
            m_sampling = id == QLatin1String("1");
            m_events.flush();
            return reply(seq, ok);
        }
        if (verb == QLatin1String("scanout")) {
            if (!id.isEmpty())
                m_scanout = id;
            refresh();
            effects->addRepaintFull();
            ok[QStringLiteral("mode")] = m_scanout;
            ok[QStringLiteral("active")] = isActive();
            ok[QStringLiteral("blocks")] = isActive() && blocksDirectScanout();
            ok[QStringLiteral("fullscreen")] = fullscreenActive();
            return reply(seq, ok);
        }
        if (verb == QLatin1String("duplicate")) {
            m_twin = find(id) ? id : QString();
            m_twinDirty = true;
            m_twinSample = {};
            effects->addRepaint(m_twinRect);
            return reply(seq, ok);
        }
        if (verb == QLatin1String("twin")) {
            Entry *e = find(m_twin);
            if (!e)
                return reply(seq, {{QStringLiteral("ok"), true}, {QStringLiteral("ready"), false}});
            QJsonObject t = previewJson(*e, m_twinRect, m_twinUpdates, m_twinSample, true);
            t[QStringLiteral("ok")] = true;
            return reply(seq, t);
        }
        Entry *e = find(id);
        if (!e)
            return reply(seq, {{QStringLiteral("ok"), false}, {QStringLiteral("error"), QStringLiteral("unknown window")}});
        Window *w = e->window->window();
        if (verb == QLatin1String("minimize"))
            w->setMinimized(true);
        else if (verb == QLatin1String("activate") || verb == QLatin1String("restore")) {
            w->setMinimized(false);
            workspace()->activateWindow(w, true);
        } else if (verb == QLatin1String("close"))
            w->closeWindow();
        else
            return reply(seq, {{QStringLiteral("ok"), false}, {QStringLiteral("error"), QStringLiteral("unknown command")}});
        reply(seq, ok);
    }

    std::vector<Entry> m_entries;
    QString m_dir;
    QTimer m_timer;
    QFile m_events;
    QString m_pendingPixels;
    QString m_scanout = QStringLiteral("block");
    QString m_twin;
    Rect m_twinRect;
    bool m_twinDirty = true;
    quint64 m_twinUpdates = 0;
    Sample m_twinSample;
    quint64 m_frames = 0;
    bool m_busy = false;
    bool m_suspended = false;
    bool m_sampling = false;
};

KWIN_EFFECT_FACTORY_ENABLED(NativeDraw, "metadata.json", return false;)

#include "nativedraw.moc"
