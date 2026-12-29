// Moves a window between its desktop geometry and its taskbar preview.
//
// Only windows whose preview geometry the shell published are animated, so
// windows that may not be captured are left alone.
"use strict";

class FlightEffect {
    constructor() {
        this.loadConfig();
        effect.configChanged.connect(this.loadConfig.bind(this));
        effect.animationEnded.connect(this.ended.bind(this));
        effects.windowAdded.connect(this.manage.bind(this));
        effects.windowClosed.connect(this.closed.bind(this));
        for (const window of effects.stackingOrder) this.manage(window);
    }

    loadConfig() {
        this.duration = animationTime(effect.readConfig("Duration", 280));
    }

    manage(window) {
        window.minimizedChanged.connect(() => this.fly(window));
        window.windowFrameGeometryChanged.connect((w, old) => this.resized(w, old));
    }

    target(window) {
        const r = window.iconGeometry;
        return r.width > 0 && r.height > 0 ? r : null;
    }

    fly(window) {
        if (window.flight) {
            const direction = window.flight.minimizing === window.minimized ? Effect.Forward : Effect.Backward;
            if (redirect(window.flight.id, direction)) return;
            this.stop(window);
        }
        if (effects.hasActiveFullScreenEffect || this.duration <= 0 || window.fullScreen || !window.onCurrentDesktop)
            return;
        const icon = this.target(window);
        if (!icon) return;
        this.start(window, icon);
    }

    start(window, icon) {
        const g = window.geometry;
        const full = { value1: g.width, value2: g.height };
        const small = { value1: icon.width, value2: icon.height };
        const home = { value1: 0, value2: 0 };
        const away = {
            value1: icon.x + icon.width / 2 - (g.x + g.width / 2),
            value2: icon.y + icon.height / 2 - (g.y + g.height / 2)
        };
        const down = window.minimized;
        const id = animate({
            window: window,
            curve: QEasingCurve.InOutCubic,
            duration: this.duration,
            keepAlive: false,
            animations: [
                { type: Effect.Size, from: down ? full : small, to: down ? small : full },
                { type: Effect.Translation, from: down ? home : away, to: down ? away : home }
            ]
        });
        if (!id || !id.length) return;
        window.flight = { id: id, minimizing: down };
        effects.setElevatedWindow(window, true);
    }

    resized(window, old) {
        if (!window.flight) return;
        const g = window.geometry;
        if (g.width === old.width && g.height === old.height) return;
        // The window changed size mid-flight, for example when geometry was
        // restored on showing. Restart towards the current state.
        this.stop(window);
        const icon = this.target(window);
        if (icon && !window.minimized) this.start(window, icon);
    }

    ended(window, attribute) {
        if (!window.flight || attribute !== Effect.Translation) return;
        delete window.flight;
        effects.setElevatedWindow(window, false);
    }

    stop(window) {
        if (!window.flight) return;
        const id = window.flight.id;
        delete window.flight;
        cancel(id);
        effects.setElevatedWindow(window, false);
    }

    closed(window) {
        this.stop(window);
    }
}

new FlightEffect();
