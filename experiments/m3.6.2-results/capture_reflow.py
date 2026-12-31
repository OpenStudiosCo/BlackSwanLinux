#!/usr/bin/env python3
"""Capture a production Reflow screenshot from the nested desktop."""

import argparse
import json
import os
import shutil
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tests/desktop"), str(ROOT / "tools")]
import m33  # noqa: E402
from m33 import wait_for  # noqa: E402
import m36_capture  # noqa: E402


def inner(args):
    dest = Path(os.environ["BLACKSWAN_RUN"]) / "reflow-capture"
    dest.mkdir(parents=True, exist_ok=True)
    s = m33.Suite(args)
    result = {"size": args.size, "error": None}
    try:
        s.start()
        m36_capture.close_overlays(s)
        windows = m36_capture.populate(s)
        s.control("presentation", "default", "reflow")
        s.control("minimize", windows["konsole"])
        wait_for(lambda: s.win(windows["konsole"]) and s.win(windows["konsole"])["minimized"], 6)
        s.settle(windows["konsole"], timeout=8)
        m36_capture.wait_live(s)
        time.sleep(0.4)
        shot = m36_capture.shot(dest, "reflow")
        result["shot"] = None if not shot else str(shot)
        result["konsole"] = s.win(windows["konsole"])
        result["preview"] = s.preview(windows["konsole"])
    except Exception as error:
        import traceback
        traceback.print_exc()
        result["error"] = f"{type(error).__name__}: {error}"
    finally:
        (Path(os.environ["BLACKSWAN_RUN"]) / "reflow-capture.json").write_text(json.dumps(result, indent=2) + "\n")
        s.cleanup()
    return 1 if result.get("error") or not result.get("shot") else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--size", default="1920x1080")
    parser.add_argument("--inside", action="store_true")
    parser.add_argument("--out", type=Path, required=False)
    args = parser.parse_args()
    args.debug = args.no_animations = args.demo = False
    args.headless = True
    if args.inside:
        return inner(args)
    name = f"m362-reflow-{args.size}-{time.strftime('%Y%m%d-%H%M%S')}"
    cmd = [sys.executable, str(ROOT / "tools/sandbox.py"), "kwin", "--name", name,
           "--size", args.size, "--env", "KDE_FULL_SESSION=true", "--setup", "src/platform/kwin/setup.sh",
           "--env", "QT_PLUGIN_PATH=/home/repo/build/workloads/monitor/plugins", "--timeout", "180", "--headless",
           "--", "python3", "/home/repo/experiments/m3.6.2-results/capture_reflow.py", "--inside", "--size", args.size]
    code = m33.m3.run_sandbox(cmd)
    run = ROOT / ".sandbox" / name
    produced = run / "reflow-capture" / "reflow.png"
    if args.out and produced.exists():
        args.out.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(produced, args.out)
    print(run / "reflow-capture.json")
    return code


if __name__ == "__main__":
    sys.exit(main())
