#!/usr/bin/env python3
"""Measure M3.9.6.1 title and presentation cost in an isolated nested session.

  m3961_measure.py --size 1920x1080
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
import m3961  # noqa: E402
from m33 import wait_for  # noqa: E402
from nested_eis import NestedEis  # noqa: E402

HERE = "tests/desktop"
SAMPLE_S = 8.0


def comm_pid(name):
    for pid in os.listdir("/proc"):
        if not pid.isdigit():
            continue
        try:
            if Path(f"/proc/{pid}/comm").read_text().strip() == name:
                return int(pid)
        except OSError:
            continue
    return None


def cpu_sample(seconds):
    p0 = measure.processes()
    time.sleep(seconds)
    p1 = measure.processes()
    groups = {}
    for pid, (comm, _, cpu, reaped) in p1.items():
        if pid not in p0:
            continue
        used = (cpu - p0[pid][2]) + max(0.0, reaped - p0[pid][3])
        key = "kwin" if comm == "kwin_wayland" else "shell" if comm == "blackswan-shell" else None
        if not key:
            continue
        acc = groups.setdefault(key, {"cpu_pct": 0.0, "pss_mib": 0.0})
        acc["cpu_pct"] += used / seconds * 100
        acc["pss_mib"] += measure.pss(pid)
    for item in groups.values():
        item["cpu_pct"] = round(item["cpu_pct"], 2)
        item["pss_mib"] = round(item["pss_mib"], 2)
    return groups


def streams(s):
    return sum(1 for w in s.control.windows() if (w.get("preview") or {}).get("stream"))


def gpu_busy():
    gpu = Path("/sys/class/drm/card0/device/gpu_busy_percent")
    intel = Path("/sys/class/drm/card0/gt_busy_percent")
    if gpu.exists():
        return {"available": True, "busy": gpu.read_text().strip()}
    if intel.exists():
        return {"available": True, "busy": intel.read_text().strip()}
    return {"available": False, "busy": None}


def pointer_latency(s, eis, samples=8):
    cells = m3961.taskbar_cells(s)
    if len(cells) < 2:
        return {"samples": 0}
    timings = []
    for i in range(samples):
        target = cells[i % len(cells)]
        target, fx, fy = m3961.face_point(s, target)
        m3961.activate_away(s, target["id"])
        sx, sy = m3961.screen_of(m3961.layout(s), fx, fy)
        started = time.monotonic()
        eis.click(sx, sy, settle=0.04)
        wait_for(lambda: m3961.active_id(s) == target["id"], 1.2)
        timings.append(round((time.monotonic() - started) * 1000, 1))
    return {"samples": len(timings), "ms": timings,
            "median_ms": sorted(timings)[len(timings) // 2] if timings else None}


def hover_pass(s, eis):
    cells = m3961.taskbar_cells(s)
    layout_before = m3961.inventory(s).get("layoutGeneration")
    streams_before = streams(s)
    for window in cells:
        window, fx, fy = m3961.face_point(s, window)
        sx, sy = m3961.screen_of(m3961.layout(s), fx, fy)
        eis.move(sx, sy)
        time.sleep(0.04)
    time.sleep(0.2)
    return {
        "layout_generation_before": layout_before,
        "layout_generation_after": m3961.inventory(s).get("layoutGeneration"),
        "streams_before": streams_before,
        "streams_after": streams(s),
    }


def scenario(s, eis, name, **desktop):
    m3961.apply_desktop(s.control, **desktop)
    time.sleep(0.6)
    idle = cpu_sample(SAMPLE_S)
    hover = hover_pass(s, eis)
    moving = cpu_sample(2.0)
    latency = pointer_latency(s, eis)
    return {
        "name": name,
        "desktop": s.control("desktop"),
        "idle": idle,
        "hover_cpu": moving,
        "hover": hover,
        "latency": latency,
        "streams": streams(s),
        "gpu": gpu_busy(),
    }


def inner(args):
    s = m33.Suite(args)
    result = {"size": args.size, "sample_s": SAMPLE_S, "scenarios": []}
    apps = launched = None
    eis = None
    try:
        s.start()
        s.control("pointer", 1)
        apps = m3961.launch_apps()
        wait_for(lambda: len(m3961.taskbar_cells(s)) >= 5, 20)
        s.control("wallpaper", "image", "DSC_0080.JPG")
        eis = NestedEis()
        result["scenarios"].append(scenario(
            s, eis, "isometric-titles-effects-off",
            composition="floating-islands", height="136", layout="angled", angled="isometric",
            edge="bottom", sizing="manual", appearance="dark", effects="off", titles="1"))
        result["scenarios"].append(scenario(
            s, eis, "isometric-no-titles-effects-off",
            titles="0", effects="off"))
        result["scenarios"].append(scenario(
            s, eis, "isometric-titles-cinematic",
            titles="1", effects="cinematic", appearance="neon", glow="0.85", reactive="1"))
        result["scenarios"].append(scenario(
            s, eis, "flat-titles-cinematic",
            layout="flat", effects="cinematic"))
        launched = []
        for name in ("cube", "swarm", "field"):
            try:
                launched.append(m3961.launch_workload(name))
            except Exception:
                pass
        time.sleep(0.8)
        result["scenarios"].append(scenario(
            s, eis, "isometric-titles-cinematic-animated",
            layout="angled", angled="isometric", effects="cinematic", titles="1"))
        log = Path(os.environ["BLACKSWAN_RUN"], "logs/shell.log").read_text(errors="replace")
        result["qml"] = [line for line in log.splitlines() if ".qml:" in line][:8]
    except Exception as error:
        import traceback
        traceback.print_exc()
        result["error"] = f"{type(error).__name__}: {error}"
    finally:
        if eis:
            eis.close()
        if launched:
            for app in launched:
                try:
                    app.stop()
                except Exception:
                    pass
        if apps:
            m3961.stop_apps(apps)
        (Path(os.environ["BLACKSWAN_RUN"]) / "m3961-measure.json").write_text(json.dumps(result, indent=2) + "\n")
        s.cleanup()
    print(json.dumps({"scenarios": len(result.get("scenarios") or []), "error": result.get("error")}))
    return 1 if result.get("error") else 0


def session(args):
    name = f"m3961-measure-{args.size}-{time.strftime('%Y%m%d-%H%M%S')}"
    cmd = [sys.executable, str(ROOT / "tools/sandbox.py"), "kwin", "--name", name,
           "--size", args.size, "--env", "KDE_FULL_SESSION=true", "--setup", "src/platform/kwin/setup.sh",
           "--env", "QT_PLUGIN_PATH=/home/repo/build/workloads/monitor/plugins", "--timeout", "900", "--headless",
           "--", "python3", f"/home/repo/{HERE}/m3961_measure.py", "--inside", "--size", args.size]
    code = m33.m3.run_sandbox(cmd)
    return code, ROOT / ".sandbox" / name


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--size", default="1920x1080")
    parser.add_argument("--inside", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--no-build", action="store_true")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    args.mode = "measure"
    args.headless = True
    args.debug = args.no_animations = args.demo = False
    if args.inside:
        return inner(args)
    dest = args.out if args.out else ROOT / "experiments/m3.9.6.1-results/performance"
    dest.mkdir(parents=True, exist_ok=True)
    code, run = session(args)
    produced = run / "m3961-measure.json"
    if produced.exists():
        shutil.copy2(produced, dest / f"measure-{args.size}.json")
    return code


if __name__ == "__main__":
    sys.exit(main())
