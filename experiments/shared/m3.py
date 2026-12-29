#!/usr/bin/env python3
"""Build, run and test the M3 live window preview experiments.

  m3.py build
  m3.py run CANDIDATE              interactive session with a few windows
  m3.py test CANDIDATE             automated capability checks
  m3.py perf CANDIDATE             preliminary resource measurements

CANDIDATE is one of enlightenment, enlightenment-x11, plasma, shell.
"""

import argparse
import json
import os
import shutil
import signal
import statistics
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from m3_control import Control  # noqa: E402
from m3_hosts import CANDIDATES, REPO, RUN, Host, has_name, kwin_script, spawn, start_service  # noqa: E402
from scenario import Probe, kwin, kwin_property  # noqa: E402
import results as result_files  # noqa: E402

SOURCE = HERE.parent.parent
INNER = Path("/home/repo/experiments/shared/m3.py")
LIVE_KIND = {
    "enlightenment": "live compositor texture",
    "enlightenment-x11": "live compositor texture",
    "plasma": "live captured stream",
    "shell": "live captured stream",
}


def build(candidate=None):
    if candidate is None or candidate.startswith("enlightenment"):
        subprocess.check_call([str(SOURCE / "experiments/enlightenment/build.sh")])
    if candidate is None or candidate in ("plasma", "shell"):
        subprocess.check_call([str(SOURCE / "experiments/kwin/build.sh")])


def desktop_index(control, candidate, index):
    if candidate.startswith("enlightenment"):
        for _ in range(5):
            control("workspace", index)
            time.sleep(0.6)
            if control("list")["workspace"] == index:
                break
    else:
        path, iface = "/VirtualDesktopManager", "org.kde.KWin.VirtualDesktopManager"
        if kwin_property(path, iface, "count") <= index:
            kwin(path, iface, "createDesktop", "us", str(index), f"BlackSwan {index + 1}")
            time.sleep(0.5)
        target = kwin_property(path, iface, "desktops")[index][1]
        subprocess.check_call(["busctl", "--user", "set-property", "org.kde.KWin", path, iface, "current", "s", target])
    time.sleep(0.8)


def place(control, candidate, window, x, y, w, h):
    if candidate.startswith("enlightenment"):
        control.act("place", window, x, y, w, h)
    else:
        kwin_script(f"""
for (const win of workspace.windowList()) {{
    if (String(win.internalId) === "{window['id']}") {{
        win.setMaximize(false, false);
        win.frameGeometry = {{x: {x}, y: {y}, width: {w}, height: {h}}};
        workspace.raiseWindow(win);
    }}
}}""")
    time.sleep(0.5)


class Apps:
    """Non-probe applications started during a session."""

    def __init__(self):
        self.procs = []

    def launch(self, name, cmd, env=None):
        proc = spawn(name, cmd, env or dict(os.environ))
        self.procs.append(proc)
        return proc

    def terminal(self, title="BlackSwanTerminal"):
        script = "i=0; while true; do i=$((i+1)); printf '\\033[4%dm%06d Black Swan terminal output %s\\033[0m\\n' $((i%7+1)) $i '############################'; sleep 0.05; done"
        script = f"printf '\\033]2;{title}\\007'; " + script
        konsole = ["konsole", "--separate", "--hide-menubar", "-e", "sh", "-c", script]
        alacritty = ["alacritty", "--title", title, "-e", "sh", "-c", script]
        kgx = ["kgx", "--", "sh", "-c", script]
        cmd = next((c for c in (konsole, alacritty, kgx) if shutil.which(c[0])), None)
        if cmd is None:
            return None
        self.terminal_name = cmd[0]
        env = dict(os.environ)
        if "WAYLAND_DISPLAY" in env and env.get("XDG_SESSION_TYPE") == "wayland":
            env.setdefault("QT_QPA_PLATFORM", "wayland")
        if cmd[0] == "kgx":
            # kgx is single-instance per session bus.
            bus = subprocess.Popen(["dbus-daemon", "--session", "--nofork", "--print-address"],
                                   stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
            self.procs.append(bus)
            env["DBUS_SESSION_BUS_ADDRESS"] = bus.stdout.readline().strip()
        return self.launch(title, cmd, env)

    def video(self):
        clip = Path(os.environ["XDG_RUNTIME_DIR"]) / "m3-clip.mkv"
        if not clip.exists():
            subprocess.check_call(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i",
                                   "testsrc2=size=640x360:rate=30:duration=10", "-c:v", "mpeg4", "-q:v", "4", "-y", str(clip)])
        runner = next(r for r in ("qml6", "/usr/lib/qt6/bin/qml", "/usr/lib/qt-6/bin/qml", "/usr/libexec/qt6/qml", "qml")
                      if shutil.which(r))
        env = dict(os.environ)
        if "WAYLAND_DISPLAY" in env and env.get("XDG_SESSION_TYPE") == "wayland":
            env.setdefault("QT_QPA_PLATFORM", "wayland")
        return self.launch("video", [runner, str(REPO / "experiments/shared/probe/Video.qml"), "--", clip.as_uri()], env)

    def kill(self, proc):
        if proc and proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()

    def stop(self):
        for proc in self.procs:
            self.kill(proc)


class Suite:
    def __init__(self, candidate, args):
        self.candidate = candidate
        self.args = args
        self.control = Control()
        self.host = Host(candidate, test=True)
        self.probes = []
        self.apps = Apps()
        self.checks = {}
        self.observations = {}
        self.kind = LIVE_KIND[candidate]

    def probe(self, pid, *opts):
        p = Probe(pid, *opts)
        self.probes.append(p)
        # Enlightenment X11 sometimes keeps the probe's initial title, so
        # probes are matched by process.
        self.control.aliases[f"BlackSwanProbe {pid}"] = p.proc.pid
        p.ready()
        return p

    def drop(self, p):
        p.stop()
        self.probes.remove(p)
        self.control.wait(f"BlackSwanProbe {p.id}", lambda w: w is None, 6)
        self.control.aliases.pop(f"BlackSwanProbe {p.id}", None)

    def window(self, title, ready=True, timeout=10):
        w = self.control.wait(title, lambda w: bool(w) and (w["preview"]["ready"] or not ready), timeout)
        if not w:
            seen = [(x["title"], x["preview"]["ready"]) for x in self.control.windows()]
            raise RuntimeError(f"{title} was not discovered; taskbar lists {seen}")
        return w

    def check(self, name, ok, **detail):
        self.checks[name] = {"ok": bool(ok), **detail}
        print(f"{'PASS' if ok else 'FAIL'} {name} {json.dumps(detail) if detail else ''}", flush=True)

    def screenshot(self, name):
        out = RUN / "shots"
        out.mkdir(exist_ok=True)
        target = out / f"{self.candidate}-{name}.png"
        time.sleep(0.4)
        if self.candidate.startswith("enlightenment"):
            ok = self.control("screenshot", target)["ok"]
        else:
            r = subprocess.run(["spectacle", "-b", "-n", "-f", "-o", str(target)], capture_output=True, timeout=20)
            ok = r.returncode == 0 and target.exists()
        return target.name if ok else None

    def observe(self, label, title, probe=None, seconds=2.0, static=False):
        """Record whether one preview really changes over a short interval."""
        samples = []
        start = time.monotonic()
        since = time.time()
        while time.monotonic() - start < seconds:
            w = self.control.find(title, pixels=True)
            if w is None:
                break
            samples.append((time.monotonic(), w))
            time.sleep(0.2)
        if not samples:
            result = {"classification": "unavailable", "reason": "window missing"}
        else:
            (t0, a), (t1, b) = samples[0], samples[-1]
            pa, pb = a["preview"], b["preview"]
            rate = (pb.get("updates", 0) - pa.get("updates", 0)) / max(t1 - t0, 1e-3)
            hashes = {s["preview"].get("hash") for _, s in samples if "hash" in s["preview"]}
            colours = {tuple(s["preview"]["rgb"]) for _, s in samples if "rgb" in s["preview"]}
            changes = max(len(hashes), len(colours))
            rgbs = [s["preview"]["rgb"] for _, s in samples if "rgb" in s["preview"]]
            result = {"path": pb.get("path"), "ready": pb["ready"], "updates_per_s": round(rate, 1),
                      "samples": len(samples), "pixel_samples": len(rgbs), "distinct_images": changes,
                      "first_rgb": rgbs[0] if rgbs else None, "last_rgb": rgbs[-1] if rgbs else None,
                      "minimized": b["minimized"], "workspace": b["workspace"]}
            if probe:
                result["client_fps"] = probe.fps(since - 0.5)
            if not pb["ready"]:
                result["classification"] = "unavailable"
            elif rate > 0.5 and changes > 1:
                result["classification"] = self.kind
            elif static:
                result["classification"] = "static source, no updates expected"
            elif not rgbs:
                result["classification"] = "unverified"
            else:
                result["classification"] = "cached last frame"
        self.observations[label] = result
        print(f"OBS  {label} {json.dumps(result)}", flush=True)
        return result

    def live(self, label):
        return self.observations[label]["classification"] == self.kind

    def cleanup_windows(self):
        for p in list(self.probes):
            self.drop(p)
        self.apps.stop()
        self.apps.procs.clear()
        time.sleep(1)

    def cleanup(self):
        for p in self.probes:
            p.stop()
        self.probes.clear()
        self.apps.stop()
        self.host.stop()


def aspect_ok(w):
    p = w["preview"]
    sw, sh = p["source"]
    _, _, dw, dh = p["drawn"]
    if min(sw, sh, dw, dh) <= 0:
        return False
    return abs((dw / dh) / (sw / sh) - 1) < 0.05 or abs(dw - dh * sw / sh) <= 1.5


def proc_names():
    names = []
    for pid in os.listdir("/proc"):
        if pid.isdigit():
            try:
                names.append(Path(f"/proc/{pid}/comm").read_text().strip())
            except OSError:
                pass
    return sorted(names)


def latency(suite, title, probe, seconds=4.0):
    c = suite.control
    w = suite.window(title)
    time.sleep(0.8)
    start = time.time()
    c("sampling", 1)
    time.sleep(seconds)
    c("sampling", 0)
    samples = [e for e in c.events() if e["event"] == "sample" and e["id"] == w["id"] and e["wall"] >= start]
    pulses = [e for e in list(probe.events) if e["event"] == "pulse" and e["wall"] >= start]
    delays = []
    for i, pulse in enumerate(pulses[:-1]):
        end = pulses[i + 1]["wall"]
        hit = next((s for s in samples if pulse["wall"] <= s["wall"] < end and s["level"] == pulse["level"]), None)
        if hit:
            delays.append((hit["wall"] - pulse["wall"]) * 1000)
    return {"pulses": max(0, len(pulses) - 1), "observed": len(delays),
            "median_ms": round(statistics.median(delays), 1) if delays else None,
            "max_ms": round(max(delays), 1) if delays else None}


def capabilities(s: Suite):
    c = s.control
    T = lambda i: f"BlackSwanProbe {i}"  # noqa: E731

    initial = c.windows()
    s.check("no_stray_windows", not initial, windows=[w["title"] for w in initial])

    # Discovery, identity, icon, aspect ratio and live updates.
    a = s.probe(0, "--second")
    b = s.probe(1, "--static")
    w0 = s.window(T(0))
    w0b = s.window(T(0) + "b")
    w1 = s.window(T(1))
    s.check("discovery", True, windows=[w["title"] for w in c.windows()])
    s.check("multiple_windows_per_app", w0["id"] != w0b["id"] and w0["app_id"] == w0b["app_id"] and w0["pid"] == w0b["pid"],
            app_id=w0["app_id"], pid=w0["pid"])
    s.check("aspect_ratio", aspect_ok(w0) and aspect_ok(w0b), source=w0["preview"]["source"], drawn=w0["preview"]["drawn"][2:])
    time.sleep(1)
    s.observe("animated_visible", T(0), a)
    s.check("live_visible", s.live("animated_visible"))
    s.observe("static_visible", T(1), b, static=True)
    s.check("static_available", s.observations["static_visible"].get("ready") and any(s.observations["static_visible"].get("last_rgb") or []))
    s.screenshot("probes")

    # Activation through a pointer click on the cell.
    c.act("activate", s.window(T(0) + "b"))
    c.wait(T(0) + "b", lambda w: w and w["active"], 4)
    c.act("click", w0, 1)
    got = c.wait(T(0), lambda w: w and w["active"], 4)
    s.check("activate_by_click", got and got["active"], title=T(0))
    c.act("click", s.window(T(1)), 1)
    got = c.wait(T(1), lambda w: w and w["active"], 4)
    s.check("switch_by_click", got and got["active"], title=T(1))

    # Minimisation and restoration.
    c.act("minimize", s.window(T(0)))
    got = c.wait(T(0), lambda w: w and w["minimized"], 4)
    s.check("minimize", got and got["minimized"])
    time.sleep(1.2)
    s.observe("animated_minimized", T(0), a)
    s.check("minimized_preview_available", s.observations["animated_minimized"].get("ready"))
    s.screenshot("minimized")
    c.act("click", s.window(T(0), ready=False), 1)
    got = c.wait(T(0), lambda w: w and not w["minimized"] and w["active"], 4)
    s.check("restore_by_click", got and not got["minimized"] and got["active"],
            minimized=got and got["minimized"], active=got and got["active"])

    # Context menu.
    menu = c.act("menu", s.window(T(0)))
    picked = c.act("menu_pick", s.window(T(0)), "Minimize")["ok"]
    got = c.wait(T(0), lambda w: w and w["minimized"], 4)
    s.check("context_menu", menu.get("open") and picked and got and got["minimized"], items=menu.get("items"))
    c.act("restore", s.window(T(0), ready=False))
    c.wait(T(0), lambda w: w and not w["minimized"], 4)

    # Full occlusion by another window.
    place(c, s.candidate, s.window(T(0)), 100, 60, 480, 356)
    c.act("activate", s.window(T(0) + "b"))
    cover = s.probe(2, "--static")
    wc = s.window(T(2))
    time.sleep(0.5)
    place(c, s.candidate, wc, 40, 20, 1000, 560)
    c.act("activate", s.window(T(2)))
    time.sleep(0.8)
    target, cover_w = s.window(T(0)), s.window(T(2))
    tx, ty, tw, th = target["geometry"]
    cx, cy, cw, ch = cover_w["geometry"]
    covered = cx <= tx and cy <= ty and cx + cw >= tx + tw and cy + ch >= ty + th and cover_w["active"]
    s.check("fully_obscured_setup", covered, target=target["geometry"], cover=cover_w["geometry"])
    s.observe("animated_obscured", T(0), a)
    s.screenshot("obscured")

    # Resize the covered client through the compositor.
    place(c, s.candidate, target, 120, 80, 300, 420)
    resized = c.wait(T(0), lambda w: w and w["preview"]["source"][1] > w["preview"]["source"][0], 5)
    s.check("resize_reflected", resized["preview"]["source"][1] > resized["preview"]["source"][0] and aspect_ok(resized),
            geometry=resized["geometry"], source=resized["preview"]["source"], drawn=resized["preview"]["drawn"][2:])
    s.drop(cover)
    gone = c.wait(T(2), lambda w: w is None, 6)
    s.check("dynamic_destruction", gone is None)

    # Other workspace.
    desktop_index(c, s.candidate, 1)
    state = c("list")
    other = c.find(T(0))
    s.check("other_workspace_listed", state["workspace"] == 1 and other and other["workspace"] == 0,
            current=state["workspace"], window=other and other["workspace"])
    time.sleep(0.8)
    s.observe("animated_other_workspace", T(0), a)
    s.screenshot("workspace")
    c.act("activate", s.window(T(0), ready=False))
    time.sleep(1)
    state = c("list")
    s.check("activate_from_other_workspace", state["workspace"] == 0, current=state["workspace"])
    if state["workspace"] != 0:
        desktop_index(c, s.candidate, 0)

    # Closing through the taskbar and restart.
    c.act("close", s.window(T(1)))
    gone = c.wait(T(1), lambda w: w is None, 6)
    s.check("close", gone is None)
    s.drop(b)
    s.drop(a)
    gone = c.wait(T(0), lambda w: w is None, 6) or c.wait(T(0) + "b", lambda w: w is None, 6)
    s.check("termination", gone is None)
    restarted = s.probe(0)
    w = s.window(T(0))
    time.sleep(0.8)
    s.observe("animated_restarted", T(0), restarted)
    s.check("restart", s.live("animated_restarted"))

    # Terminal and video.
    term = s.apps.terminal()
    term2 = s.apps.terminal("BlackSwanTerminal2")
    for name, proc in (("BlackSwanTerminal", term), ("BlackSwanTerminal2", term2)):
        if proc:
            c.aliases[name] = proc.pid
    video = s.apps.video()
    names = {}
    for key, proc in (("terminal", term), ("video", video)):
        title = "BlackSwanTerminal" if key == "terminal" else "BlackSwanVideo"
        w = c.wait(title, lambda w: w and w["preview"]["ready"], 15) if proc else None
        if not (w and w["preview"]["ready"]):
            s.check(key, False, reason="application did not appear" if not w else "preview unavailable")
            continue
        names[key] = title
    time.sleep(1.5)
    for key, title in names.items():
        w = s.window(title)
        s.observe(f"{key}_visible", title, seconds=2.5)
        s.check(f"{key}_identity", bool(w["app_id"]) and bool(w["icon"]), app_id=w["app_id"], app_name=w["app_name"], icon=w["icon"])
        s.check(f"{key}_live", s.live(f"{key}_visible"))
    t2 = c.find("BlackSwanTerminal2")
    if "terminal" in names:
        t1 = c.find("BlackSwanTerminal")
        s.check("same_app_separate_processes", t2 and t1["app_id"] == t2["app_id"] and t1["id"] != t2["id"],
                terminal=s.apps.terminal_name)
    s.screenshot("mixed")
    for key, title in names.items():
        c.act("minimize", s.window(title))
    time.sleep(1.2)
    for key, title in names.items():
        s.observe(f"{key}_minimized", title, seconds=2.5)
    for key, title in names.items():
        c.act("restore", s.window(title, ready=False))

    # Several simultaneous previews.
    for i in range(3, 7):
        s.probe(i)
    for i in range(3, 7):
        s.window(T(i))
    time.sleep(1)
    before = {w["id"]: w["preview"].get("updates", 0) for w in c.windows()}
    started = time.monotonic()
    time.sleep(2)
    after = c.windows()
    elapsed = time.monotonic() - started
    rates = {w["id"]: round((w["preview"].get("updates", 0) - before.get(w["id"], 0)) / elapsed, 1) for w in after}
    by_pid = {w["pid"]: rates[w["id"]] for w in after}
    s.check("simultaneous_previews", all(w["preview"]["ready"] for w in after) and all(by_pid.get(c.aliases[T(i)], 0) > 0 for i in range(3, 7)),
            count=len(after), updates_per_s=[[w["title"], rates[w["id"]]] for w in after])
    s.screenshot("many")

    # Suspension releases previews.
    c("suspend", 1)
    time.sleep(1.5)
    sus = c.windows()
    c.act("minimize", next(w for w in sus if w["pid"] == c.aliases[T(3)]))
    time.sleep(1.0)
    since = time.time()
    time.sleep(2.5)
    paused = s.probes[1].fps(since - 0.5) if len(s.probes) > 1 else None
    s.check("suspend_releases", all(not w["preview"]["ready"] for w in sus), minimized_client_fps=paused)
    c("suspend", 0)
    back = c.wait(T(3), lambda w: w and w["preview"]["ready"], 8)
    time.sleep(0.8)
    s.observe("resumed_while_minimized", T(3), s.probes[1])
    s.check("resume", back and back["preview"]["ready"])

    s.cleanup_windows()


def perf_sample(seconds):
    """CPU and memory of the session's processes over an interval."""
    tick = os.sysconf("SC_CLK_TCK")

    def snap():
        out = {}
        for pid in os.listdir("/proc"):
            if not pid.isdigit():
                continue
            try:
                stat = Path(f"/proc/{pid}/stat").read_text()
                comm = stat[stat.index("(") + 1:stat.rindex(")")]
                f = stat[stat.rindex(")") + 2:].split()
                out[pid] = (comm, (int(f[11]) + int(f[12])) / tick)
            except (OSError, ValueError, IndexError):
                continue
        return out

    def memory(pid):
        try:
            for line in Path(f"/proc/{pid}/smaps_rollup").read_text().splitlines():
                if line.startswith("Pss:"):
                    return int(line.split()[1]) / 1024
        except OSError:
            return 0.0
        return 0.0

    def group(comm):
        if comm in ("kwin_wayland", "enlightenment"):
            return "compositor"
        if comm in ("plasmashell", "blackswan-shell"):
            return "shell"
        if comm.startswith("qml"):
            return "clients"
        if comm in ("pipewire", "wireplumber", "pipewire-pulse"):
            return "pipewire"
        return "other"

    me = str(os.getpid())
    started = time.time()
    a, t0 = snap(), time.monotonic()
    time.sleep(seconds)
    b, t1 = snap(), time.monotonic()
    groups = {}
    for pid, (comm, cpu) in b.items():
        if pid == me or pid not in a:
            continue
        g = groups.setdefault(group(comm), {"cpu_pct": 0.0, "pss_mib": 0.0})
        g["cpu_pct"] += (cpu - a[pid][1]) / (t1 - t0) * 100
        g["pss_mib"] += memory(pid)
    result = {k: {m: round(v, 1) for m, v in g.items()} for k, g in sorted(groups.items())}
    result["total"] = {"cpu_pct": round(sum(g["cpu_pct"] for g in groups.values()), 1),
                       "pss_mib": round(sum(g["pss_mib"] for g in groups.values()), 1)}
    result["window"] = [started, time.time()]
    return result


class SessionGpu:
    """Host-side per-process NVIDIA sampling for the processes of one sandbox scope."""

    def __init__(self, name):
        import threading
        self.scope = f"blackswan-{name}.scope"
        self.samples = []
        self.done = threading.Event()
        self.thread = threading.Thread(target=self.run, daemon=True) if shutil.which("nvidia-smi") else None

    def run(self):
        members = {}
        while not self.done.is_set():
            out = subprocess.run(["nvidia-smi", "pmon", "-c", "1", "-s", "um"], capture_output=True, text=True).stdout
            header, groups = None, {}
            for line in out.splitlines():
                cols = line.lstrip("#").split()
                if line.startswith("#"):
                    header = header or cols
                    continue
                if not header or len(cols) < len(header) - 1:
                    continue
                row = dict(zip(header, cols))
                pid = row.get("pid", "")
                if not pid.isdigit():
                    continue
                if pid not in members:
                    try:
                        members[pid] = Path(f"/proc/{pid}/cgroup").read_text().strip().endswith(self.scope)
                    except OSError:
                        members[pid] = False
                if not members[pid]:
                    continue
                comm = row["command"]
                g = ("compositor" if comm in ("kwin_wayland", "enlightenment") else
                     "shell" if comm in ("plasmashell", "blackswan-shell") else
                     "clients" if comm.startswith("qml") else "other")
                acc = groups.setdefault(g, [0.0, 0.0])
                acc[0] += float(row["sm"]) if row["sm"].isdigit() else 0.0
                acc[1] += float(row["fb"]) if row["fb"].isdigit() else 0.0
            if groups:
                self.samples.append((time.time(), groups))
            self.done.wait(0.2)

    def __enter__(self):
        if self.thread:
            self.thread.start()
        return self

    def __exit__(self, *exc):
        self.done.set()
        if self.thread:
            self.thread.join(5)

    def attach(self, perf):
        """Add session GPU figures to every sample block recorded by perf_sample."""
        if isinstance(perf, list):
            for item in perf:
                self.attach(item)
            return
        if not isinstance(perf, dict):
            return
        if "window" not in perf:
            for item in perf.values():
                self.attach(item)
            return
        start, end = perf.pop("window")
        rows = [g for t, g in self.samples if start <= t <= end + 0.5]
        if not rows:
            return
        gpu = {}
        for g in sorted({k for r in rows for k in r}):
            group = {"sm_pct": round(statistics.mean(r.get(g, [0, 0])[0] for r in rows), 1),
                     "mem_mib": round(statistics.mean(r.get(g, [0, 0])[1] for r in rows))}
            if any(group.values()):
                gpu[g] = group
        gpu["total"] = {"sm_pct": round(sum(v["sm_pct"] for v in gpu.values()), 1),
                        "mem_mib": sum(v["mem_mib"] for v in gpu.values())}
        perf["gpu_session"] = gpu


def update_rates(c, seconds, measure):
    before = {w["id"]: w["preview"].get("updates", 0) for w in c.windows()}
    t0 = time.monotonic()
    data = measure(seconds)
    after = c.windows()
    dt = time.monotonic() - t0
    rates = [(w["preview"].get("updates", 0) - before.get(w["id"], 0)) / dt for w in after]
    data["preview_updates_per_s"] = round(statistics.mean(rates), 1) if rates else 0
    data["ready_previews"] = sum(1 for w in after if w["preview"]["ready"])
    return data


def performance(s: Suite):
    c = s.control
    interval = s.args.interval
    result = {"interval_s": interval, "scaling": []}
    time.sleep(2)
    result["idle"] = perf_sample(interval)
    count = 0
    for target in s.args.counts:
        while count < target:
            s.probe(count)
            s.window(f"BlackSwanProbe {count}")
            count += 1
        row = {"windows": target}
        for mode, suspended in (("previews", 0), ("suspended", 1)):
            c("suspend", suspended)
            time.sleep(2)
            since = time.time()
            data = update_rates(c, interval, perf_sample)
            fps = [p.fps(since - 1.0) for p in s.probes if p.fps(since - 1.0) is not None]
            data["client_fps"] = round(statistics.mean(fps), 1) if fps else None
            row[mode] = data
        c("suspend", 0)
        time.sleep(1.5)
        row["incremental_cpu_pct"] = round(row["previews"]["total"]["cpu_pct"] - row["suspended"]["total"]["cpu_pct"], 1)
        row["incremental_pss_mib"] = round(row["previews"]["total"]["pss_mib"] - row["suspended"]["total"]["pss_mib"], 1)
        result["scaling"].append(row)
        print(f"PERF {target}: {json.dumps({k: row[k] for k in ('incremental_cpu_pct', 'incremental_pss_mib')})} "
              f"fps={row['previews']['preview_updates_per_s']} client={row['previews']['client_fps']}", flush=True)
        if target == s.args.counts[-1]:
            for w in c.windows():
                c.act("minimize", w)
            time.sleep(2)
            row["all_minimized"] = update_rates(c, interval, perf_sample)
            c("suspend", 1)
            time.sleep(2)
            row["all_minimized_suspended"] = update_rates(c, interval, perf_sample)
            print(f"PERF minimized: {json.dumps(row['all_minimized'])}", flush=True)
            c("suspend", 0)
            if s.candidate in ("plasma", "shell"):
                time.sleep(2)
                c("maxfps", 10)
                time.sleep(1.5)
                row["all_minimized_maxfps10"] = update_rates(c, interval, perf_sample)
                c("maxfps", 0)
                if c("requestsize", 160, 120).get("ok"):
                    time.sleep(1.5)
                    row["requested_160x120_source"] = c.windows()[0]["preview"]["source"]
    for p in list(s.probes):
        s.drop(p)
    time.sleep(1)

    pulse = s.probe(50, "--pulse", 400)
    title = "BlackSwanProbe 50"
    result["latency_visible"] = latency(s, title, pulse)
    c.act("minimize", s.window(title))
    time.sleep(1)
    result["latency_minimized"] = latency(s, title, pulse)
    print(f"PERF latency {json.dumps(result['latency_visible'])} minimized {json.dumps(result['latency_minimized'])}", flush=True)
    return result


def portals():
    """Start the desktop portals and ask them for a harmless setting and capabilities."""
    report = {}
    try:
        for name in ("org.freedesktop.impl.portal.PermissionStore", "org.freedesktop.impl.portal.desktop.kde",
                     "org.freedesktop.portal.Desktop"):
            start_service(name)
    except RuntimeError as error:
        return {"error": str(error)}
    base = ["busctl", "--user", "--timeout=10", "--json=short", "get-property", "org.freedesktop.portal.Desktop",
            "/org/freedesktop/portal/desktop"]
    for iface, prop in (("org.freedesktop.portal.ScreenCast", "AvailableSourceTypes"),
                        ("org.freedesktop.portal.Screenshot", "version"),
                        ("org.freedesktop.portal.FileChooser", "version"),
                        ("org.freedesktop.portal.RemoteDesktop", "version"),
                        ("org.freedesktop.portal.GlobalShortcuts", "version")):
        r = subprocess.run([*base, iface, prop], capture_output=True, text=True)
        report[iface.rsplit(".", 1)[1] + "." + prop] = json.loads(r.stdout)["data"] if r.returncode == 0 else r.stderr.strip()
    r = subprocess.run(["busctl", "--user", "--timeout=10", "call", "org.freedesktop.portal.Desktop",
                        "/org/freedesktop/portal/desktop", "org.freedesktop.portal.Settings", "ReadOne", "ss",
                        "org.freedesktop.appearance", "color-scheme"], capture_output=True, text=True)
    report["Settings.ReadOne"] = r.returncode == 0
    r = subprocess.run(["busctl", "--user", "--timeout=10", "call", "org.freedesktop.portal.Desktop",
                        "/org/freedesktop/portal/desktop", "org.freedesktop.portal.ScreenCast", "CreateSession", "a{sv}", "2",
                        "handle_token", "s", "m3", "session_handle_token", "s", "m3"], capture_output=True, text=True)
    report["ScreenCast.CreateSession"] = r.returncode == 0
    report["backend_running"] = has_name("org.freedesktop.impl.portal.desktop.kde")
    return report


def shell_integration(s: Suite):
    c = s.control
    p = s.probe(60)
    w = s.window("BlackSwanProbe 60")
    names = proc_names()
    services = {n: has_name(n) for n in ("org.kde.plasmashell", "org.freedesktop.Notifications", "org.kde.StatusNotifierWatcher",
                                         "org.kde.kglobalaccel", "org.freedesktop.ScreenSaver", "org.kde.ActivityManager")}
    report = {"processes": sorted(set(names)), "plasmashell_present": "plasmashell" in names, "services_before": services}
    c.act("minimize", w)
    time.sleep(0.8)
    kwin_pid = subprocess.run(["busctl", "--user", "call", "org.freedesktop.DBus", "/org/freedesktop/DBus", "org.freedesktop.DBus",
                               "GetConnectionUnixProcessID", "s", "org.kde.KWin"], capture_output=True, text=True).stdout
    s.host.stop()
    time.sleep(1.5)
    since = time.time()
    time.sleep(2.5)
    report["minimized_client_fps_without_shell"] = p.fps(since - 0.5)
    s.host.start()
    c.wait_ready()
    again = s.window("BlackSwanProbe 60")
    time.sleep(0.8)
    s.observe("shell_restarted_minimized", "BlackSwanProbe 60", p)
    kwin_after = subprocess.run(["busctl", "--user", "call", "org.freedesktop.DBus", "/org/freedesktop/DBus", "org.freedesktop.DBus",
                                 "GetConnectionUnixProcessID", "s", "org.kde.KWin"], capture_output=True, text=True).stdout
    report["restart"] = {"same_kwin": kwin_pid == kwin_after, "client_alive": p.proc.poll() is None,
                         "window_rediscovered": bool(again), "still_minimized": again["minimized"],
                         "preview": s.observations["shell_restarted_minimized"]["classification"]}
    s.check("shell_restart_independent", all([report["restart"]["same_kwin"], report["restart"]["client_alive"],
                                              s.live("shell_restarted_minimized")]))
    s.check("plasmashell_absent", not report["plasmashell_present"])
    maps = Path(f"/proc/{s.host.proc.pid}/maps").read_text()
    libs = sorted({Path(line.split()[-1]).name for line in maps.splitlines() if line.split()[-1].startswith("/usr/lib") and ".so" in line})
    report["kde_libraries"] = [lib for lib in libs if lib.startswith(("libKF6", "libtaskmanager", "libKPipeWire", "libLayerShell",
                                                                       "libPlasma", "libKWayland", "libKirigami", "libkworkspace"))]
    report["portals"] = portals()
    s.check("portals", report["portals"].get("ScreenCast.CreateSession") and "ScreenCast.AvailableSourceTypes" in report["portals"]
            and isinstance(report["portals"]["ScreenCast.AvailableSourceTypes"], int), **{k: v for k, v in report["portals"].items()})
    # Window capture exclusion should be honoured by the adapter.
    kwin_script(f'for (const w of workspace.windowList()) if (String(w.internalId) === "{again["id"]}") w.excludeFromCapture = true;')
    excluded = c.wait("BlackSwanProbe 60", lambda w: w and not w["preview"]["ready"], 5)
    report["exclusion_honoured"] = bool(excluded) and not excluded["preview"]["ready"]
    s.check("capture_exclusion", report["exclusion_honoured"])
    s.drop(p)
    return report


def run_sandbox(cmd):
    """Run the sandbox and let it shut down cleanly on Ctrl+C."""
    proc = subprocess.Popen(cmd)
    while True:
        try:
            return proc.wait()
        except KeyboardInterrupt:
            proc.send_signal(signal.SIGINT)


def inner(args):
    candidate = args.candidate
    if args.mode == "run":
        host = Host(candidate)
        apps = Apps()
        host.start()
        time.sleep(2)
        probes = [Probe(0, "--second"), Probe(1, "--static")]
        apps.terminal()
        apps.video()
        print("Session running. Left click activates or minimizes, right click opens the window menu, "
              "middle click closes. Stop with Ctrl+C.", flush=True)
        try:
            while host.proc is None or host.proc.poll() is None:
                time.sleep(1)
        finally:
            for p in probes:
                p.stop()
            apps.stop()
            host.stop()
        return 0

    s = Suite(candidate, args)
    result = {"candidate": candidate, "mode": args.mode, "preview_kind": s.kind}
    try:
        s.host.start()
        s.control.wait_ready(40)
        time.sleep(3)
        if candidate.startswith("enlightenment"):
            s.control("dismiss_dialogs")
            time.sleep(1)
        result["processes"] = sorted(set(proc_names()))
        if args.mode == "test":
            capabilities(s)
            if candidate == "shell":
                result["integration"] = shell_integration(s)
        else:
            result["performance"] = performance(s)
    except Exception as error:  # report what was reached
        import traceback
        traceback.print_exc()
        result["error"] = f"{type(error).__name__}: {error}"
    finally:
        log = RUN / "logs/compositor.log"
        if candidate.startswith("enlightenment") and log.exists():
            starts = log.read_text(errors="replace").count("Enlightenment: See logs")
            if starts > 1:
                result["error"] = f"Enlightenment restarted {starts - 1} time(s) during the run"
        result["checks"] = s.checks
        result["observations"] = s.observations
        shots = RUN / "shots"
        result["screenshots"] = sorted(p.name for p in shots.glob("*.png")) if shots.exists() else []
        (RUN / "m3.json").write_text(json.dumps(result, indent=2) + "\n")
        s.cleanup()
    failed = [k for k, v in s.checks.items() if not v["ok"]]
    print(json.dumps({"candidate": candidate, "passed": len(s.checks) - len(failed), "failed": failed,
                      "error": result.get("error")}))
    return 1 if failed or "error" in result else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("mode", choices=["build", "run", "test", "perf"])
    parser.add_argument("candidate", nargs="?", choices=sorted(CANDIDATES))
    parser.add_argument("--headless", action="store_true", help="headless KWin session (plasma and shell)")
    parser.add_argument("--name", help="run directory name under .sandbox")
    parser.add_argument("--interval", type=float, default=5, help="seconds per performance sample")
    parser.add_argument("--counts", type=lambda v: [int(x) for x in v.split(",")], default=[1, 5, 10, 20])
    parser.add_argument("--results", type=Path, help="copy m3.json and screenshots into this directory")
    parser.add_argument("--no-build", action="store_true")
    parser.add_argument("--inside", action="store_true", help=argparse.SUPPRESS)
    argv = sys.argv[1:]
    args = parser.parse_args(argv)

    if args.mode == "build":
        build(args.candidate)
        return 0
    if not args.candidate:
        parser.error("a candidate is required")
    if args.inside:
        return inner(args)

    spec = CANDIDATES[args.candidate]
    out = result_files.reserve_or_exit(args.results, f"{args.candidate}-{args.mode}.json") if args.results else None
    if not args.no_build:
        if args.mode == "run" and args.candidate == "shell":
            subprocess.check_call([str(SOURCE / "experiments/kwin/build.sh"), "shell"])
        elif not (args.mode == "run" and args.candidate == "plasma"):
            build(args.candidate)
    name = args.name or f"m3-{args.candidate}-{args.mode}-{time.strftime('%Y%m%d-%H%M%S')}"
    cmd = [sys.executable, str(HERE / "sandbox.py"), spec["backend"], "--name", name]
    if spec["setup"]:
        cmd += ["--setup", spec["setup"]]
    if args.headless:
        cmd.append("--headless")
    if args.mode != "run":
        cmd += ["--env", "BLACKSWAN_M3_TEST=1", "--timeout", str(240 + args.interval * (6 * len(args.counts) + 8))]
    inner_cmd = [*cmd, "--", "python3", str(INNER), "--inside", *argv]
    run = SOURCE / ".sandbox" / name
    if args.mode == "perf":
        from benchlock import exclusive
        with exclusive(name), SessionGpu(name) as gpu:
            code = run_sandbox(inner_cmd)
        if (run / "m3.json").exists():
            data = json.loads((run / "m3.json").read_text())
            gpu.attach(data.get("performance"))
            (run / "m3.json").write_text(json.dumps(data, indent=2) + "\n")
    else:
        code = run_sandbox(inner_cmd)
    if out and (run / "m3.json").exists():
        result_files.copy_new(run / "m3.json", out)
        for shot in (run / "shots").glob("*.png") if (run / "shots").exists() else []:
            result_files.copy_new(shot, result_files.shots_for(out) / shot.name)
    return code


if __name__ == "__main__":
    sys.exit(main())
