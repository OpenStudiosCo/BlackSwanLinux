#!/usr/bin/env python3
"""Capture genuine nested M3.9.6.2 blade, bezel and retractable screenshots.

  m3962_shots.py --size 1920x1080
"""

import argparse
import json
import os
import shutil
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tests/desktop")]
import m33  # noqa: E402
import m3961  # noqa: E402
import m3962  # noqa: E402
from m33 import wait_for  # noqa: E402
from nested_eis import NestedEis  # noqa: E402

HERE = "tests/desktop"


def inner(args):
    s = m33.Suite(args)
    result = {"size": args.size, "shots": []}
    apps = None
    eis = None
    try:
        s.start()
        c = s.control
        c("pointer", 1)
        apps = m3962.populate(s)
        wait_for(lambda: len(m3961.taskbar_cells(s)) >= 5, 20)
        c("wallpaper", "image", "DSC_0080.JPG")
        m3961.apply_desktop(c, composition="floating-islands", height="136", layout="angled",
                            angled="isometric", isometric_preset="taskbar", sizing="manual",
                            appearance="dark", effects="subtle", visibility="always",
                            blade_titles="always")
        time.sleep(0.5)
        for name, desktop in (
            ("signature-blades", dict(appearance="dark", effects="subtle", edge="bottom")),
            ("appearance-light", dict(appearance="light", effects="subtle")),
            ("appearance-neon", dict(appearance="neon", effects="cinematic", glow="0.85", reactive="1")),
            ("placement-top", dict(appearance="dark", effects="subtle", edge="top")),
            ("placement-left", dict(edge="left")),
            ("placement-right", dict(edge="right")),
        ):
            m3961.apply_desktop(c, **desktop)
            time.sleep(0.5)
            result["shots"].append({"name": name, "ok": bool(m33.screenshot(name))})

        m3961.apply_desktop(c, appearance="neon", effects="cinematic", glow="0.85", reactive="1",
                            edge="top", visibility="retractable", blade_titles="interaction")
        time.sleep(0.4)
        result["shots"].append({"name": "retracted-top", "ok": bool(m33.screenshot("retracted-top"))})
        eis = NestedEis()
        state = m3961.layout(s)
        corner = state.get("deploy_corner") or [4, 4, 44, 44]
        eis.move(corner[0] + corner[2] / 2, corner[1] + corner[3] / 2)
        wait_for(lambda: m3961.layout(s).get("housing_progress", 0) > 0.95, 3)
        m3962.hold_housing(s, eis)
        time.sleep(0.35)
        result["shots"].append({"name": "deployed-top-interaction", "ok": bool(m33.screenshot("deployed-top-interaction"))})
        eis.move(s.size[0] * 0.5, s.size[1] * 0.55)
        wait_for(lambda: m3961.layout(s).get("housing_progress", 1) < 0.1, 3)
        result["shots"].append({"name": "retracted-after-leave", "ok": bool(m33.screenshot("retracted-after-leave"))})
    except Exception as error:
        import traceback
        traceback.print_exc()
        result["error"] = f"{type(error).__name__}: {error}"
    finally:
        if eis:
            eis.close()
        if apps:
            m3961.stop_apps(apps)
        (Path(os.environ["BLACKSWAN_RUN"]) / "m3962-shots.json").write_text(json.dumps(result, indent=2) + "\n")
        s.cleanup()
    print(json.dumps({"shots": result.get("shots"), "error": result.get("error")}))
    return 1 if result.get("error") or not all(item.get("ok") for item in result.get("shots") or []) else 0


def session(args):
    name = f"m3962-shots-{args.size}-{time.strftime('%Y%m%d-%H%M%S')}"
    cmd = [sys.executable, str(ROOT / "tools/sandbox.py"), "kwin", "--name", name,
           "--size", args.size, "--env", "KDE_FULL_SESSION=true", "--setup", "src/platform/kwin/setup.sh",
           "--env", "QT_PLUGIN_PATH=/home/repo/build/workloads/monitor/plugins", "--timeout", "600",
           "--", "python3", f"/home/repo/{HERE}/m3962_shots.py", "--inside", "--size", args.size]
    code = m33.m3.run_sandbox(cmd)
    return code, ROOT / ".sandbox" / name


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--size", default="1920x1080")
    parser.add_argument("--inside", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    args.mode = "shots"
    args.headless = False
    args.debug = args.no_animations = args.demo = False
    args.pin_housing = True
    if args.inside:
        return inner(args)
    dest = args.out if args.out else ROOT / "experiments/m3.9.6.2-results/screenshots"
    dest.mkdir(parents=True, exist_ok=True)
    code, run = session(args)
    shots = run / "shots"
    if shots.exists():
        for path in shots.glob("*.png"):
            shutil.copy2(path, dest / path.name)
    produced = run / "m3962-shots.json"
    if produced.exists():
        shutil.copy2(produced, dest / "shots.json")
    return code


if __name__ == "__main__":
    sys.exit(main())
