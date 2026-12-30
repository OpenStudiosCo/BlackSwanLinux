#!/usr/bin/env python3
"""Check the Black Swan shell inside a running Ubuntu desktop session.

Runs in the guest and is driven by run_tests.py. Screenshots and input are
requested from the host with an "@host" line and answered on stdin.
"""

import argparse
import colorsys
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RUN = Path(tempfile.mkdtemp(prefix="blackswan-vm-"))
(RUN / "logs").mkdir()
os.environ.update(BLACKSWAN_REPO=str(ROOT), BLACKSWAN_RUN=str(RUN))
sys.path[:0] = [str(ROOT / p) for p in ("tools", "experiments/kwin-native", "tests/desktop",
                                        "benchmarks/scripts")]
import m31  # noqa: E402
import m32  # noqa: E402
import m33  # noqa: E402
import m340  # noqa: E402
import measure  # noqa: E402
import workloads  # noqa: E402
from m3_control import Control  # noqa: E402
from m3_hosts import has_name, kwin_script, scripting, spawn  # noqa: E402
from scenario import Probe, kwin, run  # noqa: E402

PREFIX = Path("/usr/local/lib/blackswan")
LAUNCHER = "/usr/local/bin/blackswan-shell"
SUPERVISOR = str(PREFIX / "bin/session")
ENTRY = Path("/usr/share/applications/com.openstudiosco.blackswan.shell.desktop")
CHANNEL = (ROOT / "src/shell/qml/TestChannel.qml").as_uri()
LOCK = "org.freedesktop.ScreenSaver"
STANDARD_LOCKER = Path("/usr/share/plasma/shells/org.kde.plasma.desktop/contents/lockscreen/LockScreen.qml")
DARK = m340.scheme(ROOT / m340.SCHEMES / "BlackSwanDark.colors")
SURFACE_RGB = tuple(m340.rgb(DARK, "Colors:Window", "BackgroundNormal"))
# Theme.desktop is the surface mixed with a tenth of the text colour.
DESKTOP_RGB = tuple(round(a + (b - a) * 0.1) for a, b in zip(SURFACE_RGB, m340.rgb(DARK, "Colors:Window",
                                                                                   "ForegroundNormal")))
SHELL = PREFIX / "shell/PresentationShell.qml"
BAR = 136


def host(action, **args):
    print("@host " + json.dumps({"action": action, **args}), flush=True)
    return json.loads(sys.stdin.readline())


def wait(predicate, timeout=10.0, step=0.2):
    deadline = time.monotonic() + timeout
    while True:
        value = predicate()
        if value or time.monotonic() >= deadline:
            return value
        time.sleep(step)


def pids(comm):
    return [int(p) for p in run("pgrep", "-u", str(os.getuid()), "-x", comm).stdout.split()]


def supervisors():
    found = run("pgrep", "-u", str(os.getuid()), "-f", f"^/bin/sh {SUPERVISOR}$").stdout.split()
    # The script's watcher subshell shares its command line.
    return [p for p in found if run("ps", "-o", "ppid=", "-p", p).stdout.strip() not in found]


def environ(pid):
    data = Path(f"/proc/{pid}/environ").read_bytes().split(b"\0")
    return dict(item.decode(errors="replace").split("=", 1) for item in data if b"=" in item)


def owner(name):
    r = run("busctl", "--user", "call", "org.freedesktop.DBus", "/org/freedesktop/DBus", "org.freedesktop.DBus",
            "GetConnectionUnixProcessID", "s", name)
    return int(r.stdout.split()[1]) if r.returncode == 0 else None


def comm(pid):
    return Path(f"/proc/{pid}/comm").read_text().strip() if pid else None


def session_id():
    for line in run("loginctl", "list-sessions", "--no-legend").stdout.splitlines():
        sid = line.split()[0]
        if run("loginctl", "show-session", sid, "-p", "Seat", "--value").stdout.strip() == "seat0":
            return sid
    raise RuntimeError("no graphical logind session")


def locked_hint(sid):
    return run("loginctl", "show-session", sid, "-p", "LockedHint", "--value").stdout.strip() == "yes"


def lock_active():
    r = run("busctl", "--user", "call", LOCK, "/ScreenSaver", LOCK, "GetActive")
    return r.stdout.strip() == "b true" if r.returncode == 0 else None


def streams():
    return [s for s in m31.capture_streams() if s.startswith("blackswan-shell")]


def attach():
    """Take over the environment of the running graphical session."""
    if not wait(lambda: has_name("org.kde.KWin"), 60, 0.5):
        raise RuntimeError("KWin did not start")
    env = {}

    def ready():
        env.clear()
        for line in run("systemctl", "--user", "show-environment").stdout.splitlines():
            key, _, value = line.partition("=")
            env[key] = value
        return "WAYLAND_DISPLAY" in env
    if not wait(ready, 30, 0.5):
        raise RuntimeError("the session did not export WAYLAND_DISPLAY")
    for key in ("WAYLAND_DISPLAY", "DISPLAY", "XAUTHORITY", "XDG_CURRENT_DESKTOP", "XDG_SESSION_DESKTOP",
                "XDG_SESSION_TYPE", "XDG_MENU_PREFIX", "XDG_DATA_DIRS", "XDG_CONFIG_DIRS", "KDE_FULL_SESSION",
                "KDE_SESSION_VERSION", "KWIN_COMPOSE", "QT_WAYLAND_RECONNECT"):
        if key in env:
            os.environ[key] = env[key]
    os.environ["QT_QPA_PLATFORM"] = "wayland"
    return env


def compositor():
    info = kwin("/KWin", "org.kde.KWin", "supportInformation")[0]

    def field(name):
        m = re.search(rf"^{name}: (.*)$", info, re.M)
        return m[1].strip() if m else None
    size = re.search(r"^Geometry: \d+,\d+,(\d+)x(\d+)$", info, re.M)
    return {"kwin": field("KWin version"), "compositing": field("Compositing Type"),
            "renderer": field("OpenGL renderer string"), "output": [int(size[1]), int(size[2])] if size else None,
            "cursor_theme": field("themeName")}


class Windows:
    """Receives window lists from a KWin script over D-Bus."""

    XML = """<node><interface name="org.blackswan.SessionTest">
      <method name="report"><arg type="s" direction="in"/></method></interface></node>"""

    def __init__(self):
        from gi.repository import Gio, GLib
        self.GLib = GLib
        self.bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        self.reply = None
        info = Gio.DBusNodeInfo.new_for_xml(self.XML).interfaces[0]
        self.bus.register_object("/SessionTest", info, self._call, None, None)
        threading.Thread(target=GLib.MainLoop().run, daemon=True).start()

    def _call(self, _bus, _sender, _path, _iface, _method, args, invocation):
        self.reply = json.loads(args.unpack()[0])
        invocation.return_value(None)

    def list(self):
        self.reply = None
        kwin_script(f"""
const out = workspace.windowList().map(w => ({{
  id: String(w.internalId), title: w.caption, pid: w.pid, app: w.resourceClass,
  geometry: [w.frameGeometry.x, w.frameGeometry.y, w.frameGeometry.width, w.frameGeometry.height],
  desktop: w.desktopWindow, dock: w.dock, normal: w.normalWindow, layer: w.layer,
  minimized: w.minimized, active: w.active, fullscreen: w.fullScreen }}));
callDBus("{self.bus.get_unique_name()}", "/SessionTest", "org.blackswan.SessionTest", "report", JSON.stringify(out));
""")
        if wait(lambda: self.reply is not None, 5, 0.05) is False:
            raise RuntimeError("KWin script returned no window list")
        return self.reply

    def find(self, title):
        return next((w for w in self.list() if w["title"] == title), None)

    def of(self, pid):
        return [w for w in self.list() if w["pid"] == pid]


def probe_rgb(i):
    return tuple(round(c * 255) for c in colorsys.hsv_to_rgb((i * 0.13) % 1, 0.8, 0.9))


def distance(a, b):
    return sum((x - y) ** 2 for x, y in zip(a, b)) ** 0.5


class Shell:
    """A shell started by the test through the installed launcher."""

    def __init__(self, control, harness=True, binary=None):
        self.control, self.harness, self.binary = control, harness, binary
        self.proc = None

    def start(self):
        env = dict(os.environ)
        env.pop("BLACKSWAN_SANDBOX_LOCK", None)
        if self.harness:
            env["BLACKSWAN_TEST_HARNESS"] = CHANNEL
        if self.binary:
            env.update(QML_IMPORT_PATH=str(PREFIX / "imports"), QML2_IMPORT_PATH=str(PREFIX / "imports"))
            cmd = [str(self.binary), str(SHELL)]
        else:
            cmd = [LAUNCHER]
        self.proc = spawn("shell", cmd, env)
        if self.harness:
            self.control.wait_ready(30)
        return self

    def stop(self):
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(8)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait()


class Test(m32.Suite):
    def __init__(self, session):
        self.session = session
        self.control = Control()
        self.host = Shell(self.control)
        self.probes = []
        self.apps = []
        self.checks = {}
        self.info = {}
        self.env = attach()
        self.sid = session_id()
        self.windows = Windows()
        self.comp = wait(lambda: (c := compositor())["output"] and c, 20, 0.5) or compositor()
        self.info["compositor"] = self.comp
        self.W, self.H = self.comp["output"]

    def shot(self, name, points=()):
        return host("screenshot", name=f"{self.session}-{self.W}x{self.H}-{name}", points=list(points))

    def taskbar(self):
        docks = [w["geometry"] for w in self.windows.of(self.host.proc.pid) if w["dock"]]
        closed = [g for g in docks if g[3] == BAR]
        return (closed or docks)[0]

    def by_pid(self, pid, timeout=15):
        return wait(lambda: next((w for w in self.control.windows() if w["pid"] == pid), None), timeout)

    def app(self, name, cmd):
        proc = spawn(name, cmd, dict(os.environ))
        self.apps.append(proc)
        return proc

    def close_apps(self):
        for p in self.probes:
            p.stop()
        self.probes.clear()
        for a in self.apps:
            if a.poll() is None:
                a.terminate()
                try:
                    a.wait(5)
                except subprocess.TimeoutExpired:
                    a.kill()
        self.apps.clear()

    def updates(self, wid, seconds=1.5):
        a = self.preview(wid, True)
        time.sleep(seconds)
        b = self.preview(wid, True)
        return a["hash"] != b["hash"] and b["shown"] > a["shown"], b

    def lock(self):
        run("loginctl", "lock-session", self.sid)
        return wait(lambda: lock_active() and locked_hint(self.sid), 10)

    def unlock(self):
        run("loginctl", "unlock-session", self.sid)
        return wait(lambda: lock_active() is False and not locked_hint(self.sid), 10)


def session_checks(t):
    c = t.comp
    t.check("kwin_running", bool(pids("kwin_wayland")), version=c["kwin"])
    t.check("opengl_compositing", c["compositing"] == "OpenGL", renderer=c["renderer"])
    t.check("pipewire_running", bool(pids("pipewire")) and bool(pids("wireplumber")))
    lock_owner = owner(LOCK)
    t.check("lock_service_owned_by_kwin", comm(lock_owner) == "kwin_wayland", owner=comm(lock_owner))
    t.check("desktop_entry_installed", ENTRY.exists() and f"Exec={PREFIX}/bin/blackswan-shell" in ENTRY.read_text())
    t.check("presentation_shell_launched", "shell/PresentationShell.qml" in Path(LAUNCHER).read_text()
            and SHELL.exists() and (PREFIX / "platform/kwin/geometry.js").exists())
    t.check("scheduled_shell_retained", (PREFIX / "shell/ScheduledShell.qml").exists())
    t.check("colour_schemes_installed", all(Path(f"/usr/share/color-schemes/BlackSwan{n}.colors").exists()
                                            for n in ("Dark", "Light")))
    fonts = [f for f in ("Noto Sans", "Hack") if run("fc-list", f, "family").stdout.strip()]
    t.check("kde_fonts_installed", fonts == ["Noto Sans", "Hack"], fonts=fonts)
    t.check("emoji_font_installed", bool(run("fc-list", "Noto Color Emoji", "family").stdout.strip()))
    if t.session == "plasma":
        t.check("plasmashell_running", bool(wait(lambda: pids("plasmashell"), 30)))
        time.sleep(5)
    else:
        t.check("no_plasmashell", not pids("plasmashell"))
        t.check("session_selectable", Path("/usr/share/wayland-sessions/blackswan.desktop").exists())
        desktop = run("loginctl", "show-session", t.sid, "-p", "Desktop", "--value").stdout.strip()
        t.info["logind_desktop"] = desktop


def normal_session(t):
    """Observe the shell as installed, without the test harness."""
    if t.session == "blackswan":
        shell = wait(lambda: pids("blackswan-shell"), 30)
        t.check("shell_started_by_session", bool(shell))
        if not shell:
            raise RuntimeError("the session did not start the shell")
        pid = shell[0]
        env = environ(pid)
        t.check("shell_environment", env.get("QML_IMPORT_PATH") == f"{PREFIX}/imports"
                and env.get("QT_QPA_PLATFORM") == "wayland" and env.get("XDG_MENU_PREFIX") == "plasma-"
                and "BLACKSWAN_TEST_HARNESS" not in env and "BLACKSWAN_SANDBOX_LOCK" not in env,
                desktop=env.get("XDG_CURRENT_DESKTOP"), kwin_compose=env.get("KWIN_COMPOSE"))
        cmdline = Path(f"/proc/{pid}/cmdline").read_bytes().split(b"\0")
        t.check("session_runs_presentation_shell", str(SHELL).encode() in cmdline)
        t.check("desktop_entry_precedes_session", ENTRY.stat().st_mtime < time.time() - uptime())
        plain = None
    else:
        plain = Shell(t.control, harness=False).start()
        pid = plain.proc.pid
    surfaces = wait(lambda: t.windows.of(pid) if len(t.windows.of(pid)) >= 2 else None, 15) or []
    desk = next((w for w in surfaces if w["desktop"]), None)
    bar = next((w for w in surfaces if w["dock"]), None)
    t.check("desktop_surface", desk and desk["geometry"] == [0, 0, t.W, t.H], geometry=desk and desk["geometry"],
            desktop=desk and desk["desktop"])
    t.check("taskbar_surface", bar and bar["geometry"][3] == BAR and bar["geometry"][2] == t.W - 24,
            geometry=bar and bar["geometry"], dock=bar and bar["dock"])
    if t.session == "blackswan":
        t.check("taskbar_at_bottom", bar and bar["geometry"][1] == t.H - BAR)
        rgb = t.shot("desktop", [(10, 10)])["pixels"][0]
        t.check("desktop_rendered", distance(rgb, DESKTOP_RGB) < 6, rgb=rgb)
        if bar:
            # The empty taskbar is the Services button with a margin of surface around it.
            chrome = t.shot("empty-taskbar", [(int(bar["geometry"][0] + bar["geometry"][2] / 2),
                                               int(bar["geometry"][1] + 20))])["pixels"][0]
            t.check("empty_taskbar_visible", distance(chrome, SURFACE_RGB) < 6, rgb=chrome)
    else:
        plasma = pids("plasmashell")[0]
        others = [{k: w[k] for k in ("title", "geometry", "desktop", "dock", "layer")} for w in t.windows.of(plasma)]
        t.info["plasma_surfaces"] = others
        t.info["blackswan_surfaces"] = [{k: w[k] for k in ("title", "geometry", "layer")} for w in surfaces]
        rgb = t.shot("desktop", [(10, 10)])["pixels"][0]
        t.info["desktop_pixel"] = rgb

    probe = Probe(0, "--static")
    probe.ready()
    t.probes.append(probe)
    t.check("application_launches", bool(wait(lambda: t.windows.find("BlackSwanProbe 0"), 10)))
    found = wait(streams, 10)
    t.check("capture_stream_without_harness", bool(found), streams=found)
    time.sleep(1.5)
    if bar:
        x, y, w, h = bar["geometry"]
        rgb = t.shot("probe", [(int(x + w / 2), int(y + 60))])["pixels"][0]
        t.check("preview_visible_without_harness", distance(rgb, probe_rgb(0)) < 90, rgb=rgb, expected=probe_rgb(0))

    if t.session == "blackswan":
        os.kill(pid, signal.SIGTERM)
        new = wait(lambda: [p for p in pids("blackswan-shell") if p != pid], 15)
        t.check("session_restarts_shell", bool(new))
        t.check("application_survives_shell_restart", probe.proc.poll() is None
                and bool(t.windows.find("BlackSwanProbe 0")))
        t.check("capture_after_shell_restart", bool(wait(streams, 15)))
        host("keys", keys=["ctrl", "alt", "t"])
        konsole = wait(lambda: pids("konsole"), 10)
        t.check("terminal_shortcut", bool(konsole))
        for p in konsole or []:
            os.kill(p, signal.SIGTERM)
        pause_supervisor()
    else:
        plain.stop()
    t.close_apps()
    wait(lambda: not streams(), 5)


def uptime():
    return float(Path("/proc/uptime").read_text().split()[0])


def pause_supervisor():
    """Hold the session's supervisor so that the test can run its own shell."""
    for p in supervisors():
        os.kill(int(p), signal.SIGSTOP)
    for p in pids("blackswan-shell"):
        os.kill(p, signal.SIGTERM)
    wait(lambda: not pids("blackswan-shell"), 8)


def permissions(t):
    copy = RUN / "blackswan-shell"
    shutil.copy2(PREFIX / "bin/blackswan-shell", copy)
    probe = Probe(1, "--static")
    probe.ready()
    t.probes.append(probe)
    other = Shell(t.control, binary=copy).start()
    time.sleep(3)
    listed = t.control.windows()
    t.check("undeclared_executable_lists_nothing", not listed and not streams(), windows=len(listed))
    other.stop()
    t.close_apps()


def click_item(t, rect):
    bar = t.taskbar()
    host("click", x=int(bar[0] + rect[0] + rect[2] / 2), y=int(bar[1] + rect[1] + rect[3] / 2), size=[t.W, t.H])


def services_pointer_checks(t):
    c = t.control
    listing = c("list")
    t.check("services_empty_desktop", listing.get("visible") and not listing.get("windows"))
    state = c("services", "list")
    ids = [app.get("id") for app in state.get("applications") or []]
    t.info["services_applications"] = ids
    t.check("services_apps_available", "konsole" in ids, ids=ids)
    t.check("services_omits_missing", all(app.get("name") for app in state.get("applications") or []))
    click_item(t, state["button"])
    opened = wait(lambda: c("services", "list") if c("services", "list").get("open") else None, 5)
    t.check("services_click_opens_drawer", bool(opened), state=opened)
    t.shot("services-drawer")
    host("keys", keys=["esc"])
    closed = wait(lambda: not c("services", "list").get("open"), 5)
    t.check("services_escape_closes", bool(closed))
    click_item(t, c("services", "list")["button"])
    wait(lambda: c("services", "list").get("open"), 5)
    opened = c("services", "list")
    outside = [opened["drawer"][0] + opened["drawer"][2] + 40, 12, 8, 8] if opened.get("drawer") else [20, 12, 8, 8]
    click_item(t, outside)
    t.check("services_outside_click_closes", bool(wait(lambda: not c("services", "list").get("open"), 5)))
    click_item(t, c("services", "list")["button"])
    def drawer_open():
        state = c("services", "list")
        return state if state.get("open") else None
    opened = wait(drawer_open, 5)
    row = next((item["rect"] for item in (opened or {}).get("rows") or [] if item.get("id") == "konsole"), None)
    t.check("services_konsole_row", bool(row), row=row)
    if row:
        click_item(t, row)
    konsole = wait(lambda: pids("konsole"), 10)
    t.check("services_mouse_launches_konsole", bool(konsole) and not c("services", "list").get("open"),
            pids=konsole)
    t.check("services_launch_preview", bool(wait(lambda: c.windows(), 10)))
    for pid in konsole or []:
        os.kill(pid, signal.SIGTERM)
    wait(lambda: not pids("konsole") and not c.windows(), 8)
    c("services", "close")
    t.close_apps()


def presentation_checks(t):
    c = t.control
    state = wait(lambda: (p := c("presentation", "list")["presentation"])["connected"] and p, 10)
    t.check("geometry_bridge_connected", bool(state))
    t.check("flight_effect_installed", m33.EFFECT in m33.effects("listOfEffects"))
    # KWin turns animations off on software renderers.
    t.animations = m31.effect("isEffectSupported", m33.EFFECT)[0]
    t.info["kwin_animations"] = t.animations
    if t.animations:
        wait(lambda: c("presentation", "list")["presentation"]["effect"], 10)
    state = c("presentation", "list")["presentation"]
    loaded = m33.EFFECT in m33.effects()
    t.check("flight_follows_kwin_animations", loaded == t.animations and state["effect"] == t.animations
            and (state["flight"] > 0) == t.animations, animations=t.animations, loaded=loaded)
    theme = m340.theme(t)
    t.info["theme"] = theme
    t.check("kde_default_fonts", theme["font"] == "Noto Sans" and theme["fixed_font"] == "Hack",
            font=theme["font"], fixed=theme["fixed_font"])
    if t.session == "blackswan":
        t.check("dark_scheme_default", theme["scheme"] == "BlackSwanDark" and m340.matches(theme, DARK),
                scheme=theme["scheme"])


def presentation_window_checks(t, wid):
    c = t.control

    def win():
        return next((w for w in c.windows() if w["id"] == wid), {})

    def pres():
        return win().get("presentation", {})
    if t.animations:
        p = wait(lambda: (q := pres()).get("known") and q.get("published", "0,0,0,0") != "0,0,0,0" and q, 10) or pres()
        t.check("preview_geometry_published", p.get("publishes") and p.get("published", "0,0,0,0") != "0,0,0,0",
                published=p.get("published"))
    else:
        p = wait(lambda: (q := pres()).get("known") and q, 10) or pres()
        t.check("window_known_to_presentation", p.get("known") and not p.get("publishes"))
    m33.place(wid, 80, 40, 900, 500)
    time.sleep(1)
    before = t.windows.find(win()["title"])["geometry"]
    c("menu", wid, "open")
    time.sleep(0.8)
    layout = c("menu", wid)["layout"]
    x, y, w, h = layout["rect"]
    ww, wh = layout["window"]
    t.check("presentation_menu_fits", layout["open"] and x >= 0 and y >= 0 and x + w <= ww + 0.5 and y + h <= wh,
            rect=layout["rect"], window=layout["window"])
    t.shot("menu")
    c("menu", wid, "close")
    wait(lambda: not c("menu", wid)["layout"]["open"], 3)
    c("menu", wid, "Reflow")
    c("minimize", wid)
    p = wait(lambda: (q := pres()).get("reflowed") and not q["busy"] and not q["in_flight"] and q, 10) or pres()
    after = t.windows.find(win()["title"])["geometry"]
    t.check("reflow_resizes", p.get("reflowed") and after[2] < before[2], before=before, after=after,
            reason=p.get("reason"))
    c("restore", wid)
    wait(lambda: not win().get("minimized"), 8)
    wait(lambda: not pres().get("busy") and not pres().get("in_flight"), 8)
    time.sleep(0.5)
    back = t.windows.find(win()["title"])["geometry"]
    t.check("reflow_restores", not win().get("minimized") and m33.same(back, before), geometry=back)
    c("choice", wid, "default")


def flight_checks(t):
    """The flight effect on a KWin that was started with animations forced on."""
    c = t.control
    wait(lambda: pids("blackswan-shell"), 60, 0.5)
    pause_supervisor()
    t.host.start()
    c("pointer", 0)
    presentation_checks(t)
    t.check("flight_effect_loaded", t.animations and m33.EFFECT in m33.effects(), effects=m33.effects())
    _, wid = t.probe(2, "--static")
    t.until(wid, m32.live, 10)
    presentation_window_checks(t, wid)

    def pres():
        return next((w["presentation"] for w in c.windows() if w["id"] == wid), {})
    c("presentation", "duration", 1500)
    wait(lambda: pres().get("publishes"), 8)
    time.sleep(0.5)
    c("minimize", wid)
    flying = pres().get("in_flight")
    active = wait(lambda: m33.EFFECT in m33.effects("activeEffects"), 2, 0.05)
    t.check("minimize_flies", flying and active, flying=flying, active=active)
    t.check("flight_ends", wait(lambda: m33.EFFECT not in m33.effects("activeEffects") and not pres().get("in_flight"), 8))
    c("restore", wid)
    t.check("restore_flies", wait(lambda: m33.EFFECT in m33.effects("activeEffects"), 2, 0.05))
    t.check("restore_ends", wait(lambda: m33.EFFECT not in m33.effects("activeEffects")
                                 and not c.find("BlackSwanProbe 2")["minimized"], 8))
    t.close_apps()


def harness_checks(t):
    c = t.control
    t.host.start()
    state = c("list")
    t.info["shell_graphics_api"] = state["graphics_api"]
    policy = c("policy", "scheduled")["policy"]
    t.check("lock_state_unlocked", policy["lock_state"] == "unlocked", lock_state=policy["lock_state"])
    c("pointer", 0)
    presentation_checks(t)
    services_pointer_checks(t)

    a, wa = t.probe(2, "--static")
    b, wb = t.probe(5, "--static")
    t.expect("live_preview", wa, m32.live, 10)
    t.expect("second_live_preview", wb, m32.live, 10)
    time.sleep(1)
    pa, pb = t.preview(wa, True), t.preview(wb, True)
    t.info["capture_path"] = pa["path"]
    ok = (distance(pa["rgb"], probe_rgb(2)) < distance(pa["rgb"], probe_rgb(5))
          and distance(pb["rgb"], probe_rgb(5)) < distance(pb["rgb"], probe_rgb(2))
          and m32.colourful(pa) and m32.colourful(pb))
    t.check("previews_match_their_windows", ok, previews=[pa["rgb"], pb["rgb"]],
            expected=[probe_rgb(2), probe_rgb(5)])
    t.shot("previews")

    # Interaction through the taskbar with real pointer input.
    c("activate", wa)
    wait(lambda: c.find("BlackSwanProbe 2")["active"], 5)
    target = c.find("BlackSwanProbe 5")
    bar = t.taskbar()
    x, y, w, h = target["cell"]
    host("click", x=int(bar[0] + x + w / 2), y=int(bar[1] + y + h / 2), size=[t.W, t.H])
    t.check("taskbar_click_activates", c.wait("BlackSwanProbe 5", lambda w: w and w["active"], 5)["active"])
    presentation_window_checks(t, wa)
    t.close_apps()

    p, wp = t.probe(0, "--second-animated")
    wq = c.wait("BlackSwanProbe 0b", timeout=10)
    t.check("multiple_windows_distinct", wq and wq["id"] != wp and wq["pid"] == c.find("BlackSwanProbe 0")["pid"])
    wq = wq["id"]
    c("configure", "holdFor", 0)
    c("configure", "recentFor", 0)
    time.sleep(1)
    m32.on_window(wp, "workspace.activeWindow = w;")
    t.expect("focused_has_priority", wp, lambda q: q["reason"] == "focused" and m32.live(q), 10)
    t.expect("visible_is_limited", wq, lambda q: q["mode"] == "limited" and m32.live(q), 10)
    t.policy("live")
    t.expect("live_mode", wp, lambda q: q["mode"] == "live" and m32.live(q), 10)
    changed, _ = t.updates(wp)
    t.check("live_preview_updates", changed)
    t.policy("scheduled")

    c("minimize", wq)
    t.expect("minimized_is_intermittent", wq, lambda q: q["mode"] == "intermittent" and q["content"] == "intermittent", 10)
    before = t.preview(wq, True)
    time.sleep(5)
    after = t.preview(wq, True)
    t.check("intermittent_refreshes", after["refreshes"] > before["refreshes"] and after["hash"] != before["hash"]
            and m32.colourful(after), refreshes=after["refreshes"] - before["refreshes"])
    c("restore", wq)
    t.until(wq, m32.live, 10)

    extra = []
    while len(extra) < 48:
        overflow = c("list").get("overflow", {})
        cell = next((w["cell"] for w in c.windows() if w["id"] == wp), [0, 0, 40, 0])
        if overflow.get("active") and overflow.get("max", 0) > cell[2] + 8:
            break
        probe = Probe(40 + len(extra), "--static")
        probe.ready()
        extra.append(probe)
        time.sleep(0.05)
    c("scroll", 5000)
    t.expect("offscreen_is_cached", wp, lambda q: q["mode"] == "cached" and q["content"] == "cached", 10)
    c("scroll", 0)
    t.until(wp, m32.live, 10)
    for probe in extra:
        probe.stop()
    t.policy("cached")
    t.expect("cached_content", wp, lambda q: q["content"] == "cached", 10)
    time.sleep(0.5)
    first = t.preview(wp, True)
    time.sleep(1.5)
    second = t.preview(wp, True)
    t.check("cached_pixels_held", m32.colourful(first) and first["hash"] == second["hash"])
    t.policy("scheduled")
    t.until(wp, m32.live, 10)

    m32.on_window(wq, "w.fullScreen = true; workspace.activeWindow = w;")
    t.expect("fullscreen_suspends", wp, lambda q: q["mode"] == "suspended" and m32.gone(q), 10)
    m32.on_window(wq, "w.fullScreen = false;")
    t.expect("fullscreen_restores", wp, m32.live, 10)
    t.close_apps()

    m, wm = t.probe(3, "--static", "--maximize")
    time.sleep(1.5)
    g = t.windows.find("BlackSwanProbe 3")["geometry"]
    bottom = t.taskbar()[1]
    t.check("maximized_respects_exclusion_zone", g[1] + g[3] <= bottom and g[2] == t.W, window=g, taskbar_top=bottom)
    t.close_apps()


def lock_checks(t):
    c = t.control
    t.info["locker"] = "standard" if STANDARD_LOCKER.exists() else "fallback"
    expected = "standard" if t.session == "plasma" else "fallback"
    t.check("expected_locker", t.info["locker"] == expected, locker=t.info["locker"])
    p, w = t.probe(0)
    q, v = t.probe(4, "--static")
    t.until(w, m32.live, 10)
    t.until(v, m32.live, 10)
    c("minimize", v)
    t.until(v, lambda x: x["cached"], 10)
    t.check("lock_session", t.lock())
    greeter = wait(lambda: pids("kscreenlocker_g"), 10)
    t.check("lock_greeter_running", bool(greeter))
    t.expect("lock_releases_live", w, lambda x: m32.gone(x) and x["reason"] == "session locked", 10)
    t.expect("lock_releases_cached", v, lambda x: m32.gone(x) and x["reason"] == "session locked", 10)
    t.check("lock_destroys_streams", bool(wait(lambda: not streams(), 5)))
    time.sleep(1.5)
    t.shot("locked")

    t.host.stop()
    t.host.start()
    time.sleep(2)
    state = c("list")
    previews = [x["preview"] for x in state["windows"]]
    t.check("restart_while_locked_captures_nothing", state["locked"] and all(m32.gone(x) for x in previews)
            and not streams(), windows=len(previews))
    t.check("unlock_session", t.unlock())
    t.expect("unlock_restores", w, m32.live, 15)
    c("restore", v)
    c("pointer", 0)

    t.host.stop()
    t.check("shell_exit_releases_streams", bool(wait(lambda: not streams(), 8)))
    t.host.start()
    t.expect("shell_restart_restores", w, m32.live, 15)
    c("pointer", 0)
    t.close_apps()


class Video(workloads.MpvApp):
    """mpv with shared-memory output. Its OpenGL output renders black on llvmpipe here."""

    def spawn(self, cmd, env=None):
        super().spawn([cmd[0], "--vo=wlshm", *cmd[1:]], env)


def workload_checks(t):
    results = t.info["workloads"] = {}
    t.policy("live")

    konsole = t.app("konsole", ["konsole", "--separate", "-e", "sh", "-c",
                                "while :; do date +%T.%N; sleep 0.2; done"])
    w = t.by_pid(konsole.pid)
    if w:
        t.expect("konsole_preview", w["id"], m32.live, 10)
        changed, shot = t.updates(w["id"], 2)
        t.check("konsole_updates", changed and max(shot["rgb"]) > 0, rgb=shot["rgb"])
        results["konsole"] = {"path": shot["path"]}
    else:
        t.check("konsole_preview", False)
    t.close_apps()

    ids = [t.probe(i)[1] for i in range(6, 10)]
    ok = all(m32.live(t.until(i, m32.live, 10)) for i in ids)
    t.check("several_windows_live", ok)
    t.check("several_windows_update", all(t.updates(i, 0.8)[0] for i in ids))
    results["windows"] = {"count": len(ids), "probe": t.probes[0].info()}
    t.shot("windows")
    t.close_apps()

    media = ROOT / "build/media/h264-720p30.mkv"
    if not media.exists():
        subprocess.run([str(ROOT / "benchmarks/scripts/make-media.sh"), str(media.parent), "h264-720p30"],
                       check=True, capture_output=True)
    for name, app in (("cube", workloads.GlApp(ROOT, RUN, "cube", (640, 400), workloads.parse("cube"), fps=30)),
                      ("video", Video(ROOT, RUN, "video", (640, 360), media, software=True))):
        try:
            app.start()
            w = t.by_pid(app.pid)
            if not w:
                t.check(f"{name}_preview", False)
                continue
            t.expect(f"{name}_preview", w["id"], m32.live, 10)
            app.begin()
            changed, shot = t.updates(w["id"], 3)
            app.halt()
            stats = app.end(None)
            t.check(f"{name}_updates", changed and max(shot["rgb"]) > 0, rgb=shot["rgb"])
            results[name] = {"info": app.info, "stats": stats, "path": shot["path"]}
            t.shot(name)
        except (workloads.Unsupported, RuntimeError, OSError) as error:
            t.check(f"{name}_preview", False, error=str(error))
        finally:
            app.stop()
    t.policy("scheduled")
    if t.session == "plasma":
        t.info["desktop_pixel_later"] = t.shot("desktop-later", [(10, 10)])["pixels"][0]


def monitor_checks(t):
    """The monitor effect is loaded into a KWin that was started with its plugin path."""
    loaded = m31.effect("loadEffect", "blackswan_monitor")[0]
    t.check("monitor_effect_loads", loaded)
    if not loaded:
        return
    try:
        p, w = t.probe(0)
        t.until(w, m32.live, 10)
        state = m32.monitor()
        t.check("monitor_reports_opengl", state["compositing"] == "opengl", screen=state["screen"])
        first = next(x for x in state["windows"] if x["id"] == w)
        time.sleep(1)
        second = next(x for x in m32.monitor()["windows"] if x["id"] == w)
        t.check("monitor_counts_damage", second["damage"] > first["damage"], damage=second["damage"] - first["damage"])
        t.control("minimize", w)
        t.policy("live")
        t.check("monitor_sees_offscreen_rendering", t.wait_offscreen(w, True, 6))
        t.policy("suspended")
        t.check("monitor_sees_offscreen_release", t.wait_offscreen(w, False, 6))
        t.policy("scheduled")
        t.close_apps()
    finally:
        m31.effect("unloadEffect", "blackswan_monitor")


def user_processes():
    me = os.getpid()
    out = {}
    procs = measure.processes()
    for pid, (name, ppid, cpu, _) in procs.items():
        try:
            if os.stat(f"/proc/{pid}").st_uid != os.getuid():
                continue
        except OSError:
            continue
        if pid == me or name in ("sshd-session", "bash", "sleep", "pgrep", "systemctl", "busctl", "sudo", "cat"):
            continue
        out[pid] = (name, cpu)
    return out


def pss(pid):
    value = measure.pss(pid)
    if value:
        return value
    r = run("sudo", "-n", "cat", f"/proc/{pid}/smaps_rollup")
    m = re.search(r"^Pss:\s+(\d+)", r.stdout, re.M)
    return int(m[1]) / 1024 if m else 0.0


def services():
    r = run("systemctl", "--user", "list-units", "--type=service", "--state=running", "--no-legend", "--plain")
    return sorted(line.split()[0] for line in r.stdout.splitlines() if line.strip())


def started_at(pid):
    stat = Path(f"/proc/{pid}/stat").read_text()
    return int(stat[stat.rindex(")") + 2:].split()[19]) / os.sysconf("SC_CLK_TCK")


def versions():
    sys.path.insert(0, str(ROOT / "provisioning"))
    import requirements
    names = requirements.packages()
    names += ["libkscreenlocker6", "plasma-desktop-data", "kglobalacceld", "libqt6core6t64", "libkf6service6"]
    r = run("dpkg-query", "-W", "-f", "${Package} ${Version} ${db:Status-Abbrev}\n", *names)
    return {f[0]: f[1] for f in map(str.split, r.stdout.splitlines()) if len(f) == 3 and f[2].startswith("ii")}


def footprint(t):
    shell = None
    if t.session == "plasma":
        wait(lambda: pids("plasmashell"), 30)
        surface = pids("plasmashell")[0]
    else:
        surface = wait(lambda: pids("blackswan-shell"), 30)[0]
    kw = pids("kwin_wayland")[0]
    time.sleep(20)
    before = user_processes()
    time.sleep(20)
    after = user_processes()
    cpu = {}
    mem = {}
    for pid, (name, used) in after.items():
        if pid in before:
            cpu[name] = cpu.get(name, 0) + (used - before[pid][1]) / 20 * 100
        mem[name] = mem.get(name, 0) + pss(pid)
    packages = run("dpkg-query", "-W", "-f", "${Package} ${Installed-Size} ${db:Status-Abbrev}\n").stdout.splitlines()
    installed = {l.split()[0]: int(l.split()[1]) for l in packages if l.split()[-1].startswith("ii")}
    disk = shutil.disk_usage("/")
    meminfo = dict(l.split(":", 1) for l in Path("/proc/meminfo").read_text().splitlines())
    units = services()
    names = set(mem)

    if t.session == "plasma":
        shell = Shell(t.control, harness=False).start()
        time.sleep(5)
    probe = Probe(0, "--static")
    probe.ready()
    t.probes.append(probe)
    time.sleep(5)
    with_shell = {name for name, _ in user_processes().values()}
    activated = sorted(set(services()) - set(units))
    shell_pss = pss(shell.proc.pid) if shell else mem.get("blackswan-shell")
    t.lock()
    time.sleep(2)
    t.unlock()
    time.sleep(2)
    with_shell |= {name for name, _ in user_processes().values()}
    activated = sorted(set(activated) | (set(services()) - set(units)))
    t.close_apps()
    if shell:
        shell.stop()
    t.info["footprint"] = {
        "packages": len(installed),
        "package_kib": sum(installed.values()),
        "disk_used_bytes": disk.used,
        "startup_s": {"kwin": round(started_at(kw), 2), "desktop_surface": round(started_at(surface), 2)},
        "systemd_analyze": run("systemd-analyze").stdout.strip(),
        "processes": sorted(names),
        "user_services": units,
        "idle_cpu_percent": round(sum(cpu.values()), 2),
        "idle_cpu_by_process": {k: round(v, 2) for k, v in sorted(cpu.items(), key=lambda i: -i[1]) if v >= 0.05},
        "pss_mib": round(sum(mem.values()), 1),
        "pss_by_process": {k: round(v, 1) for k, v in sorted(mem.items(), key=lambda i: -i[1])},
        "system_used_mib": round((int(meminfo["MemTotal"].split()[0]) - int(meminfo["MemAvailable"].split()[0])) / 1024),
        "shell_pss_mib": round(shell_pss or 0, 1),
        "activated_processes": sorted(with_shell - names - {"qml6", "qml", "blackswan-shell"}),
        "activated_services": activated,
        "versions": versions(),
        "package_list": sorted(installed),
    }


def restart_kwin(t):
    old = pids("kwin_wayland")[0]
    os.kill(old, signal.SIGKILL)
    new = wait(lambda: [p for p in pids("kwin_wayland") if p != old] and owner("org.kde.KWin") not in (None, old), 30)
    t.check("kwin_restarts", bool(new))
    t.check("lock_service_returns", bool(wait(lambda: comm(owner(LOCK)) == "kwin_wayland", 20)))
    shell = wait(lambda: len(pids("blackswan-shell")) == 1 and pids("blackswan-shell"), 20)
    time.sleep(3)
    count = len(supervisors())
    t.check("one_shell_after_kwin_restart", bool(shell) and len(pids("blackswan-shell")) == 1 and count == 1,
            shells=len(pids("blackswan-shell")), supervisors=count)
    probe = Probe(0, "--static")
    probe.ready()
    t.probes.append(probe)
    t.check("capture_after_kwin_restart", bool(wait(streams, 15)))
    t.close_apps()


def no_lock(t):
    wait(lambda: pids("blackswan-shell"), 60, 0.5)
    cmdline = Path(f"/proc/{pids('kwin_wayland')[0]}/cmdline").read_bytes().split(b"\0")
    t.check("kwin_without_lockscreen", b"--no-lockscreen" in cmdline)
    t.check("lock_service_absent", not has_name(LOCK))
    pause_supervisor()
    probe = Probe(0)
    probe.ready()
    t.probes.append(probe)
    t.host.start()
    w = t.control.wait("BlackSwanProbe 0", timeout=10)
    t.check("windows_listed_without_lock_service", bool(w))
    time.sleep(3)
    t.expect("missing_lock_service_blocks_capture", w["id"],
             lambda p: m32.gone(p) and p["reason"] == "lock state unknown")
    t.check("no_streams_without_lock_service", not streams())
    t.policy("live")
    time.sleep(2)
    t.check("policy_cannot_bypass_missing_lock", m32.gone(t.preview(w["id"])) and not streams())


def greeter(t):
    """Show the SDDM greeter in this disposable overlay."""
    t.host.stop()
    for p in supervisors():
        os.kill(int(p), signal.SIGCONT)
    subprocess.run(["sudo", "-n", "tee", "/etc/sddm.conf.d/blackswan-vm.conf"], input="", text=True,
                   stdout=subprocess.DEVNULL, check=True)
    subprocess.run(["sudo", "-n", "systemctl", "restart", "sddm"], check=True)
    found = wait(lambda: run("pgrep", "-u", "sddm", "-f", "sddm-greeter").stdout.split(), 30, 0.5)
    points = [(x, y) for x in range(40, t.W, 80) for y in range(40, t.H, 60)]
    visible = wait(lambda: any(max(p) > 16 for p in t.shot("greeter", points)["pixels"]), 30, 2)
    time.sleep(2)
    t.shot("greeter")
    t.check("sddm_greeter_visible", bool(found) and visible)
    if not visible:
        t.info["greeter_log"] = run("sudo", "-n", "sh", "-c", "journalctl -b --no-pager -n 60 -u sddm; "
                                    "journalctl -b --no-pager -n 60 _UID=$(id -u sddm)").stdout
        t.info["greeter_processes"] = run("ps", "-u", "sddm", "-o", "pid,args").stdout
        t.info["session_processes"] = run("ps", "-u", str(os.getuid()), "-o", "pid,ppid,stat,args").stdout
        t.info["drm_users"] = run("sudo", "-n", "sh", "-c", "fuser -v /dev/dri/* 2>&1").stdout


def geometry_script():
    return scripting("isScriptLoaded", "s", "blackswan-geometry")


def harness_shell(t):
    wait(lambda: pids("blackswan-shell"), 60, 0.5)
    pause_supervisor()
    t.host.start()
    t.control("pointer", 0)
    return bool(wait(lambda: t.control("presentation", "list")["presentation"]["connected"], 15))


def release_shell(t):
    t.host.stop()
    for p in supervisors():
        os.kill(int(p), signal.SIGCONT)
    return wait(lambda: pids("blackswan-shell"), 15)


def reflow_window(t, i):
    """Reflow a new window and return its id and original geometry."""
    c = t.control
    _, wid = t.probe(i, "--static")
    t.until(wid, m32.live, 15)

    def pres():
        return next((w["presentation"] for w in c.windows() if w["id"] == wid), {})
    wait(lambda: pres().get("known"), 10)
    m33.place(wid, 80, 40, 900, 500)
    wait(lambda: m33.same(t.windows.find(f"BlackSwanProbe {i}")["geometry"], (80, 40, 900, 500)), 5)
    time.sleep(0.5)
    before = t.windows.find(f"BlackSwanProbe {i}")["geometry"]
    c("choice", wid, "reflow")
    c("minimize", wid)
    p = wait(lambda: (q := pres()).get("reflowed") and not q["busy"] and q, 12) or pres()
    after = t.windows.find(f"BlackSwanProbe {i}")["geometry"]
    return wid, before, bool(p.get("reflowed") and after[2] < before[2])


def restore_window(t, i, wid, before):
    t.control("restore", wid)
    title = f"BlackSwanProbe {i}"
    wait(lambda: not t.control.find(title)["minimized"], 10)
    return bool(wait(lambda: m33.same(t.windows.find(title)["geometry"], before), 5))


def lifecycle_checks(t):
    """Repeated restarts, recovery after a KWin restart and settings kept for the next boot."""
    shell = wait(lambda: pids("blackswan-shell"), 60, 0.5)
    t.check("lifecycle_shell_started", bool(shell) and bool(wait(geometry_script, 15)))
    probe = Probe(0, "--static")
    probe.ready()
    t.probes.append(probe)
    wait(streams, 15)
    results = []
    for _ in range(3):
        # The supervisor gives up on a shell that keeps exiting within ten seconds.
        time.sleep(11)
        old = pids("blackswan-shell")[0]
        os.kill(old, signal.SIGTERM)
        new = wait(lambda: [p for p in pids("blackswan-shell") if p != old], 20)
        results.append(bool(new) and geometry_script() and bool(wait(streams, 20)))
    t.check("repeated_session_shell_restarts", all(results) and len(pids("blackswan-shell")) == 1, results=results)
    t.check("application_survives_repeated_restarts", probe.proc.poll() is None)
    t.close_apps()

    t.check("lifecycle_bridge_connected", harness_shell(t))
    wid, before, reflowed = reflow_window(t, 1)
    t.check("reflow_before_kwin_restart", reflowed)
    # Kill KWin while a window is reflowed.
    old = pids("kwin_wayland")[0]
    os.kill(old, signal.SIGKILL)
    new = wait(lambda: [p for p in pids("kwin_wayland") if p != old] and owner("org.kde.KWin") not in (None, old), 30)
    t.check("kwin_restarts_while_reflowed", bool(new))
    t.host.stop()
    t.close_apps()
    # Let the paused supervisor of the old KWin end.
    for p in supervisors():
        os.kill(int(p), signal.SIGCONT)
    shell = wait(lambda: len(pids("blackswan-shell")) == 1 and len(supervisors()) == 1, 30)
    t.check("geometry_script_after_kwin_restart", bool(shell) and bool(wait(geometry_script, 20)),
            supervisors=len(supervisors()))
    time.sleep(3)
    t.check("bridge_after_kwin_restart", harness_shell(t))
    wid, before, reflowed = reflow_window(t, 2)
    t.check("reflow_after_kwin_restart", reflowed and restore_window(t, 2, wid, before))
    t.close_apps()

    ok = t.control("theme", "scheme", "BlackSwanLight")["ok"]
    wait(lambda: not m340.theme(t)["applying"], 10)
    ok = t.control("theme", "font", f"{m340.theme(t)['font']}:12")["ok"] and ok
    written = wait(lambda: (th := m340.theme(t))["scheme"] == "BlackSwanLight" and th["font_points"] == 12, 10)
    t.check("settings_written_before_reboot", ok and written)
    time.sleep(1)
    t.check("session_shell_returns", bool(release_shell(t)))


def rebooted_checks(t):
    """Settings after a reboot and a clean end of the session."""
    t.check("bridge_after_reboot", harness_shell(t))
    theme = m340.theme(t)
    t.check("settings_persist_across_reboot", theme["scheme"] == "BlackSwanLight" and theme["font_points"] == 12,
            scheme=theme["scheme"], font_points=theme["font_points"])
    wid, before, reflowed = reflow_window(t, 0)
    t.check("reflow_after_reboot", reflowed and restore_window(t, 0, wid, before))
    t.close_apps()
    release_shell(t)
    time.sleep(2)
    # Stopping the display manager ends the session the way a shutdown does.
    subprocess.run(["sudo", "-n", "systemctl", "stop", "sddm"], check=True)
    ended = wait(lambda: not pids("kwin_wayland") and not pids("blackswan-shell") and not supervisors()
                 and not pids("kwin_wayland_wr"), 30, 0.5)
    left = [name for name, _ in user_processes().values() if name.startswith(("kwin", "blackswan", "Xwayland"))]
    t.check("session_ends_cleanly", ended and not left and not has_name("org.kde.KWin"), left=left)
    t.check("no_streams_after_session", not pids("pipewire") or not streams())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("session", choices=["plasma", "blackswan"])
    parser.add_argument("phase", choices=["session", "footprint", "nolock", "monitor", "flight", "lifecycle", "rebooted"])
    parser.add_argument("--brief", action="store_true")
    args = parser.parse_args()
    result = {"session": args.session, "phase": args.phase}
    t = None
    try:
        t = Test(args.session)
        if args.phase == "footprint":
            footprint(t)
        elif args.phase == "flight":
            flight_checks(t)
        elif args.phase == "lifecycle":
            lifecycle_checks(t)
        elif args.phase == "rebooted":
            rebooted_checks(t)
        elif args.phase == "nolock":
            no_lock(t)
        elif args.phase == "monitor":
            wait(lambda: pids("blackswan-shell"), 60, 0.5)
            pause_supervisor()
            t.host.start()
            monitor_checks(t)
            greeter(t)
        else:
            session_checks(t)
            normal_session(t)
            if not args.brief:
                permissions(t)
            harness_checks(t)
            if not args.brief:
                lock_checks(t)
                workload_checks(t)
                if args.session == "blackswan":
                    t.host.stop()
                    for p in supervisors():
                        os.kill(int(p), signal.SIGCONT)
                    wait(lambda: pids("blackswan-shell"), 10)
                    time.sleep(2)
                    restart_kwin(t)
    except Exception as error:  # reported as a failed run
        traceback.print_exc()
        result["error"] = f"{type(error).__name__}: {error}"
    finally:
        if t:
            result["checks"] = t.checks
            result.update(t.info)
            t.close_apps()
            t.host.stop()
        logs = {p.name: p.read_text(errors="replace")[-2000:] for p in (RUN / "logs").glob("*.log")
                if not p.name.startswith("probe-") or "error" in result}
        result["logs"] = logs
        print("@result " + json.dumps(result), flush=True)
        shutil.rmtree(RUN, ignore_errors=True)
    failed = [k for k, v in result.get("checks", {}).items() if not v["ok"]]
    return 1 if failed or "error" in result else 0


if __name__ == "__main__":
    sys.exit(main())
