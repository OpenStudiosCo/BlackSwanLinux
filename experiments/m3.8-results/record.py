#!/usr/bin/env python3
"""Record genuine nested interaction for M3.8 presentation and Services."""

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tests/desktop"), str(ROOT / "tools")]
import m33  # noqa: E402
from m3_hosts import spawn  # noqa: E402
from m33 import wait_for  # noqa: E402


def start_recording(path):
    attempts = [
        ["spectacle", "-R", "s", "-o", str(path)],
        ["ffmpeg", "-y", "-f", "x11grab", "-video_size", os.environ.get("BLACKSWAN_SIZE", "1280x720"),
         "-i", os.environ.get("DISPLAY", ":0"), "-t", "18", str(path)],
    ]
    for cmd in attempts:
        try:
            proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
            time.sleep(0.8)
            if proc.poll() is None:
                return proc, cmd[0]
            proc.kill()
        except OSError:
            continue
    return None, ""


def stop_recording(proc):
    if not proc:
        return
    proc.terminate()
    try:
        proc.wait(timeout=8)
    except subprocess.TimeoutExpired:
        proc.kill()


def launch_apps():
    return [
        spawn("kate-a", ["kate", "--startanon", str(ROOT / "src/shell/PresentationShell.qml")], m33.app_env()),
        spawn("kate-b", ["kate", "--startanon", str(ROOT / "README.md")], m33.app_env()),
        spawn("konsole", ["konsole", "--separate", "--hide-menubar", "-e", "bash", "-lc",
                          "cd /home/repo && printf 'Black Swan Linux\\n'; exec bash"], m33.app_env()),
        spawn("dolphin", ["dolphin", "--new-window", "/home/repo"], m33.app_env()),
    ]


def inner(args):
    host_args = argparse.Namespace(size=args.size, debug=False, no_animations=False, demo=False, headless=False)
    s = m33.Suite(host_args)
    s.start()
    procs = launch_apps()
    wait_for(lambda: len(s.control.windows()) >= 4, 12)
    time.sleep(1.5)
    out = Path(os.environ["BLACKSWAN_RUN"])
    clips = {}
    notes = []

    def clip(name, action):
        path = out / f"{name}.webm"
        proc, tool = start_recording(path)
        if not proc:
            notes.append(f"{name}: recording unavailable")
            action()
            return
        time.sleep(0.4)
        action()
        time.sleep(0.8)
        stop_recording(proc)
        clips[name] = {"path": str(path), "tool": tool, "exists": path.exists(),
                       "bytes": path.stat().st_size if path.exists() else 0}

    def stacked_hover():
        s.control("desktop", "layout", "stacked")
        time.sleep(0.4)
        for window in [w for w in s.control.windows() if w.get("cell")]:
            s.control("hover", window["id"])
            time.sleep(0.45)
        s.control("hover", "-")

    def angled_focus():
        s.control("desktop", "layout", "angled")
        time.sleep(0.4)
        windows = [w for w in s.control.windows() if w.get("cell")]
        if windows:
            s.control("focus", windows[0]["id"])
            time.sleep(0.4)
            s.control("key", "right")
            time.sleep(0.4)
            s.control("key", "right")

    def overlay_actions():
        windows = [w for w in s.control.windows() if w.get("cell")]
        if not windows:
            return
        s.control("hover", windows[0]["id"])
        time.sleep(0.5)
        s.control("menu", windows[0]["id"])
        time.sleep(0.8)
        s.control("menu", windows[0]["id"], "close")

    def switch_layouts():
        for layout in ("flat", "stacked", "angled", "flat"):
            s.control("desktop", "layout", layout)
            time.sleep(0.7)

    def services_relations():
        s.control("manager", "open", "Overview")
        time.sleep(1.2)
        s.control("manager", "select", "org.kde.kate")
        time.sleep(1.2)
        s.control("manager", "close")

    def minimise_restore():
        windows = [w for w in s.control.windows() if w.get("cell")]
        if not windows:
            return
        s.control("minimize", windows[0]["id"])
        time.sleep(1.0)
        s.control("restore", windows[0]["id"])
        time.sleep(1.0)

    clip("stacked-pointer", stacked_hover)
    clip("angled-focus", angled_focus)
    clip("overlay-actions", overlay_actions)
    clip("layout-switch", switch_layouts)
    clip("services-relations", services_relations)
    clip("minimise-restore", minimise_restore)
    report = {"size": args.size, "clips": clips, "notes": notes}
    (out / "record.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report), flush=True)
    for proc in procs:
        if proc.poll() is None:
            proc.terminate()
    s.cleanup()
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--size", default="1280x720")
    parser.add_argument("--inside", action="store_true")
    args = parser.parse_args()
    if args.inside:
        return inner(args)
    dest = ROOT / "experiments/m3.8-results/screencasts"
    dest.mkdir(parents=True, exist_ok=True)
    name = f"m38-record-{args.size}-{time.strftime('%Y%m%d-%H%M%S')}"
    cmd = [sys.executable, str(ROOT / "tools/sandbox.py"), "kwin", "--name", name,
           "--size", args.size, "--env", "KDE_FULL_SESSION=true", "--setup", "src/platform/kwin/setup.sh",
           "--env", "QT_PLUGIN_PATH=/home/repo/build/workloads/monitor/plugins", "--timeout", "600",
           "--", "python3", "/home/repo/experiments/m3.8-results/record.py", "--inside", "--size", args.size]
    code = m33.m3.run_sandbox(cmd)
    run = ROOT / ".sandbox" / name
    for path in run.glob("*.webm"):
        (dest / path.name).write_bytes(path.read_bytes())
    if (run / "record.json").exists():
        (dest / "record.json").write_text((run / "record.json").read_text())
    return code


if __name__ == "__main__":
    sys.exit(main())
