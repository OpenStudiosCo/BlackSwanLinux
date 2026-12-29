#include "pipewirebridge.h"

#include <pipewiresourceitem.h>
#include <pipewiresourcestream.h>

namespace {
Fraction fraction(int fps)
{
    return fps > 0 ? Fraction{quint32(fps), 1} : Fraction{};
}
} // namespace

void PipeWireBridge::setItem(QQuickItem *item)
{
    if (m_item == item)
        return;
    if (m_stream)
        disconnect(m_stream, nullptr, this, nullptr);
    m_stream = nullptr;
    m_item = item;
    Q_EMIT itemChanged();
}

bool PipeWireBridge::attach()
{
    auto *source = qobject_cast<PipeWireSourceItem *>(m_item.data());
    if (!source) {
        Q_EMIT failed(QStringLiteral("capture item is not a PipeWireSourceItem"));
        return false;
    }
    auto *stream = source->findChild<PipeWireSourceStream *>(QString(), Qt::FindDirectChildrenOnly);
    if (!stream) {
        Q_EMIT failed(QStringLiteral("PipeWireSourceStream not found; KPipeWire internals may have changed"));
        return false;
    }
    if (stream == m_stream)
        return true;
    m_stream = stream;
    if (m_fps > 0)
        stream->setMaxFramerate(fraction(m_fps));
    connect(stream, &PipeWireSourceStream::frameReceived, this, [this](const PipeWireFrame &f) {
        if (f.dmabuf)
            Q_EMIT frame(f.dmabuf->width, f.dmabuf->height);
        else if (f.dataFrame)
            Q_EMIT frame(f.dataFrame->size.width(), f.dataFrame->size.height());
    });
    connect(stream, &PipeWireSourceStream::streamParametersChanged, this, &PipeWireBridge::formatChanged);
    connect(stream, &PipeWireSourceStream::stateChanged, this, [this, stream](pw_stream_state state, pw_stream_state) {
        if (state == PW_STREAM_STATE_ERROR || state == PW_STREAM_STATE_UNCONNECTED)
            Q_EMIT failed(stream->error().isEmpty() ? QStringLiteral("capture stream disconnected") : stream->error());
    });
    if (!m_active)
        stream->setActive(false);
    return true;
}

void PipeWireBridge::setFps(int fps)
{
    if (fps == m_fps)
        return;
    m_fps = fps;
    if (m_stream)
        m_stream->setMaxFramerate(fraction(fps));
}

void PipeWireBridge::setActive(bool active)
{
    if (active == m_active)
        return;
    m_active = active;
    if (m_stream)
        m_stream->setActive(active);
}
