// Geometry keeper for the M3.3 presentation experiment.
//
// Holds each reflowed window's original geometry inside KWin, so that it
// survives the shell. Qt clients ignore a resize while they are minimized and
// suspended, so a restore that cannot land yet is applied again when the
// window is shown.
"use strict";

const SERVICE = "org.blackswan.Presentation";
const PATH = "/Presentation";
const SHELL_CLASS = "blackswan-shell";
const SETTLE_MS = 900;

const saved = {};   // id -> { window, rect, orphaned }
const timers = [];
let shellPid = 0;
let generation = 0;
let outbox = [];

function id(w) { return String(w.internalId); }

function rect(r) { return [r.x, r.y, r.width, r.height]; }

function apply(w, r) {
    w.frameGeometry = { x: r[0], y: r[1], width: r[2], height: r[3] };
}

function near(a, b, t) {
    for (let i = 0; i < 4; i++)
        if (Math.abs(a[i] - b[i]) > t) return false;
    return true;
}

function later(ms, fn) {
    const t = new QTimer();
    t.singleShot = true;
    t.interval = ms;
    timers.push(t);
    t.timeout.connect(function () {
        timers.splice(timers.indexOf(t), 1);
        fn();
    });
    t.start();
}

function find(key) {
    const list = workspace.windowList();
    for (let i = 0; i < list.length; i++)
        if (id(list[i]) === key) return list[i];
    return null;
}

function managed(w) { return w.normalWindow && w.pid > 0; }

function info(w) {
    const s = saved[id(w)];
    return {
        type: "info",
        id: id(w),
        geometry: rect(w.frameGeometry),
        min: [w.minSize.width, w.minSize.height],
        max: [w.maxSize.width, w.maxSize.height],
        resizable: w.resizeable,
        maximized: w.maximizeMode !== 0,
        fullscreen: w.fullScreen,
        tiled: !!w.tile,
        minimized: w.minimized,
        scale: w.output ? w.output.devicePixelRatio : 1,
        saved: s ? s.rect : null
    };
}

function emit(e) {
    if (!shellPid) return;
    outbox.push(e);
    if (outbox.length === 1) {
        later(0, function () {
            const batch = outbox;
            outbox = [];
            if (shellPid && batch.length)
                callDBus(SERVICE, PATH, SERVICE, "report", JSON.stringify(batch));
        });
    }
}

// Wait until the window reaches the wanted geometry or the settle time ends.
function settle(w, want, tolerance, done) {
    const start = Date.now();
    const key = id(w);
    let finished = false;
    function check(final) {
        if (finished) return;
        if (!find(key)) {
            finished = true;
            return;
        }
        const now = rect(w.frameGeometry);
        if (!final && !near(now, want, tolerance)) return;
        finished = true;
        w.frameGeometryChanged.disconnect(changed);
        done(now, Date.now() - start);
    }
    function changed() { check(false); }
    w.frameGeometryChanged.connect(changed);
    later(0, changed);
    later(SETTLE_MS, function () { check(true); });
}

function reflow(c) {
    const w = find(c.id);
    if (!w || !managed(w)) return;
    if (!w.minimized || w.fullScreen || w.maximizeMode !== 0 || w.tile || !w.resizeable || w.excludeFromCapture) {
        emit({ type: "reflowed", id: c.id, seq: c.seq, ok: false, geometry: rect(w.frameGeometry) });
        return;
    }
    let s = saved[c.id];
    if (!s) {
        s = saved[c.id] = { window: w, rect: rect(w.frameGeometry), orphaned: false };
    }
    s.orphaned = false;
    const want = [s.rect[0], s.rect[1], c.width, c.height];
    apply(w, want);
    settle(w, want, 1, function (now, ms) {
        emit({ type: "reflowed", id: c.id, seq: c.seq, ok: true, geometry: now, saved: s.rect, ms: ms });
    });
}

function restore(c) {
    const w = find(c.id);
    if (!w) return;
    const s = saved[c.id];
    if (!s) {
        emit({ type: "restored", id: c.id, seq: c.seq, geometry: rect(w.frameGeometry), saved: null, ms: 0 });
        return;
    }
    s.orphaned = false;
    apply(w, s.rect);
    settle(w, s.rect, 1, function (now, ms) {
        if (saved[c.id] === s) {
            if (near(now, s.rect, 2) || !w.minimized) delete saved[c.id];
            else s.orphaned = true; // applied again when the window is shown
        }
        emit({ type: "restored", id: c.id, seq: c.seq, geometry: now, saved: s.rect, ms: ms });
    });
}

function handle(c) {
    switch (c.op) {
    case "inspect": {
        const w = find(c.id);
        if (w && managed(w)) emit(info(w));
        break;
    }
    case "reflow": reflow(c); break;
    case "restore": restore(c); break;
    }
}

function poll(gen, hello) {
    callDBus(SERVICE, PATH, SERVICE, "next", hello, function (payload) {
        if (gen !== generation) return;
        let commands = [];
        try { commands = JSON.parse(payload); } catch (e) { commands = []; }
        for (const c of commands) handle(c);
        poll(gen, "");
    });
}

function attach(shell) {
    shellPid = shell.pid;
    generation++;
    const all = [];
    for (const w of workspace.windowList())
        if (managed(w)) all.push(info(w));
    poll(generation, JSON.stringify(all));
}

function detach() {
    shellPid = 0;
    generation++;
    outbox = [];
    for (const key in saved) {
        const s = saved[key];
        s.orphaned = true;
        apply(s.window, s.rect);
        if (!s.window.minimized) delete saved[key];
    }
}

function isShell(w) { return w.dock && String(w.resourceClass).indexOf(SHELL_CLASS) >= 0; }

function track(w) {
    if (isShell(w)) {
        attach(w);
        return;
    }
    if (!managed(w)) return;
    const key = id(w);
    const update = function () { emit(info(w)); };
    w.minimizedChanged.connect(function () {
        const s = saved[key];
        if (s && !w.minimized) {
            // Shown without a completed restore: put the geometry back now.
            apply(w, s.rect);
            delete saved[key];
            settle(w, s.rect, 1, function (now, ms) {
                emit({ type: "restored", id: key, seq: 0, geometry: now, saved: s.rect, ms: ms });
            });
        }
        update();
    });
    w.maximizedChanged.connect(update);
    w.fullScreenChanged.connect(update);
    w.tileChanged.connect(update);
    w.excludeFromCaptureChanged.connect(function () {
        const s = saved[key];
        if (s && w.excludeFromCapture) {
            s.orphaned = true;
            apply(w, s.rect);
        }
        update();
    });
    update();
}

workspace.windowAdded.connect(track);
workspace.windowRemoved.connect(function (w) {
    if (shellPid && w.pid === shellPid && isShell(w)) {
        detach();
        return;
    }
    const key = id(w);
    delete saved[key];
    if (managed(w)) emit({ type: "removed", id: key });
});

for (const w of workspace.windowList()) track(w);
