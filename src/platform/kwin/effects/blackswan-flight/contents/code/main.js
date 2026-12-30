// Moves a window between its desktop geometry and its taskbar preview.
//
// Only windows whose preview geometry the shell published are animated, so
// windows that may not be captured are left alone.
"use strict";

// How long a landed window stays over its preview so the shell can reveal
// the preview underneath. Shared with PresentationController.
const HANDOVER_MS = 80;

function pair(a, b) { return { value1: a, value2: b }; }

class FlightEffect {
    constructor() {
        this.flights = [];
        this.loadConfig();
        effect.configChanged.connect(this.loadConfig.bind(this));
        effect.animationEnded.connect(this.ended.bind(this));
        effects.windowAdded.connect(this.manage.bind(this));
        effects.windowClosed.connect(this.closed.bind(this));
        effects.screenLockingChanged.connect(locked => { if (locked) this.stopAll(); });
        effects.hasActiveFullScreenEffectChanged.connect(() => {
            if (effects.hasActiveFullScreenEffect) this.stopAll();
        });
        for (const window of effects.stackingOrder) this.manage(window);
    }

    loadConfig() {
        const base = effect.readConfig("Duration", 280);
        // animationTime() never returns less than 1 ms.
        this.duration = base > 0 && effects.animationTimeFactor > 0 ? animationTime(base) : 0;
        if (this.duration <= 0) this.stopAll();
    }

    manage(window) {
        if (window.dock && String(window.windowClass).indexOf("blackswan-shell") >= 0) {
            this.shell = window;
            return;
        }
        window.minimizedChanged.connect(() => this.fly(window));
        window.windowFrameGeometryChanged.connect(w => this.moved(w));
        window.windowFullScreenChanged.connect(w => { if (w.fullScreen) this.stop(w); });
        window.windowStartUserMovedResized.connect(w => this.stop(w));
    }

    target(window) {
        const r = window.iconGeometry;
        return r.width > 0 && r.height > 0 ? r : null;
    }

    // Size and placement for the window's current destination.
    destination(window, flight) {
        const g = window.geometry;
        const icon = this.target(window) || flight.icon;
        flight.icon = { x: icon.x, y: icon.y, width: icon.width, height: icon.height };
        return this.pose(window, flight, window.minimized ? flight.icon : g);
    }

    pose(window, flight, r) {
        const cx = r.x + r.width / 2, cy = r.y + r.height / 2;
        const g = window.geometry;
        return {
            size: pair(r.width, r.height),
            place: flight.absolute ? pair(cx, cy) : pair(cx - (g.x + g.width / 2), cy - (g.y + g.height / 2))
        };
    }

    fly(window) {
        const flight = window.flight;
        if (flight) {
            if (this.duration <= 0 || !this.target(window)) {
                this.stop(window);
                return;
            }
            if (flight.holding) {
                // Leave from the preview the window is resting on.
                this.stop(window);
            } else if (this.retarget(window, this.remainingForReversal(flight))) {
                return;
            } else {
                this.stop(window);
            }
        }
        if (effects.hasActiveFullScreenEffect || this.duration <= 0 || window.fullScreen || !window.onCurrentDesktop)
            return;
        if (effect.isGrabbed(window, Effect.WindowMinimizedGrabRole) || effect.isGrabbed(window, Effect.WindowUnminimizedGrabRole))
            return;
        const icon = this.target(window);
        if (!icon) return;
        this.start(window, icon);
    }

    start(window, icon) {
        const g = window.geometry;
        const flight = {
            icon: { x: icon.x, y: icon.y, width: icon.width, height: icon.height },
            // Position is absolute and ignores negative coordinates.
            absolute: g.x + g.width / 2 >= 0 && g.y + g.height / 2 >= 0 && icon.x >= 0 && icon.y >= 0,
            holding: false,
            span: this.duration,
            began: Date.now()
        };
        const from = this.pose(window, flight, window.minimized ? g : flight.icon);
        const to = this.destination(window, flight);
        if (!this.run(window, flight, from, to, this.duration)) return;
        window.flight = flight;
        this.flights.push(window);
        effects.setElevatedWindow(window, true);
    }

    run(window, flight, from, to, duration) {
        const animations = [
            { type: Effect.Size, from: from.size, to: to.size },
            { type: flight.absolute ? Effect.Position : Effect.Translation, from: from.place, to: to.place }
        ];
        // AnimationEffect's repaint region collapses for a small stationary
        // pose. A zero rotation makes it cover the screen, so the hold ends.
        if (flight.holding) animations.push({ type: Effect.Rotation, from: 0, to: 0 });
        const id = animate({
            window: window,
            curve: QEasingCurve.InOutCubic,
            duration: duration,
            keepAlive: false,
            animations: animations
        });
        if (!id || id.length !== animations.length) {
            if (id && id.length) cancel(id);
            return false;
        }
        flight.id = id;
        flight.running = id.length;
        flight.span = duration;
        flight.began = Date.now();
        return true;
    }

    progress(flight) {
        return Math.min(1, Math.max(0, (Date.now() - flight.began) / Math.max(1, flight.span)));
    }

    // Reversing takes as long as the distance already covered.
    remainingForReversal(flight) {
        const covered = (flight.covered || 0) + this.progress(flight) * (1 - (flight.covered || 0));
        flight.covered = 1 - covered;
        return Math.max(1, Math.round(this.duration * covered));
    }

    // retarget() keeps the animation terminating at its target. redirect()
    // would leave it persistent once turned forward again.
    retarget(window, duration) {
        const flight = window.flight;
        const to = this.destination(window, flight);
        if (!retarget(flight.id[0], to.size, duration) || !retarget(flight.id[1], to.place, duration))
            return false;
        flight.span = duration;
        flight.began = Date.now();
        return true;
    }

    moved(window) {
        const flight = window.flight;
        if (!flight) return;
        if (flight.holding) {
            this.stop(window);
            return;
        }
        if (window.minimized && flight.absolute) return;
        const left = Math.max(1, Math.round(flight.span * (1 - this.progress(flight))));
        if (!this.retarget(window, left)) this.stop(window);
    }

    // KWin calls this once per attribute and always passes 0 as the second
    // argument, so the outstanding attributes are counted.
    ended(window) {
        const flight = window.flight;
        if (!flight || --flight.running > 0) return;
        if (window.minimized && !flight.holding && this.target(window)) {
            const at = this.destination(window, flight);
            flight.holding = true;
            if (this.run(window, flight, at, at, HANDOVER_MS)) return;
        }
        this.release(window);
    }

    release(window) {
        delete window.flight;
        const i = this.flights.indexOf(window);
        if (i >= 0) this.flights.splice(i, 1);
        effects.setElevatedWindow(window, false);
    }

    stop(window) {
        const flight = window.flight;
        if (!flight) return;
        this.release(window);
        cancel(flight.id);
    }

    stopAll() {
        for (const window of this.flights.slice()) this.stop(window);
    }

    closed(window) {
        if (window === this.shell) {
            this.shell = null;
            this.stopAll();
            return;
        }
        this.stop(window);
    }
}

new FlightEffect();
