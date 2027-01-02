#!/usr/bin/env python3
"""Measure M3.9.6.2 blade title and retractable housing cost in an isolated nested session.

  m3962_measure.py --size 1920x1080
"""

import argparse
import json
import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tests/desktop")]
import m33  # noqa: E402
import m3961  # noqa: E402
import m3962  # noqa: E402
import m3961_measure as measure  # noqa: E402
from m33 import wait_for  # noqa: E402
from nested_eis import NestedEis  # noqa: E402

HERE = "tests/desktop"


def inner(args):
    s = m33.Suite(args)
    result = {"size": args.size, "sample_s": measure.SAMPLE_S, "scenarios": []}
    apps = launched = None
    eis = None
    try:
        s.start()
        s.control("pointer", 1)
        apps = m3961.launch_apps()
        wait_for(lambda: len(m3961.taskbar_cells(s)) >= 5, 20)
        s.control("wallpaper", "image", "DSC_0080.JPG")
        eis = NestedEis()
        result["scenarios"].append(measure.scenario(
            s, eis, "blades-titles-always-sharp",
            composition="floating-islands", height="136", layout="angled", angled="isometric",
            edge="bottom", sizing="manual", appearance="dark", effects="off",
            visibility="always", blade_titles="always", blade_title_sharpness="1"))
        result["scenarios"].append(measure.scenario(
            s, eis, "blades-titles-always-unsharp",
            blade_title_sharpness="0"))
        result["scenarios"].append(measure.scenario(
            s, eis, "blades-titles-never",
            blade_titles="never", blade_title_sharpness="1"))
        result["scenarios"].append(measure.scenario(
            s, eis, "retractable-deployed-neon",
            visibility="retractable", blade_titles="interaction", appearance="neon",
            effects="cinematic", glow="0.85", reactive="1", edge="top"))
        m3962.deploy(s)
        idle = measure.cpu_sample(measure.SAMPLE_S)
        result["scenarios"][-1]["idle_deployed"] = idle
        NestedEis().move(s.size[0] * 0.5, s.size[1] * 0.55)
        wait_for(lambda: m3961.layout(s).get("housing_progress", 1) < 0.1, 3)
        result["scenarios"].append({
            "name": "retractable-retracted-neon",
            "desktop": s.control("desktop"),
            "layout": m3961.layout(s),
            "idle": measure.cpu_sample(measure.SAMPLE_S),
            "streams": measure.streams(s),
            "gpu": measure.gpu_busy(),
        })
        launched = []
        for name in ("cube", "swarm", "field"):
            try:
                launched.append(m3961.launch_workload(name))
            except Exception:
                pass
        time.sleep(0.8)
        m3962.deploy(s)
        result["scenarios"].append(measure.scenario(
            s, eis, "blades-cinematic-animated",
            layout="angled", angled="isometric", visibility="always",
            blade_titles="always", effects="cinematic"))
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
        (Path(os.environ["BLACKSWAN_RUN"]) / "m3962-measure.json").write_text(json.dumps(result, indent=2) + "\n")
        s.cleanup()
    print(json.dumps({"scenarios": len(result.get("scenarios") or []), "error": result.get("error")}))
    return 1 if result.get("error") else 0


def session(args):
    name = f"m3962-measure-{args.size}-{time.strftime('%Y%m%d-%H%M%S')}"
    cmd = [sys.executable, str(ROOT / "tools/sandbox.py"), "kwin", "--name", name,
           "--size", args.size, "--env", "KDE_FULL_SESSION=true", "--setup", "src/platform/kwin/setup.sh",
           "--env", "QT_PLUGIN_PATH=/home/repo/build/workloads/monitor/plugins", "--timeout", "900", "--headless",
           "--", "python3", f"/home/repo/{HERE}/m3962_measure.py", "--inside", "--size", args.size]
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
    args.pin_housing = True
    if args.inside:
        return inner(args)
    dest = args.out if args.out else ROOT / "experiments/m3.9.6.2-results/performance"
    dest.mkdir(parents=True, exist_ok=True)
    code, run = session(args)
    produced = run / "m3962-measure.json"
    if produced.exists():
        shutil.copy2(produced, dest / f"measure-{args.size}.json")
    return code


if __name__ == "__main__":
    sys.exit(main())
