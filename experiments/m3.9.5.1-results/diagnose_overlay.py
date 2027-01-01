#!/usr/bin/env python3
import json, os, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tests/desktop"), str(ROOT / "tools")]
import m33
from m33 import wait_for

def inner():
    args = type("Args", (), {"size": "1280x720", "headless": True, "debug": False, "no_animations": False, "demo": False})()
    s = m33.Suite(args)
    s.start()
    c = s.control
    c("pointer", 1)
    _, wa = s.window_probe(0, (80, 40, 720, 460))
    _, wb = s.window_probe(1, (820, 40, 380, 300))
    cell = s.win(wa)["cell"]
    c("move", f"{cell[0] + cell[2] / 2},{cell[1] + cell[3] / 2}")
    time.sleep(0.3)
    shown = s.win(wa).get("controls") or {}
    layout = c("layout")
    close = shown.get("close") or []
    before = s.win(wa)
    if close:
        c("click", f"{close[0] + close[2] / 2},{close[1] + close[3] / 2}", "left")
        time.sleep(0.8)
    after = s.win(wa)
    # second attempt: click cell centre
    cell_click = None
    if after:
        c("click", f"{cell[0] + cell[2] / 2},{cell[1] + cell[3] / 2}", "left")
        time.sleep(0.5)
        cell_click = s.win(wa)
    out = {
        "cell": cell,
        "controls": shown,
        "layout_taskbar": layout.get("taskbar"),
        "origin": layout.get("origin"),
        "before": {k: before.get(k) for k in ("id", "active", "minimized")} if before else None,
        "after_close": {k: after.get(k) for k in ("id", "active", "minimized")} if after else None,
        "after_cell_click": {k: cell_click.get(k) for k in ("id", "active", "minimized")} if cell_click else None,
        "windows": [w["id"] for w in c.windows()],
    }
    Path(os.environ["BLACKSWAN_RUN"], "diagnose.json").write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps(out), flush=True)
    s.cleanup()
    return 0

def main():
    if "--inside" in sys.argv:
        return inner()
    import subprocess, time
    name = f"m3951-diag-{time.strftime('%Y%m%d-%H%M%S')}"
    cmd = [sys.executable, str(ROOT / "tools/sandbox.py"), "kwin", "--name", name, "--size", "1280x720",
           "--headless", "--env", "KDE_FULL_SESSION=true", "--setup", "src/platform/kwin/setup.sh",
           "--env", "QT_PLUGIN_PATH=/home/repo/build/workloads/monitor/plugins", "--timeout", "180",
           "--", "python3", "/home/repo/experiments/m3.9.5.1-results/diagnose_overlay.py", "--inside"]
    code = subprocess.call(cmd)
    produced = ROOT / ".sandbox" / name / "diagnose.json"
    if produced.exists():
        print(produced.read_text())
    return code

if __name__ == "__main__":
    sys.exit(main())
