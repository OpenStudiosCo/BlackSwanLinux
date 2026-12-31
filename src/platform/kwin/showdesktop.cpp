#include "showdesktop.h"

#include <QDBusConnection>
#include <QDBusInterface>
#include <QDBusMessage>
#include <QDBusReply>
#include <QVariant>

namespace {

QDBusInterface kwin()
{
    return QDBusInterface(QStringLiteral("org.kde.KWin"), QStringLiteral("/KWin"),
                          QStringLiteral("org.kde.KWin"), QDBusConnection::sessionBus());
}

} // namespace

ShowDesktop::ShowDesktop(QObject *parent)
    : QObject(parent)
{
    QDBusConnection::sessionBus().connect(QStringLiteral("org.kde.KWin"), QStringLiteral("/KWin"),
                                          QStringLiteral("org.kde.KWin"), QStringLiteral("showingDesktopChanged"),
                                          this, SLOT(refresh()));
    refresh();
}

void ShowDesktop::refresh()
{
    QDBusInterface iface = kwin();
    m_available = iface.isValid();
    bool showing = false;
    if (m_available) {
        const QVariant value = iface.property("showingDesktop");
        showing = value.toBool();
        if (!value.isValid()) {
            const QDBusReply<bool> reply = iface.call(QStringLiteral("showingDesktop"));
            showing = reply.isValid() && reply.value();
            m_available = reply.isValid() || iface.property("showingDesktop").isValid();
        }
    }
    if (m_active == showing)
        return;
    m_active = showing;
    emit activeChanged();
}

void ShowDesktop::toggle()
{
    setActive(!m_active);
}

void ShowDesktop::setActive(bool active)
{
    apply(active);
}

void ShowDesktop::apply(bool active)
{
    QDBusInterface iface = kwin();
    m_available = iface.isValid();
    if (!m_available)
        return;
    iface.call(QStringLiteral("showDesktop"), active);
    refresh();
}
