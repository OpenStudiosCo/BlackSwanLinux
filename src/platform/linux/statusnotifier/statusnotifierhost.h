// Hosts StatusNotifier items without plasmashell.
#pragma once

#include <QObject>
#include <QString>
#include <QVariantList>
#include <QVariantMap>

class StatusNotifierHost : public QObject
{
    Q_OBJECT
    Q_PROPERTY(bool available READ available NOTIFY changed)
    Q_PROPERTY(QVariantList items READ items NOTIFY changed)
    Q_PROPERTY(int overflowCount READ overflowCount NOTIFY changed)

public:
    using QObject::QObject;

    bool available() const { return m_available; }
    QVariantList items() const { return m_items; }
    int overflowCount() const { return m_overflowCount; }

    Q_INVOKABLE virtual void activate(const QString &id) = 0;
    Q_INVOKABLE virtual void secondaryActivate(const QString &id) = 0;
    Q_INVOKABLE virtual QVariantList menu(const QString &id) = 0;
    Q_INVOKABLE virtual void requestMenu(const QString &id) { emit menuReady(id, menu(id)); }
    Q_INVOKABLE virtual void triggerMenu(const QString &id, int menuId) = 0;
    Q_INVOKABLE virtual void refresh() {}

Q_SIGNALS:
    void changed();
    void menuReady(const QString &id, const QVariantList &entries);

protected:
    bool m_available = false;
    QVariantList m_items;
    int m_overflowCount = 0;
};
