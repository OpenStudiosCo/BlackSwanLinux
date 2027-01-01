// Session taskbar organisation: user order and manual stacks.
#pragma once

#include <QObject>
#include <QString>
#include <QStringList>
#include <QVariantList>
#include <QVariantMap>
#include <QVector>

class TaskbarOrganisation : public QObject
{
    Q_OBJECT
    Q_PROPERTY(QVariantList entries READ entries NOTIFY changed)
    Q_PROPERTY(int revision READ revision NOTIFY changed)

public:
    explicit TaskbarOrganisation(QObject *parent = nullptr);

    QVariantList entries() const;
    int revision() const { return m_revision; }

    Q_INVOKABLE void sync(const QStringList &liveWindowIds);
    Q_INVOKABLE QStringList orderedWindowIds() const;
    Q_INVOKABLE QString entryForWindow(const QString &windowId) const;
    Q_INVOKABLE QStringList members(const QString &entryId) const;
    Q_INVOKABLE bool isStack(const QString &entryId) const;
    Q_INVOKABLE int indexOf(const QString &entryId) const;

    Q_INVOKABLE bool move(const QString &entryId, int index);
    Q_INVOKABLE bool moveBy(const QString &entryId, int delta);
    Q_INVOKABLE QString group(const QString &sourceWindowId, const QString &targetWindowId);
    Q_INVOKABLE bool addToStack(const QString &windowId, const QString &stackId);
    Q_INVOKABLE bool detach(const QString &windowId);
    Q_INVOKABLE bool ungroup(const QString &stackId);

    Q_INVOKABLE bool load(const QString &path);
    Q_INVOKABLE bool save(const QString &path) const;

    // Representative selection is independent of QML delegate lifetime.
    // shownIds are currently taskbar-eligible members. activeId may be empty.
    Q_INVOKABLE QString representative(const QString &entryId, const QStringList &shownIds,
                                       const QString &activeId) const;
    Q_INVOKABLE QVariantMap snapshot() const;
    Q_INVOKABLE QStringList invariantErrors(const QStringList &eligibleWindowIds) const;

Q_SIGNALS:
    void changed();

private:
    struct Entry {
        QString id;
        QStringList windows;
        bool stack = false;
    };

    int findEntry(const QString &entryId) const;
    int findWindow(const QString &windowId) const;
    void extract(const QString &windowId);
    void collapse(int index);
    void bump();

    QVector<Entry> m_entries;
    int m_revision = 0;
    int m_stackSerial = 1;
};
