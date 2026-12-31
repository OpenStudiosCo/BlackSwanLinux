#!/usr/bin/env python3
"""Measure nested application launch latency through the Black Swan launch contract."""

import argparse
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tests/desktop"), str(ROOT / "tools")]
import m33  # noqa: E402
from m33 import wait_for  # noqa: E402

HERE = "experiments/m3.7.1-results"


def named(s, needle):
    return [w for w in s.control.windows()
            if needle.lower() in str(w.get("title", "")).lower()
            or needle.lower() in str(w.get("app_id", "")).lower()]


def timed(s, kind, identity, needle):
    started = time.monotonic()
    launched = s.control("launch", kind, identity)
    window = wait_for(lambda: named(s, needle), 12, 0.05)
    elapsed = round(time.monotonic() - started, 3)
    return {"ok": bool(launched.get("ok")) and bool(window), "seconds": elapsed,
            "launched": launched, "windows": [w.get("title") for w in (window or [])]}


def inner(args):
    s = m33.Suite(args)
    result = {"size": args.size, "launches": {}}
    try:
        s.start()
        result["launches"]["kate"] = timed(s, "application", "org.kde.kate", "kate")
        result["launches"]["konsole"] = timed(s, "terminal", "", "konsole")
        result["launches"]["dolphin"] = timed(s, "preferred", "filemanager", "dolphin")
        result["ok"] = all(item["ok"] for item in result["launches"].values())
    except Exception as error:
        import traceback
        traceback.print_exc()
        result["error"] = f"{type(error).__name__}: {error}"
        result["ok"] = False
    finally:
        Path(os.environ["BLACKSWAN_RUN"], "launch-measure.json").write_text(json.dumps(result, indent=2) + "\n")
        s.cleanup()
    print(json.dumps({k: result["launches"].get(k, {}).get("seconds") for k in ("kate", "konsole", "dolphin")}))
    return 0 if result.get("ok") else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--size", default="1280x720")
    parser.add_argument("--inside", action="store_true")
    parser.add_argument("--out", type=Path, default=ROOT / "experiments/m3.7.1-results/measure")
    args = parser.parse_args()
    args.mode = "launch"
    args.headless = True
    args.debug = args.no_animations = args.demo = False
    if args.inside:
        return inner(args)
    name = f"m371-launch-{args.size}-{time.strftime('%Y%m%d-%H%M%S')}"
    cmd = [sys.executable, str(ROOT / "tools/sandbox.py"), "kwin", "--name", name,
           "--size", args.size, "--env", "KDE_FULL_SESSION=true", "--setup", "src/platform/kwin/setup.sh",
           "--env", "QT_PLUGIN_PATH=/home/repo/build/workloads/monitor/plugins", "--timeout", "180", "--headless",
           "--", "python3", f"/home/repo/{HERE}/launch_measure.py", "--inside", "--size", args.size]
    code = m33.m3.run_sandbox(cmd)
    produced = ROOT / ".sandbox" / name / "launch-measure.json"
    args.out.mkdir(parents=True, exist_ok=True)
    if produced.exists():
        (args.out / f"launch-{args.size}.json").write_text(produced.read_text())
    return code


if __name__ == "__main__":
    sys.exit(main())
