// Qt binding of the capture controller and scheduler.
//
// CaptureRuntime owns one timer for every preview. Each PreviewCapture mirrors
// the controller's backend requests as properties that a QML capture backend
// carries out.
#pragma once

#include "capture.h"

#include <QDBusConnection>
#include <QElapsedTimer>
#include <QObject>
#include <QTimer>
#include <QVariantMap>

#include <memory>
#include <optional>

class CaptureRuntime;

class PreviewCapture : public QObject, private blackswan::Backend
{
    Q_OBJECT
    Q_PROPERTY(CaptureRuntime *runtime READ runtime WRITE setRuntime)
    Q_PROPERTY(QString windowId READ windowId WRITE setWindowId NOTIFY changed)
    Q_PROPERTY(bool excluded READ excluded WRITE setExcluded NOTIFY changed)
    // Observed state consumed by the scheduler.
    Q_PROPERTY(bool hovered READ hoveredValue WRITE setHovered)
    // Requests a bounded refresh. It ends by itself after RefreshLimit.
    Q_PROPERTY(bool refresh READ refreshValue WRITE setRefresh)
    Q_PROPERTY(bool focused READ focusedValue WRITE setFocused)
    Q_PROPERTY(bool minimized READ minimizedValue WRITE setMinimized)
    Q_PROPERTY(bool otherWorkspace READ otherWorkspaceValue WRITE setOtherWorkspace)
    Q_PROPERTY(bool previewVisible READ previewVisibleValue WRITE setPreviewVisible)
    Q_PROPERTY(bool fullscreen READ fullscreenValue WRITE setFullscreen)
    Q_PROPERTY(int output READ outputValue WRITE setOutput)
    // Requests for the capture backend.
    Q_PROPERTY(int generation READ generation NOTIFY streamChanged)
    Q_PROPERTY(QString streamWindow READ streamWindow NOTIFY streamChanged)
    Q_PROPERTY(bool streamActive READ streamActive NOTIFY streamChanged)
    Q_PROPERTY(int streamFps READ streamFps NOTIFY streamChanged)
    Q_PROPERTY(bool cached READ cached NOTIFY streamChanged)
    // Resulting state.
    Q_PROPERTY(QString state READ state NOTIFY changed)
    Q_PROPERTY(QString content READ content NOTIFY changed)
    Q_PROPERTY(QString mode READ mode NOTIFY changed)
    Q_PROPERTY(QString reason READ reason NOTIFY changed)
    Q_PROPERTY(bool eligible READ eligible NOTIFY changed)
    // A granted refresh is streaming and has a frame in its current format.
    Q_PROPERTY(bool refreshReady READ refreshReady NOTIFY changed)

public:
    bool hoveredValue() const { return m_hovered; }
    bool refreshValue() const { return m_refresh; }
    static constexpr blackswan::Millis RefreshLimit = 4000;
    bool focusedValue() const { return m_focused; }
    bool minimizedValue() const { return m_minimized; }
    bool otherWorkspaceValue() const { return m_otherWorkspace; }
    bool previewVisibleValue() const { return m_previewVisible; }
    bool fullscreenValue() const { return m_fullscreen; }
    int outputValue() const { return m_output; }
    explicit PreviewCapture(QObject *parent = nullptr);
    ~PreviewCapture() override;

    CaptureRuntime *runtime() const { return m_runtime; }
    void setRuntime(CaptureRuntime *runtime);
    QString windowId() const;
    void setWindowId(const QString &id);
    bool excluded() const { return m_excluded; }
    void setExcluded(bool excluded);
    void setHovered(bool v);
    void setRefresh(bool v);
    blackswan::Millis refreshDeadline() const { return m_refreshUntil; }
    void expireRefresh(blackswan::Millis t);
    void setFocused(bool v);
    void setMinimized(bool v) { observe(m_minimized, v); }
    void setOtherWorkspace(bool v) { observe(m_otherWorkspace, v); }
    void setPreviewVisible(bool v);
    void setFullscreen(bool v) { observe(m_fullscreen, v); }
    void setOutput(int v);

    int generation() const { return m_streamGen; }
    QString streamWindow() const { return m_streamWindow; }
    bool streamActive() const { return m_streamActive; }
    int streamFps() const { return m_streamFps; }
    bool cached() const { return m_cached; }
    QString state() const;
    QString content() const;
    QString mode() const;
    QString reason() const;
    bool eligible() const { return m_capture.eligibility().allowed(); }

    Q_INVOKABLE void negotiated(int generation);
    Q_INVOKABLE void frame(int generation, int width = 0, int height = 0);
    Q_INVOKABLE void formatChanged(int generation);
    bool refreshReady() const;
    void setGranted(bool v) { m_granted = v; }
    Q_INVOKABLE void snapshotted(int generation, int snapshot);
    Q_INVOKABLE void snapshotFailed(int generation, int snapshot, const QString &error);
    Q_INVOKABLE bool awaitsSnapshot(int generation, int snapshot) const;
    Q_INVOKABLE void failed(int generation, const QString &error);
    Q_INVOKABLE void retry();
    Q_INVOKABLE void close();
    Q_INVOKABLE QVariantMap report() const;
    void swapped();

    blackswan::Capture &capture() { return m_capture; }
    blackswan::WindowState observed() const;
    void updateEligibility();
    void settle();

Q_SIGNALS:
    void changed();
    void streamChanged();
    void snapshotRequested(int generation, int snapshot);
    void cacheDropped();
    // A frame of this size was received while a refresh is in progress.
    void refreshFrame(int width, int height);

private:
    void open(blackswan::Generation g, const std::string &window, int fps) override;
    void close(blackswan::Generation g) override;
    void setActive(blackswan::Generation g, bool active) override;
    void setRate(blackswan::Generation g, int fps) override;
    void snapshot(blackswan::Generation g, blackswan::SnapshotId s) override;
    void dropCache() override;
    void observe(bool &field, bool v);
    blackswan::Millis now() const;

    CaptureRuntime *m_runtime = nullptr;
    blackswan::Capture m_capture;
    bool m_excluded = false;
    bool m_refresh = false;
    blackswan::Millis m_refreshUntil = -1;
    bool m_granted = false;
    bool m_awaitingFormat = false; // a rate change has not been negotiated yet
    bool m_formatFrame = false;    // a frame arrived since the last format change
    bool m_lastReady = false;
    int m_frameWidth = 0, m_frameHeight = 0;
    bool m_hovered = false, m_focused = false, m_minimized = false, m_otherWorkspace = false;
    bool m_previewVisible = true, m_fullscreen = false;
    int m_output = 0;
    blackswan::Millis m_lastActivity = -1;

    int m_streamGen = 0;
    QString m_streamWindow;
    bool m_streamActive = false;
    int m_streamFps = 0;
    bool m_cached = false;
    std::uint64_t m_presented = 0;
    std::uint64_t m_seenShown = 0;
    blackswan::State m_lastState = blackswan::State::Idle;
    blackswan::Content m_lastContent = blackswan::Content::None;
    QString m_lastReason;
};

class CaptureRuntime : public QObject
{
    Q_OBJECT
    Q_PROPERTY(bool taskbarVisible READ taskbarVisibleValue WRITE setTaskbarVisible NOTIFY sessionChanged)
    Q_PROPERTY(int taskbarOutput READ taskbarOutputValue WRITE setTaskbarOutput)
    Q_PROPERTY(bool batterySaving READ batterySavingValue WRITE setBatterySaving)
    Q_PROPERTY(double pressure READ pressureValue WRITE setPressure)
    Q_PROPERTY(bool locked READ locked NOTIFY sessionChanged)
    Q_PROPERTY(QString lockState READ lockState NOTIFY sessionChanged)
    Q_PROPERTY(bool retainStream READ retainStream WRITE setRetainStream)
    Q_PROPERTY(double budget READ budget WRITE setBudget)

public:
    bool taskbarVisibleValue() const { return m_taskbarVisible; }
    int taskbarOutputValue() const { return m_taskbarOutput; }
    bool batterySavingValue() const { return m_batterySaving; }
    double pressureValue() const { return m_pressure; }
    explicit CaptureRuntime(QObject *parent = nullptr);
    // Watch the lock service on a given bus. sandbox is for isolated test sessions.
    CaptureRuntime(const QDBusConnection &bus, bool sandbox, QObject *parent = nullptr);
    ~CaptureRuntime() override;

    blackswan::Millis now() const { return m_clock.elapsed(); }
    void add(PreviewCapture *p);
    void remove(PreviewCapture *p);
    void invalidate();
    void arm();

    void setTaskbarVisible(bool v);
    void setTaskbarOutput(int v);
    void setBatterySaving(bool v);
    void setPressure(double v);
    bool locked() const { return m_lock.state() != blackswan::LockState::Unlocked; }
    blackswan::LockState lock() const { return m_lock.state(); }
    QString lockState() const;
    bool retainStream() const { return m_retain; }
    void setRetainStream(bool v);
    double budget() const { return m_config.budget; }
    void setBudget(double v);

    // Replace scheduling with one fixed policy for every preview, or return to
    // scheduling with an empty mode. Eligibility still applies.
    Q_INVOKABLE bool setOverride(const QString &mode, double value = 0);
    Q_INVOKABLE bool configure(const QString &key, const QVariant &value);
    Q_INVOKABLE QVariantMap describe() const;
    Q_INVOKABLE QVariantMap snapshot() const;
    // Called after the shell window swaps a frame, to count preview updates.
    Q_INVOKABLE void swapped();
    void note(const QString &event, PreviewCapture *preview = nullptr);

Q_SIGNALS:
    void sessionChanged();

private:
    void run();
    void reschedule();
    void lockChanged();
    void publishRuntime();
    void paceStarts();

    QElapsedTimer m_clock;
    QTimer m_timer;
    QList<PreviewCapture *> m_previews;
    blackswan::SchedulerConfig m_config;
    blackswan::Schedule m_schedule;
    std::optional<blackswan::Policy> m_override;
    bool m_dirty = true;
    bool m_taskbarVisible = true;
    int m_taskbarOutput = 0;
    bool m_batterySaving = false;
    double m_pressure = 0;
    blackswan::LockTracker m_lock;
    bool m_retain = true;
    QTimer m_publish;
    bool m_diagnostics = false;
    blackswan::Millis m_published = -1;
};
