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
video-user (with --video FILE) and mixed.
Candidates: none (no preview infrastructure), shell (PipeWire), native-qml, native-draw.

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
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT / "experiments/shared"), str(ROOT / "experiments/kwin-native")]

import workloads as wl  # noqa: E402
from benchlock import exclusive  # noqa: E402
import m31  # noqa: E402

m3 = m31.m3
CANDIDATES = ("none", "shell", "native-qml", "native-draw")
VISIBILITY = ("visible", "obscured", "minimized", "workspace", "fullscreen")
MEDIA = ROOT / "build/media"
INFRA = ("compositor", "shell", "capture")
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


SUITES = {
    "baseline": BASELINE,
    "conditions": CONDITIONS,
    "mixed": MIXED,
    "representative": representative(),
    # Uncapped rendering shows what limits each GL workload.
    "uncapped": [case(w, previews=(), vsync=False) for w in GL] +
                [case("swarm-20000", previews=(), vsync=False, instancing=False)],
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


def build():
    out = ROOT / "build/workloads"
    for src, dst in (("benchmarks/workloads", out), ("benchmarks/workloads/monitor", out / "monitor")):
        subprocess.check_call(["cmake", "-S", str(ROOT / src), "-B", str(dst), "-DCMAKE_BUILD_TYPE=Release"],
                              stdout=subprocess.DEVNULL)
        subprocess.check_call(["cmake", "--build", str(dst), "--parallel"], stdout=subprocess.DEVNULL)
    m31.build()


# ---------------------------------------------------------------- in session

def monitor():
    return json.loads(m31.kwin("/BlackSwanMonitor", "org.blackswan.Monitor", "windows")[0])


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


def processes():
    tick = os.sysconf("SC_CLK_TCK")
    out = {}
    for pid in os.listdir("/proc"):
        if not pid.isdigit():
            continue
        try:
            stat = Path(f"/proc/{pid}/stat").read_text()
        except OSError:
            continue
        f = stat[stat.rindex(")") + 2:].split()
        out[int(pid)] = (stat[stat.index("(") + 1:stat.rindex(")")], int(f[1]),
                         (int(f[11]) + int(f[12])) / tick, (int(f[13]) + int(f[14])) / tick)
    return out


def pss(pid):
    try:
        for line in Path(f"/proc/{pid}/smaps_rollup").read_text().splitlines():
            if line.startswith("Pss:"):
                return int(line.split()[1]) / 1024
    except OSError:
        pass
    return 0.0


def group_of(pid, comm):
    if comm == "kwin_wayland":
        return "compositor"
    if comm == "blackswan-shell":
        return "shell"
    if comm in ("pipewire", "wireplumber", "pipewire-pulse"):
        return "capture"
    return "other"


class Session:
    def __init__(self, args):
        self.args = args
        self.candidate = args.candidate
        self.previewed = self.candidate != "none"
        self.control = m3.Control() if self.previewed else None
        self.host = m31.NativeHost(self.candidate) if self.previewed else None
        self.apps, self.aux, self.sources = [], [], {}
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
        self.wait_window(app.pid)
        return app

    def wait_window(self, pid, timeout=15):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            w = self.window(pid)
            if w:
                return w
            time.sleep(0.1)
        raise RuntimeError(f"process {pid} never showed a window")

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
            self.wait_window(proc.pid)
            place(proc.pid, 10, 250, 420, 300)
            for i in range(4):
                place(self.static(i), 460 + i * 200, 260 + (i % 2) * 40, 190, 150)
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

    def check_visibility(self, pid, vis):
        state = monitor()
        w = self.window(pid, state)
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
        if monitor()["workspace"] != 0:
            m3.desktop_index(None, "shell", 0)
        deadline = time.monotonic() + 8
        while monitor()["windows"] and time.monotonic() < deadline:
            time.sleep(0.2)
        time.sleep(0.5)

    # -- previews

    def set_preview(self, mode):
        if not self.previewed:
            return
        if self.candidate == "shell":
            self.control("maxfps", self.args.preview_fps if mode == "limited" else 0)
        self.control("suspend", 1 if mode == "suspended" else 0)
        if mode != "suspended":
            deadline = time.monotonic() + 10
            while time.monotonic() < deadline:
                ready = {w["pid"] for w in self.control.windows() if w["preview"]["ready"]}
                if set(self.sources) <= ready:
                    break
                time.sleep(0.2)

    def previews(self):
        if not self.previewed:
            return {}
        return {w["pid"]: (w["preview"].get("updates", 0), w["preview"]["ready"]) for w in self.control.windows()}

    # -- measurement

    def sample(self, seconds):
        mon0 = monitor()
        pv0 = self.previews()
        for app in self.apps:
            app.begin()
        start = time.time()
        p0, t0 = processes(), time.monotonic()
        time.sleep(seconds)
        p1, t1 = processes(), time.monotonic()
        stop = time.time()
        pv1 = self.previews()
        mon1 = monitor()
        for app in self.apps:
            app.halt()
        dt = t1 - t0

        me = os.getpid()
        aux = set()
        for item in self.aux:
            for proc in getattr(item, "procs", None) or [item.proc]:
                if proc.pid not in self.sources:
                    aux.add(proc.pid)

        def owner(pid):
            seen = pid
            while seen in p1 and seen != me and seen > 1:
                if seen in self.sources:
                    return self.sources[seen]
                if seen in aux:
                    return "background"
                seen = p1[seen][1]
            return group_of(pid, p1[pid][0])

        groups, owners, others = {}, {}, {}
        for pid, (comm, _, cpu, reaped) in p1.items():
            if pid == me or pid not in p0:
                continue
            g = owner(pid)
            owners[pid] = g
            used = (cpu - p0[pid][2]) + max(0.0, reaped - p0[pid][3])
            acc = groups.setdefault(g, {"cpu_pct": 0.0, "pss_mib": 0.0})
            acc["cpu_pct"] += used / dt * 100
            mem = pss(pid)
            acc["pss_mib"] += mem
            if g == "other" and mem > 20:
                others[comm] = round(mem, 1)
        for g in groups.values():
            for k in g:
                g[k] = round(g[k], 1)

        damage0 = {w["id"]: w["damage"] for w in mon0["windows"]}
        mdt = mon1["clock"] - mon0["clock"]
        sources = {}
        by_pid = {a.pid: a for a in self.apps}
        for pid, name in self.sources.items():
            res = dict(groups.get(name, {"cpu_pct": 0.0, "pss_mib": 0.0}))
            wins = [w for w in mon1["windows"] if w["pid"] == pid]
            res["presented_fps"] = round(sum(w["damage"] - damage0.get(w["id"], w["damage"]) for w in wins) / mdt, 1)
            if wins:
                res["window"] = {k: wins[0][k] for k in ("geometry", "minimized", "fullscreen", "workspace", "offscreen")}
            if self.previewed:
                u1 = pv1.get(pid, (0, False))
                res["preview_updates_per_s"] = round((u1[0] - pv0.get(pid, (0, False))[0]) / dt, 1)
                res["preview_ready"] = u1[1]
            if pid in by_pid:
                res.update(by_pid[pid].end(res["cpu_pct"]))
            sources[name] = res

        infra = {k: groups.get(k, {"cpu_pct": 0.0, "pss_mib": 0.0}) for k in INFRA}
        out = {
            "sources": sources,
            "infrastructure": infra,
            "background": groups.get("background", {"cpu_pct": 0.0, "pss_mib": 0.0}),
            "other": dict(groups.get("other", {"cpu_pct": 0.0, "pss_mib": 0.0}), **({"large": others} if others else {})),
            "session": {k: round(sum(g[k] for g in groups.values()), 1) for k in ("cpu_pct", "pss_mib")},
            "seconds": round(dt, 2),
            "_span": [start, stop],
            "_owners": owners,
        }
        if self.previewed:
            out["previews"] = {"ready": sum(1 for _, r in pv1.values() if r), "listed": len(pv1),
                               "updates_per_s": round(sum(u - pv0.get(p, (u, r))[0] for p, (u, r) in pv1.items()) / dt, 1)}
        return out

    def latency(self, app, seconds=3.0):
        if app.kind == "video" and not app.media.with_name(app.media.stem + "-latency.mkv").exists():
            return {"unsupported": "latency needs the companion clip generated with synthetic media"}
        self.set_preview("live")
        w = next((w for w in self.control.windows() if w["pid"] == app.pid), None)
        if w is None:
            return {"unsupported": "preview not found"}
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
        return {"reference": app.latency_reference, "pulses": max(0, len(marks) - 1), "observed": len(delays),
                "median_ms": round(statistics.median(delays), 1) if delays else None,
                "max_ms": round(max(delays), 1) if delays else None}

    def measure_case(self, c):
        modes = ["none"]
        skipped = []
        if self.previewed:
            modes = []
            for m in c["previews"]:
                if m == "limited" and self.candidate != "shell":
                    skipped.append("limited: this preview implementation has no frame-rate limit")
                    continue
                modes.append(m)
        result = {k: v for k, v in c.items() if k not in ("previews", "latency", "only")}
        if skipped:
            result["skipped"] = skipped
        try:
            self.open_case(c)
        except wl.Unsupported as reason:
            self.close_case()
            result["unsupported"] = str(reason)
            print(f"SKIP {c['workload']}: {reason}", flush=True)
            return result
        try:
            time.sleep(self.args.warmup)
            result["apps"] = {a.id: a.info for a in self.apps}
            if "terminal" in self.sources.values():
                result["terminal"] = next(i.terminal_name for i in self.aux if isinstance(i, m3.Apps))
                result["static_windows"] = sum(1 for i in self.aux if isinstance(i, m3.Probe))
            runs = {m: [] for m in modes}
            for rep in range(self.args.reps):
                for mode in (modes if rep % 2 == 0 else modes[::-1]):
                    self.set_preview(mode)
                    time.sleep(self.args.warmup)
                    s = self.sample(self.args.duration)
                    runs[mode].append(s)
                    fps = " ".join(f"{k}={v.get('fps', v['presented_fps'])}" for k, v in s["sources"].items())
                    print(f"RUN {self.candidate} {c['workload']} {c['visibility']} {mode} #{rep + 1}: "
                          f"session={s['session']['cpu_pct']}% {fps}", flush=True)
            result["runs"] = runs
            if c.get("latency") and self.previewed:
                result["latency"] = [self.latency(self.apps[0]) for _ in range(self.args.reps)]
            if self.args.screenshots and (self.args.suite == "custom" or c["workload"] in ("mixed", *CORE)) \
                    and c["visibility"] in ("visible", "minimized"):
                self.set_preview("live")
                shots = m31.RUN / "shots"
                shots.mkdir(exist_ok=True)
                time.sleep(0.8)
                target = shots / f"{self.candidate}-{c['workload']}-{c['visibility']}.png"
                subprocess.run(["spectacle", "-b", "-n", "-f", "-o", str(target)], capture_output=True, timeout=20)
        finally:
            if self.previewed:
                self.set_preview("suspended")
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
            print(f"SCALE {name}: {src['fps']} fps gpu={src['gpu_render_ms']}ms cpu={src['cpu_submit_ms']}ms {src['bound']}",
                  flush=True)
            self.close_case()
            if src["fps"] is not None and src["fps"] < (app.info.get("refresh") or 60):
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
                            sample = self.sample(self.args.duration)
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
            if name == "mixed":
                self.open_case(case("mixed"))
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
              "preview_kind": m31.KINDS.get(args.candidate, "none")}
    try:
        s.start()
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
            if s.candidate == "shell":
                result["preview_limit_fps"] = args.preview_fps
    except Exception as error:
        import traceback
        traceback.print_exc()
        result["error"] = f"{type(error).__name__}: {error}"
    finally:
        if args.mode != "inspect":
            (m31.RUN / "bench.json").write_text(json.dumps(result))
        try:
            s.close_case()
        except Exception:
            pass
        if s.host:
            try:
                s.host.stop()
            except Exception:
                pass
    return 1 if "error" in result else 0


def plan(args):
    if args.suite != "custom":
        cases = [dict(c) for c in SUITES[args.suite]]
        if args.user_video and args.suite == "baseline":
            cases.append(case("video-user"))
        return cases
    names = args.workloads.split(",") if args.workloads else ["video-user" if args.user_video else "cube"]
    for n in names:
        if n != "mixed":
            wl.parse(n)
    previews = [p for p in args.previews.split(",") if p]
    return [case(n, v, previews, latency=args.latency) for n in names for v in args.visibility.split(",")]


# ---------------------------------------------------------------- host side

class Gpu:
    """Per-process NVIDIA utilisation for one sandbox, keyed by the sandbox's PIDs."""

    def __init__(self, name):
        self.scope = f"blackswan-{name}.scope"
        self.samples = []
        self.done = threading.Event()
        self.thread = threading.Thread(target=self.run, daemon=True) if shutil.which("nvidia-smi") else None

    def inner_pid(self, pid):
        try:
            if not Path(f"/proc/{pid}/cgroup").read_text().strip().endswith(self.scope):
                return None
            for line in Path(f"/proc/{pid}/status").read_text().splitlines():
                if line.startswith("NSpid:"):
                    return int(line.split()[-1])
        except OSError:
            return None

    def run(self):
        ids = {}
        while not self.done.is_set():
            out = subprocess.run(["nvidia-smi", "pmon", "-c", "1", "-s", "um"], capture_output=True, text=True).stdout
            header, rows = None, {}
            for line in out.splitlines():
                cols = line.lstrip("#").split()
                if line.startswith("#"):
                    header = header or cols
                    continue
                if not header or len(cols) < len(header):
                    continue
                row = dict(zip(header, cols))
                pid = row.get("pid", "")
                if not pid.isdigit():
                    continue
                if (pid, row["command"]) not in ids:
                    ids[(pid, row["command"])] = self.inner_pid(pid)
                inner_id = ids[(pid, row["command"])]
                if inner_id is None:
                    continue
                rows[inner_id] = {k: float(row[k]) if row.get(k, "").isdigit() else 0.0 for k in ("sm", "dec", "fb")}
            if rows:
                self.samples.append((time.time(), rows))
            self.done.wait(0.2)

    def __enter__(self):
        if self.thread:
            self.thread.start()
        return self

    def __exit__(self, *exc):
        self.done.set()
        if self.thread:
            self.thread.join(5)

    def attach(self, s):
        start, end = s.pop("_span")
        owners = {int(k): v for k, v in s.pop("_owners").items()}
        rows = [r for t, r in self.samples if start <= t <= end + 0.5]
        if not rows:
            s["session"]["gpu"] = None
            return
        totals = {}
        for r in rows:
            for pid, v in r.items():
                g = owners.get(pid, "other")
                for key in (g, "session"):
                    acc = totals.setdefault(key, {"sm_pct": 0.0, "dec_pct": 0.0, "mem_mib": 0.0})
                    acc["sm_pct"] += v["sm"] / len(rows)
                    acc["dec_pct"] += v["dec"] / len(rows)
                    acc["mem_mib"] += v["fb"] / len(rows)
        totals = {g: {k: round(x, 1) for k, x in v.items()} for g, v in totals.items()}
        s["session"]["gpu"] = totals.get("session")
        for table in (s["sources"], s["infrastructure"]):
            for k, v in table.items():
                v["gpu"] = totals.get(k)


def spread(values):
    values = [v for v in values if v is not None]
    if not values:
        return None
    return {"median": round(statistics.median(values), 2), "min": round(min(values), 2), "max": round(max(values), 2),
            "stdev": round(statistics.stdev(values), 2) if len(values) > 1 else 0.0}


def flatten(s):
    flat = {"session.cpu_pct": s["session"]["cpu_pct"], "session.pss_mib": s["session"]["pss_mib"]}

    def res(prefix, r):
        flat[f"{prefix}.cpu_pct"] = r["cpu_pct"]
        flat[f"{prefix}.pss_mib"] = r["pss_mib"]
        for k, v in (r.get("gpu") or {}).items():
            flat[f"{prefix}.gpu.{k}"] = v

    for k, v in (s["session"].get("gpu") or {}).items():
        flat[f"session.gpu.{k}"] = v
    for k, r in s["infrastructure"].items():
        res(k, r)
    flat["infrastructure.cpu_pct"] = round(sum(r["cpu_pct"] for r in s["infrastructure"].values()), 1)
    res("background", s["background"])
    if "glFinish_ms_per_s" in s:
        flat["glFinish_ms_per_s"] = s["glFinish_ms_per_s"]
        flat["glFinish_calls_per_s"] = s["glFinish_calls_per_s"]
    if "previews" in s:
        flat["previews.updates_per_s"] = s["previews"]["updates_per_s"]
    for name, r in s["sources"].items():
        p = f"source.{name}"
        res(p, r)
        for k in ("fps", "presented_fps", "preview_updates_per_s", "gpu_render_ms", "cpu_submit_ms",
                  "decoder_fps", "output_fps", "dropped_frames"):
            if k in r:
                flat[f"{p}.{k}"] = r[k]
        ft = r.get("frame_time") or {}
        for k in ("p50_ms", "p99_ms", "low_1pct_fps"):
            if k in ft:
                flat[f"{p}.{k}"] = ft[k]
        if r.get("avsync_ms"):
            flat[f"{p}.avsync_ms"] = r["avsync_ms"]["mean"]
    return flat


def summarise(samples):
    flats = [flatten(s) for s in samples]
    keys = sorted({k for f in flats for k in f})
    out = {k: spread([f.get(k) for f in flats]) for k in keys}
    bounds = {}
    for s in samples:
        for name, r in s["sources"].items():
            if "bound" in r:
                bounds.setdefault(name, []).append(r["bound"])
    for name, b in bounds.items():
        out[f"source.{name}.bound"] = statistics.mode(b)
    return out


def delta(a, b):
    fa, fb = [flatten(s) for s in a], [flatten(s) for s in b]
    keys = [k for k in fa[0] if k in fb[0] and "preview" not in k]
    return {k: spread([x[k] - y[k] for x, y in zip(fa, fb) if x.get(k) is not None and y.get(k) is not None]) for k in keys}


def finalise(result, gpu):
    cases, software = [], []
    for c in result.get("cases", []):
        if "runs" in c:
            for samples in c["runs"].values():
                for s in samples:
                    gpu.attach(s)
            c["summary"] = {m: summarise(v) for m, v in c["runs"].items()}
            if "suspended" in c["runs"]:
                for m in ("live", "limited"):
                    if m in c["runs"]:
                        c[f"{m}_minus_suspended"] = delta(c["runs"][m], c["runs"]["suspended"])
            if c.get("latency"):
                c["latency_summary"] = spread([x.get("median_ms") for x in c["latency"]])
        soft = any(a.get("acceleration") == "software" or
                   (a.get("hardware_decoding") is False) for a in c.get("apps", {}).values())
        (software if soft else cases).append(c)
    if "cases" in result:
        result["cases"] = [c for c in cases if "unsupported" not in c]
        result["unsupported"] = [c for c in cases if "unsupported" in c]
        result["software_rendering"] = software
    return result


def sandbox(args, candidate, argv, name, timeout):
    plugins = f"{m31.BUILT}/draw/plugins:/home/repo/build/workloads/monitor/plugins"
    cmd = [sys.executable, str(ROOT / "experiments/shared/sandbox.py"), "kwin", "--name", name,
           "--setup", "experiments/custom-shell/setup.sh", "--size", args.output, "--env", f"QT_PLUGIN_PATH={plugins}"]
    if args.headless:
        cmd.append("--headless")
    if args.mode != "inspect":
        cmd += ["--env", "BLACKSWAN_M3_TEST=1", "--timeout", str(int(timeout))]
    return [*cmd, "--", "python3", "/home/repo/benchmarks/scripts/bench.py", "--inside", "--candidate", candidate, *argv]


def compare(results):
    """Deltas of live previews on each candidate against the unpreviewed session."""
    base = {(c["workload"], c["visibility"]): c for c in results.get("none", {}).get("cases", [])}
    out = []
    for cand, r in results.items():
        if cand == "none":
            continue
        for c in r.get("cases", []):
            b = base.get((c["workload"], c["visibility"]))
            if not b:
                continue
            row = {"candidate": cand, "workload": c["workload"], "visibility": c["visibility"]}
            for m in c["runs"]:
                d = {}
                for k, v in c["summary"][m].items():
                    ref = b["summary"]["none"].get(k)
                    if isinstance(v, dict) and isinstance(ref, dict):
                        d[k] = round(v["median"] - ref["median"], 2)
                row[f"{m}_minus_none"] = d
            out.append(row)
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("mode", choices=["deps", "build", "run", "scale", "glfinish", "inspect"])
    p.add_argument("target", nargs="*", help="suite, scale mode or workloads")
    p.add_argument("--candidates", help="comma-separated preview implementations")
    p.add_argument("--workloads", help="comma-separated workloads for the custom suite")
    p.add_argument("--visibility", default="visible", help=f"comma-separated: {', '.join(VISIBILITY)}")
    p.add_argument("--previews", default="suspended,live", help="comma-separated: suspended, live, limited")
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
            if n != "mixed":
                wl.parse(n)
    for v in a.visibility.split(","):
        if v not in VISIBILITY:
            p.error(f"unknown visibility {v}")
    if a.inside:
        return inner(a)

    default = {"run": "none" if a.suite == "uncapped" else ",".join(CANDIDATES), "scale": "none", "glfinish": "shell", "inspect": "shell"}
    candidates = (a.candidates or default[a.mode]).split(",")
    if any(c not in CANDIDATES for c in candidates):
        p.error(f"candidates are {', '.join(CANDIDATES)}")
    if a.mode != "run" and len(candidates) != 1:
        p.error(f"{a.mode} uses one candidate")
    if a.results and a.results.resolve() in (ROOT / "experiments/m3-results", ROOT / "experiments/m3.1-results"):
        p.error("the baseline result directories are read-only; choose another directory")

    with exclusive(f"bench {' '.join(argv)}"):
        if not a.no_build:
            build()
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
        results, code = {}, 0
        per = (a.duration + a.warmup + 2.5) * a.reps
        for cand in candidates:
            name = f"bench-{cand}-{a.suite or a.mode}-{stamp}"
            nmodes = 1 if cand == "none" else 3
            timeout = 300 + sum(per * nmodes + 30 + (8 * a.reps if c.get("latency") else 0) for c in cases)
            if a.mode == "scale":
                timeout = 900
            if a.mode == "glfinish":
                timeout = 300 + 2 * per * len(a.workloads.split(",")) * len(a.visibility.split(","))
            cmd = sandbox(a, cand, inner_argv, name, timeout)
            if a.mode == "inspect":
                return m3.run_sandbox(cmd)
            with Gpu(name) as gpu:
                rc = m3.run_sandbox(cmd)
            code = code or rc
            f = ROOT / ".sandbox" / name / "bench.json"
            if not f.exists():
                results[cand] = {"candidate": cand, "error": f"session ended with {rc}"}
                continue
            results[cand] = finalise(json.loads(f.read_text()), gpu)
            f.write_text(json.dumps(results[cand], indent=1))
            if a.results:
                a.results.mkdir(parents=True, exist_ok=True)
                for shot in (f.parent / "shots").glob("*.png") if (f.parent / "shots").exists() else []:
                    (a.results / "screenshots").mkdir(exist_ok=True)
                    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(shot), "-q:v", "4",
                                    str(a.results / "screenshots" / (shot.stem + ".jpg"))], check=False)
            report = combined(a, results)
            label = f"{a.suite or a.mode}{'-software' if a.software else ''}{'-headless' if a.headless else ''}.json"
            if a.results:
                (a.results / label).write_text(dump(report))
            print(f"DONE {cand}: .sandbox/{name}/bench.json", flush=True)
        return code


def dump(value, depth=0):
    """JSON with one line per leaf object, keeping large result files readable and compact."""
    flat = json.dumps(value, separators=(",", ":"))
    if len(flat) <= 160 or not isinstance(value, (dict, list)) or not value:
        return flat + ("\n" if depth == 0 else "")
    pad = " " * (depth + 1)
    if isinstance(value, dict):
        items = [f"{pad}{json.dumps(k)}:{dump(v, depth + 1)}" for k, v in value.items()]
        body = "{\n" + ",\n".join(items) + "\n" + " " * depth + "}"
    else:
        items = [pad + dump(v, depth + 1) for v in value]
        body = "[\n" + ",\n".join(items) + "\n" + " " * depth + "]"
    return body + ("\n" if depth == 0 else "")


def combined(a, results):
    return {
        "tool": "benchmarks/scripts/bench.py",
        "environment": {
            "session": "headless" if a.headless else "nested",
            "note": "Measured inside an isolated KWin session. The figures are relative comparisons and are "
                    "not native hardware performance.",
            "host": os.uname().release,
        },
        "method": {
            "output": a.output, "window": a.size, "warmup_s": a.warmup, "duration_s": a.duration,
            "repetitions": a.reps, "seed": a.seed, "gl_fps_limit": a.fps or ("uncapped" if a.uncapped else "display refresh"),
            "cpu_unit": "percent of one logical CPU core",
            "groups": {
                "sources": "each workload process and its children",
                "infrastructure.compositor": "KWin, including capture production and the native preview probes",
                "infrastructure.shell": "the standalone shell process",
                "infrastructure.capture": "the session PipeWire and WirePlumber",
                "background": "cover and static windows",
                "session": "all processes in the sandbox except the benchmark driver",
            },
            "presented_fps": "window content updates received by KWin per second",
            "low_1pct_fps": "reciprocal of the mean of the slowest 1% of frame times",
            "gpu": "nvidia-smi pmon averages for the processes of this session",
            "decoder_fps": "playback timeline advance multiplied by the stream frame rate, minus decoder drops",
            "avsync": "mpv avsync against the null audio output; the sandbox has no audio device",
        },
        "dependencies": dependencies(),
        "candidates": results,
        "against_none": compare(results),
    }


if __name__ == "__main__":
    sys.exit(main())
