#!/usr/bin/env python3
"""Black Swan rendering and video benchmarks.

  bench.py deps                         report available dependencies
  bench.py build                        build the workloads and preview hosts
  bench.py run SUITE [--candidates ...] measure a preset suite
  bench.py run custom --workloads ...   measure chosen workloads and conditions
  bench.py scale MODE                   grow a GL workload until it is no longer frame-limited
  bench.py glfinish --workloads ...     measure screencast glFinish cost during a workload
  bench.py inspect WORKLOAD...          show workloads in the experimental desktop

Workloads: cube, swarm-N[-cK], field-light|medium|heavy|N, video-PRESET,
video-user (with --video FILE), probe, probe-static, probe-pair, mixed and desktop.
Candidates: none (no preview infrastructure), shell (PipeWire), native-qml, native-draw
and scheduled (the M3.2 shell with runtime preview scheduling).

Measurements come from a nested or headless KWin session inside the sandbox.
"""

import argparse
import atexit
import json
import os
import shutil
import statistics
import subprocess
import sys
import time
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT / "experiments/shared"), str(ROOT / "experiments/kwin-native"),
                str(ROOT / "experiments/custom-shell")]

import workloads as wl  # noqa: E402
import measure  # noqa: E402
import provenance  # noqa: E402
import report  # noqa: E402
import build as builder  # noqa: E402
import results as result_files  # noqa: E402
from benchlock import exclusive  # noqa: E402
import m31  # noqa: E402

m3 = m31.m3
CANDIDATES = ("none", "shell", "native-qml", "native-draw")
ALL_CANDIDATES = (*CANDIDATES, "scheduled")
COMPOSITE = ("mixed", "desktop")
VISIBILITY = ("visible", "obscured", "minimized", "workspace", "fullscreen")
MEDIA = ROOT / "build/media"
VIDEOS = [f"video-{p}" for p in wl.MEDIA_PRESETS]
HEAVY = "swarm-20000-c4000"
GL = ["cube", "swarm-100", "swarm-500", "swarm-1000", HEAVY, "field-light", "field-medium", "field-heavy"]
CORE = ("cube", HEAVY, "field-heavy", "video-h264-1080p60")


def case(workload, visibility="visible", previews=("suspended", "live"), latency=False, only=None, **opts):
    c = {"workload": workload, "visibility": visibility, "previews": list(previews), "latency": latency, **opts}
    if only:
        c["only"] = list(only)
    return c


BASELINE = [case(w, latency=w.startswith("video-") or w == "cube") for w in GL + VIDEOS]
CONDITIONS = [case(w, v, ("suspended", "live", "limited") if v in ("visible", "minimized") else ("suspended", "live"))
              for w in (HEAVY, "video-h264-1080p60") for v in VISIBILITY]
MIXED = [case("mixed", "visible", ("suspended", "live", "limited"))]


def representative():
    """A reduced matrix: every workload on the PipeWire shell, core cases on every candidate."""
    cases = []
    for c in BASELINE:
        c = dict(c)
        if c["workload"] in CORE:
            c["previews"] = ["suspended", "live", "limited"]
        else:
            c["only"] = ["none", "shell"]
            c["latency"] = c["workload"].startswith("video-")
        cases.append(c)
    for w in (HEAVY, "video-h264-1080p60"):
        for v in VISIBILITY[1:]:
            if v == "minimized":
                cases.append(case(w, v, ("suspended", "live", "limited"), latency=True))
            else:
                cases.append(case(w, v, only=("none", "shell")))
    return cases + [dict(c) for c in MIXED]


CAPTURE_MODES = ("suspended", "live", "rate-30", "rate-10", "rate-5", "rate-1",
                 "intermittent-1", "intermittent-0.2", "cached")
SCHEDULED = ("suspended", "live", "scheduled")

SUITES = {
    "baseline": BASELINE,
    "conditions": CONDITIONS,
    "mixed": MIXED,
    "representative": representative(),
    # Uncapped rendering shows what limits each GL workload.
    "uncapped": [case(w, previews=(), vsync=False) for w in GL] +
                [case("swarm-20000", previews=(), vsync=False, instancing=False)],
    # M3.2 suites. The original shell runs only the modes it supports.
    "capture-modes": [case(w, "minimized", CAPTURE_MODES, count=n, transition=True)
                      for w in ("probe", HEAVY) for n in (1, 5)],
    "scheduling": [case("desktop", "visible", SCHEDULED, count=n, latency=n in (5, 20)) for n in (1, 5, 10, 20)],
    "scheduled-workloads": [
        case("probe-static", "visible", SCHEDULED),
        case("probe", "visible", SCHEDULED),
        case("probe-pair", "visible", SCHEDULED),
        case("cube", "visible", SCHEDULED, latency=True),
        case("cube", "minimized", SCHEDULED),
        case("swarm-1000", "minimized", SCHEDULED),
        case(HEAVY, "minimized", SCHEDULED),
        case(HEAVY, "workspace", SCHEDULED),
        case("field-heavy", "minimized", SCHEDULED),
        case("video-h264-1080p60", "visible", SCHEDULED, latency=True),
        case("video-h264-1080p60", "minimized", SCHEDULED),
        case("mixed", "visible", SCHEDULED),
        case(HEAVY, "fullscreen", SCHEDULED),
    ],
}


# ---------------------------------------------------------------- dependencies

def dependencies():
    def have(cmd):
        return bool(shutil.which(cmd))
    encoders = subprocess.run(["ffmpeg", "-hide_banner", "-encoders"], capture_output=True, text=True).stdout \
        if have("ffmpeg") else ""
    report = {
        "cmake": have("cmake"), "ffmpeg": have("ffmpeg"), "mpv": have("mpv"),
        "nvidia-smi": have("nvidia-smi"), "glwork_built": (ROOT / "build/workloads/glwork").exists(),
        "monitor_built": (ROOT / "build/workloads/monitor/plugins/kwin/effects/plugins/blackswan_monitor.so").exists(),
        "encoders": {e: f" {e} " in encoders for e in ("libx264", "libx265", "libvpx-vp9", "libsvtav1", "libaom-av1")},
        "media": {p: (MEDIA / f"{p}.mkv").exists() for p in wl.MEDIA_PRESETS},
    }
    if have("mpv"):
        out = subprocess.run(["mpv", "--version"], capture_output=True, text=True).stdout.splitlines()
        report["mpv_version"] = out[0] if out else None
    return report


def components(candidates=None, mode="build"):
    """Build components a run needs. Without candidates, everything is built."""
    if candidates is None:
        return ["workloads", "monitor", "harness", "shell", "native"]
    needed = ["workloads", "monitor"]
    if "shell" in candidates:
        needed += ["harness", "shell"]
    if "scheduled" in candidates:
        needed.append("shell")
    if mode == "glfinish" or any(c.startswith("native-") for c in candidates):
        needed.append("native")
    return needed


def build(candidates=None, mode="build"):
    builder.build(*components(candidates, mode))


# ---------------------------------------------------------------- in session

def monitor():
    return json.loads(m31.kwin("/BlackSwanMonitor", "org.blackswan.Monitor", "windows")[0])


def on_window(wid, body):
    m31.kwin_script(f'for (const w of workspace.windowList()) if (String(w.internalId) === "{wid}") {{ {body} }}')


def on_pid(pid, body):
    m31.kwin_script(f"for (const w of workspace.windowList()) if (w.pid === {pid} && w.normalWindow) {{ {body} }}")


def place(pid, x, y, w=None, h=None):
    for _ in range(8):
        move(pid, x, y, w, h)
        win = next((v for v in monitor()["windows"] if v["pid"] == pid), None)
        if win and abs(win["geometry"][0] - x) <= 1 and abs(win["geometry"][1] - y) <= 1:
            return
        time.sleep(0.2)


def move(pid, x, y, w=None, h=None):
    size = f"width: {w}, height: {h}" if w else "width: w.frameGeometry.width, height: w.frameGeometry.height"
    on_pid(pid, f"w.setMaximize(false, false); w.frameGeometry = {{x: {x}, y: {y}, {size}}};")


def supports(candidate, mode):
    if candidate == "scheduled":
        return True
    if mode in ("suspended", "live"):
        return True
    return mode == "limited" and candidate == "shell"


def known_mode(mode):
    if mode in ("suspended", "live", "limited", "cached", "scheduled"):
        return True
    kind, _, value = mode.partition("-")
    try:
        return kind in ("rate", "intermittent") and float(value) > 0
    except ValueError:
        return False


class Session:
    def __init__(self, args):
        self.args = args
        self.candidate = args.candidate
        self.previewed = self.candidate != "none"
        self.control = m3.Control() if self.previewed else None
        if self.candidate == "scheduled":
            from m32 import ScheduledHost
            self.host = ScheduledHost()
        else:
            self.host = m31.NativeHost(self.candidate) if self.previewed else None
        self.apps, self.aux, self.sources = [], [], {}
        self.expected = {}
        self.policy = None
        self.size = tuple(int(v) for v in args.size.split("x"))

    def start(self):
        if not m31.effect("loadEffect", "blackswan_monitor")[0]:
            raise RuntimeError("benchmark monitor failed to load")
        if self.candidate == "native-qml" and self.args.mode == "inspect":
            sid = m31.kwin("/Scripting", "org.kde.kwin.Scripting", "loadDeclarativeScript", "ss",
                           f"{m31.BUILT}/native-qml.qml", m31.PLUGIN)[0]
            m31.kwin(f"/Scripting/Script{sid}", "org.kde.kwin.Script", "run")
            self.host.loaded = True
        elif self.host:
            if self.args.mode == "inspect":
                self.host.test = False
            self.host.start()
            if self.args.mode != "inspect":
                self.control.wait_ready(30)
                if self.candidate == "scheduled":
                    self.control("pointer", 0)
        time.sleep(2)

    # -- launching

    def launch(self, name, ident=None, size=None, software=None, **opts):
        spec = wl.parse(name)
        a = self.args
        ident, size = ident or name, size or self.size
        software = a.software if software is None else software
        if spec["kind"] == "gl":
            app = wl.GlApp(m31.REPO, m31.RUN, ident, size, spec, fps=opts.get("fps", a.fps),
                           vsync=opts.get("vsync", not a.uncapped), seed=a.seed,
                           instancing=opts.get("instancing", not a.no_instancing), software=software)
        elif spec["kind"] == "probe":
            app = wl.ProbeApp(m31.REPO, m31.RUN, ident, size, spec["mode"])
        else:
            if spec["preset"] == "user":
                if not a.user_video:
                    raise wl.Unsupported("no --video file was supplied")
                media = m31.REPO / a.user_video
            else:
                media = m31.REPO / "build/media" / f"{spec['preset']}.mkv"
                if not media.exists():
                    raise wl.Unsupported(f"{spec['preset']} media is unavailable (ffmpeg or its encoder is missing)")
                decoders = subprocess.run(["mpv", "--vd=help"], capture_output=True, text=True).stdout if shutil.which("mpv") else ""
                codec = spec["preset"].split("-")[0]
                if decoders and codec not in decoders:
                    raise wl.Unsupported(f"mpv has no {codec} decoder")
            app = wl.MpvApp(m31.REPO, m31.RUN, ident, size, media, software=software, gpu_context=a.mpv_context)
        try:
            app.start()
        except wl.Unsupported:
            app.stop()
            raise
        self.apps.append(app)
        self.sources[app.pid] = app.id
        for w in self.wait_windows(app.pid, app.windows):
            self.expected[w["id"]] = {"source": app.id, "animated": app.animated}
        return app

    def wait_window(self, pid, timeout=15):
        return self.wait_windows(pid, 1, timeout)[0]

    def wait_windows(self, pid, count, timeout=15):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            found = [w for w in monitor()["windows"] if w["pid"] == pid]
            if len(found) >= count:
                return sorted(found, key=lambda w: w["title"])
            time.sleep(0.1)
        raise RuntimeError(f"process {pid} never showed {count} window(s)")

    def window(self, pid, state=None):
        for w in (state or monitor())["windows"]:
            if w["pid"] == pid:
                return w
        return None

    def static(self, i):
        p = m3.Probe(200 + i, "--static")
        p.ready()
        self.aux.append(p)
        self.wait_window(p.proc.pid)
        return p.proc.pid

    def open_case(self, c):
        opts = {k: c[k] for k in ("fps", "vsync", "instancing") if k in c}
        if c["workload"] == "mixed":
            tile = (min(self.size[0], 400), min(self.size[1], 225))
            for i, name in enumerate(("cube", "swarm-500", "video-h264-1080p60")):
                app = self.launch(name, size=tile, **opts)
                place(app.pid, 10 + i * (tile[0] + 14), 10)
            term = m3.Apps()
            proc = term.terminal()
            if proc is None:
                raise wl.Unsupported("no supported terminal emulator is installed")
            self.aux.append(term)
            self.sources[proc.pid] = "terminal"
            w = self.wait_window(proc.pid)
            self.expected[w["id"]] = {"source": "terminal", "animated": True}
            place(proc.pid, 10, 250, 420, 300)
            for i in range(4):
                place(self.static(i), 460 + i * 200, 260 + (i % 2) * 40, 190, 150)
            return
        if c["workload"] == "desktop":
            self.open_desktop(c.get("count", 1))
            return
        if c.get("count", 1) > 1:
            apps = [self.launch(c["workload"], ident=f"{c['workload']}-{i}", **opts) for i in range(c["count"])]
            for i, app in enumerate(apps):
                move(app.pid, 20 + i * 20, 10 + i * 10)
            if c["visibility"] == "minimized":
                m31.kwin_script("for (const w of workspace.windowList()) if (w.normalWindow) w.minimized = true;")
            elif c["visibility"] != "visible":
                raise ValueError("several windows support only visible and minimized")
            time.sleep(0.8)
            for app in apps:
                self.check_visibility(app.pid, c["visibility"])
            return
        app = self.launch(c["workload"], **opts)
        x, y = 40, 20
        place(app.pid, x, y)
        on_pid(app.pid, "workspace.activeWindow = w;")
        time.sleep(0.4)
        w = self.window(app.pid)
        vis = c["visibility"]
        if vis == "obscured":
            cover = self.static(0)
            gx, gy, gw, gh = w["geometry"]
            place(cover, int(gx) - 20, int(gy) - 10, int(gw) + 40, int(gh) + 40)
            on_pid(cover, "workspace.activeWindow = w; workspace.raiseWindow(w);")
        elif vis == "minimized":
            on_pid(app.pid, "w.minimized = true;")
        elif vis == "workspace":
            m3.desktop_index(None, "shell", 1)
        elif vis == "fullscreen":
            on_pid(app.pid, "w.fullScreen = true; workspace.activeWindow = w;")
        time.sleep(0.8)
        self.check_visibility(app.pid, vis)

    def open_desktop(self, count):
        """A desktop of count windows: one focused animated window, then a repeating
        mix of minimized animated, static and visible animated windows."""
        pattern = ("probe", "minimized", "probe-static", "minimized", "probe")
        for i in range(count):
            kind = pattern[i % len(pattern)]
            name = "cube" if i == 0 else "probe" if kind == "minimized" else kind
            app = self.launch(name, ident=f"{kind}-{i}", size=(480, 320))
            move(app.pid, 20 + (i % 6) * 120, 10 + (i % 4) * 40)
            if kind == "minimized":
                on_pid(app.pid, "w.minimized = true;")
        on_pid(self.apps[0].pid, "workspace.activeWindow = w;")
        time.sleep(0.8)
        for i, app in enumerate(self.apps):
            self.check_visibility(app.pid, "minimized" if pattern[i % len(pattern)] == "minimized" else "visible")

    def check_visibility(self, pid, vis):
        state = monitor()
        w = self.window(pid, state)
        if w is None:
            raise RuntimeError(f"process {pid} has no window")
        if vis == "minimized":
            ok = w["minimized"]
        elif vis == "fullscreen":
            ok = w["fullscreen"]
        elif vis == "workspace":
            ok = state["workspace"] != w["workspace"]
        elif vis == "obscured":
            top = state["windows"][-1]
            x, y, ww, hh = w["geometry"]
            cx, cy, cw, ch = top["geometry"]
            ok = top["pid"] != pid and cx <= x and cy <= y and cx + cw >= x + ww and cy + ch >= y + hh
        else:
            ok = not w["minimized"] and not w["fullscreen"]
        if not ok:
            raise RuntimeError(f"could not establish {vis} state: {state}")

    def close_case(self):
        for app in self.apps:
            app.stop()
        for item in self.aux:
            item.stop()
        self.apps.clear()
        self.aux.clear()
        self.sources.clear()
        self.expected.clear()
        if monitor()["workspace"] != 0:
            m3.desktop_index(None, "shell", 0)
        deadline = time.monotonic() + 8
        while monitor()["windows"] and time.monotonic() < deadline:
            time.sleep(0.2)
        if monitor()["windows"]:
            raise RuntimeError("windows remained after closing a case")
        time.sleep(0.5)

    # -- previews

    def set_preview(self, mode):
        """Switch preview mode and wait until every required preview is usable."""
        if not self.previewed:
            return
        if self.candidate == "scheduled":
            reply = self.control("policy", mode, self.args.preview_fps)
            if not reply.get("ok"):
                raise RuntimeError(f"scheduled shell rejected policy {mode}: {reply}")
            self.policy = reply.get("policy")
        else:
            if self.candidate == "shell":
                self.control("maxfps", self.args.preview_fps if mode == "limited" else 0)
            self.control("suspend", 1 if mode == "suspended" else 0)
        kind = report.expectation(mode)
        if kind == "off":
            report.wait_for_previews(self.expected, self.previews, lambda p: not p["ready"])
        elif kind in ("cached", "intermittent"):
            report.wait_for_previews(self.expected, self.previews, lambda p: p.get("content", "none") != "none")
        elif kind == "scheduled":
            report.wait_for_previews(self.expected, self.previews, lambda p: p.get("mode") == "suspended"
                                     or p.get("content", "none") != "none")
        else:
            report.wait_for_previews(self.expected, self.previews)

    def settle_schedule(self, timeout=10.0):
        """Wait until recent-activity priorities have expired."""
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if not any(p.get("reason", "").startswith("recent activity") for p in self.previews().values()):
                return
            time.sleep(0.25)

    def previews(self):
        if not self.previewed:
            return {}
        return measure.preview_table(self.control.windows(), self.candidate)

    # -- measurement

    def sample(self, seconds, mode="none"):
        mon0 = monitor()
        pv0 = self.previews()
        for app in self.apps:
            app.begin()
        start = time.time()
        p0, t0 = measure.processes(), time.monotonic()
        time.sleep(seconds)
        p1, t1 = measure.processes(), time.monotonic()
        stop = time.time()
        pv1 = self.previews()
        mon1 = monitor()
        alive = {a.pid: a for a in self.apps if a.proc.poll() is None}
        for app in alive.values():
            app.halt()
        dt = t1 - t0

        aux = set()
        for item in self.aux:
            for proc in getattr(item, "procs", None) or [item.proc]:
                if proc.pid not in self.sources:
                    aux.add(proc.pid)
        groups, owners, others = measure.account(p0, p1, dt, self.sources, aux, os.getpid())
        windows = measure.window_records(mon0, mon1, pv0, pv1, owners, self.sources, dt, self.previewed)

        sources = {}
        by_pid = {a.pid: a for a in self.apps}
        for pid, name in self.sources.items():
            res = {"pid": pid, **groups.get(name, {"cpu_pct": 0.0, "pss_mib": 0.0})}
            res["windows"] = sorted((i for i, w in windows.items() if w["source"] == name),
                                    key=lambda i: windows[i]["title"])
            app = by_pid.get(pid)
            if app is not None:
                res["kind"] = app.kind
                if pid in alive:
                    res.update(app.end(res["cpu_pct"]))
                else:
                    res["exited"] = True
                per_window = res.pop("window_fps", {})
                for i in res["windows"]:
                    if windows[i]["title"] in per_window:
                        windows[i]["app_fps"] = per_window[windows[i]["title"]]
            elif pid not in p1:
                res["exited"] = True
            sources[name] = res

        infra = {k: groups.get(k, {"cpu_pct": 0.0, "pss_mib": 0.0}) for k in measure.INFRA}
        out = {
            "sources": sources,
            "windows": windows,
            "infrastructure": infra,
            "background": groups.get("background", {"cpu_pct": 0.0, "pss_mib": 0.0}),
            "other": dict(groups.get("other", {"cpu_pct": 0.0, "pss_mib": 0.0}), **({"large": others} if others else {})),
            "session": {k: round(sum(g[k] for g in groups.values()), 1) for k in ("cpu_pct", "pss_mib")},
            "display_presentation": None,
            "seconds": round(dt, 2),
            "_span": [start, stop],
            "_owners": owners,
        }
        if self.previewed:
            out["previews"] = measure.preview_totals(pv0, pv1, dt)
        return report.validate(out, mode if self.previewed else "none", self.expected)

    def idle_return(self):
        """Milliseconds from suspending live capture until the source windows stop damaging."""
        self.set_preview("live")
        time.sleep(1.0)
        self.set_preview("suspended")
        t0 = time.monotonic()
        last = {w["id"]: w["damage"] for w in monitor()["windows"] if w["id"] in self.expected}
        changed = t0
        while time.monotonic() - t0 < 5:
            time.sleep(0.05)
            now = {w["id"]: w["damage"] for w in monitor()["windows"] if w["id"] in self.expected}
            if now != last:
                last, changed = now, time.monotonic()
            elif time.monotonic() - changed >= 0.5:
                return round((changed - t0) * 1000, 1)
        return None

    def latency(self, app, seconds=3.0):
        if app.kind == "probe":
            return {"unsupported": "latency is measured with GL and video workloads"}
        if app.kind == "video" and not app.media.with_name(app.media.stem + "-latency.mkv").exists():
            return {"unsupported": "latency needs the companion clip generated with synthetic media"}
        mode = self.latency_mode
        self.set_preview(mode)
        wid = next(i for i, e in self.expected.items() if e["source"] == app.id)
        w = next((w for w in self.control.windows() if w["id"] == wid), None)
        if w is None:
            return {"status": report.FAILED, "error": "preview not found"}
        app.pulse(True)
        try:
            start = time.time()
            self.control("sampling", 1)
            time.sleep(seconds)
            self.control("sampling", 0)
            stop = time.time()
            marks = app.pulses(start)
        finally:
            app.pulse(False)
        samples = [e for e in self.control.events() if e["event"] == "sample" and e["id"] == w["id"] and start <= e["wall"] <= stop]
        delays = []
        for (t, level), (end, _) in zip(marks, marks[1:]):
            hit = next((s for s in samples if t <= s["wall"] < end and s["level"] == level), None)
            if hit:
                delays.append((hit["wall"] - t) * 1000)
        return {"mode": mode, "reference": app.latency_reference, "pulses": max(0, len(marks) - 1), "observed": len(delays),
                "median_ms": round(statistics.median(delays), 1) if delays else None,
                "max_ms": round(max(delays), 1) if delays else None}

    def duration(self, mode):
        if mode.startswith("intermittent-"):
            # Cover at least three refresh periods.
            return max(self.args.duration, 3 / float(mode.partition("-")[2]))
        if mode == "scheduled":
            return max(self.args.duration, 6.0)
        return self.args.duration

    def measure_case(self, c):
        modes = ["none"]
        skipped = []
        if self.previewed:
            modes = []
            for m in c["previews"]:
                if not supports(self.candidate, m):
                    skipped.append(f"{m}: not supported by this preview implementation")
                    continue
                modes.append(m)
        result = {k: v for k, v in c.items() if k not in ("previews", "latency", "only", "transition")}
        if skipped:
            result["skipped"] = skipped
        if not modes:
            result["unsupported"] = "no requested preview mode is supported"
            return result
        try:
            self.open_case(c)
        except wl.Unsupported as reason:
            self.close_case()
            result["unsupported"] = str(reason)
            print(f"SKIP {c['workload']}: {reason}", flush=True)
            return result
        runs = {m: [] for m in modes}
        result["runs"] = runs
        try:
            time.sleep(self.args.warmup)
            result["apps"] = {a.id: a.info for a in self.apps}
            if "terminal" in self.sources.values():
                result["terminal"] = next(i.terminal_name for i in self.aux if isinstance(i, m3.Apps))
                result["static_windows"] = sum(1 for i in self.aux if isinstance(i, m3.Probe))
            for rep in range(self.args.reps):
                for mode in (modes if rep % 2 == 0 else modes[::-1]):
                    try:
                        self.set_preview(mode)
                    except report.PreviewTimeout as error:
                        runs[mode].append({"status": report.FAILED, "problems": [str(error)],
                                           "observed": error.observed})
                        print(f"FAIL {self.candidate} {c['workload']} {c['visibility']} {mode}: {error}", flush=True)
                        continue
                    if self.policy is not None:
                        result.setdefault("policies", {})[mode] = self.policy
                    time.sleep(self.args.warmup)
                    if mode == "scheduled":
                        self.settle_schedule()
                    s = self.sample(self.duration(mode), mode)
                    runs[mode].append(s)
                    fps = " ".join(f"{k}={v.get('app_fps')}" for k, v in list(s["sources"].items())[:4])
                    print(f"RUN {self.candidate} {c['workload']} {c['visibility']} {mode} #{rep + 1}: "
                          f"session={s['session']['cpu_pct']}% {fps} {s['status']}", flush=True)
                    for problem in s.get("problems", [])[:3]:
                        print(f"  {problem}", flush=True)
            try:
                if c.get("transition") and self.previewed:
                    result["idle_return_ms"] = [self.idle_return() for _ in range(self.args.reps)]
                if c.get("latency") and self.previewed:
                    self.latency_mode = "scheduled" if self.candidate == "scheduled" and "scheduled" in modes else "live"
                    result["latency"] = [self.latency(self.apps[0]) for _ in range(self.args.reps)]
                if self.args.screenshots and (self.args.suite == "custom" or c["workload"] in ("mixed", *CORE)) \
                        and c["visibility"] in ("visible", "minimized"):
                    self.set_preview("live")
                    shots = m31.RUN / "shots"
                    shots.mkdir(exist_ok=True)
                    time.sleep(0.8)
                    target = shots / f"{self.candidate}-{c['workload']}-{c['visibility']}.png"
                    subprocess.run(["spectacle", "-b", "-n", "-f", "-o", str(target)], capture_output=True, timeout=20)
            except report.PreviewTimeout as error:
                result["error"] = str(error)
        finally:
            if self.previewed:
                if self.candidate == "scheduled":
                    self.control("policy", "suspended")
                else:
                    self.control("suspend", 1)
            self.close_case()
        return result

    def scale(self):
        mode = self.args.scale_mode
        rows = []
        value = 1000 if mode == "swarm" else 256
        while value <= (4_000_000 if mode == "swarm" else 400_000):
            name = f"swarm-{value}" + (f"-c{self.args.complexity}" if self.args.complexity else "") \
                if mode == "swarm" else f"field-{value}"
            app = self.launch(name, vsync=False)
            place(app.pid, 40, 20)
            time.sleep(self.args.warmup)
            s = self.sample(self.args.duration)
            src = s["sources"][name]
            rows.append({"workload": name, "app": app.info, "source": src})
            print(f"SCALE {name}: {src['app_fps']} fps gpu={src['gpu_render_ms']}ms cpu={src['cpu_submit_ms']}ms {src['bound']}",
                  flush=True)
            self.close_case()
            if src["app_fps"] is not None and src["app_fps"] < (app.info.get("refresh") or 60):
                break
            value *= 4
        return rows

    def glfinish(self):
        """Compare preview cost with KWin's screencast glFinish kept and replaced by glFlush."""
        if not m31.effect("loadEffect", m31.OBSERVER)[0]:
            raise RuntimeError("glFinish observer failed to load")
        rows = []
        try:
            for name in self.args.workloads.split(","):
                for vis in self.args.visibility.split(","):
                    self.open_case(case(name, vis))
                    runs = {"glFinish": [], "glFlush": []}
                    self.set_preview("live")
                    for rep in range(self.args.reps):
                        for mode in ("glFinish", "glFlush") if rep % 2 == 0 else ("glFlush", "glFinish"):
                            m31.kwin("/BlackSwanObserver", "org.blackswan.Observer", "setFlushInstead", "b",
                                     "true" if mode == "glFlush" else "false")
                            time.sleep(self.args.warmup)
                            m31.observer("reset")
                            t0 = time.monotonic()
                            sample = self.sample(self.args.duration, "live")
                            status = m31.observe_status()
                            dt = time.monotonic() - t0
                            sample["glFinish_calls_per_s"] = round(status["glFinishCalls"] / dt, 1)
                            sample["glFinish_ms_per_s"] = round(status["glFinishMs"] / dt, 1)
                            sample["glFinish_callers"] = sorted(status["glFinishCallers"])
                            runs[mode].append(sample)
                            print(f"FINISH {name} {vis} {mode}: compositor={sample['infrastructure']['compositor']['cpu_pct']}% "
                                  f"wait={sample['glFinish_ms_per_s']}ms/s", flush=True)
                    m31.kwin("/BlackSwanObserver", "org.blackswan.Observer", "setFlushInstead", "b", "false")
                    rows.append({"workload": name, "visibility": vis, "apps": {x.id: x.info for x in self.apps}, "runs": runs})
                    self.close_case()
        finally:
            m31.effect("unloadEffect", m31.OBSERVER)
        return rows

    def inspect(self, names):
        x = y = 20
        for i, name in enumerate(names):
            if name in COMPOSITE:
                self.open_case(case(name, count=5))
                continue
            app = self.launch(name, ident=f"{name}-{i}" if names.count(name) > 1 else name)
            place(app.pid, x, y)
            print(f"{app.id}: {json.dumps(app.info)}", flush=True)
            x, y = x + 30, y + 30
        print("Inspect the windows in the nested desktop. Close the applications or press Ctrl+C to finish.", flush=True)
        try:
            while any(a.proc.poll() is None for a in self.apps):
                time.sleep(0.5)
        finally:
            self.close_case()


def inner(args):
    s = Session(args)
    result = {"candidate": args.candidate, "suite": args.suite,
              "session": "headless KWin virtual output" if args.headless else f"nested Wayland KWin output {args.output}",
              "preview_kind": "scheduled captured stream" if args.candidate == "scheduled"
              else m31.KINDS.get(args.candidate, "none")}
    try:
        s.start()
        state = monitor()
        result["display"] = {"size": state["screen"], "outputs": state["outputs"], "refresh_hz": state["refresh_hz"],
                             "scale": state["scale"]}
        result["rendering"] = {"compositor": state["compositing"]}
        if s.previewed:
            listing = s.control("list")
            result["rendering"]["shell"] = listing.get("graphics_api") or (
                "in compositor" if s.candidate.startswith("native") else None)
        result["processes"] = sorted(set(m3.proc_names()))
        if args.mode == "inspect":
            s.inspect(args.workload_list)
            return 0
        if args.mode == "scale":
            result["scale"] = s.scale()
        elif args.mode == "glfinish":
            result["cases"] = s.glfinish()
        else:
            cases = plan(args)
            result["cases"] = []
            for c in cases:
                if s.previewed and not c["previews"]:
                    continue
                if "only" in c and s.candidate not in c["only"]:
                    continue
                r = s.measure_case(c)
                result["cases"].append(r)
                (m31.RUN / "bench.json").write_text(json.dumps(result))
            if s.candidate in ("shell", "scheduled"):
                result["preview_limit_fps"] = args.preview_fps
    except Exception as error:  # the run is reported as failed with what was reached
        traceback.print_exc()
        result["error"] = f"{type(error).__name__}: {error}"
    finally:
        cleanup = []
        for step in (s.close_case, s.host.stop if s.host else None):
            if step is None:
                continue
            try:
                step()
            except (RuntimeError, OSError, subprocess.SubprocessError) as error:
                cleanup.append(f"{type(error).__name__}: {error}")
        if cleanup:
            result["cleanup_errors"] = cleanup
        if args.mode != "inspect":
            (m31.RUN / "bench.json").write_text(json.dumps(result))
    return 1 if "error" in result or "cleanup_errors" in result else 0


def plan(args):
    if args.suite != "custom":
        cases = [dict(c) for c in SUITES[args.suite]]
        if args.user_video and args.suite == "baseline":
            cases.append(case("video-user"))
        return cases
    names = args.workloads.split(",") if args.workloads else ["video-user" if args.user_video else "cube"]
    for n in names:
        if n not in COMPOSITE:
            wl.parse(n)
    previews = [p for p in args.previews.split(",") if p]
    for m in previews:
        if not known_mode(m):
            raise ValueError(f"unknown preview mode {m!r}")
    extra = {"count": args.count} if args.count != 1 else {}
    return [case(n, v, previews, latency=args.latency, **extra) for n in names for v in args.visibility.split(",")]


# ---------------------------------------------------------------- host side

def sandbox(args, candidate, argv, name, timeout):
    plugins = f"{m31.BUILT}/draw/plugins:/home/repo/build/workloads/monitor/plugins"
    cmd = [sys.executable, str(ROOT / "experiments/shared/sandbox.py"), "kwin", "--name", name,
           "--setup", "experiments/custom-shell/setup.sh", "--size", args.output, "--env", f"QT_PLUGIN_PATH={plugins}"]
    if args.headless:
        cmd.append("--headless")
    if args.mode != "inspect":
        cmd += ["--env", "BLACKSWAN_M3_TEST=1", "--timeout", str(int(timeout))]
    return [*cmd, "--", "python3", "/home/repo/benchmarks/scripts/bench.py", "--inside", "--candidate", candidate, *argv]


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("mode", choices=["deps", "build", "run", "scale", "glfinish", "inspect"])
    p.add_argument("target", nargs="*", help="suite, scale mode or workloads")
    p.add_argument("--candidates", help="comma-separated preview implementations")
    p.add_argument("--workloads", help="comma-separated workloads for the custom suite")
    p.add_argument("--visibility", default="visible", help=f"comma-separated: {', '.join(VISIBILITY)}")
    p.add_argument("--previews", default="suspended,live",
                   help="comma-separated: suspended, live, limited; scheduled only: rate-FPS, intermittent-HZ, cached, scheduled")
    p.add_argument("--count", type=int, default=1, help="number of windows in a custom case")
    p.add_argument("--latency", action="store_true", help="measure preview latency in the custom suite")
    p.add_argument("--video", type=Path, help="user-supplied video for the video-user workload")
    p.add_argument("--mpv-context", help="mpv --gpu-context, for example wayland or waylandvk")
    p.add_argument("--size", default="800x450", help="workload window size")
    p.add_argument("--output", default="1280x720", help="nested output size")
    p.add_argument("--fps", type=float, default=0, help="GL workload frame limit (0: display refresh)")
    p.add_argument("--uncapped", action="store_true", help="render GL workloads without waiting for the display")
    p.add_argument("--no-instancing", action="store_true")
    p.add_argument("--complexity", type=int, default=0, help="shader complexity used by scale swarm")
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--preview-fps", type=int, default=10, help="limit for the limited preview state")
    p.add_argument("--warmup", type=float, default=2.0)
    p.add_argument("--duration", type=float, default=5.0)
    p.add_argument("--reps", type=int, default=3)
    p.add_argument("--software", action="store_true", help="force software rendering and decoding")
    p.add_argument("--headless", action="store_true")
    p.add_argument("--screenshots", action="store_true")
    p.add_argument("--results", type=Path, help="directory for the combined results")
    p.add_argument("--name", help="file name of the combined results, without .json")
    p.add_argument("--no-build", action="store_true")
    p.add_argument("--inside", action="store_true", help=argparse.SUPPRESS)
    p.add_argument("--candidate", help=argparse.SUPPRESS)
    p.add_argument("--user-video", help=argparse.SUPPRESS)
    argv = sys.argv[1:]
    a = p.parse_args(argv)

    if a.mode == "deps":
        print(json.dumps(dependencies(), indent=2))
        return 0
    if a.mode == "build":
        build()
        return 0
    a.suite = a.target[0] if a.mode == "run" and a.target else None
    a.scale_mode = a.target[0] if a.mode == "scale" and a.target else "swarm"
    a.workload_list = a.target or ["video-user" if a.video or a.user_video else "cube"]
    if a.mode == "run" and a.suite not in (*SUITES, "custom"):
        p.error(f"suite must be one of {', '.join([*SUITES, 'custom'])}")
    if a.mode == "scale" and a.scale_mode not in ("swarm", "field"):
        p.error("scale takes swarm or field")
    if a.mode == "glfinish" and not a.workloads:
        p.error("glfinish needs --workloads")
    if a.mode == "inspect":
        for n in a.workload_list:
            if n not in COMPOSITE:
                wl.parse(n)
    for v in a.visibility.split(","):
        if v not in VISIBILITY:
            p.error(f"unknown visibility {v}")
    if a.inside:
        return inner(a)

    m32 = a.suite in ("capture-modes", "scheduling", "scheduled-workloads")
    default = {"run": "none" if a.suite == "uncapped" else "none,shell,scheduled" if m32 else ",".join(CANDIDATES),
               "scale": "none", "glfinish": "shell", "inspect": "shell"}
    candidates = (a.candidates or default[a.mode]).split(",")
    if any(c not in ALL_CANDIDATES for c in candidates):
        p.error(f"candidates are {', '.join(ALL_CANDIDATES)}")
    if a.mode != "run" and len(candidates) != 1:
        p.error(f"{a.mode} uses one candidate")
    label = a.name or f"{a.suite or a.mode}{'-software' if a.software else ''}{'-headless' if a.headless else ''}"
    out = result_files.reserve_or_exit(a.results, label + ".json") if a.results else None
    env = provenance.environment(ROOT)

    with exclusive(f"bench {' '.join(argv)}"):
        if not a.no_build:
            build(candidates, a.mode)
        inner_argv = list(argv)
        if a.video:
            src = a.video.resolve()
            if not src.is_file():
                p.error(f"{src} is not a file")
            stage = MEDIA / "user"
            shutil.rmtree(stage, ignore_errors=True)
            stage.mkdir(parents=True)
            atexit.register(shutil.rmtree, stage, ignore_errors=True)
            dst = stage / ("user" + src.suffix)
            try:
                os.link(src, dst)
            except OSError:
                shutil.copy2(src, dst)
            inner_argv += ["--user-video", str(dst.relative_to(ROOT))]
        cases = plan(a) if a.mode == "run" else []
        wanted = set()
        for n in [c["workload"] for c in cases] + (a.workload_list if a.mode == "inspect" else []) + \
                (a.workloads.split(",") if a.mode == "glfinish" else []):
            if n == "mixed":
                wanted.add("h264-1080p60")
            elif n.startswith("video-") and n != "video-user":
                wanted.add(n[6:])
        missing = sorted(w for w in wanted if not (MEDIA / f"{w}.mkv").exists())
        if missing and shutil.which("ffmpeg"):
            subprocess.run([str(HERE / "make-media.sh"), str(MEDIA), *missing], check=False)

        stamp = time.strftime("%Y%m%d-%H%M%S")
        results, code, written = {}, 0, False
        per = (a.duration + a.warmup + 2.5) * a.reps
        for cand in candidates:
            name = f"bench-{cand}-{a.suite or a.mode}-{stamp}"
            timeout = 300 + sum(per * (1 if cand == "none" else len(c["previews"])) + 30 + 3 * c.get("count", 1)
                                + (8 * a.reps if c.get("latency") or c.get("transition") else 0)
                                + 15 * a.reps * sum(m.startswith("intermittent") or m == "scheduled" for m in c["previews"])
                                for c in cases)
            if a.mode == "scale":
                timeout = 900
            if a.mode == "glfinish":
                timeout = 300 + 2 * per * len(a.workloads.split(",")) * len(a.visibility.split(","))
            cmd = sandbox(a, cand, inner_argv, name, timeout)
            if a.mode == "inspect":
                return m3.run_sandbox(cmd)
            with measure.Gpu(name) as gpu:
                rc = m3.run_sandbox(cmd)
            code = code or rc
            f = ROOT / ".sandbox" / name / "bench.json"
            if not f.exists():
                results[cand] = {"candidate": cand, "status": report.FAILED, "error": f"session ended with {rc}"}
                code = code or 1
                continue
            results[cand] = report.finalise(json.loads(f.read_text()), gpu)
            if results[cand]["status"] != report.OK:
                code = code or 1
            f.write_text(json.dumps(results[cand], indent=1))
            if out:
                for shot in (f.parent / "shots").glob("*.png") if (f.parent / "shots").exists() else []:
                    shots = result_files.shots_for(out)
                    shots.mkdir(parents=True, exist_ok=True)
                    subprocess.run(["ffmpeg", "-loglevel", "error", "-n", "-i", str(shot), "-q:v", "4",
                                    str(shots / (shot.stem + ".jpg"))], check=False)
            if out:
                text = report.dump(combined(a, results, env, cases))
                if not written:
                    written = True
                    result_files.write_new(out, text)
                else:
                    out.write_text(text)  # this run created the file
            print(f"DONE {cand}: .sandbox/{name}/bench.json", flush=True)
        return code


def combined(a, results, env, cases):
    return {
        "schema": report.SCHEMA,
        "tool": "benchmarks/scripts/bench.py",
        "environment": {
            "session": "headless" if a.headless else "nested",
            "note": "Measured inside an isolated KWin session. The figures are relative comparisons and are "
                    "not native hardware performance.",
            **env,
        },
        "workloads": cases,
        "method": {
            "output": a.output, "window": a.size, "warmup_s": a.warmup, "duration_s": a.duration,
            "repetitions": a.reps, "seed": a.seed, "preview_limit_fps": a.preview_fps,
            "mpv_context": a.mpv_context or "default", "software": a.software,
            "gl_fps_limit": a.fps or ("uncapped" if a.uncapped else "display refresh"),
            "cpu_unit": "percent of one logical CPU core",
            "groups": {
                "sources": "each workload process and its children, counted once per process group",
                "windows": "per-window measurements keyed by KWin window ID, referring to their source",
                "infrastructure.compositor": "KWin, including capture production and the native preview probes",
                "infrastructure.shell": "the standalone shell process",
                "infrastructure.capture": "the session PipeWire and WirePlumber",
                "background": "cover and static windows",
                "session": "all processes in the sandbox except the benchmark driver",
            },
        },
        "metrics": report.METRICS,
        "dependencies": dependencies(),
        "candidates": results,
        "against_none": report.compare(results),
    }


if __name__ == "__main__":
    sys.exit(main())
