#include "harness.h"

#include <QDateTime>
#include <QDir>
#include <QCoreApplication>
#include <QGuiApplication>
#include <QImage>
#include <QKeyEvent>
#include <QMouseEvent>
#include <QPointingDevice>
#include <QWheelEvent>
#include <QJsonArray>
#include <QJsonDocument>
#include <QQuickItem>
#include <QQuickWindow>
#include <QSGRendererInterface>
#include <QSaveFile>
#include <QVariantMap>
#include <QWindow>

namespace {

QVariantMap escapeState(QQuickItem *bar)
{
    QVariantMap state;
    if (!bar)
        return state;
    state.insert(QStringLiteral("stack"), bar->property("expandedStack"));
    state.insert(QStringLiteral("menu"), bar->property("menuOpen"));
    state.insert(QStringLiteral("drag"), bar->property("dragCell"));
    if (QQuickWindow *shell = bar->window()) {
        state.insert(QStringLiteral("services"), shell->property("servicesOpen"));
        state.insert(QStringLiteral("manager"), shell->property("managerOpen"));
        state.insert(QStringLiteral("quick"), shell->property("quickOpen"));
        state.insert(QStringLiteral("config"), shell->property("configOpen"));
        state.insert(QStringLiteral("taskbarMenu"), shell->property("taskbarMenuOpen"));
        if (QObject *menu = shell->property("desktopMenu").value<QObject *>())
            state.insert(QStringLiteral("desktopMenu"), menu->property("visible"));
    }
    return state;
}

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
    if (verb == QLatin1String("move")) {
        const QPointF at(id.section(QLatin1Char(','), 0, 0).toDouble(), id.section(QLatin1Char(','), 1, 1).toDouble());
        const QPointF global = window->mapToGlobal(at);
        QMouseEvent e(QEvent::MouseMove, at, at, global, Qt::NoButton, Qt::NoButton, Qt::NoModifier,
                      QPointingDevice::primaryPointingDevice());
        e.setTimestamp(QDateTime::currentMSecsSinceEpoch());
        QCoreApplication::sendEvent(window, &e);
        return reply(seq, {{QStringLiteral("ok"), true}});
    }
    if (verb == QLatin1String("click")) {
        // click x,y left|middle|right delivers a pointer click to the taskbar window.
        const QPointF at(id.section(QLatin1Char(','), 0, 0).toDouble(), id.section(QLatin1Char(','), 1, 1).toDouble());
        const Qt::MouseButton button = rest == QLatin1String("right") ? Qt::RightButton
            : rest == QLatin1String("middle") ? Qt::MiddleButton : Qt::LeftButton;
        const QPointF global = window->mapToGlobal(at);
        const auto send = [&](QEvent::Type type, Qt::MouseButton b, Qt::MouseButtons held) {
            QMouseEvent e(type, at, at, global, b, held, Qt::NoModifier, QPointingDevice::primaryPointingDevice());
            e.setTimestamp(QDateTime::currentMSecsSinceEpoch());
            QCoreApplication::sendEvent(window, &e);
        };
        send(QEvent::MouseMove, Qt::NoButton, Qt::NoButton);
        send(QEvent::MouseButtonPress, button, button);
        send(QEvent::MouseButtonRelease, button, Qt::NoButton);
        return reply(seq, {{QStringLiteral("ok"), true}});
    }
    if (verb == QLatin1String("wheel")) {
        // wheel x,y dx,dy delivers a pixel scroll to the taskbar window.
        const QPointF at(id.section(QLatin1Char(','), 0, 0).toDouble(), id.section(QLatin1Char(','), 1, 1).toDouble());
        const QPoint pixel(rest.section(QLatin1Char(','), 0, 0).toInt(), rest.section(QLatin1Char(','), 1, 1).toInt());
        const QPointF global = window->mapToGlobal(at);
        QMouseEvent move(QEvent::MouseMove, at, at, global, Qt::NoButton, Qt::NoButton, Qt::NoModifier,
                         QPointingDevice::primaryPointingDevice());
        move.setTimestamp(QDateTime::currentMSecsSinceEpoch());
        QCoreApplication::sendEvent(window, &move);
        QWheelEvent e(at, global, pixel, pixel * 2, Qt::NoButton, Qt::NoModifier, Qt::NoScrollPhase, false);
        e.setTimestamp(QDateTime::currentMSecsSinceEpoch());
        QCoreApplication::sendEvent(window, &e);
        return reply(seq, {{QStringLiteral("ok"), true}});
    }
    if (verb == QLatin1String("drag")) {
        // drag x1,y1 x2,y2 presses, moves and releases across the taskbar.
        const QPointF from(id.section(QLatin1Char(','), 0, 0).toDouble(), id.section(QLatin1Char(','), 1, 1).toDouble());
        const QPointF to(rest.section(QLatin1Char(','), 0, 0).toDouble(), rest.section(QLatin1Char(','), 1, 1).toDouble());
        const auto send = [&](QEvent::Type type, const QPointF &at, Qt::MouseButton button, Qt::MouseButtons held) {
            const QPointF global = window->mapToGlobal(at);
            QMouseEvent e(type, at, at, global, button, held, Qt::NoModifier, QPointingDevice::primaryPointingDevice());
            e.setTimestamp(QDateTime::currentMSecsSinceEpoch());
            QCoreApplication::sendEvent(window, &e);
        };
        send(QEvent::MouseMove, from, Qt::NoButton, Qt::NoButton);
        send(QEvent::MouseButtonPress, from, Qt::LeftButton, Qt::LeftButton);
        for (int i = 1; i <= 6; ++i) {
            const QPointF at(from.x() + (to.x() - from.x()) * i / 6.0, from.y() + (to.y() - from.y()) * i / 6.0);
            send(QEvent::MouseMove, at, Qt::NoButton, Qt::LeftButton);
        }
        send(QEvent::MouseButtonRelease, to, Qt::LeftButton, Qt::NoButton);
        return reply(seq, {{QStringLiteral("ok"), true}});
    }
    if (verb == QLatin1String("draghold")) {
        // draghold x1,y1 x2,y2 presses and moves without releasing, so a
        // screenshot can show insertion or grouping feedback.
        const QPointF from(id.section(QLatin1Char(','), 0, 0).toDouble(), id.section(QLatin1Char(','), 1, 1).toDouble());
        const QPointF to(rest.section(QLatin1Char(','), 0, 0).toDouble(), rest.section(QLatin1Char(','), 1, 1).toDouble());
        const auto send = [&](QEvent::Type type, const QPointF &at, Qt::MouseButton button, Qt::MouseButtons held) {
            const QPointF global = window->mapToGlobal(at);
            QMouseEvent e(type, at, at, global, button, held, Qt::NoModifier, QPointingDevice::primaryPointingDevice());
            e.setTimestamp(QDateTime::currentMSecsSinceEpoch());
            QCoreApplication::sendEvent(window, &e);
        };
        send(QEvent::MouseMove, from, Qt::NoButton, Qt::NoButton);
        send(QEvent::MouseButtonPress, from, Qt::LeftButton, Qt::LeftButton);
        for (int i = 1; i <= 6; ++i) {
            const QPointF at(from.x() + (to.x() - from.x()) * i / 6.0, from.y() + (to.y() - from.y()) * i / 6.0);
            send(QEvent::MouseMove, at, Qt::NoButton, Qt::LeftButton);
        }
        return reply(seq, {{QStringLiteral("ok"), true}});
    }
    if (verb == QLatin1String("dragrelease")) {
        const QPointF at(id.section(QLatin1Char(','), 0, 0).toDouble(), id.section(QLatin1Char(','), 1, 1).toDouble());
        const QPointF global = window->mapToGlobal(at);
        QMouseEvent move(QEvent::MouseMove, at, at, global, Qt::NoButton, Qt::LeftButton, Qt::NoModifier,
                         QPointingDevice::primaryPointingDevice());
        move.setTimestamp(QDateTime::currentMSecsSinceEpoch());
        QCoreApplication::sendEvent(window, &move);
        QMouseEvent release(QEvent::MouseButtonRelease, at, at, global, Qt::LeftButton, Qt::NoButton, Qt::NoModifier,
                            QPointingDevice::primaryPointingDevice());
        release.setTimestamp(QDateTime::currentMSecsSinceEpoch());
        QCoreApplication::sendEvent(window, &release);
        return reply(seq, {{QStringLiteral("ok"), true}});
    }
    if (verb == QLatin1String("dragcancel")) {
        const QPointF from(id.section(QLatin1Char(','), 0, 0).toDouble(), id.section(QLatin1Char(','), 1, 1).toDouble());
        const QPointF to(rest.section(QLatin1Char(','), 0, 0).toDouble(), rest.section(QLatin1Char(','), 1, 1).toDouble());
        const auto send = [&](QEvent::Type type, const QPointF &at, Qt::MouseButton button, Qt::MouseButtons held) {
            const QPointF global = window->mapToGlobal(at);
            QMouseEvent e(type, at, at, global, button, held, Qt::NoModifier, QPointingDevice::primaryPointingDevice());
            e.setTimestamp(QDateTime::currentMSecsSinceEpoch());
            QCoreApplication::sendEvent(window, &e);
        };
        send(QEvent::MouseMove, from, Qt::NoButton, Qt::NoButton);
        send(QEvent::MouseButtonPress, from, Qt::LeftButton, Qt::LeftButton);
        for (int i = 1; i <= 6; ++i) {
            const QPointF at(from.x() + (to.x() - from.x()) * i / 6.0, from.y() + (to.y() - from.y()) * i / 6.0);
            send(QEvent::MouseMove, at, Qt::NoButton, Qt::LeftButton);
        }
        QKeyEvent press(QEvent::KeyPress, Qt::Key_Escape, Qt::NoModifier);
        QKeyEvent release(QEvent::KeyRelease, Qt::Key_Escape, Qt::NoModifier);
        QCoreApplication::sendEvent(window, &press);
        QCoreApplication::sendEvent(window, &release);
        send(QEvent::MouseButtonRelease, to, Qt::LeftButton, Qt::NoButton);
        return reply(seq, {{QStringLiteral("ok"), true}});
    }
    if (verb == QLatin1String("key")) {
        const QString keyName = id.toLower();
        const int key = keyName == QLatin1String("escape") ? Qt::Key_Escape : keyName == QLatin1String("down") ? Qt::Key_Down
            : keyName == QLatin1String("up") ? Qt::Key_Up : keyName == QLatin1String("return") ? Qt::Key_Return
            : keyName == QLatin1String("space") ? Qt::Key_Space : keyName == QLatin1String("left") ? Qt::Key_Left
            : keyName == QLatin1String("right") ? Qt::Key_Right : keyName == QLatin1String("tab") ? Qt::Key_Tab
            : keyName == QLatin1String("menu") ? Qt::Key_Menu : keyName == QLatin1String("delete") ? Qt::Key_Delete
            : keyName == QLatin1String("f10") ? Qt::Key_F10 : 0;
        const Qt::KeyboardModifiers modifiers = rest == QLatin1String("shift") ? Qt::ShiftModifier
            : rest == QLatin1String("ctrl") ? Qt::ControlModifier
            : rest == QLatin1String("ctrlshift") ? (Qt::ControlModifier | Qt::ShiftModifier)
            : Qt::NoModifier;
        if (key) {
            // Deliver keys to the focused window so Services and overlay menus
            // can take Escape after they become separate windows. Forward Escape
            // to the taskbar only when that first delivery left the popup state
            // unchanged, so one synthetic key cannot collapse a flyout and then
            // close Services.
            QQuickWindow *focusedQuick = nullptr;
            if (QWindow *focused = QGuiApplication::focusWindow())
                focusedQuick = qobject_cast<QQuickWindow *>(focused);
            QQuickWindow *primary = focusedQuick ? focusedQuick : window;
            const QVariantMap before = key == Qt::Key_Escape ? escapeState(m_bar) : QVariantMap();
            QKeyEvent press(QEvent::KeyPress, key, modifiers);
            QKeyEvent release(QEvent::KeyRelease, key, modifiers);
            QCoreApplication::sendEvent(primary, &press);
            QCoreApplication::sendEvent(primary, &release);
            if (key == Qt::Key_Escape && primary != window && escapeState(m_bar) == before) {
                QKeyEvent shellPress(QEvent::KeyPress, key, modifiers);
                QKeyEvent shellRelease(QEvent::KeyRelease, key, modifiers);
                QCoreApplication::sendEvent(window, &shellPress);
                QCoreApplication::sendEvent(window, &shellRelease);
            }
        }
        return reply(seq, {{QStringLiteral("ok"), key != 0}});
    }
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
