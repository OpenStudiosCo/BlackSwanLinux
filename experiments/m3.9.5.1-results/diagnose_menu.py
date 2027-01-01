#!/usr/bin/env python3
import json, os, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tests/desktop"), str(ROOT / "tools")]
import m33
import m341
from m33 import wait_for

def inner():
    args = type("Args", (), {"size": "1280x720", "headless": True, "debug": False, "no_animations": False, "demo": False})()
    s = m33.Suite(args)
    s.start()
    c = s.control
    p, wid = s.probe(0, "--static")
    s.until(wid, m33.m32.live, 10)
    time.sleep(0.4)
    family = m341.theme(s)["font"]
    before = c("layout")
    shots = {}
    fonts = {}
    for points in (10, 40, 48, 64, 72):
        applied = m341.kcm("fonts", family, points) and m341.until_theme(s, lambda t, p=points: t["font_points"] == p)
        time.sleep(0.3)
        layout = c("layout")
        tray = c("tray")
        cell = (s.win(wid) or {}).get("cell")
        m341.open_menu(s, wid)
        time.sleep(0.5)
        menu = m341.menu(s, wid)
        fonts[str(points)] = {
            "applied": bool(applied),
            "tasks": layout.get("tasks_region"),
            "system": layout.get("system_region"),
            "chrome": layout.get("chrome"),
            "tray": tray.get("rect") if isinstance(tray, dict) else tray,
            "clock": tray.get("clock") if isinstance(tray, dict) else None,
            "cell": cell,
            "menu_open": menu.get("open"),
            "menu": menu.get("rect"),
        }
        m341.close_menu(s, wid)
        time.sleep(0.2)
    layout = c("layout")
    out = {
        "before_tasks": before.get("tasks_region"),
        "fonts": fonts,
        "layout": {k: layout.get(k) for k in ("desktop", "taskbar", "origin", "tasks_region", "chrome", "services_region", "system_region")},
    }
    Path(os.environ["BLACKSWAN_RUN"], "diagnose-menu.json").write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps(out), flush=True)
    m341.kcm("fonts", family, 10)
    s.cleanup()
    return 0

def main():
    if "--inside" in sys.argv:
        return inner()
    import subprocess, time
    name = f"m3951-menu-{time.strftime('%Y%m%d-%H%M%S')}"
    cmd = [sys.executable, str(ROOT / "tools/sandbox.py"), "kwin", "--name", name, "--size", "1280x720",
           "--headless", "--env", "KDE_FULL_SESSION=true", "--setup", "src/platform/kwin/setup.sh",
           "--env", "QT_PLUGIN_PATH=/home/repo/build/workloads/monitor/plugins", "--timeout", "180",
           "--", "python3", "/home/repo/experiments/m3.9.5.1-results/diagnose_menu.py", "--inside"]
    code = subprocess.call(cmd)
    produced = ROOT / ".sandbox" / name / "diagnose-menu.json"
    if produced.exists():
        print(produced.read_text())
    return code

if __name__ == "__main__":
    sys.exit(main())
