#include "statusnotifierhost.h"

#include <QDBusAbstractAdaptor>
#include <QDBusArgument>
#include <QDBusConnection>
#include <QDBusConnectionInterface>
#include <QDBusContext>
#include <QDBusInterface>
#include <QDBusMessage>
#include <QDBusObjectPath>
#include <QDBusVariant>
#include <QCoreApplication>
#include <QVariantMap>

class StatusNotifierService;

class StatusNotifierWatcherAdaptor : public QDBusAbstractAdaptor, protected QDBusContext
{
    Q_OBJECT
    Q_CLASSINFO("D-Bus Interface", "org.kde.StatusNotifierWatcher")
    Q_PROPERTY(QStringList RegisteredStatusNotifierItems READ registeredItems)
    Q_PROPERTY(bool IsStatusNotifierHostRegistered READ hostRegistered)
    Q_PROPERTY(int ProtocolVersion READ protocolVersion)

public:
    explicit StatusNotifierWatcherAdaptor(StatusNotifierService *service);

    QStringList registeredItems() const;
    bool hostRegistered() const { return true; }
    int protocolVersion() const { return 0; }

public Q_SLOTS:
    void RegisterStatusNotifierItem(const QString &service);
    void RegisterStatusNotifierHost(const QString &service);

Q_SIGNALS:
    void StatusNotifierItemRegistered(const QString &service);
    void StatusNotifierItemUnregistered(const QString &service);
    void StatusNotifierHostRegistered();

private:
    StatusNotifierService *m_service;
};

class StatusNotifierService : public StatusNotifierHost
{
    Q_OBJECT
public:
    explicit StatusNotifierService(QObject *parent = nullptr);
    void activate(const QString &id) override;
    void secondaryActivate(const QString &id) override;
    QVariantList menu(const QString &id) override;
    void triggerMenu(const QString &id, int menuId) override;
    void refresh() override;

    void add(const QString &service, const QString &sender);
    void remove(const QString &service);
    QStringList registered() const { return m_registered; }

private Q_SLOTS:
    void ownerChanged(const QString &name, const QString &before, const QString &after);
    void itemChanged();

private:
    QVariantMap describe(const QString &service) const;
    QString pathFor(const QString &service) const;
    QString busFor(const QString &service) const;
    void watchItem(const QString &service);
    void readMenu(const QDBusArgument &argument, QVariantList *rows, int depth) const;

    QStringList m_registered;
};

StatusNotifierWatcherAdaptor::StatusNotifierWatcherAdaptor(StatusNotifierService *service)
    : QDBusAbstractAdaptor(service)
    , m_service(service)
{
}

QStringList StatusNotifierWatcherAdaptor::registeredItems() const
{
    return m_service->registered();
}

void StatusNotifierWatcherAdaptor::RegisterStatusNotifierItem(const QString &service)
{
    const QString sender = calledFromDBus() ? message().service() : QString();
    m_service->add(service, sender);
    emit StatusNotifierItemRegistered(service);
}

void StatusNotifierWatcherAdaptor::RegisterStatusNotifierHost(const QString &)
{
    emit StatusNotifierHostRegistered();
}

StatusNotifierService::StatusNotifierService(QObject *parent)
    : StatusNotifierHost(parent)
{
    auto bus = QDBusConnection::sessionBus();
    if (!bus.isConnected())
        return;
    new StatusNotifierWatcherAdaptor(this);
    m_available = bus.registerService(QStringLiteral("org.kde.StatusNotifierWatcher"))
        && bus.registerObject(QStringLiteral("/StatusNotifierWatcher"), this);
    const QString host = QStringLiteral("org.kde.StatusNotifierHost-%1").arg(QCoreApplication::applicationPid());
    bus.registerService(host);
    bus.connect(QStringLiteral("org.freedesktop.DBus"), QStringLiteral("/org/freedesktop/DBus"),
                QStringLiteral("org.freedesktop.DBus"), QStringLiteral("NameOwnerChanged"),
                this, SLOT(ownerChanged(QString, QString, QString)));
}

QString StatusNotifierService::busFor(const QString &service) const
{
    return service.contains(QLatin1Char('/')) ? service.section(QLatin1Char('/'), 0, 0) : service;
}

QString StatusNotifierService::pathFor(const QString &service) const
{
    return service.contains(QLatin1Char('/')) ? QLatin1Char('/') + service.section(QLatin1Char('/'), 1)
                                              : QStringLiteral("/StatusNotifierItem");
}

void StatusNotifierService::watchItem(const QString &service)
{
    const QString busName = busFor(service);
    const QString path = pathFor(service);
    auto bus = QDBusConnection::sessionBus();
    for (const char *signal : {"NewIcon", "NewAttentionIcon", "NewTitle", "NewStatus", "NewToolTip", "NewMenu"}) {
        bus.connect(busName, path, QStringLiteral("org.kde.StatusNotifierItem"), QLatin1String(signal),
                    this, SLOT(itemChanged()));
    }
}

void StatusNotifierService::add(const QString &service, const QString &sender)
{
    QString id = service;
    if (id.startsWith(QLatin1Char('/')))
        id = sender + id;
    else if (!id.contains(QLatin1Char('/')) && id.startsWith(QLatin1Char(':')))
        id = id + QStringLiteral("/StatusNotifierItem");
    if (id.isEmpty())
        return;
    if (!m_registered.contains(id)) {
        m_registered.append(id);
        watchItem(id);
    }
    refresh();
}

void StatusNotifierService::remove(const QString &service)
{
    m_registered.removeAll(service);
    refresh();
}

void StatusNotifierService::ownerChanged(const QString &name, const QString &, const QString &after)
{
    if (!after.isEmpty())
        return;
    const QStringList copy = m_registered;
    for (const QString &item : copy) {
        if (busFor(item) == name || item == name)
            remove(item);
    }
}

void StatusNotifierService::itemChanged()
{
    refresh();
}

QVariantMap StatusNotifierService::describe(const QString &service) const
{
    QDBusInterface item(busFor(service), pathFor(service), QStringLiteral("org.kde.StatusNotifierItem"));
    QVariantMap row;
    row.insert(QStringLiteral("id"), service);
    row.insert(QStringLiteral("title"), item.property("Title").toString());
    row.insert(QStringLiteral("status"), item.property("Status").toString());
    const QString status = row.value(QStringLiteral("status")).toString();
    QString icon = item.property(status == QLatin1String("NeedsAttention") ? "AttentionIconName" : "IconName").toString();
    if (icon.isEmpty())
        icon = item.property("IconName").toString();
    row.insert(QStringLiteral("icon"), icon);
    row.insert(QStringLiteral("tooltip"), item.property("Title").toString());
    const QVariant tooltip = item.property("ToolTip");
    if (tooltip.canConvert<QDBusArgument>()) {
        const QDBusArgument argument = tooltip.value<QDBusArgument>();
        QString iconName;
        QVariant pixmaps;
        QString title;
        QString body;
        argument.beginStructure();
        argument >> iconName >> pixmaps >> title >> body;
        argument.endStructure();
        if (!title.isEmpty())
            row.insert(QStringLiteral("tooltip"), title);
        else if (!body.isEmpty())
            row.insert(QStringLiteral("tooltip"), body);
    }
    if (row.value(QStringLiteral("title")).toString().isEmpty())
        row.insert(QStringLiteral("title"), item.property("Id").toString());
    return row;
}

void StatusNotifierService::refresh()
{
    m_items.clear();
    for (const QString &service : m_registered) {
        const QVariantMap row = describe(service);
        if (row.value(QStringLiteral("status")).toString() == QLatin1String("Passive"))
            continue;
        m_items.append(row);
    }
    m_overflowCount = qMax(0, m_items.size() - 4);
    emit changed();
}

void StatusNotifierService::activate(const QString &id)
{
    QDBusInterface item(busFor(id), pathFor(id), QStringLiteral("org.kde.StatusNotifierItem"));
    item.call(QStringLiteral("Activate"), 0, 0);
}

void StatusNotifierService::secondaryActivate(const QString &id)
{
    QDBusInterface item(busFor(id), pathFor(id), QStringLiteral("org.kde.StatusNotifierItem"));
    item.call(QStringLiteral("SecondaryActivate"), 0, 0);
}

void StatusNotifierService::readMenu(const QDBusArgument &argument, QVariantList *rows, int depth) const
{
    if (depth > 4)
        return;
    argument.beginStructure();
    int id = 0;
    QVariantMap properties;
    argument >> id >> properties;
    argument.beginArray();
    while (!argument.atEnd()) {
        QDBusVariant child;
        argument >> child;
        if (child.variant().canConvert<QDBusArgument>())
            readMenu(child.variant().value<QDBusArgument>(), rows, depth + 1);
    }
    argument.endArray();
    argument.endStructure();
    const QString label = properties.value(QStringLiteral("label")).toString();
    if (id != 0 && !label.isEmpty() && properties.value(QStringLiteral("visible"), true).toBool())
        rows->append(QVariantMap{{QStringLiteral("id"), id}, {QStringLiteral("text"), label}});
}

QVariantList StatusNotifierService::menu(const QString &id)
{
    QVariantList rows;
    QDBusInterface item(busFor(id), pathFor(id), QStringLiteral("org.kde.StatusNotifierItem"));
    const QDBusObjectPath path = item.property("Menu").value<QDBusObjectPath>();
    if (path.path().isEmpty() || path.path() == QLatin1String("/")) {
        item.call(QStringLiteral("ContextMenu"), 0, 0);
        return rows;
    }
    QDBusInterface dbusmenu(busFor(id), path.path(), QStringLiteral("com.canonical.dbusmenu"));
    const QDBusMessage reply = dbusmenu.call(QStringLiteral("GetLayout"), 0, 1, QStringList{QStringLiteral("label"),
                                                                                           QStringLiteral("visible")});
    if (reply.type() != QDBusMessage::ReplyMessage || reply.arguments().size() < 2)
        return rows;
    const QDBusArgument layout = reply.arguments().at(1).value<QDBusArgument>();
    readMenu(layout, &rows, 0);
    return rows;
}

void StatusNotifierService::triggerMenu(const QString &id, int menuId)
{
    QDBusInterface item(busFor(id), pathFor(id), QStringLiteral("org.kde.StatusNotifierItem"));
    const QDBusObjectPath path = item.property("Menu").value<QDBusObjectPath>();
    if (path.path().isEmpty() || path.path() == QLatin1String("/")) {
        item.call(QStringLiteral("ContextMenu"), 0, 0);
        return;
    }
    QDBusInterface dbusmenu(busFor(id), path.path(), QStringLiteral("com.canonical.dbusmenu"));
    dbusmenu.call(QStringLiteral("Event"), menuId, QStringLiteral("clicked"), QVariant::fromValue(QDBusVariant()), uint(0));
}

StatusNotifierHost *createStatusNotifierHost(QObject *parent)
{
    return new StatusNotifierService(parent);
}

#include "statusnotifierhost.moc"
