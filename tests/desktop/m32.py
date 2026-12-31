#!/usr/bin/env python3
"""Run and test the M3.2 scheduled shell.

  m32.py build          build the shell and run the capture unit tests
  m32.py run            empty interactive session; launch applications from Services
  m32.py test           integration checks with real windows
  m32.py suspension     compare pausing and destroying capture streams
"""

import argparse
import json
import subprocess
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "experiments/kwin-native")]
import build as builder  # noqa: E402
import m31  # noqa: E402
import results as result_files  # noqa: E402
from m3_control import Control  # noqa: E402
from m3_hosts import REPO, RUN, Host, qml_env, spawn  # noqa: E402
from scenario import Probe  # noqa: E402

m3 = m31.m3
SHELL = "src/shell/ScheduledShell.qml"
CHANNEL = "file:///home/repo/src/shell/qml/TestChannel.qml"


class ScheduledHost(Host):
    def __init__(self, test=True, lock_fallback=True):
        super().__init__("scheduled", test=test)
        self.lock_fallback = lock_fallback

    def start(self):
        env = qml_env(False)
        # The sandbox runs KWin without a lock screen.
        if self.lock_fallback:
            env["BLACKSWAN_SANDBOX_LOCK"] = "absent"
        if self.test:
            env["BLACKSWAN_TEST_HARNESS"] = CHANNEL
        self.proc = spawn("shell", [str(REPO / "build/custom-shell/blackswan-shell"), str(REPO / SHELL)], env)


class FakeLock:
    """A stand-in org.freedesktop.ScreenSaver on the sandbox session bus."""

    XML = """<node><interface name="org.freedesktop.ScreenSaver">
      <method name="GetActive"><arg type="b" direction="out"/></method>
      <signal name="ActiveChanged"><arg type="b"/></signal></interface></node>"""
    NAME = "org.freedesktop.ScreenSaver"

    @staticmethod
    def available():
        try:
            from gi.repository import Gio  # noqa: F401
        except ImportError:
            return False
        return True

    def __init__(self):
        from gi.repository import Gio, GLib
        self.Gio, self.GLib = Gio, GLib
        self.active = False
        self.bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        info = Gio.DBusNodeInfo.new_for_xml(self.XML).interfaces[0]
        self.bus.register_object("/ScreenSaver", info, self._call, None, None)
        loop = GLib.MainLoop()
        threading.Thread(target=loop.run, daemon=True).start()

    def _call(self, _bus, _sender, _path, _iface, _method, _args, invocation):
        invocation.return_value(self.GLib.Variant("(b)", (self.active,)))

    def _dbus(self, method, args):
        return self.bus.call_sync("org.freedesktop.DBus", "/org/freedesktop/DBus", "org.freedesktop.DBus", method,
                                  args, None, self.Gio.DBusCallFlags.NONE, -1, None).unpack()[0]

    def start(self, active):
        self.active = active
        if self._dbus("RequestName", self.GLib.Variant("(su)", (self.NAME, 4))) != 1:
            raise RuntimeError("could not own org.freedesktop.ScreenSaver")

    def set(self, active):
        self.active = active
        self.bus.emit_signal(None, "/ScreenSaver", self.NAME, "ActiveChanged", self.GLib.Variant("(b)", (active,)))
        self.bus.flush_sync(None)

    def stop(self):
        self._dbus("ReleaseName", self.GLib.Variant("(s)", (self.NAME,)))


def monitor():
    return json.loads(m31.kwin("/BlackSwanMonitor", "org.blackswan.Monitor", "windows")[0])


def on_window(wid, body):
    m31.script_on({"id": wid}, body)


class Suite:
    def __init__(self):
        self.control = Control()
        self.host = ScheduledHost()
        self.probes = []
        self.checks = {}

    def check(self, name, ok, **info):
        self.checks[name] = {"ok": bool(ok), **info}
        print(f"{'PASS' if ok else 'FAIL'} {name} {json.dumps(info) if info else ''}", flush=True)

    def start(self):
        if not m31.effect("loadEffect", "blackswan_monitor")[0]:
            raise RuntimeError("benchmark monitor failed to load")
        self.host.start()
        self.control.wait_ready(30)

    def probe(self, i, *opts):
        p = Probe(i, *opts)
        p.ready()
        self.probes.append(p)
        w = self.control.wait(f"BlackSwanProbe {i}", timeout=10)
        if w is None:
            raise RuntimeError(f"probe {i} was not listed")
        return p, w["id"]

    def drop(self, p):
        p.stop()
        self.probes.remove(p)

    def preview(self, wid, pixels=False):
        listing = self.control("list", "pixels") if pixels else self.control("list")
        for w in listing["windows"]:
            if w["id"] == wid:
                return w["preview"]
        return None

    def until(self, wid, predicate, timeout=6.0):
        deadline = time.monotonic() + timeout
        p = None
        while time.monotonic() < deadline:
            p = self.preview(wid)
            if p is not None and predicate(p):
                return p
            time.sleep(0.1)
        return p

    def expect(self, name, wid, predicate, timeout=6.0):
        p = self.until(wid, predicate, timeout)
        ok = p is not None and predicate(p)
        self.check(name, ok, **({} if ok else {"preview": p}))
        return p

    def offscreen(self, wid):
        return next((w["offscreen"] for w in monitor()["windows"] if w["id"] == wid), None)

    def wait_offscreen(self, wid, value, timeout=3.0):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if self.offscreen(wid) == value:
                return True
            time.sleep(0.1)
        return False

    def policy(self, name):
        reply = self.control("policy", name)
        if not reply.get("ok"):
            raise RuntimeError(f"policy {name} rejected")

    def cleanup(self):
        for p in self.probes:
            p.stop()
        self.host.stop()


def live(p):
    return p["content"] == "live" and p["state"] == "streaming"


def gone(p):
    return p["content"] == "none" and not p["stream"] and not p["cached"]


def colourful(p):
    r, g, b = p["rgb"]
    return max(r, g, b) - min(r, g, b) > 40


def services_checks(s):
    c = s.control
    listing = c("list")
    s.check("empty_taskbar_visible", listing.get("visible") and not listing.get("windows"),
            windows=len(listing.get("windows") or []))
    state = c("services", "list")
    apps = state.get("applications") or []
    ids = [app.get("id") for app in apps]
    s.check("services_lists_available_apps", bool(ids) and all(app.get("name") and app.get("icon") for app in apps),
            ids=ids)
    s.check("unavailable_apps_omitted", "blackswan-missing-app" not in ids
            and all(app.get("id") for app in apps), ids=ids)
    opened = c("services", "open")
    s.check("services_drawer_opens", opened.get("open") is True, height=opened.get("height"))
    closed = c("services", "close")
    s.check("services_drawer_closes", closed.get("open") is False)
    launch_id = "konsole" if "konsole" in ids else (ids[0] if ids else "")
    launched = c("services", "launch", launch_id) if launch_id else {"ok": False}
    window = None
    deadline = time.monotonic() + 10
    while launch_id and time.monotonic() < deadline:
        windows = c.windows()
        if windows:
            window = windows[0]
            break
        time.sleep(0.1)
    s.check("services_launch_opens_window", bool(launched.get("ok")) and window is not None,
            app=launch_id, window=window and window.get("title"))
    if window:
        c("close", window["id"])
        deadline = time.monotonic() + 6
        while c.windows() and time.monotonic() < deadline:
            time.sleep(0.1)
    s.check("services_launch_closes_drawer", c("services", "list").get("open") is False)
    leftover = [w for w in c.windows()]
    s.check("services_windows_cleared", not leftover, windows=len(leftover))


def integration(s):
    c = s.control
    compat = subprocess.run([str(REPO / "build/custom-shell/test_kpipewire")], capture_output=True, text=True,
                            env={**qml_env(False), "QT_QPA_PLATFORM": "offscreen"}, timeout=30)
    s.check("kpipewire_compatibility", compat.returncode == 0 and "SKIP" not in compat.stdout,
            **({} if compat.returncode == 0 else {"output": compat.stdout[-500:]}))

    services_checks(s)

    c("configure", "holdFor", 0)
    c("configure", "recentFor", 0)
    a, wa = s.probe(0, "--second-animated")
    wb = c.wait("BlackSwanProbe 0b")["id"]
    s.check("two_windows_one_process", wa != wb and len({w["pid"] for w in c.windows()}) == 1)
    s.expect("scheduled_startup", wa, live)
    s.expect("second_window_startup", wb, live)
    time.sleep(0.5)
    s.check("live_pixels", colourful(s.preview(wa, True)))

    # Exclusion while streaming.
    c("exclude", wa)
    s.expect("exclusion_while_streaming", wa, lambda p: gone(p) and not p["eligible"])
    s.check("exclusion_releases_offscreen", s.wait_offscreen(wa, False))
    s.policy("live")
    time.sleep(0.5)
    s.check("policy_cannot_override_exclusion", gone(s.preview(wa)))
    s.check("sibling_unaffected", live(s.preview(wb)))
    c("exclude", wa)
    s.expect("eligibility_restored", wa, live)

    # Cached content and exclusion while cached.
    s.policy("cached")
    p = s.expect("cached_content", wa, lambda p: p["content"] == "cached" and p["state"] == "paused")
    s.check("cached_releases_offscreen", s.wait_offscreen(wa, False))
    time.sleep(0.3)
    shot = s.preview(wa, True)
    s.check("cached_pixels", colourful(shot), rgb=shot["rgb"])
    time.sleep(1.0)
    later = s.preview(wa, True)
    s.check("cached_is_not_live", later["shown"] == shot["shown"] and later["hash"] == shot["hash"]
            and later["age_ms"] > shot["age_ms"])
    c("exclude", wa)
    s.expect("exclusion_while_cached", wa, gone)
    c("exclude", wa)
    s.expect("cached_after_restore", wa, lambda p: p["content"] == "cached")

    c("retain", 0)
    s.policy("live")
    s.until(wa, live)
    s.policy("cached")
    s.expect("cached_without_stream", wa, lambda p: p["state"] == "cached" and not p["stream"])
    time.sleep(0.3)
    s.check("cached_pixels_without_stream", colourful(s.preview(wa, True)))
    c("retain", 1)

    # Identity replacement.
    s.policy("live")
    s.until(wa, live)
    before = s.preview(wa)
    c("rebind", wa, wb)
    after = s.until(wa, lambda p: live(p) and p["generation"] != before["generation"])
    s.check("identity_replacement", after["generation"] != before["generation"] and after["streams"] == before["streams"] + 1
            and s.wait_offscreen(wa, False))
    c("rebind", wa, "-")
    s.expect("identity_restored", wa, live)

    # Failure and recovery.
    s.until(wa, live)
    c("fail", wa)
    s.expect("transient_failure_recovers", wa, lambda p: live(p) and p["streams"] > after["streams"] + 1)
    c("rebind", wa, "{00000000-0000-0000-0000-000000000000}")
    s.expect("retry_exhaustion", wa, lambda p: p["state"] == "failed", timeout=15)
    c("rebind", wa, "-")
    s.expect("recovery_after_rebind", wa, live)

    # Simulated lock service. This is not a real session lock.
    locker = FakeLock() if FakeLock.available() else None
    if locker is None:
        s.checks["simulated_lock"] = {"ok": True, "skipped": "PyGObject is unavailable"}
    else:
        locker.start(False)
        locker.set(True)
        s.expect("simulated_lock_releases", wa, lambda p: gone(p) and p["reason"] == "session locked")
        locker.set(False)
        s.expect("simulated_unlock_restores", wa, live)
        locker.stop()
        s.expect("sandbox_fallback_without_lock_service", wa, live)

    # Intermittent capture.
    c("minimize", wa)
    s.policy("intermittent-1")
    s.expect("intermittent_content", wa, lambda p: p["content"] == "intermittent")
    p0 = s.preview(wa)
    time.sleep(3.2)
    p1 = s.preview(wa)
    s.check("intermittent_refreshes", p1["refreshes"] - p0["refreshes"] >= 2, refreshes=p1["refreshes"] - p0["refreshes"])
    st, ws = s.probe(1, "--static")
    s.expect("static_window_goes_stale", ws, lambda p: p["content"] == "stale", timeout=6)
    s.until(ws, lambda p: p["state"] == "paused")
    streams = s.preview(ws)["streams"]
    s.policy("live")
    s.expect("static_window_resumes", ws, lambda p: live(p) and p["streams"] == streams)
    s.drop(st)

    # Scheduler behaviour.
    c("restore", wa)
    s.policy("scheduled")
    c("minimize", wa)
    s.expect("minimized_is_intermittent", wa, lambda p: p["mode"] == "intermittent")
    c("hover", wa)
    s.expect("hover_priority", wa, lambda p: live(p) and p["reason"] == "hovered")
    c("hover", "-")
    s.expect("hover_released", wa, lambda p: p["mode"] == "intermittent")
    c("restore", wa)
    s.expect("restored_is_limited", wa, lambda p: p["mode"] == "limited" and live(p))

    on_window(wb, "w.fullScreen = true; workspace.activeWindow = w;")
    s.expect("fullscreen_suspends", wa, lambda p: p["mode"] == "suspended" and gone(p))
    on_window(wb, "w.fullScreen = false;")
    s.expect("fullscreen_restores", wa, live)

    c("bar", 0)
    s.expect("hidden_taskbar_suspends", wa, lambda p: gone(p) and p["reason"] == "taskbar hidden")
    c("bar", 1)
    s.expect("shown_taskbar_restores", wa, live)

    extra = []
    while len(extra) < 48:
        overflow = c("list").get("overflow", {})
        cell = next((w["cell"] for w in c.windows() if w["id"] == wa), [0, 0, 40, 0])
        if overflow.get("active") and overflow.get("max", 0) > cell[2] + 8:
            break
        extra.append(s.probe(40 + len(extra), "--static"))
        time.sleep(0.05)
    c("scroll", 5000)
    s.expect("offscreen_preview_cached", wa, lambda p: p["mode"] == "cached")
    hidden = []
    deadline = time.monotonic() + 3
    while time.monotonic() < deadline:
        hidden = [w for w in c.windows() if (w.get("preview") or {}).get("reason") == "preview off screen"]
        if hidden and all(w["preview"]["mode"] == "cached" for w in hidden):
            break
        time.sleep(0.1)
    s.check("overflow_offscreen_previews_stay_cached",
            bool(hidden) and all(w["preview"]["mode"] == "cached" and not w["preview"].get("stream")
                                 for w in hidden),
            hidden=len(hidden),
            modes=[w["preview"]["mode"] for w in hidden],
            streams=[w["preview"].get("stream") for w in hidden])
    labelled = [w for w in hidden if w.get("look") and w["cell"][2] >= 36]
    if labelled:
        deadline = time.monotonic() + 3
        while time.monotonic() < deadline and not all(w["look"].get("label") in ("cached", "stale") for w in labelled):
            hidden = [w for w in c.windows() if (w.get("preview") or {}).get("reason") == "preview off screen"]
            labelled = [w for w in hidden if w.get("look") and w["cell"][2] >= 36]
            time.sleep(0.1)
        s.check("overflow_cached_cells_labelled",
                bool(labelled) and all(w["look"].get("label") in ("cached", "stale") for w in labelled),
                labels=[w["look"].get("label") for w in labelled],
                widths=[w["cell"][2] for w in labelled])
    c("scroll", 0)
    s.expect("onscreen_preview_restored", wa, live)
    visible = []
    deadline = time.monotonic() + 4
    while time.monotonic() < deadline:
        visible = [w for w in c.windows() if (w.get("preview") or {}).get("reason") != "preview off screen"]
        if visible and all(w["preview"]["content"] in ("live", "intermittent", "stale") for w in visible):
            break
        time.sleep(0.1)
    s.check("overflow_visible_previews_restore",
            bool(visible) and all(w["preview"]["content"] in ("live", "intermittent", "stale") for w in visible),
            visible=len(visible),
            contents=[w["preview"]["content"] for w in visible])
    for probe, _ in extra:
        s.drop(probe)

    c("configure", "budget", 4)
    time.sleep(0.5)
    budgeted = c.windows()
    total = sum(w["preview"]["fps"] for w in budgeted if w["preview"]["mode"] == "limited")
    s.check("bounded_budget", total <= 4, allocated=total,
            modes=[w["preview"]["mode"] for w in budgeted],
            fps=[w["preview"]["fps"] for w in budgeted])
    c("configure", "budget", 120)

    def preview_fields(p):
        if not p:
            return None
        return {k: p.get(k) for k in ("content", "state", "stream", "mode", "reason", "error",
                                      "failures", "generation", "cached")}

    # Repeated suspend and resume.
    ok = True
    suspend_fail = None
    for i in range(10):
        s.policy("suspended")
        paused = s.until(wa, gone)
        s.policy("live")
        resumed = s.until(wa, live)
        cycle_ok = paused is not None and gone(paused) and resumed is not None and live(resumed)
        ok &= cycle_ok
        if not cycle_ok and suspend_fail is None:
            suspend_fail = {"cycle": i, "gone": preview_fields(paused), "live": preview_fields(resumed)}
    s.check("repeated_suspend_resume", ok, **({} if ok else suspend_fail))
    ok = True
    pause_fail = None
    for i in range(10):
        s.policy("cached")
        held = s.until(wa, lambda p: p["state"] == "paused")
        s.policy("live")
        resumed = s.until(wa, live)
        cycle_ok = held is not None and held["state"] == "paused" and resumed is not None and live(resumed)
        ok &= cycle_ok
        if not cycle_ok and pause_fail is None:
            pause_fail = {"cycle": i, "paused": preview_fields(held), "live": preview_fields(resumed)}
    s.check("repeated_pause_resume", ok, **({} if ok else pause_fail))

    # Closing while a stream is being created.
    for i in range(3):
        q, wq = s.probe(10 + i)
        s.drop(q)
    time.sleep(1.0)
    s.check("closed_during_negotiation", len(c.windows()) == 2)
    s.drop(a)
    deadline = time.monotonic() + 6
    while c.windows() and time.monotonic() < deadline:
        time.sleep(0.1)
    s.check("closed_windows_removed", not c.windows())
    time.sleep(0.5)
    streams = m31.capture_streams()
    s.check("no_leftover_streams", not streams, streams=streams)

    # Repeated shell restarts.
    r, wr = s.probe(20)
    s.policy("scheduled")
    ok = True
    for _ in range(3):
        s.host.stop()
        ok &= s.wait_offscreen(wr, False)
        s.host.start()
        c.wait_ready(20)
        ok &= live(s.until(wr, live))
    s.check("repeated_shell_restarts", ok)

    # Production lock handling, without the sandbox fallback.
    s.host.stop()
    s.host.lock_fallback = False
    s.host.start()
    c.wait_ready(20)
    time.sleep(1.0)
    s.expect("unknown_lock_state_blocks_capture", wr, lambda p: gone(p) and p["reason"] == "lock state unknown")
    if locker is not None:
        locker.start(True)
        s.expect("lock_service_reports_locked", wr, lambda p: gone(p) and p["reason"] == "session locked")
        s.host.stop()
        s.host.start()
        c.wait_ready(20)
        time.sleep(1.0)
        s.expect("restart_while_locked", wr, lambda p: gone(p) and p["reason"] == "session locked")
        locker.set(False)
        s.expect("unlock_after_restart", wr, live)
        locker.stop()
        s.expect("lost_lock_service_releases", wr, lambda p: gone(p) and p["reason"] == "lock state unknown")
    s.drop(r)


def suspension(s):
    """Compare pausing a retained stream with destroying it."""
    out = {}
    p, w = s.probe(0)
    s.control("minimize", w)
    for label, retain in (("pause", 1), ("destroy", 0)):
        s.control("retain", retain)
        s.policy("suspended")
        s.until(w, gone)
        s.policy("live")
        s.until(w, live)
        time.sleep(1)
        s.policy("cached")
        state = s.until(w, lambda q: q["content"] == "cached")
        released = s.wait_offscreen(w, False)
        time.sleep(1)
        pixels = s.preview(w, True)
        idle = m31.client_fps(p, 2.5)
        streams = m31.capture_streams()
        s.policy("intermittent-1")
        s.until(w, lambda q: q["content"] == "intermittent")
        q0 = s.preview(w)
        since = time.time()
        time.sleep(6)
        q1 = s.preview(w)
        out[label] = {
            "state": state["state"], "offscreen_released": released, "idle_client_fps": idle,
            "cached_pixels": colourful(pixels),
            "pipewire_nodes": len(streams),
            "intermittent_refreshes": q1["refreshes"] - q0["refreshes"],
            "intermittent_streams": q1["streams"] - q0["streams"],
            "intermittent_client_fps": p.fps(since),
            "wakeup_ms": q1["wakeup_ms"], "negotiation_ms": q1["negotiation_ms"],
        }
        print(label, json.dumps(out[label]), flush=True)
    s.drop(p)
    return out


def interactive():
    host = ScheduledHost(test=False)
    host.start()
    print("Session running. Click Services at the left of the taskbar to launch an application. "
          "Left click a preview to activate or minimize, right click opens the window menu, "
          "middle click closes. Stop with Ctrl+C.", flush=True)
    try:
        while host.proc.poll() is None:
            time.sleep(0.5)
    finally:
        host.stop()
    return 0


def inner(args):
    if args.mode == "run":
        return interactive()
    s = Suite()
    result = {"mode": args.mode, "size": args.size, "session": "headless" if args.headless else "nested"}
    try:
        s.start()
        if args.mode == "test":
            integration(s)
        else:
            result["suspension"] = suspension(s)
    except Exception as error:  # reported as a failed run
        import traceback
        traceback.print_exc()
        result["error"] = f"{type(error).__name__}: {error}"
    finally:
        result["checks"] = s.checks
        (RUN / "m32.json").write_text(json.dumps(result, indent=2) + "\n")
        s.cleanup()
    failed = [k for k, v in s.checks.items() if not v["ok"]]
    print(json.dumps({"passed": len(s.checks) - len(failed), "failed": failed, "error": result.get("error")}))
    return 1 if failed or "error" in result else 0


def build():
    builder.build("shell", "tests", "monitor")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("mode", choices=["build", "run", "test", "suspension"])
    parser.add_argument("--size", default="1280x720")
    parser.add_argument("--headless", action="store_true")
    parser.add_argument("--results", type=Path)
    parser.add_argument("--no-build", action="store_true")
    parser.add_argument("--inside", action="store_true", help=argparse.SUPPRESS)
    argv = sys.argv[1:]
    args = parser.parse_args(argv)
    if args.inside:
        return inner(args)
    if args.mode == "build":
        build()
        return 0
    suffix = "" if args.size == "1280x720" else f"-{args.size}"
    out = result_files.reserve_or_exit(args.results, f"scheduled-{args.mode}{suffix}.json") if args.results else None
    if not args.no_build:
        build()
    name = f"m32-{args.mode}{suffix}-{time.strftime('%Y%m%d-%H%M%S')}"
    cmd = [sys.executable, str(ROOT / "tools/sandbox.py"), "kwin", "--name", name, "--size", args.size,
           "--setup", "src/shell/setup.sh",
           "--env", "QT_PLUGIN_PATH=/home/repo/build/workloads/monitor/plugins"]
    if args.headless:
        cmd.append("--headless")
    if args.mode != "run":
        cmd += ["--timeout", "300"]
    code = m3.run_sandbox([*cmd, "--", "python3", "/home/repo/tests/desktop/m32.py", "--inside", *argv])
    produced = ROOT / ".sandbox" / name / "m32.json"
    if out and produced.exists():
        result_files.copy_new(produced, out)
    return code


if __name__ == "__main__":
    sys.exit(main())
