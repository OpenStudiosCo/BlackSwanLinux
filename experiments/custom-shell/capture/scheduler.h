// Preview scheduling decisions.
//
// The scheduler is a pure function of observed state, configuration and time.
// It knows nothing about Qt Quick, KWin or capture streams.
#pragma once

#include <cstdint>
#include <map>
#include <string>
#include <vector>

namespace blackswan {

using Millis = std::int64_t;

enum class Mode { Live, Limited, Intermittent, Cached, Suspended };

const char *modeName(Mode mode);
bool parseMode(const std::string &name, Mode &mode);

struct Policy {
    Mode mode = Mode::Suspended;
    int fps = 0;          // frame limit for Live and Limited; 0 is unrestricted
    Millis period = 0;    // refresh period for Intermittent
    std::string reason;

    bool sameAction(const Policy &o) const { return mode == o.mode && fps == o.fps && period == o.period; }
    // Frames per second this policy is expected to consume.
    double cost(int displayFps) const;
};

struct WindowState {
    std::string id;
    bool eligible = true;     // capture is permitted
    bool available = true;    // capture has not failed
    bool hovered = false;
    bool refresh = false;     // a bounded refresh is in progress
    bool focused = false;
    bool minimized = false;
    bool otherWorkspace = false;
    bool previewVisible = true; // the preview cell is inside the visible taskbar area
    bool fullscreen = false;
    int output = 0;
    Millis lastActivity = -1;
};

struct SessionState {
    bool taskbarVisible = true;
    int taskbarOutput = 0;
    bool batterySaving = false;
    double pressure = 0.0; // 0 idle .. 1 saturated
};

struct SchedulerConfig {
    double budget = 120;        // total preview frames per second
    int perWindowLimit = 30;    // upper bound for any single preview
    int displayFps = 60;
    Policy priority{Mode::Live, 0, 0, ""};
    Policy recent{Mode::Limited, 15, 0, ""};
    Policy visible{Mode::Limited, 10, 0, ""};
    Policy hidden{Mode::Intermittent, 0, 2000, ""};
    Policy offscreen{Mode::Cached, 0, 0, ""};
    Policy fullscreen{Mode::Suspended, 0, 0, ""};
    Policy barHidden{Mode::Suspended, 0, 0, ""};
    Millis recentFor = 5000;
    Millis holdFor = 1500;      // minimum time between changes of one preview's policy
    double batteryScale = 0.5;
    double pressureScale = 0.5; // budget multiplier at full pressure
};

struct Decision {
    Policy policy;
    Millis since = 0;
    bool refresh = false; // granted for a bounded refresh and released at once
};

struct Schedule {
    std::map<std::string, Decision> decisions;
    Millis nextDeadline = -1; // -1 when nothing changes with time alone
    double budget = 0;
    double allocated = 0;
};

Schedule schedule(const std::vector<WindowState> &windows, const SessionState &session, const SchedulerConfig &config,
                  const std::map<std::string, Decision> &previous, Millis now);

} // namespace blackswan
