#!/usr/bin/env python3
"""Capture chronological nested frames of M3.9 organisation interactions."""

import argparse
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tests/desktop"), str(ROOT / "tools")]
import m33  # noqa: E402
from m33 import screenshot, wait_for  # noqa: E402
from m3_hosts import spawn  # noqa: E402


def cells(s):
    return [w for w in s.control.windows() if w.get("cell") and w["cell"][2] > 0]


def frame(report, name):
    path = screenshot(name)
    report["frames"].append({
        "name": name,
        "utc": datetime.now(timezone.utc).isoformat(),
        "path": str(path) if path else "",
    })
    return path


def inner(args):
    host_args = argparse.Namespace(size=args.size, debug=False, no_animations=False, demo=False, headless=True)
    s = m33.Suite(host_args)
    s.start()
    procs = [
        spawn("kate-a", ["kate", "--startanon", str(ROOT / "src/shell/PresentationShell.qml")], m33.app_env()),
        spawn("kate-b", ["kate", "--startanon", str(ROOT / "README.md")], m33.app_env()),
        spawn("konsole-a", ["konsole", "--separate", "--hide-menubar", "-e", "bash", "-lc",
                            "cd /home/repo && printf 'Black Swan Linux\\n'; exec bash"], m33.app_env()),
        spawn("konsole-b", ["konsole", "--separate", "--hide-menubar", "-e", "bash", "-lc",
                            "cd /home/repo && printf 'Second Konsole\\n'; exec bash"], m33.app_env()),
        spawn("dolphin", ["dolphin", "--new-window", "/home/repo"], m33.app_env()),
        spawn("settings", ["systemsettings"], m33.app_env()),
    ]
    wait_for(lambda: len(cells(s)) >= 5, 20)
    time.sleep(0.8)
    report = {"size": args.size, "kind": "chronological compositor frames", "frames": []}
    frame(report, "01-desktop")
    visible = sorted(cells(s), key=lambda w: w["cell"][0])
    if len(visible) >= 2:
        a, b = visible[0], visible[-1]
        s.control("drag",
                  f"{a['cell'][0] + a['cell'][2] / 2},{a['cell'][1] + a['cell'][3] / 2}",
                  f"{b['cell'][0] + b['cell'][2] - 8},{b['cell'][1] + b['cell'][3] / 2}")
        time.sleep(0.4)
        frame(report, "02-reordered")
        visible = sorted(cells(s), key=lambda w: w["cell"][0])
        left, right = visible[0], visible[1]
        s.control("drag",
                  f"{left['cell'][0] + left['cell'][2] / 2},{left['cell'][1] + left['cell'][3] / 2}",
                  f"{right['cell'][0] + right['cell'][2] / 2},{right['cell'][1] + right['cell'][3] / 2}")
        time.sleep(0.4)
        frame(report, "03-stack-created")
        stacked = next((w for w in cells(s) if w.get("stack")), None)
        if stacked:
            s.control("click",
                      f"{stacked['cell'][0] + stacked['cell'][2] / 2},{stacked['cell'][1] + stacked['cell'][3] / 2}")
            time.sleep(0.5)
            frame(report, "04-stack-expanded")
            s.control("key", "escape")
            time.sleep(0.3)
            frame(report, "05-stack-collapsed")
    s.control("showdesktop", "show")
    time.sleep(0.4)
    frame(report, "06-show-desktop")
    s.control("showdesktop", "restore")
    time.sleep(0.4)
    frame(report, "07-show-desktop-restored")
    Path(os.environ["BLACKSWAN_RUN"], "sequence.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"frames": [f["name"] for f in report["frames"]]}), flush=True)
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
    dest = ROOT / "experiments/m3.9-results/recording" / args.size
    dest.mkdir(parents=True, exist_ok=True)
    name = f"m39-sequence-{args.size}-{time.strftime('%Y%m%d-%H%M%S')}"
    cmd = [sys.executable, str(ROOT / "tools/sandbox.py"), "kwin", "--name", name,
           "--size", args.size, "--headless", "--env", "KDE_FULL_SESSION=true",
           "--setup", "src/platform/kwin/setup.sh",
           "--env", "QT_PLUGIN_PATH=/home/repo/build/workloads/monitor/plugins", "--timeout", "240"]
    code = m33.m3.run_sandbox([*cmd, "--", "python3", "/home/repo/experiments/m3.9-results/capture_sequence.py",
                               "--inside", "--size", args.size])
    run = ROOT / ".sandbox" / name
    for path in (run / "shots").glob("*.png"):
        (dest / path.name).write_bytes(path.read_bytes())
    produced = next(run.rglob("sequence.json"), None)
    if produced:
        (dest / "sequence.json").write_text(produced.read_text())
    return code


if __name__ == "__main__":
    sys.exit(main())
