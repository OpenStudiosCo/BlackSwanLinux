#include "desktopsession.h"

#include "audioprovider.h"
#include "faketray.h"
#include "networkmanager.h"
#include "networkprovider.h"
#include "pipewireaudio.h"
#include "powerprovider.h"
#include "statusnotifierhost.h"
#include "upower.h"

#include <KConfigGroup>
#include <KSharedConfig>
#include <QDateTime>
#include <QLocale>
#include <QProcess>
#include <QStandardPaths>
#include <QTime>
#include <QTimer>
#include <QTimeZone>

StatusNotifierHost *createStatusNotifierHost(QObject *parent);

namespace {

QString configuredTimeFormat()
{
    const KSharedConfig::Ptr config = KSharedConfig::openConfig(QStringLiteral("kdeglobals"));
    return config->group(QStringLiteral("Locale")).readEntry("TimeFormat");
}

bool sandboxFake()
{
    return qEnvironmentVariable("BLACKSWAN_TRAY_FAKE") == QLatin1String("1")
        && qEnvironmentVariable("BLACKSWAN_RUN") == QLatin1String("/run/blackswan")
        && qEnvironmentVariable("HOME") == QLatin1String("/home/blackswan");
}

} // namespace

DesktopSession *DesktopSession::instance()
{
    static DesktopSession session;
    return &session;
}

DesktopSession::DesktopSession(QObject *parent)
    : QObject(parent)
    , m_fake(sandboxFake())
{
    if (m_fake) {
        m_audio = new FakeAudio(this);
        m_network = new FakeNetwork(this);
        m_power = new FakePower(this);
        m_tray = new FakeStatusNotifier(this);
    } else {
        m_audio = new PipeWireAudio(this);
        m_network = new NetworkManagerProvider(this);
        m_power = new UPowerProvider(this);
        m_tray = createStatusNotifierHost(this);
    }
    startClock();
}

void DesktopSession::startClock()
{
    refreshClock();
    auto *timer = new QTimer(this);
    timer->setTimerType(Qt::VeryCoarseTimer);
    connect(timer, &QTimer::timeout, this, &DesktopSession::refreshClock);
    const int ms = (60 - QTime::currentTime().second()) * 1000 - QTime::currentTime().msec();
    QTimer::singleShot(qMax(250, ms), this, [this, timer] {
        refreshClock();
        timer->start(60000);
    });
}

void DesktopSession::refreshClock()
{
    const QDateTime now = QDateTime::currentDateTime();
    const QLocale locale;
    const QString format = !m_clockFormat.isEmpty() ? m_clockFormat : configuredTimeFormat();
    m_timeText = format.isEmpty() ? locale.toString(now.time(), QLocale::ShortFormat) : now.toString(format);
    m_dateText = locale.toString(now.date(), QLocale::ShortFormat);
    m_clockTooltip = locale.toString(now, QLocale::LongFormat) + QLatin1Char('\n') + QTimeZone::systemTimeZoneId();
    emit clockChanged();
}

void DesktopSession::setClockFormat(const QString &format)
{
    if (m_clockFormat == format)
        return;
    m_clockFormat = format;
    refreshClock();
}

bool DesktopSession::openSettings(const QString &module)
{
    QString program = QStandardPaths::findExecutable(QStringLiteral("systemsettings"));
    QStringList arguments;
    if (program.isEmpty()) {
        program = QStandardPaths::findExecutable(QStringLiteral("kcmshell6"));
        if (program.isEmpty() || module.isEmpty())
            return false;
        arguments << module;
    } else if (!module.isEmpty()) {
        arguments << module;
    }
    return QProcess::startDetached(program, arguments);
}

QVariantMap DesktopSession::snapshot() const
{
    QVariantList items = m_tray ? m_tray->items() : QVariantList{};
    return {
        {QStringLiteral("fake"), m_fake},
        {QStringLiteral("time"), m_timeText},
        {QStringLiteral("date"), m_dateText},
        {QStringLiteral("tooltip"), m_clockTooltip},
        {QStringLiteral("audio"), QVariantMap{
             {QStringLiteral("available"), m_audio && m_audio->available()},
             {QStringLiteral("name"), m_audio ? m_audio->deviceName() : QString()},
             {QStringLiteral("id"), m_audio ? m_audio->deviceId() : QString()},
             {QStringLiteral("volume"), m_audio ? m_audio->volume() : 0},
             {QStringLiteral("muted"), m_audio && m_audio->muted()},
             {QStringLiteral("devices"), m_audio ? m_audio->devices() : QVariantList{}},
         }},
        {QStringLiteral("network"), QVariantMap{
             {QStringLiteral("available"), m_network && m_network->available()},
             {QStringLiteral("connected"), m_network && m_network->connected()},
             {QStringLiteral("kind"), m_network ? m_network->kind() : QString()},
             {QStringLiteral("name"), m_network ? m_network->name() : QString()},
             {QStringLiteral("strength"), m_network ? m_network->strength() : -1},
             {QStringLiteral("networks"), m_network ? m_network->networks() : QVariantList{}},
         }},
        {QStringLiteral("power"), QVariantMap{
             {QStringLiteral("available"), m_power && m_power->available()},
             {QStringLiteral("present"), m_power && m_power->present()},
             {QStringLiteral("charging"), m_power && m_power->charging()},
             {QStringLiteral("percentage"), m_power ? m_power->percentage() : -1},
             {QStringLiteral("remaining"), m_power ? m_power->remainingSeconds() : -1},
             {QStringLiteral("low"), m_power && m_power->low()},
             {QStringLiteral("devices"), m_power ? m_power->devices() : QVariantList{}},
         }},
        {QStringLiteral("tray"), QVariantMap{
             {QStringLiteral("available"), m_tray && m_tray->available()},
             {QStringLiteral("items"), items},
             {QStringLiteral("overflow"), m_tray ? m_tray->overflowCount() : 0},
         }},
    };
}

bool DesktopSession::testAudio(qreal volume, bool muted, const QString &device)
{
    auto *audio = qobject_cast<FakeAudio *>(m_audio);
    if (!audio)
        return false;
    if (!device.isEmpty())
        audio->setDevice(device);
    audio->setVolume(volume);
    audio->setMuted(muted);
    return true;
}

bool DesktopSession::testNetwork(bool available, bool connected, const QString &kind, const QString &name, int strength)
{
    auto *network = qobject_cast<FakeNetwork *>(m_network);
    if (!network)
        return false;
    network->setAvailable(available);
    if (available)
        network->setState(connected, kind, name, strength);
    return true;
}

bool DesktopSession::testPower(bool available, bool present, bool charging, int percentage, int remaining)
{
    auto *power = qobject_cast<FakePower *>(m_power);
    if (!power)
        return false;
    power->setAvailable(available);
    if (available)
        power->setState(present, charging, percentage, remaining);
    return true;
}

bool DesktopSession::testTrayAdd(const QString &id, const QString &title, const QString &status)
{
    auto *tray = qobject_cast<FakeStatusNotifier *>(m_tray);
    if (!tray)
        return false;
    tray->addItem(id, title, status);
    return true;
}

bool DesktopSession::testTrayRemove(const QString &id)
{
    auto *tray = qobject_cast<FakeStatusNotifier *>(m_tray);
    if (!tray)
        return false;
    tray->removeItem(id);
    return true;
}

QString DesktopSession::testTrayAction() const
{
    auto *tray = qobject_cast<FakeStatusNotifier *>(m_tray);
    return tray ? tray->lastAction() : QString();
}

bool DesktopSession::testRestart()
{
    if (!m_fake)
        return false;
    if (auto *audio = qobject_cast<FakeAudio *>(m_audio))
        audio->restart();
    if (auto *network = qobject_cast<FakeNetwork *>(m_network))
        network->restart();
    if (auto *power = qobject_cast<FakePower *>(m_power))
        power->restart();
    if (auto *tray = qobject_cast<FakeStatusNotifier *>(m_tray))
        tray->restart();
    refreshClock();
    return true;
}
