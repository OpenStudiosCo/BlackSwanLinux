#!/usr/bin/env python3
"""Run and test the M3.3 responsive presentation experiment.

  m33.py run            empty interactive session
  m33.py run --demo     interactive session with representative applications
  m33.py test           integration and robustness checks
  m33.py compat         application compatibility and state restoration
  m33.py perf           transition and capture measurements

--debug adds diagnostic badges, slow motion and presentation controls.
--no-animations disables transitions.
"""

import argparse
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tests/desktop"), str(ROOT / "benchmarks/scripts")]
import m32  # noqa: E402
import measure  # noqa: E402
import workloads  # noqa: E402
from m3_hosts import REPO, RUN, qml_env, spawn  # noqa: E402
from scenario import kwin_property  # noqa: E402

m31, m3 = m32.m31, m32.m3
SHELL = "src/shell/PresentationShell.qml"
EFFECT = "blackswan-flight"
PAGE = "src/lib/presentation/responsive.html"


class PresentationHost(m32.ScheduledHost):
    extra = ()

    def __init__(self, args, test=True):
        super().__init__(test=test)
        self.args = args

    def start(self):
        env = qml_env(False)
        if self.lock_fallback:
            env["BLACKSWAN_SANDBOX_LOCK"] = "absent"
        if self.test:
            env["BLACKSWAN_TEST_HARNESS"] = m32.CHANNEL
        if self.args.debug:
            env["BLACKSWAN_DEBUG"] = "1"
        if self.args.no_animations:
            env["BLACKSWAN_ANIMATIONS"] = "0"
        self.proc = spawn("shell", [str(REPO / "build/custom-shell/blackswan-shell"), str(REPO / SHELL), *self.extra], env)

    def crash(self):
        self.proc.send_signal(signal.SIGKILL)
        self.proc.wait()


def app_env():
    env = dict(os.environ, QT_QPA_PLATFORM="wayland", MOZ_ENABLE_WAYLAND="1", GDK_BACKEND="wayland")
    env.pop("QT_PLUGIN_PATH", None)
    env.pop("DISPLAY", None)
    return env


def fixture(name, text):
    d = Path(os.environ["HOME"]) / "m33"
    d.mkdir(exist_ok=True)
    p = d / name
    p.write_text(text)
    return p


def document():
    words = "The quick brown fox jumps over the lazy dog while the window changes size. "
    return fixture("document.txt", "".join(f"Line {i:03d}: {words * 2}\n" for i in range(1, 201)))


def folder():
    d = Path(os.environ["HOME"]) / "m33" / "files"
    d.mkdir(parents=True, exist_ok=True)
    for i in range(40):
        (d / f"item-{i:02d}.txt").write_text(f"item {i}\n")
    return d


def media():
    clip = REPO / "build/media/h264-720p30.mkv"
    if clip.exists():
        return clip
    clip = RUN / "m33-clip.mkv"
    if not clip.exists():
        subprocess.check_call(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i",
                               "testsrc2=size=640x360:rate=30:duration=10", "-c:v", "mpeg4", "-q:v", "4",
                               "-y", str(clip)])
    return clip


def firefox(fragment="", size=(960, 540)):
    profile = Path(os.environ["HOME"]) / "m33" / "firefox"
    profile.mkdir(parents=True, exist_ok=True)
    prefs = {
        "browser.shell.checkDefaultBrowser": "false",
        "browser.aboutwelcome.enabled": "false",
        "browser.startup.homepage_override.mstone": '"ignore"',
        "datareporting.policy.dataSubmissionEnabled": "false",
        "datareporting.policy.dataSubmissionPolicyBypassNotification": "true",
        "toolkit.telemetry.reportingpolicy.firstRun": "false",
        "browser.sessionstore.resume_from_crash": "false",
        "browser.tabs.warnOnClose": "false",
        "browser.startup.page": "0",
    }
    (profile / "user.js").write_text("".join(f'user_pref("{k}", {v});\n' for k, v in prefs.items()))
    return ["firefox", "--no-remote", "--profile", str(profile), "--width", str(size[0]), "--height", str(size[1]),
            (REPO / PAGE).as_uri() + fragment]


def terminal(live=True):
    lines = ("for i in $(seq 1 120); do printf '\\033[3%dm%03d\\033[0m terminal scrollback line that is long enough "
             "to wrap when the window becomes narrow\\n' $((i%6+1)) $i; done; ")
    tail = ("i=0; while true; do i=$((i+1)); printf '\\r%06d live output' $i; sleep 0.2; done" if live
            else "sleep infinity")
    return ["konsole", "--separate", "--hide-menubar", "-p", "tabtitle=BlackSwanTerminal", "-e", "sh", "-c",
            lines + tail]


def launch_command(name, compat=False, size=(800, 500)):
    if name == "konsole":
        return terminal(live=not compat)
    if name == "dolphin":
        return ["dolphin", "--new-window", str(folder())]
    if name == "firefox":
        return firefox("#scrolled" if compat else "", size)
    if name == "kate":
        return ["kate", "--startanon", "--line", "80", "--column", "12", str(document())]
    if name == "gtk":
        for cmd in (["gnome-text-editor", "--standalone"], ["nautilus", "--new-window"]):
            if shutil.which(cmd[0]):
                return cmd + [str(document() if cmd[0] == "gnome-text-editor" else folder())]
        return None
    if name == "kcalc":
        return ["kcalc"]
    raise ValueError(name)


class Apps:
    def __init__(self):
        self.procs = {}
        self.bench = {}

    def launch(self, name, compat=False, size=(800, 500)):
        if name in ("cube", "swarm", "field"):
            spec = workloads.parse({"cube": "cube", "swarm": "swarm-2000", "field": "field-light"}[name])
            app = workloads.GlApp(REPO, RUN, name, size, spec)
            app.start()
            self.bench[name] = app
            self.procs[name] = app.proc
            return app.proc
        if name == "mpv":
            app = workloads.MpvApp(REPO, RUN, "mpv", size, media())
            app.start()
            self.bench[name] = app
            self.procs[name] = app.proc
            return app.proc
        cmd = launch_command(name, compat, size)
        if not cmd or not shutil.which(cmd[0]):
            raise workloads.Unsupported(f"{name} is not installed")
        proc = spawn(name, cmd, app_env())
        self.procs[name] = proc
        return proc

    def stop(self, name):
        app = self.bench.pop(name, None)
        proc = self.procs.pop(name, None)
        if app:
            app.stop()
        elif proc and proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()

    def stop_all(self):
        for name in list(self.procs):
            self.stop(name)


def place(wid, x, y, w, h):
    m32.on_window(wid, f"w.setMaximize(false, false); w.frameGeometry = {{x: {x}, y: {y}, width: {w}, height: {h}}};")


def geometry(wid):
    return next((w["geometry"] for w in m32.monitor()["windows"] if w["id"] == wid), None)


def window_state(wid):
    return next((w for w in m32.monitor()["windows"] if w["id"] == wid), None)


def same(a, b, t=2):
    return a is not None and b is not None and all(abs(i - j) <= t for i, j in zip(a, b))


def effects(prop="loadedEffects"):
    return kwin_property("/Effects", "org.kde.kwin.Effects", prop)


def screenshot(name):
    out = RUN / "shots"
    out.mkdir(exist_ok=True)
    target = out / f"{name}.png"
    try:
        r = subprocess.run(["spectacle", "-b", "-n", "-f", "-o", str(target)], capture_output=True, timeout=20)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return target if r.returncode == 0 and target.exists() else None


def wait_for(fn, timeout=6.0, step=0.05):
    deadline = time.monotonic() + timeout
    value = fn()
    while not value and time.monotonic() < deadline:
        time.sleep(step)
        value = fn()
    return value


class Suite(m32.Suite):
    def __init__(self, args):
        super().__init__()
        self.args = args
        self.host = PresentationHost(args)
        self.apps = Apps()
        self.size = tuple(int(v) for v in args.size.split("x"))

    def start(self):
        super().start()
        self.control("pointer", 0)
        wait_for(lambda: self.settings()["connected"], 8)
        # Historical suites exercise a deployed housing and persistent titles.
        # M3.9.6.2 defaults are retractable and titles-on-interaction; those
        # behaviours are covered by tests/desktop/m3962.py.
        if getattr(self.args, "pin_housing", True):
            self.control("desktop", "visibility", "always")
            self.control("desktop", "blade_titles", "always")

    def settings(self, key="list", value=""):
        return self.control("presentation", key, *([value] if value != "" else []))["presentation"]

    def win(self, wid):
        return next((w for w in self.control.windows() if w["id"] == wid), None)

    def pres(self, wid):
        w = self.win(wid)
        return w["presentation"] if w else {}

    def settle(self, wid, predicate=lambda p: True, timeout=6.0):
        def done():
            p = self.pres(wid)
            return p if p and not p["busy"] and not p["in_flight"] and predicate(p) else None
        return wait_for(done, timeout) or self.pres(wid)

    def window_probe(self, i, rect=(80, 40, 900, 520), *opts):
        p, w = self.probe(i, *opts)
        self.until(w, m32.live)
        place(w, *rect)
        wait_for(lambda: same(geometry(w), rect), 3)
        wait_for(lambda: self.pres(w).get("known") and self.pres(w).get("published", "0,0,0,0") != "0,0,0,0", 4)
        time.sleep(0.2)
        return p, w

    def launch(self, name, compat=False, size=(800, 500)):
        before = {w["id"] for w in self.control.windows()}
        proc = self.apps.launch(name, compat, size)

        def found():
            new = [w for w in self.control.windows() if w["id"] not in before]
            mine = [w for w in new if w["pid"] == proc.pid]
            return (mine or new or [None])[0]
        w = wait_for(found, 20, 0.1)
        if not w:
            self.apps.stop(name)
            raise workloads.Unsupported(f"{name} opened no window")
        return w["id"]

    def cleanup(self):
        self.apps.stop_all()
        super().cleanup()


def integration(s):
    c = s.control
    st = s.settings()
    s.check("geometry_bridge_connected", st["connected"])
    s.check("scale_is_default", st["default"] == "scale")
    s.check("debug_off_by_default", st["debug"] is False)
    loaded = effects()
    s.check("flight_effect_loaded", EFFECT in loaded and "squash" not in loaded)

    m32.services_checks(s)

    rect = (80, 40, 900, 520)
    a, wa = s.window_probe(0, rect)
    p = s.pres(wa)
    s.check("window_defaults_to_scale", p["mode"] == "scale" and p["choice"] == "default")
    icon = window_state(wa)["icon"]
    drawn = s.preview(wa)["drawn"]
    s.check("preview_geometry_published", p["publishes"] and same(icon, [drawn[0] + 12, drawn[1] + s.size[1] - 136,
                                                                          drawn[2], drawn[3]], 2), icon=icon)

    menu = c("menu", wa)
    texts = [i["text"] for i in menu["items"]]
    s.check("context_menu_entries", texts[0] in ("Open", "Minimize") and "Close" in texts
            and texts[-3:] == ["Default", "Scale", "Reflow"]
            and [i["checked"] for i in menu["items"] if i["text"] in ("Default", "Scale", "Reflow")] == [True, False, False],
            items=menu["items"])

    # Scale keeps geometry.
    c("minimize", wa)
    flying = s.pres(wa)["in_flight"]
    s.check("minimize_starts_flight", flying)
    s.settle(wa)
    time.sleep(0.4)
    s.check("scale_keeps_geometry", same(geometry(wa), rect), geometry=geometry(wa))
    c("restore", wa)
    s.settle(wa)
    s.check("scale_restores", not s.win(wa)["minimized"] and same(geometry(wa), rect))

    # Reflow through the context menu.
    menu = c("menu", wa, "Reflow")
    s.check("context_menu_selects_reflow",
            [i["checked"] for i in menu["items"] if i["text"] in ("Default", "Scale", "Reflow")] == [False, False, True])
    streams = s.preview(wa)["streams"]
    c("minimize", wa)
    p = s.settle(wa, lambda p: p["reflowed"])
    g = geometry(wa)
    s.check("reflow_resizes", p["reflowed"] and g[2] < rect[2] and abs(g[2] / g[3] - rect[2] / rect[3]) < 0.05,
            geometry=g, reason=p["reason"])
    pv = s.until(wa, lambda q: q["source"][0] == g[2], 5)
    s.check("reflow_updates_preview", pv["source"][0] == g[2], source=pv["source"])
    s.check("reflow_reuses_stream", pv["streams"] == streams, before=streams, after=pv["streams"])
    c("restore", wa)
    wait_for(lambda: not s.win(wa)["minimized"], 5)
    s.check("geometry_back_when_shown", same(geometry(wa), rect), geometry=geometry(wa))
    p = s.settle(wa)
    s.check("reflow_restores", not p["reflowed"] and same(geometry(wa), rect) and p["mode"] == "reflow",
            reason=p["reason"])

    # Switching to Scale while reflowed puts the geometry back.
    c("minimize", wa)
    s.settle(wa, lambda p: p["reflowed"])
    c("menu", wa, "Scale")
    p = s.settle(wa, lambda p: not p["reflowed"])
    s.check("switching_to_scale_restores", same(geometry(wa), rect) and s.win(wa)["minimized"], geometry=geometry(wa))
    c("menu", wa, "Reflow")
    p = s.settle(wa, lambda p: p["reflowed"])
    s.check("switching_to_reflow_while_minimized", p["reflowed"], reason=p["reason"])

    # Shown from outside the shell.
    m32.on_window(wa, "w.minimized = false;")
    wait_for(lambda: same(geometry(wa), rect), 3)
    p = s.settle(wa)
    s.check("external_restore_keeps_geometry", same(geometry(wa), rect) and not p["reflowed"], geometry=geometry(wa))

    # Maximized windows fall back and keep their state.
    m32.on_window(wa, "w.setMaximize(true, true);")
    wait_for(lambda: s.win(wa)["maximized"], 3)
    time.sleep(0.6)
    mg = geometry(wa)
    c("minimize", wa)
    s.check("maximized_starts_flight", s.pres(wa)["in_flight"])
    p = s.settle(wa, lambda p: p["fallback"])
    s.check("maximized_falls_back", p["fallback"] and p["reason"] == "maximized" and same(geometry(wa), mg),
            reason=p["reason"])
    c("restore", wa)
    s.settle(wa)
    s.check("maximized_state_kept", s.win(wa)["maximized"] and same(geometry(wa), mg))
    place(wa, *rect)
    wait_for(lambda: same(geometry(wa), rect), 3)
    time.sleep(0.5)

    # Interrupted animation.
    s.settings("duration", 1200)
    time.sleep(0.3)
    c("choice", wa, "scale")
    c("minimize", wa)
    time.sleep(0.4)
    active = EFFECT in effects("activeEffects")
    c("restore", wa)
    time.sleep(0.1)
    still = s.pres(wa)["in_flight"]
    p = s.settle(wa)
    time.sleep(0.3)
    s.check("interrupted_animation", active and still and not p["in_flight"] and not s.win(wa)["minimized"]
            and EFFECT not in effects("activeEffects"), active=active)
    s.settings("duration", 280)
    time.sleep(0.3)

    # Rapid toggling in both modes.
    for mode in ("scale", "reflow"):
        c("choice", wa, mode)
        for delay in (0.03, 0.1, 0.35, 0.5, 0.05):
            c("minimize", wa)
            time.sleep(delay)
            c("restore", wa)
            time.sleep(delay)
        wait_for(lambda: not s.win(wa)["minimized"], 5)
        p = s.settle(wa, timeout=8)
        time.sleep(0.3)
        s.check(f"rapid_toggle_{mode}", not s.win(wa)["minimized"] and same(geometry(wa), rect)
                and not p["reflowed"] and not p["in_flight"] and EFFECT not in effects("activeEffects"),
                geometry=geometry(wa), reason=p["reason"])

    # Closure during a transition.
    s.settings("duration", 1200)
    time.sleep(0.3)
    for i, mode in enumerate(("scale", "reflow")):
        q, wq = s.window_probe(10 + i)
        c("choice", wq, mode)
        c("minimize", wq)
        time.sleep(0.3)
        s.drop(q)
        gone = wait_for(lambda: s.win(wq) is None, 5)
        time.sleep(1.4)
        s.check(f"closed_during_{mode}_transition", gone and EFFECT not in effects("activeEffects"))
    s.settings("duration", 280)
    q, wq = s.window_probe(12)
    c("choice", wq, "reflow")
    c("minimize", wq)
    wait_for(lambda: s.pres(wq).get("wake"), 3, 0.01)
    s.drop(q)
    s.check("closed_while_reflowing", wait_for(lambda: s.win(wq) is None, 5))

    # Privacy and suspension.
    c("choice", wa, "reflow")
    c("minimize", wa)
    s.settle(wa, lambda p: p["reflowed"])
    c("exclude", wa)
    p = wait_for(lambda: (lambda p: p if p["reason"] == "capture ineligible" else None)(s.pres(wa)), 4) or s.pres(wa)
    s.check("exclusion_disables_reflow", p["mode"] == "scale" and not p["publishes"], reason=p["reason"])
    s.check("exclusion_withdraws_geometry", bool(wait_for(lambda: window_state(wa)["icon"][2] == 0, 2)))
    c("restore", wa)
    wait_for(lambda: same(geometry(wa), rect), 4)
    s.check("excluded_window_restores_geometry", same(geometry(wa), rect), geometry=geometry(wa))
    c("exclude", wa)
    s.until(wa, m32.live)

    b, wb = s.window_probe(1, (200, 60, 700, 450))
    m32.on_window(wb, "w.fullScreen = true; workspace.activeWindow = w;")
    s.expect("fullscreen_suspends", wa, lambda q: q["mode"] == "suspended" and m32.gone(q))
    wait_for(lambda: not s.pres(wa)["publishes"], 2)
    s.check("fullscreen_withdraws_geometry", not s.pres(wa)["publishes"])
    m32.on_window(wb, "w.fullScreen = false;")
    s.expect("fullscreen_restores", wa, m32.live)
    s.drop(b)

    if m32.FakeLock.available():
        locker = m32.FakeLock()
        locker.start(False)
        locker.set(True)
        s.expect("lock_releases_capture", wa, lambda q: m32.gone(q) and q["reason"] == "session locked")
        wait_for(lambda: not s.pres(wa)["publishes"], 2)
        s.check("lock_withdraws_geometry", not s.pres(wa)["publishes"])
        locker.set(False)
        s.expect("unlock_restores_capture", wa, m32.live)
        locker.stop()
        s.until(wa, m32.live)

    # Animations off.
    st = s.settings("animations", 0)
    time.sleep(0.3)
    loaded = effects()
    s.check("animations_disabled", st["flight"] == 0 and EFFECT not in loaded and "squash" not in loaded)
    c("minimize", wa)
    s.check("no_flight_when_disabled", not s.pres(wa)["in_flight"])
    p = s.settle(wa, lambda p: p["reflowed"])
    s.check("reflow_without_animation", p["reflowed"], reason=p["reason"])
    c("restore", wa)
    wait_for(lambda: not s.win(wa)["minimized"], 5)
    s.settle(wa)
    s.check("restore_without_animation", same(geometry(wa), rect))
    s.settings("animations", 1)
    wait_for(lambda: EFFECT in effects(), 3)
    s.check("animations_reenabled", EFFECT in effects())

    # Shell crash while reflowed.
    c("choice", wa, "reflow")
    c("minimize", wa)
    s.settle(wa, lambda p: p["reflowed"])
    s.host.crash()
    time.sleep(0.8)
    m32.on_window(wa, "w.minimized = false;")
    wait_for(lambda: same(geometry(wa), rect), 3)
    s.check("crash_while_reflowed_restores", same(geometry(wa), rect), geometry=geometry(wa))
    s.host.start()
    c.wait_ready(20)
    c("pointer", 0)
    s.check("bridge_reconnects", bool(wait_for(lambda: s.settings()["connected"], 6)))
    s.until(wa, m32.live)

    # A restarted shell adopts and restores leftover geometry.
    c("choice", wa, "reflow")
    c("minimize", wa)
    s.settle(wa, lambda p: p["reflowed"])
    s.host.crash()
    s.host.start()
    c.wait_ready(20)
    c("pointer", 0)
    wait_for(lambda: same(geometry(wa), rect), 6)
    s.check("restarted_shell_restores_leftover", same(geometry(wa), rect), geometry=geometry(wa))
    c("restore", wa)
    s.settle(wa)

    # Shell crash in flight.
    s.settings("duration", 1500)
    time.sleep(0.4)
    c("minimize", wa)
    time.sleep(0.4)
    s.host.crash()
    time.sleep(2.0)
    s.check("crash_in_flight_ends_effect", EFFECT not in effects("activeEffects"))
    m32.on_window(wa, "w.minimized = false;")
    time.sleep(0.5)
    s.check("window_usable_after_crash", not window_state(wa)["minimized"] and same(geometry(wa), rect))
    s.host.start()
    c.wait_ready(20)
    s.expect("shell_recovers_after_crash", wa, m32.live)
    s.drop(a)


# ---------------------------------------------------------------- compatibility

COMPAT = ("konsole", "dolphin", "firefox", "mpv", "kate", "gtk", "cube", "swarm", "field", "kcalc")


def dbus(service, path, iface, method, *args):
    r = subprocess.run(["busctl", "--user", "--json=short", "call", service, path, iface, method, *args],
                       capture_output=True, text=True, timeout=5)
    if r.returncode:
        return None
    return json.loads(r.stdout)["data"] if r.stdout.strip() else []


def app_state(s, name, wid):
    proc = s.apps.procs[name]
    w = s.win(wid)
    if name == "firefox":
        m = re.search(r"scroll=(\d+) card=(\d+) width=(\d+)", w["title"])
        return dict(zip(("scroll", "card", "width"), map(int, m.groups()))) if m else {"title": w["title"]}
    if name == "konsole":
        service = f"org.kde.konsole-{proc.pid}"
        tree = subprocess.run(["busctl", "--user", "--list", "tree", service], capture_output=True, text=True).stdout
        session = next((l.strip() for l in tree.splitlines() if l.strip().startswith("/Sessions/")), None)
        if not session:
            return {}
        iface = "org.kde.konsole.Session"
        out = {}
        v = dbus(service, session, iface, "getAllDisplayedText")
        if v:
            text = v[0]
            out["displayed"] = "\n".join(text) if isinstance(text, list) else text
        v = dbus(service, session, iface, "getDisplayedText", "ii", "0", "0")
        if v:
            text = v[0]
            out["first_line"] = "\n".join(text) if isinstance(text, list) else text
        return out
    if name == "mpv":
        app = s.apps.bench["mpv"]
        return {"vo": app.get("current-vo"), "configured": app.get("vo-configured"), "pos": app.get("time-pos"),
                "drops": app.get("frame-drop-count"), "size": app.get("osd-dimensions")}
    if name in ("cube", "swarm", "field"):
        app = s.apps.bench[name]
        frames = [e for e in app.read() if e["event"] == "frames"]
        last = frames[-1] if frames else {}
        fps = last.get("count", 0) / last["span"] if last.get("span") else None
        return {"fps": round(fps, 1) if fps else None, "size": last.get("size"), "alive": proc.poll() is None}
    if name == "kate":
        return {"title": w["title"]}
    return {"title": w["title"]}


def difference(a, b, rect):
    """Share of pixels inside rect that changed noticeably."""
    if not a or not b:
        return None
    try:
        from PIL import Image, ImageChops
    except ImportError:
        return None
    x, y, w, h = map(int, rect)
    box = (x, y, x + w, y + h)
    ia = Image.open(a).convert("L").crop(box)
    ib = Image.open(b).convert("L").crop(box)
    hist = ImageChops.difference(ia, ib).histogram()
    return round(sum(hist[24:]) / (w * h), 4)


def cpu_of(pid):
    procs = measure.processes()
    total = 0.0
    for p, (_, _, cpu, reaped) in procs.items():
        q = p
        while q in procs and q > 1:
            if q == pid:
                total += cpu + reaped
                break
            q = procs[q][1]
    return total


def compat(s):
    c = s.control
    W, H = s.size
    rect = (40, 30, int(W * 0.75), int((H - 136) * 0.88))
    out = {}
    names = s.args.apps.split(",") if s.args.apps else COMPAT
    for name in names:
        try:
            wid = s.launch(name, compat=True, size=(rect[2], rect[3]))
        except workloads.Unsupported as error:
            out[name] = {"skipped": str(error)}
            print(name, "skipped", error, flush=True)
            continue
        proc = s.apps.procs[name]
        time.sleep(2.5 if name == "firefox" else 1.2)
        for _ in range(3):
            place(wid, *rect)
            if wait_for(lambda: same(geometry(wid), rect), 1.0):
                break
        time.sleep(2.5 if name == "firefox" else 1.2)
        before = geometry(wid)
        state0 = app_state(s, name, wid)
        shot0 = screenshot(f"{name}-before")
        c("choice", wid, "reflow")
        streams = s.preview(wid)["streams"]
        cpu0, t0 = cpu_of(proc.pid), time.monotonic()
        c("minimize", wid)
        p = s.settle(wid, lambda p: p["reflowed"] or p["fallback"], 8)
        cpu1, t1 = cpu_of(proc.pid), time.monotonic()
        time.sleep(1.5)
        during = geometry(wid)
        state1 = app_state(s, name, wid)
        pv = s.preview(wid)
        shot1 = screenshot(f"{name}-reflowed")
        c("restore", wid)
        wait_for(lambda: not s.win(wid)["minimized"], 6)
        q = s.settle(wid, timeout=8)
        time.sleep(1.5)
        after = geometry(wid)
        state2 = app_state(s, name, wid)
        shot2 = screenshot(f"{name}-after")
        rec = {
            "app_id": s.win(wid)["app_id"],
            "min": p["min"], "max": p["max"], "resizable": p["resizable"],
            "before": before, "requested": p["requested"] if p["reflowed"] or p["requested"][0] else p["target"],
            "during": during, "after": after,
            "reflowed": p["reflowed"], "reason": p["reason"], "reason_after": q["reason"],
            "settle_ms": p["settle_ms"], "restore_ms": q["restore_ms"],
            "restore_error": max(abs(i - j) for i, j in zip(before, after)),
            "resize_cpu_ms": round((cpu1 - cpu0) * 1000), "resize_span_ms": round((t1 - t0) * 1000),
            "preview_source": pv["source"], "streams_created": s.preview(wid)["streams"] - streams,
            "state_before": state0, "state_during": state1, "state_after": state2,
            "pixel_change": difference(shot0, shot2, before),
            "screenshots": [x.name for x in (shot0, shot1, shot2) if x],
        }
        out[name] = rec
        brief = {k: rec[k] for k in ("min", "before", "during", "after", "reflowed", "reason", "reason_after",
                                     "settle_ms", "restore_error", "pixel_change")}
        print(name, json.dumps(brief), flush=True)
        s.check(f"{name}_restores_geometry", rec["restore_error"] <= 2, error=rec["restore_error"])
        c("close", wid)
        wait_for(lambda: s.win(wid) is None, 4)
        s.apps.stop(name)
        wait_for(lambda: not c.windows(), 5)
    return out


# ---------------------------------------------------------------- performance

def sample(s, seconds, action=None):
    c = s.control
    sources = {p.pid: n for n, p in s.apps.procs.items()}
    sources.update({p.proc.pid: f"probe{p.id}" for p in s.probes})
    pv0 = measure.preview_table(c.windows(), "scheduled")
    mon0 = m32.monitor()
    p0, t0, wall0 = measure.processes(), time.monotonic(), time.time()
    if action:
        action()
    time.sleep(max(0.0, seconds - (time.monotonic() - t0)))
    p1, dt, wall1 = measure.processes(), time.monotonic() - t0, time.time()
    mon1 = m32.monitor()
    windows = c.windows()
    pv1 = measure.preview_table(windows, "scheduled")
    groups, owners, _ = measure.account(p0, p1, dt, sources, set(), os.getpid())
    infra = {k: groups.get(k, {"cpu_pct": 0.0, "pss_mib": 0.0}) for k in measure.INFRA}
    srcs = {n: groups.get(n, {"cpu_pct": 0.0, "pss_mib": 0.0}) for n in sources.values()}
    records = measure.window_records(mon0, mon1, pv0, pv1, owners, sources, dt, True)
    return {
        "seconds": round(dt, 2),
        "infrastructure": infra,
        "sources": srcs,
        "session": {"cpu_pct": round(sum(g["cpu_pct"] for g in groups.values()), 1),
                    "pss_mib": round(sum(g["pss_mib"] for g in groups.values()), 1)},
        "previews": measure.preview_totals(pv0, pv1, dt),
        "streams_created": sum(v.get("streams", 0) - pv0.get(k, {}).get("streams", 0) for k, v in pv1.items()),
        "windows": records,
        "_span": [wall0, wall1],
        "_owners": owners,
    }


def pacing(start):
    return json.loads(m31.kwin("/BlackSwanMonitor", "org.blackswan.Monitor", "pacing", "b",
                               "true" if start else "false")[0])


def perf(s):
    c = s.control
    result = {"transitions": {}, "steady": {}, "cycling": {}}
    ids = {}
    for name in ("cube", "mpv", "konsole"):
        ids[name] = s.launch(name, size=(800, 450))
    for i, wid in enumerate(ids.values()):
        place(wid, 40 + 60 * i, 20 + 20 * i, 800, 450)
    time.sleep(2)

    target = ids["cube"]
    for label, mode in (("scale", "scale"), ("reflow", "reflow")):
        c("choice", target, mode)
        down, up = [], []
        for _ in range(5):
            pacing(True)
            c("minimize", target)
            time.sleep(0.3)
            down += pacing(False)
            s.settle(target)
            time.sleep(0.5)
            pacing(True)
            c("restore", target)
            wait_for(lambda: not s.win(target)["minimized"], 4, 0.01)
            time.sleep(0.3)
            up += pacing(False)
            s.settle(target)
            time.sleep(0.5)
        result["transitions"][label] = {"minimize": workloads.frame_times(down), "restore": workloads.frame_times(up)}
        print(label, json.dumps(result["transitions"][label]), flush=True)
    c("choice", target, "default")
    # Both shells are sampled from a fresh start with the windows already open.
    s.host.stop()
    s.host.start()
    c.wait_ready(20)
    c("pointer", 0)
    wait_for(lambda: s.settings()["connected"], 6)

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
        result["steady"][mode] = sample(s, 6)
        for wid in ids.values():
            c("restore", wid)
        time.sleep(2)
        result["cycling"][mode] = sample(s, 8, cycle)
        time.sleep(1.5)
        for kind in ("steady", "cycling"):
            r = result[kind][mode]
            print(kind, mode, json.dumps({"session": r["session"], "infra": r["infrastructure"],
                                          "previews": r["previews"], "streams": r["streams_created"]}), flush=True)

    # The M3.2 shell as the baseline, with the same windows.
    s.host.stop()
    base = m32.ScheduledHost()
    base.start()
    c.wait_ready(20)
    c("pointer", 0)
    for wid in ids.values():
        c("minimize", wid)
    time.sleep(7)
    result["steady"]["m32"] = sample(s, 6)
    for wid in ids.values():
        c("restore", wid)
    time.sleep(2)
    result["cycling"]["m32"] = sample(s, 8, cycle)
    for kind in ("steady", "cycling"):
        r = result[kind]["m32"]
        print(kind, "m32", json.dumps({"session": r["session"], "infra": r["infrastructure"],
                                       "previews": r["previews"], "streams": r["streams_created"]}), flush=True)
    base.stop()
    return result


# ---------------------------------------------------------------- interactive

def interactive(args):
    host = PresentationHost(args, test=False)
    host.start()
    apps = Apps()
    try:
        if args.demo:
            W, H = (int(v) for v in args.size.split("x"))
            names = ("konsole", "dolphin", "firefox", "mpv", "cube")
            for name in names:
                try:
                    apps.launch(name, size=(int(W * 0.45), int(H * 0.45)))
                except workloads.Unsupported as error:
                    print(f"skipped {name}: {error}", flush=True)
            w, h = max(int(W * 0.6), min(W, 800)), int((H - 136) * 0.75)
            spots = {proc.pid: [int((W - w) * (0.05 + 0.22 * i)), int((H - 136 - h) * (0.1 + 0.18 * i))]
                     for i, proc in enumerate(apps.procs.values())}
            script = (f"const spots = {json.dumps(spots)}; for (const w of workspace.windowList()) "
                      f"if (w.normalWindow && spots[w.pid]) {{ const p = spots[w.pid]; w.setMaximize(false, false); "
                      f"w.frameGeometry = {{x: p[0], y: p[1], width: {w}, height: {h}}}; }}")
            for _ in range(3):
                time.sleep(1)
                m31.kwin_script(script)
        print("Session running. Left click a preview to activate or minimize, right click to choose "
              "Default, Scale or Reflow, middle click to close. Stop with Ctrl+C.", flush=True)
        while host.proc.poll() is None:
            time.sleep(0.5)
    finally:
        apps.stop_all()
        host.stop()
    return 0


def inner(args):
    if args.mode == "run":
        return interactive(args)
    s = Suite(args)
    result = {"mode": args.mode, "size": args.size, "session": "headless" if args.headless else "nested"}
    try:
        s.start()
        if args.mode == "test":
            integration(s)
        elif args.mode == "compat":
            result["compat"] = compat(s)
        elif args.mode == "perf":
            result["perf"] = perf(s)
    except Exception as error:  # reported as a failed run
        import traceback
        traceback.print_exc()
        result["error"] = f"{type(error).__name__}: {error}"
    finally:
        result["checks"] = s.checks
        (RUN / "m33.json").write_text(json.dumps(result, indent=2) + "\n")
        s.cleanup()
    failed = [k for k, v in s.checks.items() if not v["ok"]]
    print(json.dumps({"passed": len(s.checks) - len(failed), "failed": failed, "error": result.get("error")}))
    return 1 if failed or "error" in result else 0


def build(args):
    """Rebuild only what this mode needs, without reconfiguring an existing build."""
    shell = ROOT / "build/custom-shell"
    if args.mode == "run":
        if (shell / "CMakeCache.txt").exists():
            m32.builder.cmake_build(shell, "blackswan-shell", stdout=subprocess.DEVNULL)
        else:
            m32.builder.build("shell")
        if args.demo and not (ROOT / "build/workloads/glwork").exists():
            m32.builder.build("workloads")
        return
    m32.builder.build("shell", "tests", "monitor")
    if args.mode in ("compat", "perf"):
        m32.builder.build("workloads")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("mode", choices=["build", "run", "test", "compat", "perf"])
    parser.add_argument("--demo", action="store_true", help="open representative applications")
    parser.add_argument("--debug", action="store_true", help="show badges and presentation controls")
    parser.add_argument("--no-animations", action="store_true", help="disable transitions")
    parser.add_argument("--size", default="1280x720")
    parser.add_argument("--headless", action="store_true")
    parser.add_argument("--apps", help="comma-separated applications for compat")
    parser.add_argument("--results", type=Path)
    parser.add_argument("--no-build", action="store_true")
    parser.add_argument("--inside", action="store_true", help=argparse.SUPPRESS)
    argv = sys.argv[1:]
    args = parser.parse_args(argv)
    if not re.fullmatch(r"\d+x\d+", args.size):
        parser.error("--size must be WIDTHxHEIGHT")
    if args.inside:
        return inner(args)
    if args.mode == "build":
        m32.builder.build("shell", "tests", "monitor", "workloads")
        return 0
    filename = f"presentation-{args.mode}-{args.size}.json"
    out = m32.result_files.reserve_or_exit(args.results, filename) if args.results else None
    if not args.no_build:
        build(args)
    if not (ROOT / "build/custom-shell/blackswan-shell").exists():
        sys.exit("the shell is not built; run m33.py build")
    name = f"m33-{args.mode}-{args.size}-{time.strftime('%Y%m%d-%H%M%S')}"
    cmd = [sys.executable, str(ROOT / "tools/sandbox.py"), "kwin", "--name", name,
           "--size", args.size, "--env", "KDE_FULL_SESSION=true", "--setup", "src/platform/kwin/setup.sh"]
    if args.headless:
        cmd.append("--headless")
    if args.mode != "run":
        cmd += ["--env", "QT_PLUGIN_PATH=/home/repo/build/workloads/monitor/plugins", "--timeout", "900"]
    cmd += ["--", "python3", "/home/repo/tests/desktop/m33.py", "--inside", *argv]
    gpu = measure.Gpu(name) if args.mode == "perf" else None
    if gpu:
        with gpu:
            code = m3.run_sandbox(cmd)
    else:
        code = m3.run_sandbox(cmd)
    run = ROOT / ".sandbox" / name
    produced = run / "m33.json"
    if produced.exists():
        data = json.loads(produced.read_text())
        if gpu and "perf" in data:
            for kind in ("steady", "cycling"):
                for s in data["perf"][kind].values():
                    gpu.attach(s)
            produced.write_text(json.dumps(data, indent=2) + "\n")
        if out:
            m32.result_files.copy_new(produced, out)
            shots = run / "shots"
            if shots.exists():
                dest = m32.result_files.shots_for(out)
                dest.mkdir(parents=True)
                for f in sorted(shots.iterdir()):
                    shutil.copy2(f, dest / f.name)
    return code


if __name__ == "__main__":
    sys.exit(main())
