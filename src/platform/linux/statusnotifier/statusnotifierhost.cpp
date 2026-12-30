#include "statusnotifierhost.h"

#include <QDBusAbstractAdaptor>
#include <QDBusArgument>
#include <QDBusConnection>
#include <QDBusConnectionInterface>
#include <QDBusContext>
#include <QDBusMessage>
#include <QDBusObjectPath>
#include <QDBusPendingCallWatcher>
#include <QDBusPendingReply>
#include <QDBusVariant>
#include <QCoreApplication>
#include <QHash>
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
    void requestMenu(const QString &id) override;
    void triggerMenu(const QString &id, int menuId) override;
    void refresh() override;

    void add(const QString &service, const QString &sender);
    void remove(const QString &service);
    QStringList registered() const { return m_registered; }

private Q_SLOTS:
    void ownerChanged(const QString &name, const QString &before, const QString &after);
    void itemChanged();

private:
    static constexpr int kTimeoutMs = 400;

    QString pathFor(const QString &service) const;
    QString busFor(const QString &service) const;
    void watchItem(const QString &service);
    void fetchItem(const QString &service, int generation);
    void fetchItemProperties(const QString &service, int generation);
    void finishRefresh(int generation);
    void publishRows();
    QVariantMap rowFromProperties(const QString &service, const QVariantMap &properties) const;
    void readMenu(const QDBusArgument &argument, QVariantList *rows, int depth) const;
    void callItem(const QString &id, const QString &method, const QVariantList &arguments = {});
    QDBusPendingCall asyncCall(const QString &service, const QString &interface, const QString &method,
                               const QVariantList &arguments = {}) const;
    QDBusPendingCall asyncProperty(const QString &service, const QString &name) const;

    QStringList m_registered;
    QHash<QString, QVariantMap> m_rows;
    QHash<QString, QVariantList> m_menus;
    int m_generation = 0;
    int m_pending = 0;
    bool m_refreshing = false;
    bool m_refreshQueued = false;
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

QDBusPendingCall StatusNotifierService::asyncCall(const QString &service, const QString &interface,
                                                  const QString &method, const QVariantList &arguments) const
{
    QDBusMessage message = QDBusMessage::createMethodCall(busFor(service), pathFor(service), interface, method);
    message.setArguments(arguments);
    return QDBusConnection::sessionBus().asyncCall(message, kTimeoutMs);
}

QDBusPendingCall StatusNotifierService::asyncProperty(const QString &service, const QString &name) const
{
    return asyncCall(service, QStringLiteral("org.freedesktop.DBus.Properties"), QStringLiteral("Get"),
                     {QStringLiteral("org.kde.StatusNotifierItem"), name});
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
    m_rows.remove(service);
    m_menus.remove(service);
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

QVariantMap StatusNotifierService::rowFromProperties(const QString &service, const QVariantMap &properties) const
{
    QVariantMap row;
    row.insert(QStringLiteral("id"), service);
    row.insert(QStringLiteral("title"), properties.value(QStringLiteral("Title")).toString());
    row.insert(QStringLiteral("status"), properties.value(QStringLiteral("Status")).toString());
    const QString status = row.value(QStringLiteral("status")).toString();
    QString icon = properties.value(status == QLatin1String("NeedsAttention") ? QStringLiteral("AttentionIconName")
                                                                              : QStringLiteral("IconName")).toString();
    if (icon.isEmpty())
        icon = properties.value(QStringLiteral("IconName")).toString();
    row.insert(QStringLiteral("icon"), icon);
    row.insert(QStringLiteral("tooltip"), properties.value(QStringLiteral("Title")).toString());
    const QVariant tooltip = properties.value(QStringLiteral("ToolTip"));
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
        row.insert(QStringLiteral("title"), properties.value(QStringLiteral("Id")).toString());
    return row;
}

void StatusNotifierService::publishRows()
{
    m_items.clear();
    for (const QString &service : m_registered) {
        const QVariantMap row = m_rows.value(service);
        if (row.isEmpty())
            continue;
        if (row.value(QStringLiteral("status")).toString() == QLatin1String("Passive"))
            continue;
        m_items.append(row);
    }
    m_overflowCount = qMax(0, m_items.size() - 4);
    emit changed();
}

void StatusNotifierService::finishRefresh(int generation)
{
    if (generation != m_generation)
        return;
    publishRows();
    m_refreshing = false;
    if (m_refreshQueued) {
        m_refreshQueued = false;
        refresh();
    }
}

void StatusNotifierService::fetchItem(const QString &service, int generation)
{
    auto *watcher = new QDBusPendingCallWatcher(
        asyncCall(service, QStringLiteral("org.freedesktop.DBus.Properties"), QStringLiteral("GetAll"),
                  {QStringLiteral("org.kde.StatusNotifierItem")}),
        this);
    connect(watcher, &QDBusPendingCallWatcher::finished, this, [this, service, generation, watcher] {
        watcher->deleteLater();
        if (generation != m_generation)
            return;
        const QDBusPendingReply<QVariantMap> reply = *watcher;
        if (!reply.isError()) {
            m_rows.insert(service, rowFromProperties(service, reply.value()));
            if (--m_pending <= 0)
                finishRefresh(generation);
            return;
        }
        fetchItemProperties(service, generation);
    });
}

void StatusNotifierService::fetchItemProperties(const QString &service, int generation)
{
    const QStringList names{QStringLiteral("Title"), QStringLiteral("Status"), QStringLiteral("IconName"),
                            QStringLiteral("AttentionIconName"), QStringLiteral("ToolTip"), QStringLiteral("Id")};
    auto *pending = new QObject(this);
    pending->setProperty("left", names.size());
    pending->setProperty("failed", false);
    auto properties = new QVariantMap;
    for (const QString &name : names) {
        auto *watcher = new QDBusPendingCallWatcher(asyncProperty(service, name), this);
        connect(watcher, &QDBusPendingCallWatcher::finished, this,
                [this, service, generation, name, pending, properties, watcher] {
            watcher->deleteLater();
            if (generation != m_generation) {
                if (pending->property("left").toInt() <= 1) {
                    delete properties;
                    pending->deleteLater();
                } else {
                    pending->setProperty("left", pending->property("left").toInt() - 1);
                }
                return;
            }
            const QDBusPendingReply<QDBusVariant> reply = *watcher;
            if (reply.isError())
                pending->setProperty("failed", true);
            else
                properties->insert(name, reply.value().variant());
            const int left = pending->property("left").toInt() - 1;
            pending->setProperty("left", left);
            if (left > 0)
                return;
            if (pending->property("failed").toBool() && properties->isEmpty())
                m_rows.remove(service);
            else
                m_rows.insert(service, rowFromProperties(service, *properties));
            delete properties;
            pending->deleteLater();
            if (--m_pending <= 0)
                finishRefresh(generation);
        });
    }
}

void StatusNotifierService::refresh()
{
    if (m_refreshing) {
        m_refreshQueued = true;
        return;
    }
    m_refreshing = true;
    const int generation = ++m_generation;
    if (m_registered.isEmpty()) {
        m_rows.clear();
        finishRefresh(generation);
        return;
    }
    m_pending = m_registered.size();
    const QStringList copy = m_registered;
    for (const QString &service : copy)
        fetchItem(service, generation);
}

void StatusNotifierService::callItem(const QString &id, const QString &method, const QVariantList &arguments)
{
    auto *watcher = new QDBusPendingCallWatcher(asyncCall(id, QStringLiteral("org.kde.StatusNotifierItem"), method, arguments),
                                                this);
    connect(watcher, &QDBusPendingCallWatcher::finished, watcher, &QObject::deleteLater);
}

void StatusNotifierService::activate(const QString &id)
{
    callItem(id, QStringLiteral("Activate"), {0, 0});
}

void StatusNotifierService::secondaryActivate(const QString &id)
{
    callItem(id, QStringLiteral("SecondaryActivate"), {0, 0});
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
    return m_menus.value(id);
}

void StatusNotifierService::requestMenu(const QString &id)
{
    auto *property = new QDBusPendingCallWatcher(asyncProperty(id, QStringLiteral("Menu")), this);
    connect(property, &QDBusPendingCallWatcher::finished, this, [this, id, property] {
        property->deleteLater();
        const QDBusPendingReply<QDBusVariant> reply = *property;
        QDBusObjectPath path;
        if (!reply.isError())
            path = reply.value().variant().value<QDBusObjectPath>();
        if (path.path().isEmpty() || path.path() == QLatin1String("/")) {
            callItem(id, QStringLiteral("ContextMenu"), {0, 0});
            m_menus.insert(id, {});
            emit menuReady(id, {});
            return;
        }
        QDBusMessage message = QDBusMessage::createMethodCall(busFor(id), path.path(), QStringLiteral("com.canonical.dbusmenu"),
                                                             QStringLiteral("GetLayout"));
        message.setArguments({0, 1, QStringList{QStringLiteral("label"), QStringLiteral("visible")}});
        auto *layout = new QDBusPendingCallWatcher(QDBusConnection::sessionBus().asyncCall(message, kTimeoutMs), this);
        connect(layout, &QDBusPendingCallWatcher::finished, this, [this, id, layout] {
            layout->deleteLater();
            QVariantList rows;
            const QDBusMessage reply = layout->reply();
            if (layout->isError() || reply.arguments().size() < 2) {
                m_menus.insert(id, rows);
                emit menuReady(id, rows);
                return;
            }
            const QDBusArgument layoutArgument = reply.arguments().at(1).value<QDBusArgument>();
            readMenu(layoutArgument, &rows, 0);
            m_menus.insert(id, rows);
            emit menuReady(id, rows);
        });
    });
}

void StatusNotifierService::triggerMenu(const QString &id, int menuId)
{
    auto *property = new QDBusPendingCallWatcher(asyncProperty(id, QStringLiteral("Menu")), this);
    connect(property, &QDBusPendingCallWatcher::finished, this, [this, id, menuId, property] {
        property->deleteLater();
        const QDBusPendingReply<QDBusVariant> reply = *property;
        QDBusObjectPath path;
        if (!reply.isError())
            path = reply.value().variant().value<QDBusObjectPath>();
        if (path.path().isEmpty() || path.path() == QLatin1String("/")) {
            callItem(id, QStringLiteral("ContextMenu"), {0, 0});
            return;
        }
        QDBusMessage message = QDBusMessage::createMethodCall(busFor(id), path.path(), QStringLiteral("com.canonical.dbusmenu"),
                                                             QStringLiteral("Event"));
        message.setArguments({menuId, QStringLiteral("clicked"), QVariant::fromValue(QDBusVariant()), uint(0)});
        auto *event = new QDBusPendingCallWatcher(QDBusConnection::sessionBus().asyncCall(message, kTimeoutMs), this);
        connect(event, &QDBusPendingCallWatcher::finished, event, &QObject::deleteLater);
    });
}

StatusNotifierHost *createStatusNotifierHost(QObject *parent)
{
    return new StatusNotifierService(parent);
}

#include "statusnotifierhost.moc"
