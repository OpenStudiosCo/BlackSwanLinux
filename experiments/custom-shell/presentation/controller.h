// Per-window presentation state for the M3.3 experiment.
#pragma once

#include "geometry.h"
#include "policy.h"

#include <KConfigWatcher>
#include <KSharedConfig>
#include <QElapsedTimer>
#include <QHash>
#include <QJsonObject>
#include <QObject>
#include <QTimer>
#include <QVariantMap>

#include <functional>

class PresentationController;

// One window's presentation. The cell feeds observed state in and reads the
// resulting mode, transition state and capture refresh request out.
class PresentationWindow : public QObject
{
    Q_OBJECT
    Q_PROPERTY(PresentationController *controller READ controller WRITE setController)
    Q_PROPERTY(QString windowId READ windowId WRITE setWindowId NOTIFY changed)
    Q_PROPERTY(bool minimized READ minimized WRITE setMinimized)
    Q_PROPERTY(bool eligible READ eligible WRITE setEligible)
    Q_PROPERTY(bool streaming READ streaming WRITE setStreaming)
    Q_PROPERTY(bool available READ available WRITE setAvailable)
    Q_PROPERTY(bool hasContent READ hasContent WRITE setHasContent)
    Q_PROPERTY(double captureScale MEMBER m_captureScale)

    Q_PROPERTY(QString choice READ choice WRITE setChoice NOTIFY choiceChanged)
    Q_PROPERTY(QString mode READ mode NOTIFY changed)
    Q_PROPERTY(QString reason READ reason NOTIFY changed)
    Q_PROPERTY(bool fallback READ fallback NOTIFY changed)
    Q_PROPERTY(bool reflowed READ reflowed NOTIFY changed)
    Q_PROPERTY(bool wake READ wake NOTIFY wakeChanged)
    Q_PROPERTY(bool inFlight READ inFlight NOTIFY flightChanged)
    Q_PROPERTY(bool publishesGeometry READ publishesGeometry NOTIFY publishesChanged)

public:
    explicit PresentationWindow(QObject *parent = nullptr);
    ~PresentationWindow() override;

    PresentationController *controller() const { return m_controller; }
    void setController(PresentationController *c);
    QString windowId() const { return m_id; }
    void setWindowId(const QString &id);
    bool minimized() const { return m_minimized; }
    void setMinimized(bool v);
    bool eligible() const { return m_facts.eligible; }
    void setEligible(bool v);
    bool streaming() const { return m_streaming; }
    void setStreaming(bool v);
    bool available() const { return m_available; }
    void setAvailable(bool v);
    bool hasContent() const { return m_hasContent; }
    void setHasContent(bool v);

    QString choice() const;
    void setChoice(const QString &name);
    QString mode() const;
    QString reason() const;
    bool fallback() const { return m_decision.fallback; }
    bool reflowed() const { return m_reflowed; }
    bool wake() const { return m_wake; }
    bool inFlight() const { return m_inFlight; }
    bool publishesGeometry() const { return m_publishes; }

    // Ask to show the window. Returns true when the caller should activate it
    // now; otherwise restoreReady() is emitted once geometry is back.
    Q_INVOKABLE bool requestShow();
    Q_INVOKABLE void cancelShow();
    // Called once the initial state has been supplied.
    Q_INVOKABLE void observe() { m_observed = true; }
    // A captured frame of this size arrived during a refresh.
    Q_INVOKABLE void frame(int width, int height);
    Q_INVOKABLE QVariantMap report() const;

    void reevaluate();
    void handle(const QJsonObject &event);
    void settingsChanged();

Q_SIGNALS:
    void changed();
    void choiceChanged();
    void wakeChanged();
    void flightChanged();
    void publishesChanged();
    void restoreReady();

private:
    enum class Step { Idle, Landing, Inspecting, WakeReflow, Reflowing, WakeRestore, Restoring, Refreshing, Showing };

    void beginFlight();
    void endFlight();
    void dropFlight();
    void setInFlight(bool v);
    void awaitRelease(int waited);
    void updatePublishes();
    void setWake(bool v);
    void startReflow();
    void startRestore();
    void proceed();
    bool matches(const blackswan::presentation::Size &want) const;
    void sendCommand(const QString &op);
    void refreshContent();
    void finish();

    PresentationController *m_controller = nullptr;
    QString m_id;
    blackswan::presentation::WindowFacts m_facts;
    blackswan::presentation::Choice m_choice = blackswan::presentation::Choice::Default;
    blackswan::presentation::Decision m_decision;
    blackswan::presentation::Rect m_original;
    blackswan::presentation::Size m_requested;
    bool m_minimized = false;
    bool m_streaming = false;
    bool m_available = true;
    bool m_hasContent = true;
    bool m_publishes = false;
    bool m_reflowed = false;
    bool m_wake = false;
    bool m_inFlight = false;
    bool m_showAfter = false;
    bool m_inspected = false;
    bool m_adopted = false;
    bool m_observed = false;
    Step m_step = Step::Idle;
    int m_seq = 0;
    int m_settleMs = 0;
    int m_restoreMs = 0;
    blackswan::presentation::Rect m_accepted;
    blackswan::presentation::Rect m_restoredTo;
    QTimer m_flight;
    QTimer m_guard;

    QElapsedTimer m_flightClock;
    int m_flightSpan = 0;
    double m_covered = 0;
    int m_flightId = 0;
    bool m_awaitingContent = false;
    qint64 m_hiddenAt = 0;
    qint64 m_shownAt = 0;

    double m_captureScale = 1;
    bool m_frameValid = false;
    blackswan::presentation::Size m_before;
    blackswan::presentation::Size m_frame;
    int m_refreshMs = -1;
    QString m_refreshed;
    QElapsedTimer m_refreshClock;
};

class PresentationController : public QObject
{
    Q_OBJECT
    Q_PROPERTY(QString defaultMode READ defaultMode WRITE setDefaultMode NOTIFY changed)
    Q_PROPERTY(bool animations READ animations WRITE setAnimations NOTIFY changed)
    Q_PROPERTY(int duration READ duration WRITE setDuration NOTIFY changed)
    Q_PROPERTY(int flightDuration READ flightDuration NOTIFY changed)
    Q_PROPERTY(bool debug READ debug CONSTANT)
    Q_PROPERTY(bool connected READ connected NOTIFY changed)
    Q_PROPERTY(bool effectLoaded READ effectLoaded NOTIFY changed)

public:
    // Matches HANDOVER_MS in the flight effect.
    static constexpr int Handover = 80;

    explicit PresentationController(QObject *parent = nullptr);
    ~PresentationController() override;

    QString defaultMode() const;
    void setDefaultMode(const QString &name);
    blackswan::presentation::Mode mode() const { return m_default; }
    bool animations() const { return m_animations; }
    void setAnimations(bool v);
    int duration() const { return m_duration; }
    void setDuration(int ms);
    int flightDuration() const;
    bool debug() const { return m_debug; }
    bool connected() const { return m_bridge.connected(); }
    bool effectLoaded() const { return m_effectLoaded; }
    const blackswan::presentation::Config &config() const { return m_config; }

    Q_INVOKABLE void start(const QString &script);
    Q_INVOKABLE QVariantMap describe() const;
    Q_INVOKABLE void setTarget(double width, double height);

    void add(PresentationWindow *w);
    void remove(PresentationWindow *w);
    void send(const QJsonObject &command) { m_bridge.send(command); }
    QJsonObject facts(const QString &id) const { return m_facts.value(id); }
    // Report whether the compositor is still animating any window.
    void animating(QObject *context, std::function<void(bool)> done);

Q_SIGNALS:
    void changed();

private:
    int wanted() const;
    void applyEffect();
    void setEffectLoaded(bool v);
    void readFactor();
    void notifyAll();

    GeometryBridge m_bridge;
    QHash<QString, PresentationWindow *> m_windows;
    QHash<QString, QJsonObject> m_facts;
    blackswan::presentation::Config m_config;
    blackswan::presentation::Mode m_default = blackswan::presentation::Mode::Scale;
    KSharedConfigPtr m_globals;
    KConfigWatcher::Ptr m_watcher;
    bool m_animations = true;
    bool m_debug = false;
    bool m_started = false;
    bool m_effectLoaded = false;
    int m_effectRequest = 0;
    int m_duration = 280;
    double m_factor = 1.0;
};
