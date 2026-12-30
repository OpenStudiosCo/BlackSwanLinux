// In-memory tray providers for isolated nested tests.
#pragma once

#include "audioprovider.h"
#include "networkprovider.h"
#include "powerprovider.h"
#include "statusnotifierhost.h"

class FakeAudio : public AudioProvider
{
    Q_OBJECT
public:
    explicit FakeAudio(QObject *parent = nullptr);
    void setVolume(qreal volume) override;
    void setMuted(bool muted) override;
    void setDevice(const QString &id) override;
    void setAvailable(bool available);
    void restart();
};

class FakeNetwork : public NetworkProvider
{
    Q_OBJECT
public:
    explicit FakeNetwork(QObject *parent = nullptr);
    Q_INVOKABLE void setState(bool connected, const QString &kind, const QString &name, int strength);
    void setAvailable(bool available);
    void restart();
};

class FakePower : public PowerProvider
{
    Q_OBJECT
public:
    explicit FakePower(QObject *parent = nullptr);
    Q_INVOKABLE void setState(bool present, bool charging, int percentage, int remaining);
    void setAvailable(bool available);
    void restart();
};

class FakeStatusNotifier : public StatusNotifierHost
{
    Q_OBJECT
public:
    explicit FakeStatusNotifier(QObject *parent = nullptr);
    void activate(const QString &id) override;
    void secondaryActivate(const QString &id) override;
    QVariantList menu(const QString &id) override;
    void triggerMenu(const QString &id, int menuId) override;
    Q_INVOKABLE void addItem(const QString &id, const QString &title, const QString &status);
    Q_INVOKABLE void removeItem(const QString &id);
    Q_INVOKABLE QString lastAction() const { return m_lastAction; }
    void restart();

private:
    void publish();
    QString m_lastAction;
};
