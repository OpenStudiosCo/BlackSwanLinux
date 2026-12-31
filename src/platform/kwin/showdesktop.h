// Native Show Desktop through the compositor. Black Swan does not minimise windows itself.
#pragma once

#include <QObject>

class ShowDesktop : public QObject
{
    Q_OBJECT
    Q_PROPERTY(bool active READ active NOTIFY activeChanged)
    Q_PROPERTY(bool available READ available NOTIFY activeChanged)

public:
    explicit ShowDesktop(QObject *parent = nullptr);

    bool active() const { return m_active; }
    bool available() const { return m_available; }

    Q_INVOKABLE void toggle();
    Q_INVOKABLE void setActive(bool active);

public Q_SLOTS:
    void refresh();

Q_SIGNALS:
    void activeChanged();

private:
    void apply(bool active);

    bool m_active = false;
    bool m_available = false;
};
