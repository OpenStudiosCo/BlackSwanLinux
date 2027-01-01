#!/usr/bin/env python3
"""Run and test the M3.3.1 presentation lifecycle and capture refresh.

  m331.py run [--demo] [--debug]   interactive session, as m33.py run
  m331.py test                     compositor lifecycle and visual checks
  m331.py perf                     transition, capture and cleanup measurements
  m331.py perf --baseline          the same measurements on the M3.3 shell
"""

import argparse
import json
import os
import re
import shutil
import statistics
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tests/desktop"))
import m33  # noqa: E402
from m33 import EFFECT, effects, geometry, place, same, wait_for, window_state  # noqa: E402
from m3_hosts import REPO, RUN, qml_env, spawn  # noqa: E402

m32, m31 = m33.m32, m33.m31
BASELINE = "build/m33-baseline"
BASELINE_COMMIT = "adeefd0"
EMPTY = (25, 25, 28)   # cell background, read from the theme by lifecycle()
BLUE = (70, 110, 170)  # active cell background


def compositor(wid):
    w = window_state(wid) or {}
    return {k: w.get(k) for k in ("minimized", "elevated", "painted")}


def animated():
    return m31.kwin("/Effects", "org.kde.kwin.Effects", "debug", "ss", EFFECT, "")[0]


def trace(wid=""):
    return json.loads(m31.kwin("/BlackSwanMonitor", "org.blackswan.Monitor", "trace", "s", wid)[0])


def released(wid, minimized):
    """The compositor has finished with the window and let go of it."""
    st = compositor(wid)
    return (st["minimized"] == minimized and not st["elevated"] and st["painted"] != minimized
            and animated() == "No window is animated" and EFFECT not in effects("activeEffects"))


def check_released(s, name, wid, minimized, timeout=3.0):
    ok = wait_for(lambda: released(wid, minimized), timeout)
    s.check(name, ok, **({} if ok else {"compositor": compositor(wid), "effect": animated()[:200]}))


def near(rgb, want, t=24):
    return rgb is not None and all(abs(a - b) <= t for a, b in zip(rgb, want))


def hue_kept(rgb, want):
    """The same dominant channel, allowing for fixed-size content after a resize."""
    return filled(rgb) and rgb.index(max(rgb)) == want.index(max(want)) and max(rgb) - min(rgb) > 60


def filled(rgb):
    return rgb is not None and not near(rgb, EMPTY, 12) and not near(rgb, BLUE, 12) and max(rgb) > 40


def handover(events, pres):
    """Compositor flight span and where the shell revealed the preview in it."""
    up = next((e for e in events if e["elevated"]), None)
    if not up:
        return None
    down = next((e for e in events if e["ms"] > up["ms"] and not e["elevated"]), None)
    if not down:
        return {"span_ms": None}
    out = {"span_ms": round(down["ms"] - up["ms"], 1), "start": up["wall"], "end": down["wall"]}
    if pres.get("shown_at"):
        out["reveal_ms"] = round(pres["shown_at"] - up["wall"])
        out["covered_ms"] = round(down["wall"] - pres["shown_at"])
    return out


def flight(s, wid, verb):
    trace(wid)
    t0 = time.time() * 1000
    s.control(verb, wid)
    wait_for(lambda: s.pres(wid).get("in_flight"), 3, 0.01)
    t_settle = time.time() * 1000
    p = s.settle(wid, timeout=8)
    settle_ms = round(time.time() * 1000 - t_settle, 1)
    t_elev = time.time() * 1000
    wait_for(lambda: not compositor(wid)["elevated"], 3, 0.01)
    elevated_wait_ms = round(time.time() * 1000 - t_elev, 1)
    h = handover(trace(), p)
    if h and h.get("start"):
        h["latency_ms"] = round(h["start"] - t0)
        h["settle_ms"] = settle_ms
        h["elevated_wait_ms"] = elevated_wait_ms
        h["presentation"] = {k: p.get(k) for k in ("busy", "in_flight", "mode", "reason", "fallback")}
        h["compositor"] = compositor(wid)
        h["effect"] = animated()[:200]
    return p, h


def set_factor(value):
    subprocess.check_call(["kwriteconfig6", "--notify", "--file", "kdeglobals", "--group", "KDE",
                           "--key", "AnimationDurationFactor", str(value)])


def restart(s):
    s.host.start()
    s.control.wait_ready(20)
    s.control("pointer", 0)
    wait_for(lambda: s.settings()["connected"], 6)


def lifecycle(s):
    global EMPTY, BLUE
    c = s.control
    colours = c("theme", "list")["theme"]["colors"]
    EMPTY, BLUE = tuple(colours["sunken"]), tuple(colours["accent"])
    st = wait_for(lambda: (lambda v: v if v.get("effect") else None)(s.settings()), 4) or s.settings()
    s.check("effect_load_confirmed", st.get("effect") and st["flight"] == 280, settings=st)

    rect = (80, 40, 900, 520)
    a, wa = s.window_probe(0, rect, "--static")
    colour = s.preview(wa, True)["rgb"]
    s.check("probe_preview_filled", filled(colour), rgb=colour)

    # Normal minimize and restore, observed in the compositor.
    p, h = flight(s, wa, "minimize")
    s.check("minimize_elevates_in_compositor", h is not None and h["span_ms"] and 260 <= h["span_ms"] <= 600,
            handover=h)
    s.check("preview_revealed_under_landed_window", h is not None and h.get("covered_ms", -1) >= 0
            and h["reveal_ms"] >= 200, handover=h)
    check_released(s, "minimize_releases_compositor_state", wa, True)
    pv = s.preview(wa, True)
    s.check("minimized_preview_shows_content", near(pv["rgb"], colour), rgb=pv["rgb"])
    s.check("scale_keeps_geometry", same(geometry(wa), rect))

    p, h = flight(s, wa, "restore")
    s.check("restore_elevates_in_compositor", h is not None and h["span_ms"] and 200 <= h["span_ms"] <= 500,
            handover=h)
    check_released(s, "restore_releases_compositor_state", wa, False)
    s.check("restored_preview_shows_content", near(s.preview(wa, True)["rgb"], colour))

    # While flying the cell shows its plain background.
    s.settings("duration", 1500)
    time.sleep(0.3)
    c("minimize", wa)
    time.sleep(0.4)
    mid = compositor(wa)
    dbg = animated()
    s.check("flight_animates_both_attributes", mid["elevated"] and mid["painted"]
            and "Size" in dbg and "Position" in dbg, compositor=mid, effect=dbg[:300])
    pv = s.preview(wa, True)
    s.check("no_placeholder_while_minimizing", near(pv["rgb"], EMPTY, 12), rgb=pv["rgb"])
    c("restore", wa)
    time.sleep(0.15)
    pv = s.preview(wa, True)
    s.check("no_placeholder_while_restoring", near(pv["rgb"], EMPTY, 12), rgb=pv["rgb"])
    s.check("reversal_keeps_elevation", compositor(wa)["elevated"])
    s.settle(wa)
    check_released(s, "reversal_releases_compositor_state", wa, False)

    # Double reversal previously left a persistent animation.
    c("minimize", wa)
    time.sleep(0.4)
    c("restore", wa)
    time.sleep(0.15)
    c("minimize", wa)
    s.settle(wa)
    check_released(s, "double_reversal_releases_compositor_state", wa, True)
    c("restore", wa)
    s.settle(wa)
    check_released(s, "after_double_reversal_restore", wa, False)

    # Geometry changes during a restore retarget the flight.
    c("minimize", wa)
    s.settle(wa)
    check_released(s, "slow_minimize_releases", wa, True)
    c("restore", wa)
    time.sleep(0.3)
    moved = (120, 60, 860, 500)
    place(wa, *moved)
    s.settle(wa)
    check_released(s, "geometry_change_in_flight_releases", wa, False)
    s.check("geometry_change_in_flight_kept", same(geometry(wa), moved), geometry=geometry(wa))
    place(wa, *rect)
    wait_for(lambda: same(geometry(wa), rect), 3)
    s.settings("duration", 280)
    time.sleep(0.4)

    # Restore during the handover hold.
    c("minimize", wa)
    wait_for(lambda: not s.pres(wa)["in_flight"], 2, 0.005)
    c("restore", wa)
    time.sleep(0.05)
    s.settle(wa)
    check_released(s, "restore_during_handover_releases", wa, False)

    # Maximized.
    m32.on_window(wa, "w.setMaximize(true, true);")
    wait_for(lambda: s.win(wa)["maximized"], 3)
    time.sleep(0.8)
    mg = geometry(wa)
    c("choice", wa, "reflow")
    p, h = flight(s, wa, "minimize")
    flew = h is not None and h["span_ms"] and h["span_ms"] <= 600
    s.check("maximized_flies_in_compositor", flew, handover=h,
            **({} if flew else {"compositor": compositor(wa), "effect": animated()[:400],
                                "presentation": p, "geometry": geometry(wa)}))
    check_released(s, "maximized_minimize_releases", wa, True)
    s.check("maximized_geometry_unchanged", same(geometry(wa), mg) and p["fallback"], reason=p["reason"])
    p, h = flight(s, wa, "restore")
    check_released(s, "maximized_restore_releases", wa, False)
    s.check("maximized_restored", s.win(wa)["maximized"] and same(geometry(wa), mg))
    place(wa, *rect)
    wait_for(lambda: same(geometry(wa), rect), 3)
    time.sleep(0.6)

    # Reflow refresh.
    time.sleep(1.6)
    streams = s.preview(wa)["streams"]
    p, h = flight(s, wa, "minimize")
    p = s.settle(wa, lambda q: q["reflowed"])
    g = geometry(wa)
    check_released(s, "reflow_releases_compositor_state", wa, True)
    s.check("reflow_refresh_ends_on_frame", p["reflowed"] and p["refresh"] == "frame" and not p["wake"]
            and same(p["frame"], g[2:]), refresh=p["refresh"], ms=p["refresh_ms"], frame=p["frame"], geometry=g)
    pv = s.until(wa, lambda q: q["mode"] == "intermittent" and q["content"] == "intermittent", 1.0)
    s.check("refresh_returns_to_schedule", pv["mode"] == "intermittent" and not pv["refreshing"]
            and pv["reason"] == "minimized", mode=pv["mode"], reason=pv["reason"], content=pv["content"])
    s.check("refresh_releases_offscreen_rendering", s.wait_offscreen(wa, False, 1.0))
    pv = s.preview(wa, True)
    s.check("reflowed_preview_shows_content", hue_kept(pv["rgb"], colour) and pv["source"][0] == g[2],
            rgb=pv["rgb"], source=pv["source"])
    s.check("refresh_reuses_stream", pv["streams"] == streams)
    c("restore", wa)
    wait_for(lambda: not s.win(wa)["minimized"], 5)
    s.settle(wa)
    check_released(s, "reflow_restore_releases", wa, False)
    s.check("reflow_restore_geometry", same(geometry(wa), rect), geometry=geometry(wa))
    pv = s.until(wa, m32.live, 0.5)
    s.check("capture_live_after_reflow_restore", m32.live(pv) and not pv["refreshing"], reason=pv["reason"])

    # Rapid transitions.
    for mode in ("scale", "reflow"):
        c("choice", wa, mode)
        for delay in (0.02, 0.08, 0.2, 0.3, 0.45, 0.05):
            c("minimize", wa)
            time.sleep(delay)
            c("restore", wa)
            time.sleep(delay)
        wait_for(lambda: not s.win(wa)["minimized"], 5)
        p = s.settle(wa, timeout=8)
        check_released(s, f"rapid_{mode}_releases", wa, False)
        pv = s.until(wa, lambda q: not q["refreshing"], 2)
        s.check(f"rapid_{mode}_state", same(geometry(wa), rect) and not p["reflowed"] and not p["wake"]
                and not pv["refreshing"], geometry=geometry(wa), reason=p["reason"])

    # Exclusion and locking during a refresh.
    c("choice", wa, "reflow")
    for name in ("exclusion", "lock"):
        if name == "lock" and not m32.FakeLock.available():
            continue
        locker = None
        if name == "lock":
            locker = m32.FakeLock()
            locker.start(False)
            time.sleep(0.3)
        c("minimize", wa)
        woke = wait_for(lambda: s.pres(wa).get("wake"), 3, 0.005)
        if locker:
            locker.set(True)
        else:
            c("exclude", wa)
        pv = s.until(wa, m32.gone, 3)
        p = s.settle(wa)
        s.check(f"{name}_during_refresh_releases_capture", m32.gone(pv) and not p["wake"] and not p["publishes"],
                woke=bool(woke), reason=p["reason"])
        check_released(s, f"{name}_during_refresh_releases_compositor", wa, True)
        c("restore", wa)
        wait_for(lambda: same(geometry(wa), rect) and not s.win(wa)["minimized"], 5)
        s.settle(wa)
        s.check(f"{name}_during_refresh_restores_geometry", same(geometry(wa), rect), geometry=geometry(wa))
        if locker:
            locker.set(False)
            locker.stop()
        else:
            c("exclude", wa)
        s.until(wa, m32.live)
        wait_for(lambda: s.pres(wa)["publishes"], 3)
        time.sleep(0.3)

    # Fullscreen during a refresh.
    b, wb = s.window_probe(1, (200, 60, 700, 450), "--static")
    c("minimize", wa)
    wait_for(lambda: s.pres(wa).get("wake"), 3, 0.005)
    m32.on_window(wb, "w.fullScreen = true; workspace.activeWindow = w;")
    s.expect("fullscreen_during_refresh_suspends", wa, lambda q: q["mode"] == "suspended" and m32.gone(q))
    m32.on_window(wb, "w.fullScreen = false;")
    s.drop(b)
    wait_for(lambda: s.win(wb) is None, 4)
    c("restore", wa)
    wait_for(lambda: not s.win(wa)["minimized"], 5)
    s.settle(wa)
    s.check("fullscreen_during_refresh_restores", same(geometry(wa), rect), geometry=geometry(wa))
    c("choice", wa, "default")
    c("choice", wa, "reflow")

    # Window closure in flight.
    s.settings("duration", 1200)
    time.sleep(0.3)
    q, wq = s.window_probe(2)
    c("minimize", wq)
    time.sleep(0.3)
    flying = compositor(wq)["elevated"]
    s.drop(q)
    gone = wait_for(lambda: s.win(wq) is None and animated() == "No window is animated", 4)
    s.check("closure_in_flight_clears_compositor", flying and gone and EFFECT not in effects("activeEffects"))

    # Disabling animations in flight.
    c("choice", wa, "scale")
    wait_for(lambda: s.pres(wa)["publishes"], 3)
    time.sleep(0.3)
    c("minimize", wa)
    time.sleep(0.3)
    s.settings("animations", 0)
    wait_for(lambda: EFFECT not in effects(), 3)
    st = compositor(wa)
    s.check("disabling_in_flight_releases_elevation", not st["elevated"] and not st["painted"]
            and not s.pres(wa)["in_flight"], compositor=st)
    c("restore", wa)
    s.settle(wa)
    s.check("disabled_animations_do_not_elevate", not compositor(wa)["elevated"] and not s.win(wa)["minimized"])
    s.settings("duration", 280)
    s.settings("animations", 1)
    s.check("animations_reenabled", bool(wait_for(lambda: s.settings()["effect"], 3)))

    # System animation speed.
    set_factor(2)
    st = wait_for(lambda: (lambda v: v if v["factor"] == 2 else None)(s.settings()), 4) or s.settings()
    time.sleep(0.4)
    p, h = flight(s, wa, "minimize")
    s.check("system_speed_scales_flight", st["flight"] == 560 and h is not None and h["span_ms"] >= 540,
            flight=st["flight"], handover=h)
    check_released(s, "scaled_flight_releases", wa, True)
    flight(s, wa, "restore")
    set_factor(0)
    st = wait_for(lambda: (lambda v: v if v["factor"] == 0 else None)(s.settings()), 4) or s.settings()
    wait_for(lambda: EFFECT not in effects(), 3)
    trace(wa)
    c("minimize", wa)
    time.sleep(0.5)
    events = trace()
    s.check("system_disabled_animations_respected", st["flight"] == 0 and EFFECT not in effects()
            and not any(e["elevated"] for e in events) and not s.pres(wa)["in_flight"], flight=st["flight"])
    c("restore", wa)
    s.settle(wa)
    set_factor(1)
    s.check("system_speed_restored", bool(wait_for(lambda: s.settings()["flight"] == 280, 4)))

    # Effect loading failure.
    s.settings("animations", 0)
    wait_for(lambda: EFFECT not in effects(), 3)
    code = Path(os.environ["XDG_DATA_HOME"]) / "kwin/effects" / EFFECT / "contents/code/main.js"
    original = code.read_text()
    code.write_text("this is not javascript (\n")
    s.settings("animations", 1)
    time.sleep(0.8)
    st = s.settings()
    s.check("effect_load_failure_detected", not st["effect"] and st["flight"] == 0 and EFFECT not in effects(),
            settings=st)
    c("choice", wa, "reflow")
    c("minimize", wa)
    s.check("no_flight_without_effect", not s.pres(wa)["in_flight"])
    p = s.settle(wa, lambda q: q["reflowed"])
    s.check("reflow_without_effect", p["reflowed"] and p["refresh"] == "frame", reason=p["reason"])
    c("restore", wa)
    wait_for(lambda: not s.win(wa)["minimized"], 5)
    s.settle(wa)
    s.check("restore_without_effect", same(geometry(wa), rect))
    code.write_text(original)
    s.settings("animations", 0)
    s.settings("animations", 1)
    s.check("effect_recovers", bool(wait_for(lambda: s.settings()["effect"], 3)))
    s.drop(a)
    wait_for(lambda: not c.windows(), 4)

    # Static and slowly rendering applications, reflowed together.
    probes = []
    for i in range(6):
        opts = ("--pulse", 1000) if i >= 4 else ("--static",)
        q, wq = s.window_probe(i, (40 + 30 * i, 30, 800, 500), *opts)
        want = s.preview(wq, True)["rgb"]
        if opts[0] != "--pulse":
            ready = wait_for(lambda: (lambda pv: pv if pv and filled(pv["rgb"]) else None)(s.preview(wq, True)), 4)
            if ready:
                want = ready["rgb"]
        probes.append((q, wq, opts[0] == "--pulse", want))
    s.settings("default", "reflow")
    bad, refreshes = [], []
    for r in range(2):
        for _, wq, _, _ in probes:
            c("minimize", wq)
        for _, wq, pulse, want in probes:
            p = s.settle(wq, lambda v: v["reflowed"], 6)
            pv = s.until(wq, lambda v: v["mode"] == "intermittent" and v["content"] in ("intermittent", "stale"), 2)
            pv = s.preview(wq, True)
            rgb = pv["rgb"]
            ok = (max(rgb) > 200 or max(rgb) < 30 and abs(rgb[0] - rgb[2]) < 4 and not near(rgb, EMPTY, 4)
                  and max(rgb) > 8) if pulse else hue_kept(rgb, want)
            refreshes.append(p["refresh_ms"])
            if not (p["reflowed"] and p["refresh"] == "frame" and ok and pv["source"][0] == geometry(wq)[2]
                    and pv["mode"] == "intermittent" and not compositor(wq)["elevated"]):
                bad.append({"round": r, "pulse": pulse, "reason": p["reason"], "refresh": p["refresh"],
                            "rgb": rgb, "source": pv["source"], "mode": pv["mode"]})
        for _, wq, _, _ in probes:
            c("restore", wq)
        wait_for(lambda: not any(w["minimized"] for w in c.windows()), 6)
        time.sleep(0.6)
    s.check("concurrent_static_and_slow_reflow", not bad, failures=bad, refresh_ms=refreshes)
    s.check("concurrent_release", animated() == "No window is animated"
            and not any(w["elevated"] for w in m32.monitor()["windows"]))
    s.settings("default", "scale")
    for q, wq, _, _ in probes[1:]:
        s.drop(q)
    q, wq = probes[0][:2]
    wait_for(lambda: len(c.windows()) == 1, 5)

    # Shell crash in flight releases elevation promptly.
    s.settings("duration", 2000)
    time.sleep(0.4)
    c("minimize", wq)
    time.sleep(0.3)
    flying = compositor(wq)["elevated"]
    s.host.crash()
    ok = wait_for(lambda: not compositor(wq)["elevated"], 1.0)
    s.check("shell_crash_releases_elevation", flying and ok, compositor=compositor(wq))
    m32.on_window(wq, "w.minimized = false;")
    restart(s)
    s.until(wq, m32.live)
    wait_for(lambda: s.pres(wq).get("published", "0,0,0,0") != "0,0,0,0", 4)
    time.sleep(0.3)
    p, h = flight(s, wq, "minimize")
    s.check("flight_after_restart", h is not None and h["span_ms"] and h["span_ms"] <= 600, handover=h)
    check_released(s, "release_after_restart", wq, True)
    s.drop(q)


# ---------------------------------------------------------------- performance

def distribution(values):
    values = [v for v in values if v is not None]
    if not values:
        return None
    return {"samples": len(values), "mean": round(statistics.mean(values), 1),
            "p50": round(statistics.median(values), 1), "max": round(max(values), 1)}


def resources(s):
    pid = s.host.proc.pid
    status = Path(f"/proc/{pid}/status").read_text()
    rss = int(re.search(r"VmRSS:\s+(\d+)", status).group(1))
    return {"rss_mib": round(rss / 1024, 1), "fds": len(os.listdir(f"/proc/{pid}/fd")),
            "pipewire_nodes": len(m31.capture_streams()),
            "elevated": sum(1 for w in m32.monitor()["windows"] if w["elevated"]),
            "offscreen": sum(1 for w in m32.monitor()["windows"] if w["offscreen"]),
            "effect_active": EFFECT in effects("activeEffects")}


def perf(s):
    c = s.control
    result = {"transitions": {}, "steady": {}, "cycling": {}}
    ids = {name: s.launch(name, size=(800, 450)) for name in ("cube", "mpv", "konsole")}
    for i, wid in enumerate(ids.values()):
        place(wid, 40 + 60 * i, 20 + 20 * i, 800, 450)
    time.sleep(2)
    target = ids["cube"]
    for mode in ("scale", "reflow"):
        c("choice", target, mode)
        out = {}
        for verb in ("minimize", "restore"):
            out[verb] = {"frames": [], "latency": [], "span": [], "settle": [], "refresh": []}
        for _ in range(6):
            for verb in ("minimize", "restore"):
                r = out[verb]
                trace(target)
                m33.pacing(True)
                t0 = time.time() * 1000
                c(verb, target)
                wait_for(lambda: s.win(target)["minimized"] == (verb == "minimize"), 4, 0.01)
                time.sleep(0.3)
                r["frames"] += m33.pacing(False)
                p = s.settle(target, timeout=8)
                r["settle"].append(time.time() * 1000 - t0)
                time.sleep(0.4)
                events = trace()
                want = verb == "minimize"
                changed = next((e for e in events if e["minimized"] == want), None)
                if changed:
                    r["latency"].append(changed["wall"] - t0)
                    down = next((e for e in events if e["ms"] > changed["ms"] and not e["elevated"]), None)
                    if down and changed["elevated"]:
                        r["span"].append(down["ms"] - changed["ms"])
                if verb == "minimize" and mode == "reflow" and p.get("refresh") == "frame":
                    r["refresh"].append(p["refresh_ms"])
                time.sleep(0.3)
        result["transitions"][mode] = {
            verb: {"frames": m33.workloads.frame_times(r["frames"]), "latency_ms": distribution(r["latency"]),
                   "elevated_ms": distribution(r["span"]), "settled_ms": distribution(r["settle"]),
                   **({"refresh_ms": distribution(r["refresh"])} if r["refresh"] else {})}
            for verb, r in out.items()}
        print(mode, json.dumps(result["transitions"][mode]), flush=True)
    c("choice", target, "default")
    result["after_transitions"] = resources(s)

    s.host.stop()
    restart(s)

    def cycle():
        end = time.monotonic() + 8
        while time.monotonic() < end:
            for wid in ids.values():
                c("minimize", wid)
            time.sleep(1.2)
            for wid in ids.values():
                c("restore", wid)
            time.sleep(1.2)

    for mode in ("scale", "reflow"):
        s.settings("default", mode)
        for wid in ids.values():
            c("minimize", wid)
        time.sleep(7)
        result["steady"][mode] = m33.sample(s, 6)
        for wid in ids.values():
            c("restore", wid)
        time.sleep(2)
        result["cycling"][mode] = m33.sample(s, 8, cycle)
        time.sleep(1.5)
        for kind in ("steady", "cycling"):
            r = result[kind][mode]
            print(kind, mode, json.dumps({"session": r["session"], "infra": r["infrastructure"],
                                          "previews": r["previews"], "streams": r["streams_created"]}), flush=True)

    # Capture held after one reflow, and memory over repeated cycles.
    s.settings("default", "reflow")
    for wid in ids.values():
        c("minimize", wid)
    time.sleep(1.0)
    result["after_reflow"] = m33.sample(s, 4)
    for wid in ids.values():
        c("restore", wid)
    time.sleep(2)
    before = resources(s)
    for _ in range(10):
        for wid in ids.values():
            c("minimize", wid)
        time.sleep(1.0)
        for wid in ids.values():
            c("restore", wid)
        time.sleep(1.0)
    time.sleep(2)
    after = resources(s)
    s.apps.stop_all()
    wait_for(lambda: not c.windows(), 8)
    time.sleep(2)
    result["cleanup"] = {"before": before, "after_cycles": after, "after_close": resources(s)}
    print("cleanup", json.dumps(result["cleanup"]), flush=True)
    print("after_reflow", json.dumps({"infra": result["after_reflow"]["infrastructure"],
                                      "previews": result["after_reflow"]["previews"]}), flush=True)
    return result


class BaselineHost(m33.PresentationHost):
    def start(self):
        env = qml_env(False)
        env["BLACKSWAN_SANDBOX_LOCK"] = "absent"
        env["BLACKSWAN_TEST_HARNESS"] = f"file://{REPO}/{BASELINE}/experiments/custom-shell/qml/TestChannel.qml"
        self.proc = spawn("shell", [str(REPO / BASELINE / "blackswan-shell"),
                                    str(REPO / BASELINE / m33.SHELL)], env)


def prepare_baseline():
    base = ROOT / BASELINE
    if not (base / "blackswan-shell").exists():
        base.mkdir(parents=True, exist_ok=True)
        archive = subprocess.check_output(["git", "-C", str(ROOT), "archive", BASELINE_COMMIT,
                                           "experiments/custom-shell"])
        subprocess.run(["tar", "-x", "-C", str(base)], input=archive, check=True)
        out = base / "out"
        subprocess.check_call(["cmake", "-S", str(base / "experiments/custom-shell"), "-B", str(out),
                               "-DCMAKE_BUILD_TYPE=Release", "-DBLACKSWAN_TESTS=OFF"], stdout=subprocess.DEVNULL)
        m32.builder.cmake_build(out, stdout=subprocess.DEVNULL)
        shutil.copy2(out / "blackswan-shell", base / "blackswan-shell")
    src = f"$BLACKSWAN_REPO/{BASELINE}/experiments/custom-shell"
    (base / "setup.sh").write_text(
        "#!/bin/sh\nset -eu\nmkdir -p \"$XDG_DATA_HOME/applications\" \"$XDG_DATA_HOME/kwin/effects\"\n"
        f"sed \"s|@EXEC@|$BLACKSWAN_REPO/{BASELINE}/blackswan-shell|\" \"{src}/com.openstudiosco.blackswan.shell.desktop\""
        " > \"$XDG_DATA_HOME/applications/com.openstudiosco.blackswan.shell.desktop\"\n"
        f"cp -r \"{src}/kwin/effects/{EFFECT}\" \"$XDG_DATA_HOME/kwin/effects/\"\n")


def inner(args):
    s = m33.Suite(args)
    if args.baseline:
        s.host = BaselineHost(args)
    result = {"mode": args.mode, "size": args.size, "session": "headless" if args.headless else "nested",
              "shell": "m3.3" if args.baseline else "m3.3.1"}
    try:
        s.start()
        if args.mode == "test":
            lifecycle(s)
        else:
            result["perf"] = perf(s)
    except Exception as error:  # reported as a failed run
        import traceback
        traceback.print_exc()
        result["error"] = f"{type(error).__name__}: {error}"
    finally:
        result["checks"] = s.checks
        (RUN / "m331.json").write_text(json.dumps(result, indent=2) + "\n")
        s.cleanup()
    failed = [k for k, v in s.checks.items() if not v["ok"]]
    print(json.dumps({"passed": len(s.checks) - len(failed), "failed": failed, "error": result.get("error")}))
    return 1 if failed or "error" in result else 0


def main():
    argv = sys.argv[1:]
    if argv[:1] == ["run"]:
        os.execv(sys.executable, [sys.executable, str(ROOT / "tests/desktop/m33.py"), *argv])
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("mode", choices=["test", "perf"])
    parser.add_argument("--size", default="1280x720")
    parser.add_argument("--headless", action="store_true")
    parser.add_argument("--baseline", action="store_true", help="measure the M3.3 shell instead")
    parser.add_argument("--results", type=Path)
    parser.add_argument("--no-build", action="store_true")
    parser.add_argument("--inside", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    args.debug = args.no_animations = False
    if not re.fullmatch(r"\d+x\d+", args.size):
        parser.error("--size must be WIDTHxHEIGHT")
    if args.inside:
        return inner(args)
    filename = f"m331-{args.mode}{'-baseline' if args.baseline else ''}-{args.size}.json"
    out = m32.result_files.reserve_or_exit(args.results, filename) if args.results else None
    if not args.no_build:
        m33.build(args)
    setup = "src/platform/kwin/setup.sh"
    if args.baseline:
        prepare_baseline()
        setup = f"{BASELINE}/setup.sh"
    name = f"m331-{args.mode}-{args.size}-{time.strftime('%Y%m%d-%H%M%S')}"
    cmd = [sys.executable, str(ROOT / "tools/sandbox.py"), "kwin", "--name", name,
           "--size", args.size, "--env", "KDE_FULL_SESSION=true", "--setup", setup]
    if args.headless:
        cmd.append("--headless")
    cmd += ["--env", "QT_PLUGIN_PATH=/home/repo/build/workloads/monitor/plugins", "--timeout", "900",
            "--", "python3", "/home/repo/tests/desktop/m331.py", "--inside", *argv]
    gpu = m33.measure.Gpu(name) if args.mode == "perf" else None
    if gpu:
        with gpu:
            code = m33.m3.run_sandbox(cmd)
    else:
        code = m33.m3.run_sandbox(cmd)
    produced = ROOT / ".sandbox" / name / "m331.json"
    if produced.exists():
        data = json.loads(produced.read_text())
        if gpu and "perf" in data:
            for kind in ("steady", "cycling"):
                for r in data["perf"][kind].values():
                    gpu.attach(r)
            gpu.attach(data["perf"]["after_reflow"])
            produced.write_text(json.dumps(data, indent=2) + "\n")
        if out:
            m32.result_files.copy_new(produced, out)
    return code


if __name__ == "__main__":
    sys.exit(main())
