#!/usr/bin/env python3
"""Smoke-check M3.9 show desktop, menus, reordering and stacks."""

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


def cells(s):
    return [w for w in s.control.windows() if w.get("cell") and w["cell"][2] > 0]


def inner(args):
    host_args = argparse.Namespace(size=args.size, debug=False, no_animations=False, demo=False, headless=True)
    s = m33.Suite(host_args)
    s.start()
    probes = [s.probe(i, "--static") for i in range(4)]
    wait_for(lambda: len(cells(s)) >= 4, 10)
    time.sleep(0.6)
    report = {"size": args.size}
    out = Path(os.environ["BLACKSWAN_RUN"])

    ids = [w["id"] for w in sorted(cells(s), key=lambda w: w["cell"][0])]
    report["initial"] = ids
    moved = s.control("organise", "move", f"{ids[-1]},0")
    time.sleep(0.3)
    after = [w["id"] for w in sorted(cells(s), key=lambda w: w["cell"][0])]
    report["reordered"] = after
    report["reorder_ok"] = bool(moved.get("ok") and after and after[0] == ids[-1])

    grouped = s.control("organise", "group", f"{after[1]},{after[0]}")
    time.sleep(0.3)
    stacked = [w for w in s.control.windows() if w.get("stack")]
    report["group"] = grouped
    report["stacked"] = [{"id": w["id"], "stack": w.get("stack"), "count": w.get("stack_count"), "cell": w.get("cell")} for w in stacked]
    screenshot("stack-collapsed")

    if stacked:
        s.control("organise", "expand", stacked[0]["stack"])
        time.sleep(0.4)
        screenshot("stack-expanded")
        s.control("organise", "expand", stacked[0]["stack"])
        time.sleep(0.2)

    shown = s.control("showdesktop", "show")
    time.sleep(0.5)
    screenshot("show-desktop")
    restored = s.control("showdesktop", "restore")
    time.sleep(0.4)
    report["showdesktop"] = {"show": shown, "restore": restored}

    visible = sorted(cells(s), key=lambda w: w["cell"][0])
    if visible:
        s.control("menu", visible[-1]["id"], "open")
        time.sleep(0.4)
        layout = s.control("menu", visible[-1]["id"]).get("layout") or {}
        report["menu"] = layout
        screenshot("menu-last")
        s.control("menu", visible[-1]["id"], "close")

    (out / "smoke.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({k: report[k] for k in ("reorder_ok", "showdesktop", "initial", "reordered")}), flush=True)
    for probe, _ in probes:
        s.drop(probe)
    s.cleanup()
    return 0 if report.get("reorder_ok") else 1


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--size", default="1280x720")
    parser.add_argument("--inside", action="store_true")
    args = parser.parse_args()
    if args.inside:
        return inner(args)
    name = f"m39-smoke-{args.size}"
    dest = ROOT / "experiments/m3.9-results/smoke" / args.size
    dest.mkdir(parents=True, exist_ok=True)
    cmd = [sys.executable, str(ROOT / "tools/sandbox.py"), "kwin", "--name", name,
           "--size", args.size, "--headless", "--env", "KDE_FULL_SESSION=true",
           "--setup", "src/platform/kwin/setup.sh",
           "--env", "QT_PLUGIN_PATH=/home/repo/build/workloads/monitor/plugins", "--timeout", "180"]
    code = m33.m3.run_sandbox([*cmd, "--", "python3", "/home/repo/experiments/m3.9-results/smoke.py",
                               "--inside", "--size", args.size])
    run = ROOT / ".sandbox" / name
    for path in list(run.glob("*.png")) + list((run / "shots").glob("*.png")):
        (dest / path.name).write_bytes(path.read_bytes())
    for src in run.rglob("smoke.json"):
        (dest / "smoke.json").write_text(src.read_text())
        break
    log = run / "logs" / "shell.log"
    if log.exists():
        (dest / "shell.log").write_text(log.read_text())
    return code


if __name__ == "__main__":
    sys.exit(main())
