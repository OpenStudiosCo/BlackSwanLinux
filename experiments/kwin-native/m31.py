#!/usr/bin/env python3
"""Build, test and measure the M3.1 compositor-native preview probes.

  m31.py build
  m31.py test CANDIDATE     capability checks
  m31.py perf CANDIDATE     repeated resource measurements
  m31.py diag CANDIDATE     glFinish counting and direct-scanout decisions

CANDIDATE is native-qml, native-draw, or shell (the C baseline).
--results DIR copies results into DIR. The recorded baseline in experiments/m3.1-results is read-only.
"""

import argparse
import json
import shutil
import statistics
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments/shared"))
import m3  # noqa: E402
import results as result_files  # noqa: E402
from m3_hosts import REPO, RUN, Host, kwin_script  # noqa: E402
from scenario import kwin  # noqa: E402

INNER = "/home/repo/experiments/kwin-native/m31.py"
BUILT = "/home/repo/build/kwin-native"
PLUGIN = "blackswan-native-qml"
DRAW = "blackswan_nativedraw"
OBSERVER = "blackswan_observe"
KINDS = {
    "native-qml": "live window thumbnail",
    "native-draw": "live compositor redraw",
    "shell": m3.LIVE_KIND["shell"],
}
m3.LIVE_KIND.update(KINDS)
RENDER_GROUPS = ("compositor", "shell", "pipewire")


def effect(method, name):
    return kwin("/Effects", "org.kde.kwin.Effects", method, "s", name)


def kwin_pid():
    return subprocess.run(["busctl", "--user", "call", "org.freedesktop.DBus", "/org/freedesktop/DBus",
                           "org.freedesktop.DBus", "GetConnectionUnixProcessID", "s", "org.kde.KWin"],
                          capture_output=True, text=True).stdout.strip()


class NativeHost(Host):
    def __init__(self, candidate):
        super().__init__(candidate, test=True)
        self.loaded = False

    def start(self):
        if self.candidate == "native-qml":
            sid = kwin("/Scripting", "org.kde.kwin.Scripting", "loadDeclarativeScript", "ss",
                       f"{BUILT}/native-qml-test.qml", PLUGIN)[0]
            if sid < 0:
                raise RuntimeError("native-qml script was rejected")
            kwin(f"/Scripting/Script{sid}", "org.kde.kwin.Script", "run")
        elif self.candidate == "native-draw":
            if not effect("loadEffect", DRAW)[0]:
                raise RuntimeError("native-draw effect failed to load")
        else:
            super().start()
        self.loaded = True

    def stop(self):
        if not self.loaded:
            return
        self.loaded = False
        if self.candidate == "native-qml":
            kwin("/Scripting", "org.kde.kwin.Scripting", "unloadScript", "s", PLUGIN)
        elif self.candidate == "native-draw":
            effect("unloadEffect", DRAW)
        else:
            super().stop()
        time.sleep(0.3)


def T(i):
    return f"BlackSwanProbe {i}"


def script_on(window, body):
    kwin_script(f'for (const w of workspace.windowList()) if (String(w.internalId) === "{window["id"]}") {{ {body} }}')


def capture_streams():
    """PipeWire video nodes currently present in the sandbox session."""
    out = subprocess.run(["pw-dump"], capture_output=True, text=True, timeout=10)
    if out.returncode:
        raise RuntimeError(out.stderr.strip() or "pw-dump failed")
    nodes = []
    for item in json.loads(out.stdout):
        if item.get("type") != "PipeWire:Interface:Node":
            continue
        props = item.get("info", {}).get("props", {})
        media = props.get("media.class", "")
        if "Video" in media or props.get("media.role") == "Screen":
            nodes.append(f"{props.get('node.name')} [{media}]")
    return nodes


def client_fps(probe, seconds=2.5):
    since = time.time()
    time.sleep(seconds)
    return probe.fps(since - 0.5)


def mean_fps(probes, since):
    fps = [f for f in (p.fps(since - 1.0) for p in probes) if f is not None]
    return round(statistics.mean(fps), 1) if fps else None


def draw_capabilities(s):
    """The subset of the M3 checks that applies to a probe without UI or input."""
    c = s.control
    s.check("no_stray_windows", not c.windows(), windows=[w["title"] for w in c.windows()])
    a = s.probe(0, "--second")
    b = s.probe(1, "--static")
    w0, w0b, w1 = s.window(T(0)), s.window(T(0) + "b"), s.window(T(1))
    s.check("discovery", True, windows=[w["title"] for w in c.windows()])
    s.check("aspect_ratio", m3.aspect_ok(w0) and m3.aspect_ok(w0b), source=w0["preview"]["source"],
            drawn=w0["preview"]["drawn"][2:])
    time.sleep(1)
    s.observe("animated_visible", T(0), a)
    s.check("live_visible", s.live("animated_visible"))
    s.observe("static_visible", T(1), b, static=True)
    s.check("static_available", any(s.observations["static_visible"].get("last_rgb") or []))
    s.screenshot("probes")

    c.act("minimize", w0)
    s.check("minimize", bool(c.wait(T(0), lambda w: w and w["minimized"], 4)["minimized"]))
    time.sleep(1.2)
    s.observe("animated_minimized", T(0), a)
    s.screenshot("minimized")
    c.act("restore", w0)
    c.wait(T(0), lambda w: w and not w["minimized"], 4)

    m3.place(c, s.candidate, s.window(T(0)), 100, 60, 480, 356)
    cover = s.probe(2, "--static")
    wc = s.window(T(2))
    time.sleep(0.5)
    m3.place(c, s.candidate, wc, 40, 20, 1000, 560)
    c.act("activate", wc)
    time.sleep(0.8)
    target, top = s.window(T(0)), s.window(T(2))
    tx, ty, tw, th = target["geometry"]
    cx, cy, cw, ch = top["geometry"]
    s.check("fully_obscured_setup", cx <= tx and cy <= ty and cx + cw >= tx + tw and cy + ch >= ty + th and top["active"])
    s.observe("animated_obscured", T(0), a)
    s.screenshot("obscured")
    m3.place(c, s.candidate, target, 120, 80, 300, 420)
    resized = c.wait(T(0), lambda w: w and w["preview"]["source"][1] > w["preview"]["source"][0], 5)
    s.check("resize_reflected", resized["preview"]["source"][1] > resized["preview"]["source"][0] and m3.aspect_ok(resized),
            source=resized["preview"]["source"], drawn=resized["preview"]["drawn"][2:])
    s.drop(cover)
    s.check("dynamic_destruction", c.wait(T(2), lambda w: w is None, 6) is None)

    m3.desktop_index(c, s.candidate, 1)
    other = c.find(T(0))
    s.check("other_workspace_listed", c("list")["workspace"] == 1 and other and other["workspace"] == 0)
    time.sleep(0.8)
    s.observe("animated_other_workspace", T(0), a)
    s.screenshot("workspace")
    m3.desktop_index(c, s.candidate, 0)

    c.act("close", w1)
    s.check("close", c.wait(T(1), lambda w: w is None, 6) is None)
    s.drop(b)
    s.drop(a)
    s.check("termination", not c.windows())

    video = s.apps.video()
    w = c.wait("BlackSwanVideo", lambda w: w and w["preview"]["ready"], 15) if video else None
    if w:
        time.sleep(1.5)
        s.observe("video_visible", "BlackSwanVideo", seconds=2.5)
    s.check("video_live", bool(w) and s.live("video_visible"))

    for i in range(3, 7):
        s.probe(i)
        s.window(T(i))
    time.sleep(1)
    data = m3.update_rates(c, 2, lambda seconds: (time.sleep(seconds), {})[1])
    s.check("simultaneous_previews", data["ready_previews"] == 5 and data["preview_updates_per_s"] > 0.5, **data)
    s.screenshot("many")

    c("suspend", 1)
    time.sleep(1.0)
    c.act("minimize", s.window(T(3), ready=False))
    time.sleep(1.0)
    paused = client_fps(s.probes[0])
    sus = c.windows()
    s.check("suspend_releases", all(not w["preview"]["ready"] and not w["preview"]["offscreen"] for w in sus) and paused == 0,
            minimized_client_fps=paused)
    c("suspend", 0)
    s.window(T(3))
    time.sleep(0.8)
    s.observe("resumed_while_minimized", T(3), s.probes[0])
    s.check("resume", s.live("resumed_while_minimized"))
    s.cleanup_windows()


def twin_pair(c, w):
    c("list", "pixels")
    first = c("twin", "pixels")
    t0 = time.monotonic()
    a = c.find(w)["preview"].get("updates", 0)
    hashes = {first.get("hash")}
    while time.monotonic() - t0 < 2:
        time.sleep(0.25)
        c("list", "pixels")
        last = c("twin", "pixels")
        hashes.add(last.get("hash"))
    dt = time.monotonic() - t0
    b = c.find(w)["preview"].get("updates", 0)
    hashes.discard(None)
    return {"ready": last.get("ready"), "primary_updates_per_s": round((b - a) / dt, 1),
            "twin_updates_per_s": round((last.get("updates", 0) - first.get("updates", 0)) / dt, 1),
            "twin_distinct_images": len(hashes)}


def native_checks(s):
    c = s.control
    report = {}
    p = s.probe(60)
    w = s.window(T(60))
    q = s.probe(61)
    s.window(T(61))
    time.sleep(1.5)

    report["capture_streams"] = capture_streams()
    s.check("no_pipewire_capture", report["capture_streams"] == [], streams=report["capture_streams"])
    if s.candidate == "native-qml":
        report["host"] = c("host")
        state = c("list")
        s.check("host_not_listed", len(state["windows"]) == 2, titles=[x["title"] for x in state["windows"]])
        # Applications stay interactive while the in-compositor bar is present.
        c.act("activate", s.window(T(61)))
        focused = c.wait(T(61), lambda x: x and x["active"], 4)
        time.sleep(0.5)
        m3.place(c, s.candidate, s.window(T(60)), 50, 50, 400, 300)
        moved = c.wait(T(60), lambda x: x and round(x["geometry"][0]) == 50, 4)
        c.act("maximize", s.window(T(60)))
        big = c.wait(T(60), lambda x: x and x["maximized"], 4)
        c.act("maximize", big)
        c.wait(T(60), lambda x: x and not x["maximized"], 4)
        c.act("send", s.window(T(60)), 1)
        sent = c.wait(T(60), lambda x: x and x["workspace"] == 1, 4)
        c.act("send", s.window(T(60)), 0)
        c.wait(T(60), lambda x: x and x["workspace"] == 0, 4)
        s.check("applications_usable", all([focused["active"], round(moved["geometry"][0]) == 50, big["maximized"],
                                            sent["workspace"] == 1, p.proc.poll() is None]))

    c.act("duplicate", s.window(T(60)))
    time.sleep(1)
    report["twin"] = twin_pair(c, T(60))
    t = report["twin"]
    s.check("two_representations", t["ready"] and t["primary_updates_per_s"] > 0.5 and t["twin_updates_per_s"] > 0.5
            and t["twin_distinct_images"] > 1, **t)
    s.screenshot("twin")
    c.act("minimize", s.window(T(60)))
    time.sleep(1)
    report["twin_minimized"] = twin_pair(c, T(60))
    t = report["twin_minimized"]
    s.check("two_representations_minimized", t["ready"] and t["twin_updates_per_s"] > 0.5 and t["twin_distinct_images"] > 1, **t)
    c("duplicate", "none")

    # Suspension must hand minimized clients back to idling.
    c("suspend", 1)
    time.sleep(1.5)
    report["suspended_minimized_client_fps"] = client_fps(p)
    s.check("suspension_idles_clients", report["suspended_minimized_client_fps"] == 0,
            client_fps=report["suspended_minimized_client_fps"])
    c("suspend", 0)
    s.window(T(60))
    time.sleep(1)

    before = kwin_pid()
    s.host.stop()
    time.sleep(1.5)
    report["unloaded_minimized_client_fps"] = client_fps(p)
    s.check("unload_releases", report["unloaded_minimized_client_fps"] == 0 and kwin_pid() == before
            and p.proc.poll() is None, client_fps=report["unloaded_minimized_client_fps"])
    s.host.start()
    c.wait_ready(20)
    again = s.window(T(60))
    time.sleep(1)
    s.observe("reloaded_minimized", T(60), p)
    s.check("reload", kwin_pid() == before and again["minimized"] and s.live("reloaded_minimized"))

    w = s.window(T(61))
    script_on(w, "w.excludeFromCapture = true;")
    excluded = c.wait(T(61), lambda x: x and not x["preview"]["ready"], 5)
    released = excluded["preview"].get("offscreen", False) is False
    s.check("capture_exclusion", not excluded["preview"]["ready"] and released)
    script_on(w, "w.excludeFromCapture = false;")
    s.check("capture_reenabled", bool(c.wait(T(61), lambda x: x and x["preview"]["ready"], 5)["preview"]["ready"]))

    c.act("duplicate", s.window(T(61)))
    time.sleep(0.5)
    s.drop(q)
    time.sleep(0.5)
    s.check("twin_destruction", not c("twin")["ready"] and c.find(T(61)) is None)
    c("duplicate", "none")
    s.cleanup_windows()
    return report


def render_cpu(block):
    return round(sum(block.get(g, {}).get("cpu_pct", 0) for g in RENDER_GROUPS), 1)


def sample(s, seconds):
    since = time.time()
    data = m3.update_rates(s.control, seconds, m3.perf_sample)
    data["client_fps"] = mean_fps(s.probes, since)
    data["render_cpu_pct"] = render_cpu(data)
    return data


def spread(values):
    values = [v for v in values if v is not None]
    if not values:
        return None
    return {"median": round(statistics.median(values), 1), "min": round(min(values), 1), "max": round(max(values), 1)}


def summarise(blocks):
    out = {}
    for g in (*RENDER_GROUPS, "clients", "other", "total"):
        present = [b[g] for b in blocks if g in b]
        if present:
            out[g] = {m: spread([p[m] for p in present]) for m in ("cpu_pct", "pss_mib")}
    for key in ("render_cpu_pct", "preview_updates_per_s", "client_fps"):
        out[key] = spread([b.get(key) for b in blocks])
    return out


def paired(s, seconds, reps):
    """Alternate preview-on and suspended samples, returning raw blocks and summaries."""
    c = s.control
    on, off = [], []
    for i in range(reps):
        order = (0, 1) if i % 2 == 0 else (1, 0)
        for suspended in order:
            c("suspend", suspended)
            time.sleep(2)
            (off if suspended else on).append(sample(s, seconds))
    c("suspend", 0)
    time.sleep(1.5)
    return {
        "previews": on, "suspended": off,
        "summary": {
            "previews": summarise(on), "suspended": summarise(off),
            "render_overhead_cpu_pct": spread([a["render_cpu_pct"] - b["render_cpu_pct"] for a, b in zip(on, off)]),
            "session_overhead_cpu_pct": spread([a["total"]["cpu_pct"] - b["total"]["cpu_pct"] for a, b in zip(on, off)]),
            "clients_overhead_cpu_pct": spread([a.get("clients", {}).get("cpu_pct", 0) - b.get("clients", {}).get("cpu_pct", 0)
                                                for a, b in zip(on, off)]),
            "render_overhead_pss_mib": spread([sum(a.get(g, {}).get("pss_mib", 0) - b.get(g, {}).get("pss_mib", 0)
                                                   for g in RENDER_GROUPS) for a, b in zip(on, off)]),
        },
    }


def performance(s):
    c = s.control
    seconds, reps = s.args.interval, s.args.reps
    result = {"interval_s": seconds, "repetitions": reps, "cpu_unit": "percent of one logical CPU core", "scaling": []}
    time.sleep(2)
    result["idle"] = sample(s, seconds)
    count = 0
    for target in s.args.counts:
        while count < target:
            s.probe(count)
            s.window(T(count))
            count += 1
        row = {"windows": target, **paired(s, seconds, reps)}
        result["scaling"].append(row)
        m = row["summary"]
        print(f"PERF {target}: render+{m['render_overhead_cpu_pct']} session+{m['session_overhead_cpu_pct']} "
              f"updates={m['previews']['preview_updates_per_s']} client={m['previews']['client_fps']}", flush=True)
    for w in c.windows():
        c.act("minimize", w)
    time.sleep(2)
    result["all_minimized"] = {"windows": count, **paired(s, seconds, reps)}
    m = result["all_minimized"]["summary"]
    print(f"PERF minimized: on={m['previews']['total']['cpu_pct']} off={m['suspended']['total']['cpu_pct']} "
          f"client={m['previews']['client_fps']}/{m['suspended']['client_fps']}", flush=True)
    s.cleanup_windows()

    # A few larger windows plus a video, closer to a working desktop.
    for i in range(3):
        s.probe(40 + i)
        m3.place(c, s.candidate, s.window(T(40 + i)), 20 + 30 * i, 10 + 10 * i, 1000, 560)
    s.apps.video()
    s.window("BlackSwanVideo", timeout=15)
    time.sleep(3)
    result["larger_windows"] = {"windows": 4, "geometry": [w["geometry"] for w in c.windows()], **paired(s, seconds, reps)}
    m = result["larger_windows"]["summary"]
    print(f"PERF larger: render+{m['render_overhead_cpu_pct']} session+{m['session_overhead_cpu_pct']}", flush=True)
    s.cleanup_windows()

    pulse = s.probe(50, "--pulse", 400)
    visible = [m3.latency(s, T(50), pulse) for _ in range(reps)]
    c.act("minimize", s.window(T(50)))
    time.sleep(1)
    hidden = [m3.latency(s, T(50), pulse) for _ in range(reps)]
    result["latency"] = {"visible": visible, "minimized": hidden,
                         "visible_summary": spread([x["median_ms"] for x in visible]),
                         "minimized_summary": spread([x["median_ms"] for x in hidden])}
    print(f"PERF latency {result['latency']['visible_summary']} minimized {result['latency']['minimized_summary']}", flush=True)
    return result


def observer(method):
    return kwin("/BlackSwanObserver", "org.blackswan.Observer", method)


def observe_status():
    return json.loads(observer("status")[0])


def gpu_summary(result):
    def walk(node):
        if isinstance(node, dict):
            if isinstance(node.get("previews"), list) and "summary" in node:
                for mode in ("previews", "suspended"):
                    gpus = [b["gpu_session"] for b in node[mode] if "gpu_session" in b]
                    if gpus:
                        node["summary"][mode]["gpu_session"] = {
                            g: {m: spread([x[g][m] for x in gpus if g in x]) for m in ("sm_pct", "mem_mib")}
                            for g in sorted({k for x in gpus for k in x})}
                pairs = [(a.get("gpu_session"), b.get("gpu_session")) for a, b in zip(node["previews"], node["suspended"])]
                pairs = [(a, b) for a, b in pairs if a and b]
                if pairs:
                    node["summary"]["session_overhead_gpu_mib"] = spread([a["total"]["mem_mib"] - b["total"]["mem_mib"] for a, b in pairs])
                    node["summary"]["session_overhead_gpu_sm_pct"] = spread([a["total"]["sm_pct"] - b["total"]["sm_pct"] for a, b in pairs])
                return
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)
    walk(result)


def finish_sample(s, seconds):
    before = {w["id"]: w["preview"].get("updates", 0) for w in s.control.windows()}
    observer("reset")
    t0 = time.monotonic()
    perf = m3.perf_sample(seconds)
    status = observe_status()
    dt = time.monotonic() - t0
    updates = sum(w["preview"].get("updates", 0) - before.get(w["id"], 0) for w in s.control.windows())
    calls = status["glFinishCalls"]
    return {"seconds": round(dt, 2), "glFinish_per_s": round(calls / dt, 1),
            "glFinish_ms_per_s": round(status["glFinishMs"] / dt, 2),
            "glFinish_mean_us": round(status["glFinishMs"] * 1000 / calls, 1) if calls else 0,
            "callers": status["glFinishCallers"], "compositor_frames_per_s": round(status["frames"] / dt, 1),
            "total_preview_updates_per_s": round(updates / dt, 1), "render_cpu_pct": render_cpu(perf),
            "streams": len(capture_streams())}


def scan_state(s, settle=2.0):
    time.sleep(settle)
    observer("reset")
    time.sleep(1)
    status = observe_status()
    state = {k: v for k, v in status.items() if not k.startswith("glFinish")}
    state["activeEffects"] = [e for e in state.get("activeEffects", []) if e != OBSERVER]
    return state


def diagnostics(s):
    c = s.control
    if not effect("loadEffect", OBSERVER)[0]:
        raise RuntimeError("observer failed to load")
    result = {"glFinish": [], "scanout": {}}
    seconds = s.args.interval
    try:
        count = 0
        for target in s.args.counts:
            while count < target:
                s.probe(count)
                s.window(T(count))
                count += 1
            row = {"windows": target}
            for mode, suspended in (("previews", 0), ("suspended", 1)):
                c("suspend", suspended)
                time.sleep(2)
                row[mode] = finish_sample(s, seconds)
            c("suspend", 0)
            time.sleep(1.5)
            if row["previews"]["callers"].get("screencast.so"):
                kwin("/BlackSwanObserver", "org.blackswan.Observer", "setFlushInstead", "b", "true")
                try:
                    time.sleep(1)
                    row["previews_flush_instead"] = finish_sample(s, seconds)
                finally:
                    kwin("/BlackSwanObserver", "org.blackswan.Observer", "setFlushInstead", "b", "false")
                time.sleep(1)
                row["previews_again"] = finish_sample(s, seconds)
            result["glFinish"].append(row)
            print(f"FINISH {target}: {json.dumps(row)}", flush=True)
        for w in c.windows():
            c.act("minimize", w)
        time.sleep(2)
        row = {"windows": count, "all_minimized": finish_sample(s, seconds)}
        c("suspend", 1)
        time.sleep(2)
        row["all_minimized_suspended"] = finish_sample(s, seconds)
        c("suspend", 0)
        result["glFinish"].append(row)
        print(f"FINISH minimized: {json.dumps(row)}", flush=True)
        s.cleanup_windows()

        # Direct scanout decisions with one fullscreen application.
        scan = result["scanout"]
        other = s.probe(70)
        ow = s.window(T(70))
        c.act("minimize", ow)
        game = s.probe(71)
        gw = s.window(T(71))
        scan["windowed"] = scan_state(s)
        script_on(gw, "w.fullScreen = true; workspace.activeWindow = w;")
        scan["fullscreen_previews_on"] = scan_state(s, 3)
        scan["fullscreen_previews_on"]["background_client_fps"] = client_fps(other)
        scan["fullscreen_previews_on"]["game_fps"] = client_fps(game)
        s.screenshot("fullscreen-previews")
        c("suspend", 1)
        scan["fullscreen_suspended"] = scan_state(s)
        scan["fullscreen_suspended"]["background_client_fps"] = client_fps(other)
        c("suspend", 0)
        time.sleep(1)
        if s.candidate == "native-draw":
            for mode in ("allow", "fullscreen-aware", "block"):
                reply = c("scanout", mode)
                st = scan_state(s)
                st["probe"] = reply
                st["host_active"] = any(w["preview"]["ready"] for w in c.windows())
                st["background_client_fps"] = client_fps(other)
                scan[f"fullscreen_{mode}"] = st
                if mode != "block":
                    s.screenshot(f"fullscreen-{mode}")
        s.host.stop()
        scan["fullscreen_without_host"] = scan_state(s, 2.5)
        s.host.start()
        c.wait_ready(20)
        time.sleep(1.5)
        script_on(gw, "w.fullScreen = false;")
        scan["restored"] = scan_state(s)
        print(f"SCAN {json.dumps(scan)}", flush=True)
        s.cleanup_windows()
    finally:
        effect("unloadEffect", OBSERVER)
    return result


def inner(args):
    s = m3.Suite(args.candidate, args)
    s.host = NativeHost(args.candidate)
    result = {"candidate": args.candidate, "mode": args.mode, "preview_kind": s.kind,
              "session": "headless virtual output" if args.headless else "nested Wayland output 1280x720"}
    try:
        s.host.start()
        s.control.wait_ready(30)
        time.sleep(3)
        result["processes"] = sorted(set(m3.proc_names()))
        if args.mode == "test":
            if args.candidate == "native-draw":
                draw_capabilities(s)
            else:
                m3.capabilities(s)
            if args.candidate != "shell":
                for label in ("animated_minimized", "animated_obscured", "animated_other_workspace"):
                    s.check(f"live_{label.split('_', 1)[1]}", s.live(label))
                result["native"] = native_checks(s)
                s.check("suspension_return_to_zero", s.checks["suspend_releases"].get("minimized_client_fps") == 0)
        elif args.mode == "perf":
            result["performance"] = performance(s)
        else:
            result["diagnostics"] = diagnostics(s)
    except Exception as error:
        import traceback
        traceback.print_exc()
        result["error"] = f"{type(error).__name__}: {error}"
    finally:
        result["checks"] = s.checks
        result["observations"] = s.observations
        shots = RUN / "shots"
        result["screenshots"] = sorted(p.name for p in shots.glob("*.png")) if shots.exists() else []
        log = RUN / "logs/compositor.log"
        if log.exists():
            lines = log.read_text(errors="replace").splitlines()
            result["compositor_warnings"] = [line for line in lines if any(
                k in line for k in ("native", "Native", "BlackSwan", "TaskBar", "TaskCell", "Failed to load", "failed to load"))][:60]
        (RUN / "m31.json").write_text(json.dumps(result, indent=2) + "\n")
        try:
            s.cleanup()
        except Exception as error:  # KWin may already be gone
            print(f"cleanup: {error}", file=sys.stderr)
    failed = [k for k, v in s.checks.items() if not v["ok"]]
    print(json.dumps({"candidate": args.candidate, "passed": len(s.checks) - len(failed), "failed": failed,
                      "error": result.get("error")}))
    return 1 if failed or "error" in result else 0


def build():
    subprocess.check_call([str(ROOT / "experiments/kwin/build.sh")])
    subprocess.check_call([str(ROOT / "experiments/kwin-native/build.sh")])


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("mode", choices=["build", "test", "perf", "diag"])
    parser.add_argument("candidate", nargs="?", choices=sorted(KINDS))
    parser.add_argument("--headless", action="store_true", help="headless KWin virtual output")
    parser.add_argument("--name", help="run directory name under .sandbox")
    parser.add_argument("--interval", type=float, default=5, help="seconds per sample")
    parser.add_argument("--reps", type=int, default=3, help="repetitions of each measurement")
    parser.add_argument("--counts", type=lambda v: [int(x) for x in v.split(",")], default=None)
    parser.add_argument("--results", type=Path, help="copy results and screenshots into this directory")
    parser.add_argument("--no-build", action="store_true")
    parser.add_argument("--inside", action="store_true", help=argparse.SUPPRESS)
    argv = sys.argv[1:]
    args = parser.parse_args(argv)
    if args.mode == "build":
        build()
        return 0
    if not args.candidate:
        parser.error("a candidate is required")
    if args.counts is None:
        args.counts = [1, 5, 10] if args.mode == "diag" else [1, 5, 10, 20]
    if args.inside:
        return inner(args)
    out = result_files.reserve_or_exit(args.results, f"{args.candidate}-{args.mode}.json") if args.results else None
    if not args.no_build:
        build()
    name = args.name or f"m31-{args.candidate}-{args.mode}-{time.strftime('%Y%m%d-%H%M%S')}"
    per = args.interval + 3
    timeout = 400 + per * (len(args.counts) + 3) * 2 * args.reps
    cmd = [sys.executable, str(ROOT / "experiments/shared/sandbox.py"), "kwin", "--name", name,
           "--setup", "experiments/custom-shell/setup.sh",
           "--env", "BLACKSWAN_M3_TEST=1", "--env", f"QT_PLUGIN_PATH={BUILT}/draw/plugins",
           "--timeout", str(int(timeout))]
    if args.headless:
        cmd.append("--headless")
    inner_cmd = [*cmd, "--", "python3", INNER, "--inside", *argv]
    run = ROOT / ".sandbox" / name
    if args.mode == "perf":
        from benchlock import exclusive
        with exclusive(name), m3.SessionGpu(name) as gpu:
            code = m3.run_sandbox(inner_cmd)
        if (run / "m31.json").exists():
            data = json.loads((run / "m31.json").read_text())
            gpu.attach(data.get("performance"))
            gpu_summary(data.get("performance"))
            (run / "m31.json").write_text(json.dumps(data, indent=2) + "\n")
    else:
        code = m3.run_sandbox(inner_cmd)
    if out and (run / "m31.json").exists():
        result_files.copy_new(run / "m31.json", out)
        if (run / "shots").exists():
            shots = result_files.shots_for(out)
            shots.mkdir(parents=True)
            for shot in (run / "shots").glob("*.png"):
                subprocess.run(["ffmpeg", "-loglevel", "error", "-n", "-i", str(shot), "-q:v", "4",
                                str(shots / (shot.stem + ".jpg"))], check=False)
    return code


if __name__ == "__main__":
    sys.exit(main())
