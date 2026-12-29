// Presentation mode decisions.
//
// These are pure functions of observed window state. They know nothing about
// Qt Quick, KWin or capture scheduling.
#pragma once

#include <string>

namespace blackswan::presentation {

enum class Mode { Scale, Reflow };
enum class Choice { Default, Scale, Reflow };

const char *modeName(Mode mode);
const char *choiceName(Choice choice);
bool parseMode(const std::string &name, Mode &mode);
bool parseChoice(const std::string &name, Choice &choice);

struct Size {
    double width = 0;
    double height = 0;
};

struct Rect {
    double x = 0, y = 0, width = 0, height = 0;
    Size size() const { return {width, height}; }
};

struct WindowFacts {
    Rect geometry;
    Size minimum;
    Size maximum; // zero means unbounded
    bool known = false; // the geometry bridge has reported this window
    bool eligible = true;
    bool maximized = false;
    bool fullscreen = false;
    bool tiled = false;
    bool resizable = true;
    std::string failure; // an earlier refusal or inaccurate restore
};

struct Config {
    Size target{480, 320};   // intermediate logical size for reflow
    double minimumGain = 0.8; // reflow must shrink the area to at most this share
    double tolerance = 24;    // accepted deviation from the requested size
    double restoreTolerance = 2;
};

struct Decision {
    Mode mode = Mode::Scale;
    Size size;
    std::string reason;
    bool fallback = false;
};

Mode requested(Choice choice, Mode fallbackDefault);

// Intermediate size that keeps the aspect ratio and respects the limits.
Size targetSize(const WindowFacts &facts, const Config &config);

Decision decide(Choice choice, Mode fallbackDefault, const WindowFacts &facts, const Config &config);

bool accepted(Size requested, Size actual, Size original, const Config &config);
bool restored(const Rect &original, const Rect &actual, const Config &config);

} // namespace blackswan::presentation
