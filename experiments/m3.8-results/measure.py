#!/usr/bin/env python3
"""Measure M3.8 presentation layouts and Services relationship cost."""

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


def snapshot():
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
    listing = None
    return {
        "shell_pid": pid,
        "shell_pss_mib": round(measure.pss(pid), 2) if pid else None,
        "idle_shell_cpu_percent": idle,
        "runtime": runtime,
        "listing": listing,
    }


def streams(s):
    return sum(1 for w in s.control.windows() if w.get("preview", {}).get("stream"))


def inner(args):
    s = m33.Suite(args)
    result = {"size": args.size, "layouts": {}, "counts": {}}
    extras = []
    try:
        s.start()
        wait_for(lambda: s.control("list").get("ok"), 8)
        time.sleep(3.0)
        result["idle_empty"] = snapshot()
        for count in (4, 8, 20):
            while len([w for w in s.control.windows() if w.get("cell")]) < count:
                extras.append(s.probe(len(extras), "--static")[0])
                time.sleep(0.05)
            wait_for(lambda count=count: len([w for w in s.control.windows() if w.get("cell")]) >= count, 8)
            time.sleep(1.0)
            for layout in ("flat", "stacked", "angled"):
                s.control("desktop", "layout", layout)
                wait_for(lambda layout=layout: s.control("list").get("layout") == layout, 3)
                time.sleep(1.2)
                sample = snapshot()
                sample["layout"] = s.control("list").get("layout")
                sample["windows"] = len([w for w in s.control.windows() if w.get("cell")])
                sample["streams"] = streams(s)
                sample["overflow"] = s.control("list").get("overflow")
                result["counts"][f"{layout}-{count}"] = sample
        s.control("desktop", "layout", "flat")
        time.sleep(0.6)
        result["services_closed"] = snapshot()
        s.control("manager", "open", "Overview")
        wait_for(lambda: s.control("manager", "list").get("open"), 4)
        time.sleep(2.0)
        result["services_overview_open"] = snapshot()
        s.control("manager", "close")
        wait_for(lambda: not s.control("manager", "list").get("open"), 3)
        time.sleep(1.0)
        result["services_closed_again"] = snapshot()
        windows = [w for w in s.control.windows() if w.get("cell")]
        if windows:
            s.control("desktop", "layout", "stacked")
            time.sleep(0.4)
            before = snapshot()
            for window in windows[:8]:
                s.control("hover", window["id"])
                time.sleep(0.12)
            s.control("hover", "-")
            time.sleep(0.8)
            after = snapshot()
            result["stacked_hover_travel"] = {"before": before, "after": after}
        gpu = Path("/sys/class/drm/card0/gt_busy_percent")
        result["gpu"] = {
            "available": gpu.exists(),
            "busy": gpu.read_text().strip() if gpu.exists() else None,
        }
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
        (Path(os.environ["BLACKSWAN_RUN"]) / "m38-measure.json").write_text(json.dumps(result, indent=2) + "\n")
        s.cleanup()
    print(json.dumps({"error": result.get("error"), "counts": list(result.get("counts", {}))}))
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
    dest = ROOT / "experiments/m3.8-results/measure"
    dest.mkdir(parents=True, exist_ok=True)
    name = f"m38-measure-{args.size}-{time.strftime('%Y%m%d-%H%M%S')}"
    cmd = [sys.executable, str(ROOT / "tools/sandbox.py"), "kwin", "--name", name,
           "--size", args.size, "--env", "KDE_FULL_SESSION=true", "--setup", "src/platform/kwin/setup.sh",
           "--env", "QT_PLUGIN_PATH=/home/repo/build/workloads/monitor/plugins", "--timeout", "720", "--headless",
           "--", "python3", "/home/repo/experiments/m3.8-results/measure.py", "--inside", "--size", args.size, "--headless"]
    code = m33.m3.run_sandbox(cmd)
    produced = ROOT / ".sandbox" / name / "m38-measure.json"
    if produced.exists():
        (dest / f"measure-{args.size}.json").write_text(produced.read_text())
    return code


if __name__ == "__main__":
    sys.exit(main())
