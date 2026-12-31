#!/usr/bin/env python3
"""Diagnose mid-drag taskbar feedback."""

import argparse
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tests/desktop"), str(ROOT / "tools")]
import m33  # noqa: E402
from m33 import screenshot, wait_for  # noqa: E402
from m3_hosts import spawn  # noqa: E402


def cells(s):
    return [w for w in s.control.windows() if w.get("cell") and w["cell"][2] > 0]


def inner(args):
    host_args = argparse.Namespace(size=args.size, debug=False, no_animations=False, demo=False, headless=True)
    s = m33.Suite(host_args)
    s.start()
    spawn("kate", ["kate", "--startanon", str(ROOT / "README.md")], m33.app_env())
    spawn("konsole", ["konsole", "--separate", "--hide-menubar", "-e", "bash", "-lc", "exec bash"], m33.app_env())
    spawn("dolphin", ["dolphin", "--new-window", "/home/repo"], m33.app_env())
    wait_for(lambda: len(cells(s)) >= 3, 16)
    time.sleep(0.6)
    ordered = sorted(cells(s), key=lambda w: w["cell"][0])
    a, b = ordered[0], ordered[1]
    start = f"{a['cell'][0] + a['cell'][2] / 2},{a['cell'][1] + a['cell'][3] / 2}"
    insert = f"{b['cell'][0] + 8},{b['cell'][1] + b['cell'][3] / 2}"
    report = {"cells": [{"id": w["id"], "title": w.get("title"), "cell": w["cell"]} for w in ordered],
              "start": start, "insert": insert}
    report["hold"] = s.control("draghold", start, insert)
    time.sleep(0.3)
    report["layout_hold"] = s.control("layout")
    out = Path(os.environ["BLACKSWAN_RUN"])
    grab = out / "shots" / "drag-hold-window.png"
    grab.parent.mkdir(exist_ok=True)
    report["window_grab"] = s.control("screenshot", str(grab))
    report["spectacle"] = str(screenshot("drag-hold-spectacle") or "")
    s.control("dragrelease", insert)
    time.sleep(0.3)
    report["after"] = [{"id": w["id"], "title": w.get("title"), "cell": w.get("cell")} for w in sorted(cells(s), key=lambda w: w["cell"][0])]
    (out / "diagnose-drag.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report), flush=True)
    s.cleanup()
    return 0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--size", default="1280x720")
    parser.add_argument("--inside", action="store_true")
    args = parser.parse_args()
    if args.inside:
        return inner(args)
    dest = ROOT / "experiments/m3.9-results/diagnose-drag"
    dest.mkdir(parents=True, exist_ok=True)
    name = f"m39-diagnose-drag-{time.strftime('%Y%m%d-%H%M%S')}"
    cmd = [sys.executable, str(ROOT / "tools/sandbox.py"), "kwin", "--name", name,
           "--size", args.size, "--headless", "--env", "KDE_FULL_SESSION=true",
           "--setup", "src/platform/kwin/setup.sh",
           "--env", "QT_PLUGIN_PATH=/home/repo/build/workloads/monitor/plugins", "--timeout", "180",
           "--", "python3", "/home/repo/experiments/m3.9-results/diagnose_drag.py", "--inside"]
    code = m33.m3.run_sandbox(cmd)
    run = ROOT / ".sandbox" / name
    for path in (run / "shots").glob("*.png") if (run / "shots").exists() else []:
        (dest / path.name).write_bytes(path.read_bytes())
    if (run / "diagnose-drag.json").exists():
        (dest / "diagnose-drag.json").write_text((run / "diagnose-drag.json").read_text())
    return code


if __name__ == "__main__":
    sys.exit(main())
