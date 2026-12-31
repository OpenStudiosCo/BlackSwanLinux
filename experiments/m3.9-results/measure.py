#!/usr/bin/env python3
"""Measure M3.9 organisation, stack and Show Desktop resource impact."""

import argparse
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tests/desktop"), str(ROOT / "benchmarks/scripts")]
import m33  # noqa: E402
import measure  # noqa: E402
from m33 import wait_for  # noqa: E402


def shell_pid():
    for pid in os.listdir("/proc"):
        if not pid.isdigit():
            continue
        try:
            if Path(f"/proc/{pid}/comm").read_text().strip() == "blackswan-shell":
                return int(pid)
        except OSError:
            continue
    return None


def streams(s):
    return sum(1 for w in s.control.windows() if w.get("preview", {}).get("stream"))


def snapshot(s):
    pid = shell_pid()
    idle = None
    if pid:
        t0 = measure.processes()
        time.sleep(2.0)
        t1 = measure.processes()
        if pid in t0 and pid in t1:
            idle = round((t1[pid][2] - t0[pid][2]) / 2.0 * 100, 2)
    runtime = None
    try:
        runtime = json.loads(Path(os.environ["BLACKSWAN_RUN"], "runtime.json").read_text())
    except (OSError, json.JSONDecodeError, KeyError):
        runtime = None
    windows = s.control.windows()
    return {
        "shell_pid": pid,
        "shell_pss_mib": round(measure.pss(pid), 2) if pid else None,
        "idle_shell_cpu_percent": idle,
        "streams": streams(s),
        "windows": len(windows),
        "visible_cells": len([w for w in windows if w.get("cell") and w["cell"][2] > 0]),
        "stacks": len({w.get("stack") for w in windows if w.get("stack")}),
        "runtime": runtime,
    }


def inner(args):
    s = m33.Suite(args)
    result = {"size": args.size}
    extras = []
    try:
        s.start()
        wait_for(lambda: s.control("list").get("ok"), 8)
        time.sleep(3.0)
        result["idle_empty"] = snapshot(s)
        for count in (4, 8):
            while len(s.control.windows()) < count:
                extras.append(s.probe(len(extras), "--static")[0])
                time.sleep(0.05)
            wait_for(lambda count=count: len(s.control.windows()) >= count, 8)
            time.sleep(1.0)
            result[f"windows_{count}"] = snapshot(s)
        ids = [w["id"] for w in s.control.windows()]
        if len(ids) >= 8:
            s.control("organise", "group", f"{ids[1]},{ids[0]}")
            s.control("organise", "group", f"{ids[3]},{ids[2]}")
            s.control("organise", "add", f"{ids[4]},{s.control.windows()[0].get('stack')}")
            time.sleep(0.8)
            result["collapsed_stacks"] = snapshot(s)
            stack = next((w.get("stack") for w in s.control.windows() if w.get("stack")), "")
            if stack:
                s.control("organise", "expand", stack)
                time.sleep(0.8)
                result["expanded_stack"] = snapshot(s)
                s.control("organise", "expand", stack)
                time.sleep(0.4)
        visible = [w for w in s.control.windows() if w.get("cell") and w["cell"][2] > 0]
        if len(visible) >= 2:
            a, b = visible[0], visible[1]
            s.control("drag",
                      f"{a['cell'][0] + a['cell'][2] / 2},{a['cell'][1] + a['cell'][3] / 2}",
                      f"{b['cell'][0] + 8},{b['cell'][1] + b['cell'][3] / 2}")
            time.sleep(0.6)
            result["after_drag"] = snapshot(s)
        s.control("showdesktop", "show")
        time.sleep(0.6)
        result["show_desktop"] = snapshot(s)
        s.control("showdesktop", "restore")
        time.sleep(0.6)
        result["show_desktop_restored"] = snapshot(s)
        log = Path(os.environ["BLACKSWAN_RUN"], "logs/shell.log").read_text(errors="replace")
        result["qml"] = [line for line in log.splitlines() if ".qml:" in line][:8]
    except Exception as error:
        import traceback
        traceback.print_exc()
        result["error"] = f"{type(error).__name__}: {error}"
    finally:
        for proc in extras:
            if getattr(proc, "poll", lambda: 0)() is None:
                proc.terminate()
        (Path(os.environ["BLACKSWAN_RUN"]) / "m39-measure.json").write_text(json.dumps(result, indent=2) + "\n")
        s.cleanup()
    print(json.dumps({"error": result.get("error"), "keys": [k for k in result if k not in ("qml",)]}))
    return 1 if result.get("error") else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--size", default="1280x720")
    parser.add_argument("--inside", action="store_true")
    parser.add_argument("--headless", action="store_true")
    args = parser.parse_args()
    args.debug = args.no_animations = args.demo = False
    args.mode = "measure"
    if args.inside:
        return inner(args)
    dest = ROOT / "experiments/m3.9-results/measure"
    dest.mkdir(parents=True, exist_ok=True)
    name = f"m39-measure-{args.size}-{time.strftime('%Y%m%d-%H%M%S')}"
    cmd = [sys.executable, str(ROOT / "tools/sandbox.py"), "kwin", "--name", name,
           "--size", args.size, "--env", "KDE_FULL_SESSION=true", "--setup", "src/platform/kwin/setup.sh",
           "--env", "QT_PLUGIN_PATH=/home/repo/build/workloads/monitor/plugins", "--timeout", "420", "--headless",
           "--", "python3", "/home/repo/experiments/m3.9-results/measure.py", "--inside", "--size", args.size, "--headless"]
    code = m33.m3.run_sandbox(cmd)
    produced = ROOT / ".sandbox" / name / "m39-measure.json"
    if produced.exists():
        (dest / f"measure-{args.size}.json").write_text(produced.read_text())
    return code


if __name__ == "__main__":
    sys.exit(main())
