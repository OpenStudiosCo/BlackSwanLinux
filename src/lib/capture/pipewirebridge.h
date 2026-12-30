// Access to the stream behind a KPipeWire PipeWireSourceItem.
//
// PipeWireSourceItem renders a stream but exposes neither its frame-rate limit
// nor its frames. KPipeWire 6.6 to 6.8 creates the PipeWireSourceStream as a
// QObject child of the item, and this is the only place that relies on that.
// attach() fails explicitly when the child is missing.
#pragma once

#include <QObject>
#include <QPointer>
#include <QQuickItem>

class PipeWireSourceStream;

class PipeWireBridge : public QObject
{
    Q_OBJECT
    Q_PROPERTY(QQuickItem *item READ item WRITE setItem NOTIFY itemChanged)
    Q_PROPERTY(int fps READ fpsValue WRITE setFps)
    Q_PROPERTY(bool active READ activeValue WRITE setActive)

public:
    int fpsValue() const { return m_fps; }
    bool activeValue() const { return m_active; }
    using QObject::QObject;

    QQuickItem *item() const { return m_item; }
    void setItem(QQuickItem *item);
    void setFps(int fps);
    void setActive(bool active);

    // Connect to the stream once the item has a node. Returns false if none is found.
    Q_INVOKABLE bool attach();

Q_SIGNALS:
    void itemChanged();
    // A frame with content arrived. Its size is the size of that frame,
    // which can lag streamSize while a new format is negotiated.
    void frame(int width, int height);
    // The stream format was negotiated or renegotiated.
    void formatChanged();
    void failed(const QString &error);

private:
    QPointer<QQuickItem> m_item;
    QPointer<PipeWireSourceStream> m_stream;
    int m_fps = 0;
    bool m_active = true;
};
