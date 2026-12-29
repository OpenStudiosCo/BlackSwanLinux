#include "policy.h"

#include <algorithm>
#include <cmath>

namespace blackswan::presentation {

const char *modeName(Mode mode)
{
    return mode == Mode::Reflow ? "reflow" : "scale";
}

const char *choiceName(Choice choice)
{
    switch (choice) {
    case Choice::Scale: return "scale";
    case Choice::Reflow: return "reflow";
    case Choice::Default: break;
    }
    return "default";
}

bool parseMode(const std::string &name, Mode &mode)
{
    if (name == "scale") mode = Mode::Scale;
    else if (name == "reflow") mode = Mode::Reflow;
    else return false;
    return true;
}

bool parseChoice(const std::string &name, Choice &choice)
{
    if (name == "default") choice = Choice::Default;
    else if (name == "scale") choice = Choice::Scale;
    else if (name == "reflow") choice = Choice::Reflow;
    else return false;
    return true;
}

Mode requested(Choice choice, Mode fallbackDefault)
{
    switch (choice) {
    case Choice::Scale: return Mode::Scale;
    case Choice::Reflow: return Mode::Reflow;
    case Choice::Default: break;
    }
    return fallbackDefault;
}

Size targetSize(const WindowFacts &facts, const Config &config)
{
    const double w = facts.geometry.width, h = facts.geometry.height;
    if (w <= 0 || h <= 0)
        return {};
    double f = std::min(config.target.width / w, config.target.height / h);
    // Keep the aspect ratio while staying above the minimum size.
    f = std::max({f, facts.minimum.width / w, facts.minimum.height / h});
    f = std::min(f, 1.0);
    Size out{std::round(w * f), std::round(h * f)};
    if (facts.maximum.width > 0) out.width = std::min(out.width, facts.maximum.width);
    if (facts.maximum.height > 0) out.height = std::min(out.height, facts.maximum.height);
    return out;
}

Decision decide(Choice choice, Mode fallbackDefault, const WindowFacts &facts, const Config &config)
{
    Decision d;
    d.size = facts.geometry.size();
    const Mode want = requested(choice, fallbackDefault);
    if (want == Mode::Scale) {
        d.reason = choice == Choice::Default ? "default" : "override";
        return d;
    }
    auto fall = [&](const std::string &why) {
        d.reason = why;
        d.fallback = true;
        return d;
    };
    if (!facts.eligible) return fall("capture ineligible");
    if (!facts.known) return fall("geometry unavailable");
    if (facts.fullscreen) return fall("fullscreen");
    if (facts.maximized) return fall("maximized");
    if (facts.tiled) return fall("tiled");
    const bool fixed = facts.maximum.width > 0 && facts.maximum.height > 0
        && facts.maximum.width <= facts.minimum.width && facts.maximum.height <= facts.minimum.height;
    if (!facts.resizable || fixed) return fall("fixed size");
    if (!facts.failure.empty()) return fall(facts.failure);
    const Size size = targetSize(facts, config);
    const double area = facts.geometry.width * facts.geometry.height;
    if (area <= 0 || size.width * size.height > area * config.minimumGain)
        return fall("too little room to shrink");
    d.mode = Mode::Reflow;
    d.size = size;
    d.reason = choice == Choice::Default ? "default" : "override";
    return d;
}

bool accepted(Size requested, Size actual, Size original, const Config &config)
{
    if (std::abs(actual.width - requested.width) > config.tolerance
        || std::abs(actual.height - requested.height) > config.tolerance)
        return false;
    return actual.width * actual.height < original.width * original.height;
}

bool restored(const Rect &original, const Rect &actual, const Config &config)
{
    const double t = config.restoreTolerance;
    return std::abs(original.x - actual.x) <= t && std::abs(original.y - actual.y) <= t
        && std::abs(original.width - actual.width) <= t && std::abs(original.height - actual.height) <= t;
}

} // namespace blackswan::presentation
