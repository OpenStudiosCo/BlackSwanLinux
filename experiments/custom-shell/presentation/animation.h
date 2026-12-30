// Compositor animation for presentation transitions.
//
// Loads the KWin flight effect and follows the session's animation speed.
// The controller only learns whether the effect is available and how fast
// the user wants animations to run.
#pragma once

#include <KConfigWatcher>
#include <KSharedConfig>
#include <QObject>

#include <functional>

class CompositorAnimation : public QObject
{
    Q_OBJECT

public:
    explicit CompositorAnimation(QObject *parent = nullptr);

    // The user's animation speed. 0 turns animations off.
    double factor() const { return m_factor; }
    bool loaded() const { return m_loaded; }

    // Load the effect with this duration, or unload it when duration is 0.
    void apply(int duration);
    // Report whether the compositor is still animating any window.
    void animating(QObject *context, int timeout, std::function<void(bool)> done);
    // Notice an effect that was unloaded from outside.
    void verify();

Q_SIGNALS:
    void factorChanged();
    void loadedChanged();

private:
    void readFactor();
    void setLoaded(bool v);

    KSharedConfigPtr m_globals;
    KConfigWatcher::Ptr m_watcher;
    double m_factor = 1.0;
    bool m_loaded = false;
    int m_request = 0;
};
