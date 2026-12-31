#!/usr/bin/env python3
import argparse, json, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tests/desktop"), str(ROOT / "tools")]
import m33
from m33 import wait_for

def inner():
    s = m33.Suite(argparse.Namespace(size="1280x720", debug=False, no_animations=False, demo=False, headless=True))
    s.start()
    probes = [s.probe(i, "--static") for i in range(2)]
    wait_for(lambda: len([w for w in s.control.windows() if w.get("cell") and w["cell"][2] > 0]) >= 2, 8)
    time.sleep(0.4)
    vis = [w for w in s.control.windows() if w.get("cell") and w["cell"][2] > 0]
    s.control("menu", vis[-1]["id"], "open")
    time.sleep(0.4)
    layout = s.control("layout")
    menu = s.control("menu", vis[-1]["id"]).get("layout")
    print(json.dumps({"layout": layout, "menu": menu, "cell": vis[-1]["cell"]}, indent=2))
    s.cleanup()
    return 0

if __name__ == "__main__":
    if "--inside" in sys.argv:
        raise SystemExit(inner())
    cmd = [sys.executable, str(ROOT / "tools/sandbox.py"), "kwin", "--name", f"m39-origin-{int(time.time())}",
           "--size", "1280x720", "--headless", "--env", "KDE_FULL_SESSION=true",
           "--setup", "src/platform/kwin/setup.sh",
           "--env", "QT_PLUGIN_PATH=/home/repo/build/workloads/monitor/plugins", "--timeout", "90",
           "--", "python3", "/home/repo/experiments/m3.9-results/diagnose_origin.py", "--inside"]
    raise SystemExit(m33.m3.run_sandbox(cmd))
