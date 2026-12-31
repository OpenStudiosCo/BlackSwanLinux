#!/usr/bin/env python3
"""Measure M3.6 idle cost, Services overhead and opening latency.

  m36_measure.py --size 1280x720 --label before
"""

import argparse
import json
import os
import shutil
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tests/desktop"), str(ROOT / "benchmarks/scripts")]
import m33  # noqa: E402
import measure  # noqa: E402
from m33 import wait_for  # noqa: E402

HERE = "tests/desktop"


def shell_pid():
    for pid in os.listdir("/proc"):
        if not pid.isdigit():
            continue
        try:
            comm = Path(f"/proc/{pid}/comm").read_text().strip()
        except OSError:
            continue
        if comm == "blackswan-shell":
            return int(pid)
    return None


def snapshot():
    pid = shell_pid()
    session = 0.0
    processes = []
    for entry in os.listdir("/proc"):
        if not entry.isdigit():
            continue
        pss = measure.pss(int(entry))
        if pss:
            session += pss
            try:
                comm = Path(f"/proc/{entry}/comm").read_text().strip()
            except OSError:
                comm = ""
            processes.append({"pid": int(entry), "comm": comm, "pss_mib": round(pss, 2)})
    idle = None
    if pid:
        t0 = measure.processes()
        time.sleep(2.0)
        t1 = measure.processes()
        if pid in t0 and pid in t1:
            idle = round((t1[pid][2] - t0[pid][2]) / 2.0 * 100, 2)
    captures = None
    if pid:
        try:
            runtime = json.loads(Path(os.environ["BLACKSWAN_RUN"], "runtime.json").read_text())
            captures = runtime
        except (OSError, json.JSONDecodeError, KeyError):
            captures = None
    return {
        "shell_pid": pid,
        "shell_pss_mib": round(measure.pss(pid), 2) if pid else None,
        "session_pss_mib": round(session, 2),
        "idle_shell_cpu_percent": idle,
        "processes": [p for p in processes if p["pss_mib"] >= 1],
        "runtime": captures,
    }


def inner(args):
    s = m33.Suite(args)
    result = {"size": args.size, "label": args.label, "runs": []}
    try:
        started = time.monotonic()
        s.start()
        wait_for(lambda: s.control("list").get("ok") or s.control("layout").get("ok"), 8)
        result["startup_s"] = round(time.monotonic() - started, 3)
        time.sleep(5.0)
        for run in range(args.repeat):
            sample = {"run": run + 1}
            sample["idle_closed"] = snapshot()
            t0 = time.monotonic()
            s.control("manager", "open", "Programs")
            wait_for(lambda: s.control("manager").get("open"), 4)
            sample["open_programs_s"] = round(time.monotonic() - t0, 3)
            time.sleep(0.8)
            sample["programs_open"] = snapshot()
            s.control("manager", "view", "Settings")
            wait_for(lambda: s.control("manager").get("view") == "Settings", 4)
            time.sleep(1.2)
            sample["settings_open"] = snapshot()
            services = next((w for w in s.control("list").get("windows", [])
                             if (w.get("title") or "") == "Services"), None)
            if services:
                s.control("exclude", services["id"])
                time.sleep(1.0)
                sample["settings_capture_excluded"] = snapshot()
                s.control("exclude", services["id"])
                time.sleep(0.6)
            else:
                sample["settings_capture_excluded"] = None
            t1 = time.monotonic()
            s.control("manager", "view", "Overview")
            wait_for(lambda: s.control("manager").get("sampling"), 4)
            sample["open_overview_s"] = round(time.monotonic() - t1, 3)
            time.sleep(2.0)
            sample["overview_open"] = snapshot()
            s.control("manager", "view", "Performance")
            time.sleep(2.0)
            sample["performance_open"] = snapshot()
            s.control("manager", "close")
            wait_for(lambda: not s.control("manager").get("open"), 3)
            time.sleep(1.0)
            sample["closed_again"] = snapshot()
            t2 = time.monotonic()
            s.control("manager", "open", "Overview")
            wait_for(lambda: s.control("manager").get("open"), 4)
            sample["reopen_s"] = round(time.monotonic() - t2, 3)
            s.control("manager", "close")
            wait_for(lambda: not s.control("manager").get("open"), 3)
            cycles = []
            for cycle in range(4):
                s.control("manager", "open", "Programs")
                wait_for(lambda: s.control("manager").get("open"), 4)
                time.sleep(0.5)
                s.control("manager", "close")
                wait_for(lambda: not s.control("manager").get("open"), 3)
                time.sleep(0.6)
                pid = shell_pid()
                cycles.append({"cycle": cycle + 1, "shell_pss_mib": round(measure.pss(pid), 2) if pid else None})
            sample["open_close_cycles"] = cycles
            result["runs"].append(sample)
        s.control("wallpaper", "image", "none")
        time.sleep(0.6)
        result["solid_background"] = snapshot()
        s.control("wallpaper", "restore")
        time.sleep(0.6)
        result["wallpaper_restored"] = snapshot()
        gpu = Path("/sys/class/drm/card0/device/gpu_busy_percent")
        intel = Path("/sys/class/drm/card0/gt_busy_percent")
        result["gpu"] = {
            "available": gpu.exists() or intel.exists(),
            "busy": (gpu.read_text().strip() if gpu.exists() else intel.read_text().strip() if intel.exists() else None),
        }
        log = Path(os.environ["BLACKSWAN_RUN"], "logs/shell.log").read_text(errors="replace")
        result["qml"] = [line for line in log.splitlines() if ".qml:" in line][:8]
        if result["runs"]:
            result.update({k: result["runs"][0][k] for k in result["runs"][0] if k != "run"})
    except Exception as error:
        import traceback
        traceback.print_exc()
        result["error"] = f"{type(error).__name__}: {error}"
    finally:
        (Path(os.environ["BLACKSWAN_RUN"]) / "m36-measure.json").write_text(json.dumps(result, indent=2) + "\n")
        s.cleanup()
    print(json.dumps({k: result.get(k) for k in ("startup_s", "open_programs_s", "reopen_s", "error")}))
    return 1 if result.get("error") else 0


def session(args):
    name = f"m36-measure-{args.label}-{args.size}-{time.strftime('%Y%m%d-%H%M%S')}"
    cmd = [sys.executable, str(ROOT / "tools/sandbox.py"), "kwin", "--name", name,
           "--size", args.size, "--env", "KDE_FULL_SESSION=true", "--setup", "src/platform/kwin/setup.sh",
           "--env", "QT_PLUGIN_PATH=/home/repo/build/workloads/monitor/plugins", "--timeout", "720", "--headless",
           "--", "python3", f"/home/repo/{HERE}/m36_measure.py", "--inside", "--size", args.size,
           "--label", args.label, "--repeat", str(args.repeat)]
    code = m33.m3.run_sandbox(cmd)
    return code, ROOT / ".sandbox" / name


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--size", default="1280x720")
    parser.add_argument("--label", default="before")
    parser.add_argument("--repeat", type=int, default=2)
    parser.add_argument("--inside", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--no-build", action="store_true")
    parser.add_argument("--out", type=Path, help="directory for measure JSON; default is experiments/m3.6-results/<label>")
    args = parser.parse_args()
    args.mode = "measure"
    args.headless = True
    args.debug = args.no_animations = args.demo = False
    if args.inside:
        return inner(args)
    if not args.no_build:
        m33.build(argparse.Namespace(mode="test", demo=False, no_build=False))
    dest = args.out if args.out else ROOT / "experiments/m3.6-results" / args.label
    dest.mkdir(parents=True, exist_ok=True)
    code, run = session(args)
    produced = run / "m36-measure.json"
    if produced.exists():
        dest.joinpath(f"measure-{args.size}.json").write_text(produced.read_text())
        shutil.copy2(produced, dest / f"measure-{args.size}.json")
    return code


if __name__ == "__main__":
    sys.exit(main())
