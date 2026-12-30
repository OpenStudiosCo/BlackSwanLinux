#!/usr/bin/env python3
"""Measure Increment 5 idle cost, Services overhead and opening latency."""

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
    wallpaper = 0
    if pid:
        try:
            for line in Path(f"/proc/{pid}/smaps").read_text(errors="replace").splitlines():
                if "wallpapers" in line or line.endswith(".JPG") or line.endswith(".jpg"):
                    wallpaper += 1
        except OSError:
            pass
    return {
        "shell_pid": pid,
        "shell_pss_mib": round(measure.pss(pid), 2) if pid else None,
        "session_pss_mib": round(session, 2),
        "idle_shell_cpu_percent": idle,
        "wallpaper_maps": wallpaper,
        "processes": [p for p in processes if p["pss_mib"] >= 1],
    }


def inner(args):
    s = m33.Suite(args)
    result = {"size": args.size}
    try:
        s.start()
        time.sleep(5.0)
        result["idle_closed"] = snapshot()
        t0 = time.monotonic()
        s.control("manager", "open", "Programs")
        wait_for(lambda: s.control("manager").get("open"), 4)
        result["open_programs_s"] = round(time.monotonic() - t0, 3)
        time.sleep(0.8)
        result["programs_open"] = snapshot()
        t1 = time.monotonic()
        s.control("manager", "view", "Overview")
        wait_for(lambda: s.control("manager").get("sampling"), 4)
        result["open_overview_s"] = round(time.monotonic() - t1, 3)
        time.sleep(2.0)
        result["overview_open"] = snapshot()
        s.control("manager", "view", "Performance")
        time.sleep(2.0)
        result["performance_open"] = snapshot()
        s.control("manager", "close")
        wait_for(lambda: not s.control("manager").get("open"), 3)
        time.sleep(1.0)
        result["closed_again"] = snapshot()
        t2 = time.monotonic()
        s.control("manager", "open", "Programs")
        wait_for(lambda: s.control("manager").get("open"), 4)
        result["reopen_s"] = round(time.monotonic() - t2, 3)
        s.control("manager", "close")
        s.control("desktop", "treatment", "glass")
        time.sleep(0.8)
        result["glass_idle"] = snapshot()
        s.control("desktop", "treatment", "baseline")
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
    except Exception as error:
        import traceback
        traceback.print_exc()
        result["error"] = f"{type(error).__name__}: {error}"
    finally:
        (Path(os.environ["BLACKSWAN_RUN"]) / "inc5-measure.json").write_text(json.dumps(result, indent=2) + "\n")
        s.cleanup()
    print(json.dumps({k: result.get(k) for k in ("open_programs_s", "reopen_s", "error")}))
    return 1 if result.get("error") else 0


def session(args):
    name = f"inc5-measure-{args.size}-{time.strftime('%Y%m%d-%H%M%S')}"
    cmd = [sys.executable, str(ROOT / "tools/sandbox.py"), "kwin", "--name", name,
           "--size", args.size, "--env", "KDE_FULL_SESSION=true", "--setup", "src/platform/kwin/setup.sh",
           "--env", "QT_PLUGIN_PATH=/home/repo/build/workloads/monitor/plugins", "--timeout", "300", "--headless",
           "--", "python3", f"/home/repo/{HERE}/inc5_measure.py", "--inside", "--size", args.size]
    code = m33.m3.run_sandbox(cmd)
    return code, ROOT / ".sandbox" / name


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--size", default="1280x720")
    parser.add_argument("--inside", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--no-build", action="store_true")
    args = parser.parse_args()
    args.mode = "measure"
    args.headless = True
    args.debug = args.no_animations = args.demo = False
    if args.inside:
        return inner(args)
    if not args.no_build:
        m33.build(argparse.Namespace(mode="test", demo=False, no_build=False))
    code, run = session(args)
    produced = run / "inc5-measure.json"
    dest = ROOT / "experiments/m3.5-results/increment-5"
    dest.mkdir(parents=True, exist_ok=True)
    if produced.exists():
        dest.joinpath(f"measure-{args.size}.json").write_text(produced.read_text())
    return code


if __name__ == "__main__":
    sys.exit(main())
