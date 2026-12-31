#!/usr/bin/env python3
import argparse
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tests/desktop"), str(ROOT / "tools")]
import m33
from m3_hosts import spawn
from m33 import wait_for


def inner():
    s = m33.Suite(argparse.Namespace(size="1280x720", debug=False, no_animations=False, demo=False, headless=True))
    s.start()
    procs = [
        spawn("kate-a", ["kate", "--startanon", str(ROOT / "src/shell/PresentationShell.qml")], m33.app_env()),
        spawn("kate-b", ["kate", "--startanon", str(ROOT / "README.md")], m33.app_env()),
        spawn("konsole", ["konsole", "--separate", "--hide-menubar", "-e", "bash", "-lc", "sleep 20"], m33.app_env()),
        spawn("dolphin", ["dolphin", "--new-window", "/home/repo"], m33.app_env()),
        spawn("settings", ["systemsettings"], m33.app_env()),
    ]
    wait_for(lambda: len([w for w in s.control.windows() if w.get("cell")]) >= 5, 16)
    time.sleep(1.5)
    report = {}
    for layout in ("flat", "stacked", "angled"):
        s.control("desktop", "layout", layout)
        wait_for(lambda layout=layout: s.control("list").get("layout") == layout, 3)
        time.sleep(0.6)
        windows = s.control.windows()
        cells = [w for w in windows if w.get("cell")]
        report[layout] = {
            "windows": [{"id": w.get("id"), "title": w.get("title"), "cell": w.get("cell"),
                         "representation": w.get("representation")} for w in windows],
            "cell_count": len(cells),
        }
    Path(os.environ["BLACKSWAN_RUN"], "diagnose-cells.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({k: v["cell_count"] for k, v in report.items()}), flush=True)
    for proc in procs:
        if proc.poll() is None:
            proc.terminate()
    s.cleanup()
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--inside":
        raise SystemExit(inner())
    name = f"m38-diagnose-{time.strftime('%Y%m%d-%H%M%S')}"
    cmd = [sys.executable, str(ROOT / "tools/sandbox.py"), "kwin", "--name", name,
           "--size", "1280x720", "--env", "KDE_FULL_SESSION=true", "--setup", "src/platform/kwin/setup.sh",
           "--env", "QT_PLUGIN_PATH=/home/repo/build/workloads/monitor/plugins", "--timeout", "180", "--headless",
           "--", "python3", "/home/repo/experiments/m3.8-results/diagnose_cells.py", "--inside"]
    code = m33.m3.run_sandbox(cmd)
    produced = ROOT / ".sandbox" / name / "diagnose-cells.json"
    if produced.exists():
        dest = ROOT / "experiments/m3.8-results/diagnose-cells.json"
        dest.write_text(produced.read_text())
        print(dest.read_text())
    raise SystemExit(code)
