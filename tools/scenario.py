#!/usr/bin/env python3
"""Run a repeatable scenario inside an isolated nested session.

Without --inside this script starts the sandbox itself and stores the result
in the run directory as scenario.json.
"""

import argparse
import json
import os
import statistics
import subprocess
import sys
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
INNER_HERE = Path("/home/repo/tools")
PROBE = HERE / "probe/probe.sh"

SCENARIOS = {
    "minimize": "one animated probe that minimizes itself halfway",
    "windows": "N animated or static probes",
    "obscured": "one probe covered by a maximized probe",
    "workspace": "one probe left on another virtual desktop",
    "media": "control a real MPRIS player",
    "gpu-load": "vkcube alongside one probe",
}


class Probe:
    def __init__(self, probe_id, *options, x11=False):
        self.id = probe_id
        self.events = []
        cmd = [str(PROBE), *(["--x11"] if x11 else []), "--id", str(probe_id), *map(str, options)]
        self.proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        log_dir = Path(os.environ["BLACKSWAN_RUN"]) / "logs"
        self.log = open(log_dir / f"probe-{probe_id}.log", "w")
        self.thread = threading.Thread(target=self._read, daemon=True)
        self.thread.start()

    def _read(self):
        for line in self.proc.stdout:
            self.log.write(line)
            self.log.flush()
            start = line.find("{")
            if start == -1:
                continue
            try:
                event = json.loads(line[start:])
            except json.JSONDecodeError:
                continue
            self.events.append(event)

    def ready(self, timeout=15):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            for event in list(self.events):
                if event["event"] == "ready":
                    return event
            if self.proc.poll() is not None:
                break
            time.sleep(0.05)
        tail = ""
        try:
            self.log.flush()
            tail = Path(self.log.name).read_text()[-400:]
        except OSError:
            pass
        raise RuntimeError(
            f"probe {self.id} did not start; exit={self.proc.poll()} events={len(self.events)} log={tail!r}"
        )

    def info(self):
        event = self.ready()
        return {"window_system": event.get("windowSystem"), "qt_graphics_api": event.get("graphicsApi")}

    def fps(self, since, until=None):
        """Frame rates for whole sampling intervals inside the wall-clock range."""
        until = until or float("inf")
        values = [e["fps"] for e in list(self.events)
                  if e["event"] == "frames" and since + 1.0 <= e["wall"] <= until]
        return round(statistics.median(values), 1) if values else None

    def stop(self):
        if self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(5)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait()
        self.thread.join(2)
        self.log.close()


def run(*cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=kw.pop("timeout", 10), **kw)


def kwin(path, interface, method, *args):
    result = run("busctl", "--user", "--json=short", "call", "org.kde.KWin", path, interface, method, *args)
    if result.returncode:
        raise RuntimeError(result.stderr.strip())
    return json.loads(result.stdout)["data"] if result.stdout.strip() else None


def kwin_property(path, interface, name):
    result = run("busctl", "--user", "--json=short", "get-property", "org.kde.KWin", path, interface, name)
    if result.returncode:
        raise RuntimeError(result.stderr.strip())
    return json.loads(result.stdout)["data"]


def switch_workspace():
    """Show a second virtual desktop. Returns a description or raises."""
    backend = os.environ["BLACKSWAN_BACKEND"]
    if backend == "kwin":
        path, iface = "/VirtualDesktopManager", "org.kde.KWin.VirtualDesktopManager"
        if kwin_property(path, iface, "count") < 2:
            kwin(path, iface, "createDesktop", "us", "1", "BlackSwan 2")
            time.sleep(0.5)
        desktops = kwin_property(path, iface, "desktops")
        target = desktops[-1][1]
        run("busctl", "--user", "set-property", "org.kde.KWin", path, iface, "current", "s", target, check=True)
        time.sleep(0.5)
        if kwin_property(path, iface, "current") != target:
            raise RuntimeError("KWin did not switch desktop")
        return "KWin virtual desktop 2"
    if backend.startswith("enlightenment"):
        remote = ("org.enlightenment.wm.service", "/org/enlightenment/wm/RemoteObject")
        result = run("busctl", "--user", "call", *remote, "org.enlightenment.wm.Desktop", "Show", "ii", "1", "0")
        if result.returncode:
            raise RuntimeError("Enlightenment offers no desktop control with the stock profile. Enable its msgbus "
                               "module or provide a control hook in the experiment module.")
        return "Enlightenment desktop 1,0"
    raise RuntimeError(f"workspace switching is not implemented for {backend}")


def media_control():
    media = subprocess.Popen([str(HERE / "media.sh")], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    target = "org.mpris.MediaPlayer2.vlc"
    path, iface = "/org/mpris/MediaPlayer2", "org.mpris.MediaPlayer2.Player"

    def status():
        result = run("busctl", "--user", "--json=short", "get-property", target, path, iface, "PlaybackStatus")
        return json.loads(result.stdout)["data"] if result.returncode == 0 else None

    def expect(wanted, timeout=10):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if status() == wanted:
                return True
            time.sleep(0.2)
        return False

    try:
        started = expect("Playing", 15)
        run("busctl", "--user", "call", target, path, iface, "Pause")
        paused = expect("Paused")
        run("busctl", "--user", "call", target, path, iface, "Play")
        resumed = expect("Playing")
        return {"player": target, "started": started, "paused": paused, "resumed": resumed,
                "ok": started and paused and resumed}
    finally:
        media.terminate()
        try:
            media.wait(5)
        except subprocess.TimeoutExpired:
            media.kill()
            media.wait()


def execute(args):
    interval = args.interval
    probes = []
    result = {"scenario": args.scenario, "backend": os.environ.get("BLACKSWAN_BACKEND"), "x11_probe": args.x11}
    try:
        time.sleep(args.settle)
        if args.scenario == "media":
            result.update(media_control())
            return result

        if args.scenario == "windows":
            options = ["--static"] if args.static else []
            probes = [Probe(i, *options, x11=args.x11) for i in range(args.count)]
            result["probe"] = [p.info() for p in probes][0]
            time.sleep(2)
            since = time.time()
            time.sleep(interval)
            result["fps"] = [p.fps(since) for p in probes]
            result["ok"] = all(f is not None for f in result["fps"])
            return result

        if args.scenario == "minimize":
            probe = Probe(0, "--minimize-after", interval + 1, x11=args.x11)
            probes.append(probe)
            result["probe"] = probe.info()
            deadline = time.monotonic() + interval + 10
            while not any(e["event"] == "request_minimize" for e in list(probe.events)):
                if time.monotonic() > deadline:
                    raise RuntimeError("probe never requested minimize")
                time.sleep(0.1)
            events = list(probe.events)
            ready = next(e for e in events if e["event"] == "ready")
            minimized = next(e for e in events if e["event"] == "request_minimize")
            time.sleep(interval + 1)
            result["fps_visible"] = probe.fps(ready["wall"] + 0.5, minimized["wall"])
            result["fps_minimized"] = probe.fps(minimized["wall"] + 0.5)
            result["frame_rate_changed"] = (result["fps_visible"] or 0) > 0 and result["fps_minimized"] is not None and result["fps_minimized"] < result["fps_visible"] * 0.5
            result["ok"] = bool(result["fps_visible"]) and result["fps_minimized"] is not None
            return result

        probe = Probe(0, x11=args.x11)
        probes.append(probe)
        result["probe"] = probe.info()
        time.sleep(2)
        since = time.time()
        time.sleep(interval)
        result["fps_before"] = probe.fps(since)

        if args.scenario == "obscured":
            cover = Probe(1, "--maximize", x11=args.x11)
            probes.append(cover)
            cover.ready()
            result["cover"] = cover
        elif args.scenario == "workspace":
            result["workspace"] = switch_workspace()
        elif args.scenario == "gpu-load":
            load = subprocess.Popen(["vkcube"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(1.5)
        since = time.time()
        time.sleep(interval)
        result["fps_after"] = probe.fps(since)
        if args.scenario == "gpu-load":
            result["load_running"] = load.poll() is None
            load.terminate()
            load.wait(5)
        cover = result.pop("cover", None)
        if cover:
            result["cover_visibility"] = cover.events[-1]["visibility"]
        result["ok"] = bool(result["fps_before"]) and result["fps_after"] is not None and result.get("load_running", True)
        return result
    except RuntimeError as error:
        result.pop("cover", None)
        result.update(ok=False, error=str(error))
        return result
    finally:
        for probe in probes:
            probe.stop()


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("backend")
    parser.add_argument("scenario", choices=sorted(SCENARIOS), metavar="{" + ",".join(SCENARIOS) + "}")
    parser.add_argument("--inside", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--headless", action="store_true")
    parser.add_argument("--count", type=int, default=5)
    parser.add_argument("--static", action="store_true")
    parser.add_argument("--x11", action="store_true", help="run probes through XWayland")
    parser.add_argument("--interval", type=float, default=4)
    parser.add_argument("--settle", type=float, default=3)
    parser.add_argument("--name")
    argv = sys.argv[1:]
    args = parser.parse_args(argv)

    if args.inside:
        result = execute(args)
        text = json.dumps(result, indent=2)
        (Path(os.environ["BLACKSWAN_RUN"]) / "scenario.json").write_text(text + "\n")
        print(text)
        return 0 if result["ok"] else 1

    cmd = [sys.executable, str(HERE / "sandbox.py"), args.backend, "--timeout", str(60 + 4 * args.interval)]
    if args.headless:
        cmd.append("--headless")
    if args.name:
        cmd += ["--name", args.name]
    return subprocess.call([*cmd, "--", "python3", str(INNER_HERE / "scenario.py"), "--inside", *argv])


if __name__ == "__main__":
    sys.exit(main())
