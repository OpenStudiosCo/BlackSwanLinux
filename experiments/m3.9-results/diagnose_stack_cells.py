#!/usr/bin/env python3
"""Dump taskbar cell geometry after creating a manual stack."""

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


def brief(windows):
    rows = []
    for w in windows:
        rows.append({
            "id": w.get("id"),
            "title": w.get("title"),
            "app": w.get("app_id"),
            "active": w.get("active"),
            "cell": w.get("cell"),
            "stack": w.get("stack"),
            "count": w.get("stack_count"),
            "rep": w.get("representation"),
            "source": (w.get("preview") or {}).get("source"),
            "content": (w.get("preview") or {}).get("content"),
            "mode": (w.get("preview") or {}).get("mode"),
        })
    return rows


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
    wait_for(lambda: len(cells(s)) >= 6, 18)
    time.sleep(1.0)
    report = {"desktop": brief(s.control.windows())}
    ids = [w["id"] for w in sorted(cells(s), key=lambda w: w["cell"][0])]
    s.control("organise", "move", f"{ids[-1]},0")
    time.sleep(0.4)
    ids = [w["id"] for w in sorted(cells(s), key=lambda w: w["cell"][0])]
    report["reordered"] = brief(sorted(cells(s), key=lambda w: w["cell"][0]))
    grouped = s.control("organise", "group", f"{ids[1]},{ids[0]}")
    time.sleep(0.5)
    report["group"] = grouped
    report["collapsed"] = brief(s.control.windows())
    report["visible_collapsed"] = brief(sorted(cells(s), key=lambda w: w["cell"][0]))
    screenshot("diag-collapsed")
    stacked = [w for w in s.control.windows() if w.get("stack")]
    if stacked:
        s.control("organise", "expand", stacked[0]["stack"])
        time.sleep(0.5)
        report["expanded"] = brief(s.control.windows())
        report["layout"] = s.control("layout")
        screenshot("diag-expanded")
        s.control("organise", "expand", stacked[0]["stack"])
        time.sleep(0.4)
        report["recollapsed"] = brief(s.control.windows())
        report["visible_recollapsed"] = brief(sorted(cells(s), key=lambda w: w["cell"][0]))
        screenshot("diag-recollapsed")
    Path(os.environ["BLACKSWAN_RUN"], "diagnose-stack-cells.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({
        "visible_collapsed": report.get("visible_collapsed"),
        "visible_recollapsed": report.get("visible_recollapsed"),
    }, indent=2), flush=True)
    for proc in procs:
        if proc.poll() is None:
            proc.terminate()
    s.cleanup()
    return 0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--size", default="1280x720")
    parser.add_argument("--inside", action="store_true")
    args = parser.parse_args()
    if args.inside:
        return inner(args)
    dest = ROOT / "experiments/m3.9-results/diagnose-stack"
    dest.mkdir(parents=True, exist_ok=True)
    name = f"m39-diag-stack-{time.strftime('%Y%m%d-%H%M%S')}"
    cmd = [sys.executable, str(ROOT / "tools/sandbox.py"), "kwin", "--name", name,
           "--size", args.size, "--headless", "--env", "KDE_FULL_SESSION=true",
           "--setup", "src/platform/kwin/setup.sh",
           "--env", "QT_PLUGIN_PATH=/home/repo/build/workloads/monitor/plugins", "--timeout", "180"]
    code = m33.m3.run_sandbox([*cmd, "--", "python3", "/home/repo/experiments/m3.9-results/diagnose_stack_cells.py",
                               "--inside", "--size", args.size])
    run = ROOT / ".sandbox" / name
    for path in list(run.glob("*.png")) + list((run / "shots").glob("*.png")):
        (dest / path.name).write_bytes(path.read_bytes())
    for src in run.rglob("diagnose-stack-cells.json"):
        (dest / "diagnose-stack-cells.json").write_text(src.read_text())
        break
    return code


if __name__ == "__main__":
    sys.exit(main())
