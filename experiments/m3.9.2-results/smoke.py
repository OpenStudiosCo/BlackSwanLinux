#!/usr/bin/env python3
import argparse, json, os, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tests/desktop"), str(ROOT / "tools")]
import m33
from m33 import screenshot, wait_for

def inner(args):
    host_args = argparse.Namespace(size=args.size, debug=False, no_animations=False, demo=False, headless=False)
    s = m33.Suite(host_args)
    s.start()
    time.sleep(1.5)
    layout = s.control("layout")
    services = s.control("services", "list")
    tray = s.control("tray")
    print(json.dumps({"layout": layout, "button": services.get("button"), "tray": tray.get("rect"), "clock": tray.get("clock"), "height": tray.get("height")}, indent=2, default=str))
    shot = screenshot("smoke")
    print("shot", shot)
    # live composition changes
    for composition in ("full-width", "floating-islands", "compact"):
        reply = s.control("desktop", "composition", composition)
        time.sleep(0.6)
        layout = s.control("layout")
        print("composition", composition, "taskbar", layout.get("taskbar"), "chrome", layout.get("chrome"), "comp", layout.get("composition"))
        screenshot("smoke-" + composition)
    s.control("desktop", "height", "104")
    time.sleep(0.5)
    print("height104", s.control("layout").get("taskbar"), s.control("services","list").get("button"))
    screenshot("smoke-medium")
    s.cleanup()
    return 0

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--inside", action="store_true")
    parser.add_argument("--size", default="1280x720")
    args = parser.parse_args()
    if args.inside:
        return inner(args)
    import time
    name = "m392-smoke-" + time.strftime("%Y%m%d-%H%M%S")
    cmd = [sys.executable, str(ROOT / "tools/sandbox.py"), "kwin", "--name", name,
           "--size", args.size, "--env", "KDE_FULL_SESSION=true", "--setup", "src/platform/kwin/setup.sh",
           "--env", "QT_PLUGIN_PATH=/home/repo/build/workloads/monitor/plugins", "--timeout", "90",
           "--", "python3", "/home/repo/experiments/m3.9.2-results/smoke.py", "--inside", "--size", args.size]
    return m33.m3.run_sandbox(cmd)

if __name__ == "__main__":
    sys.exit(main())
