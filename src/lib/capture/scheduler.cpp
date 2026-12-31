#include "scheduler.h"

#include <algorithm>
#include <set>

namespace blackswan {

const char *modeName(Mode mode)
{
    switch (mode) {
    case Mode::Live: return "live";
    case Mode::Limited: return "limited";
    case Mode::Intermittent: return "intermittent";
    case Mode::Cached: return "cached";
    case Mode::Suspended: return "suspended";
    }
    return "unknown";
}

bool parseMode(const std::string &name, Mode &mode)
{
    for (Mode m : {Mode::Live, Mode::Limited, Mode::Intermittent, Mode::Cached, Mode::Suspended}) {
        if (name == modeName(m)) {
            mode = m;
            return true;
        }
    }
    return false;
}

double Policy::cost(int displayFps) const
{
    switch (mode) {
    case Mode::Live: return fps > 0 ? std::min(fps, displayFps) : displayFps;
    case Mode::Limited: return fps;
    case Mode::Intermittent: return period > 0 ? 1000.0 / double(period) : 0.0;
    default: return 0.0;
    }
}

namespace {

// Rates are rounded down to these steps so that small budget changes do not
// renegotiate streams.
constexpr int Steps[] = {60, 30, 20, 15, 10, 5, 2, 1};
constexpr int RefreshFps = 15;

int step(double fps)
{
    for (int s : Steps)
        if (s <= fps + 1e-9)
            return s;
    return 0;
}

struct Candidate {
    const WindowState *window;
    Policy policy;
    int rank;      // lower is served first
    bool immediate; // bypasses the hold time
};

Policy with(Policy p, const char *reason)
{
    p.reason = reason;
    return p;
}

Policy capped(Policy p, const SchedulerConfig &c)
{
    if (p.mode == Mode::Live) {
        const int wanted = p.fps > 0 ? p.fps : c.displayFps;
        if (c.perWindowLimit > 0 && wanted > c.perWindowLimit) {
            p.mode = Mode::Limited;
            p.fps = c.perWindowLimit;
        }
    } else if (p.mode == Mode::Limited) {
        if (c.perWindowLimit > 0)
            p.fps = std::min(p.fps, c.perWindowLimit);
        p.fps = std::max(1, p.fps);
    }
    return p;
}

// Fit a policy into the remaining budget, demoting it when necessary.
Policy fit(Policy p, double remaining, const SchedulerConfig &c)
{
    if (p.cost(c.displayFps) <= remaining + 1e-9)
        return p;
    if (p.mode == Mode::Live || p.mode == Mode::Limited) {
        const int fps = step(remaining);
        if (fps >= 2)
            return {Mode::Limited, fps, 0, p.reason + ", reduced by budget"};
        Policy slow{Mode::Intermittent, 0, std::max<Millis>(c.hidden.period, 1000), p.reason + ", reduced by budget"};
        if (slow.cost(c.displayFps) <= remaining + 1e-9)
            return slow;
    }
    return {Mode::Cached, 0, 0, p.reason + ", over budget"};
}

void earliest(Millis &deadline, Millis at)
{
    if (deadline < 0 || at < deadline)
        deadline = at;
}

} // namespace

Schedule schedule(const std::vector<WindowState> &windows, const SessionState &session, const SchedulerConfig &config,
                  const std::map<std::string, Decision> &previous, Millis now)
{
    Schedule out;
    double budget = config.budget;
    if (session.batterySaving)
        budget *= config.batteryScale;
    const double pressure = std::clamp(session.pressure, 0.0, 1.0);
    budget *= 1.0 - pressure * (1.0 - config.pressureScale);
    out.budget = budget;

    std::set<int> fullscreenOutputs;
    for (const WindowState &w : windows)
        if (w.fullscreen && !w.minimized && !w.otherWorkspace)
            fullscreenOutputs.insert(w.output);
    const bool barCovered = fullscreenOutputs.count(session.taskbarOutput) > 0;

    std::vector<Candidate> candidates;
    for (const WindowState &w : windows) {
        Candidate c{&w, {}, 5, false};
        if (!w.eligible) {
            c = {&w, {Mode::Suspended, 0, 0, "not eligible"}, 9, true};
        } else if (!w.available) {
            c = {&w, {Mode::Suspended, 0, 0, "capture unavailable"}, 9, true};
        } else if (!session.taskbarVisible) {
            c = {&w, with(config.barHidden, "taskbar hidden"), 8, true};
        } else if (barCovered || fullscreenOutputs.count(w.output)) {
            c = {&w, with(config.fullscreen, "fullscreen window"), 8, true};
        } else if (!w.previewVisible) {
            // Overflow scrolling changes which previews are on screen. Holding
            // the previous live or cached policy would keep the wrong frames.
            c = {&w, with(config.offscreen, "preview off screen"), 7, true};
        } else if (w.refresh) {
            // A refresh needs only a few frames, so it is capped to let
            // several windows refresh together.
            Policy refresh = with(config.priority, "refresh");
            if (refresh.cost(config.displayFps) > RefreshFps)
                refresh = {Mode::Limited, RefreshFps, 0, refresh.reason};
            c = {&w, refresh, 0, true};
            // A running refresh keeps its rate, since changing it would
            // renegotiate the stream in the middle of the refresh.
            auto old = previous.find(w.id);
            if (old != previous.end() && old->second.refresh
                && (old->second.policy.mode == Mode::Live || old->second.policy.mode == Mode::Limited)) {
                c.policy = with(old->second.policy, "refresh");
                c.rank = -1;
            }
        } else if (w.hovered) {
            c = {&w, with(config.priority, "hovered"), 0, true};
        } else if (w.focused && !w.minimized) {
            c = {&w, with(config.priority, "focused"), 1, false};
        } else if (w.minimized || w.otherWorkspace) {
            c = {&w, with(config.hidden, w.minimized ? "minimized" : "other workspace"), 4, false};
        } else if (w.lastActivity >= 0 && now - w.lastActivity < config.recentFor) {
            c = {&w, with(config.recent, "recent activity"), 2, false};
            earliest(out.nextDeadline, w.lastActivity + config.recentFor);
        } else {
            c = {&w, with(config.visible, "visible"), 3, false};
        }
        c.policy = capped(c.policy, config);
        candidates.push_back(c);
    }

    std::stable_sort(candidates.begin(), candidates.end(), [](const Candidate &a, const Candidate &b) {
        return a.rank < b.rank;
    });

    // When the budget is short, keep an intermittent floor for lower priorities
    // and share the rest evenly among previews of the same priority.
    const double floor = 1000.0 / double(std::max<Millis>(config.hidden.period, 1000));
    auto floorOf = [&](const Candidate &c) { return std::min(floor, c.policy.cost(config.displayFps)); };
    double below = 0;
    for (const Candidate &c : candidates)
        below += floorOf(c);
    double remaining = budget;
    for (size_t i = 0; i < candidates.size();) {
        size_t end = i;
        double wanted = 0;
        while (end < candidates.size() && candidates[end].rank == candidates[i].rank) {
            wanted += candidates[end].policy.cost(config.displayFps);
            below -= floorOf(candidates[end]);
            ++end;
        }
        const double keep = std::clamp(below, 0.0, std::max(0.0, remaining) / 2);
        const double available = std::max(0.0, remaining - keep);
        if (wanted > available + 1e-9) {
            const double share = available / double(end - i);
            for (size_t k = i; k < end; ++k)
                candidates[k].policy = fit(candidates[k].policy, share, config);
        }
        for (size_t k = i; k < end; ++k)
            remaining -= candidates[k].policy.cost(config.displayFps);
        i = end;
    }

    remaining = budget;
    for (Candidate &c : candidates) {
        Policy policy = fit(c.policy, remaining, config);
        Decision d{policy, now, c.window->refresh && c.rank <= 0};
        auto old = previous.find(c.window->id);
        if (old != previous.end()) {
            const Policy &before = old->second.policy;
            if (before.sameAction(policy)) {
                d.since = old->second.since;
            } else if (!c.immediate && before.mode != Mode::Cached && !old->second.refresh && before.mode != Mode::Suspended
                       && now - old->second.since < config.holdFor
                       && before.cost(config.displayFps) <= remaining + 1e-9) {
                // Keep the previous action briefly, but only while it still fits the budget.
                d = old->second;
                earliest(out.nextDeadline, d.since + config.holdFor);
            }
        }
        const double cost = d.policy.cost(config.displayFps);
        remaining -= cost;
        out.allocated += cost;
        out.decisions[c.window->id] = d;
    }
    return out;
}

} // namespace blackswan
