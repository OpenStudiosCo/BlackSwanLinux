// Session services used by the tray and quick settings.
#pragma once

#include "audioprovider.h"
#include "networkprovider.h"
#include "powerprovider.h"
#include "statusnotifierhost.h"

#include <QObject>
#include <QString>
#include <QVariantList>
#include <QVariantMap>

class DesktopSession : public QObject
{
    Q_OBJECT
    Q_PROPERTY(AudioProvider *audio READ audio CONSTANT)
    Q_PROPERTY(NetworkProvider *network READ network CONSTANT)
    Q_PROPERTY(PowerProvider *power READ power CONSTANT)
    Q_PROPERTY(StatusNotifierHost *tray READ tray CONSTANT)
    Q_PROPERTY(QString timeText READ timeText NOTIFY clockChanged)
    Q_PROPERTY(QString dateText READ dateText NOTIFY clockChanged)
    Q_PROPERTY(QString clockTooltip READ clockTooltip NOTIFY clockChanged)
    Q_PROPERTY(bool fake READ fake CONSTANT)

public:
    static DesktopSession *instance();

    AudioProvider *audio() const { return m_audio; }
    NetworkProvider *network() const { return m_network; }
    PowerProvider *power() const { return m_power; }
    StatusNotifierHost *tray() const { return m_tray; }
    QString timeText() const { return m_timeText; }
    QString dateText() const { return m_dateText; }
    QString clockTooltip() const { return m_clockTooltip; }
    bool fake() const { return m_fake; }

    Q_INVOKABLE void refreshClock();
    Q_INVOKABLE void setClockFormat(const QString &format);
    Q_INVOKABLE bool openSettings(const QString &module);
    Q_INVOKABLE QVariantMap snapshot() const;
    Q_INVOKABLE bool testAudio(qreal volume, bool muted, const QString &device);
    Q_INVOKABLE bool testNetwork(bool available, bool connected, const QString &kind, const QString &name, int strength);
    Q_INVOKABLE bool testPower(bool available, bool present, bool charging, int percentage, int remaining);
    Q_INVOKABLE bool testTrayAdd(const QString &id, const QString &title, const QString &status);
    Q_INVOKABLE bool testTrayRemove(const QString &id);
    Q_INVOKABLE QString testTrayAction() const;
    Q_INVOKABLE bool testRestart();

Q_SIGNALS:
    void clockChanged();

private:
    explicit DesktopSession(QObject *parent = nullptr);
    void startClock();

    AudioProvider *m_audio = nullptr;
    NetworkProvider *m_network = nullptr;
    PowerProvider *m_power = nullptr;
    StatusNotifierHost *m_tray = nullptr;
    QString m_timeText;
    QString m_dateText;
    QString m_clockTooltip;
    QString m_clockFormat;
    bool m_fake = false;
};
