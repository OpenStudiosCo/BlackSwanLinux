#!/usr/bin/env python3
"""Keep a populated 1280x720 nested production desktop open for M3.9.4 review."""

import argparse
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tests/desktop"), str(ROOT / "tools")]
import m33  # noqa: E402
from m33 import wait_for  # noqa: E402
from m3_hosts import spawn  # noqa: E402


def launch(name, command):
    return spawn(name, command, m33.app_env())


def cells(s):
    return [w for w in s.control.windows() if w.get("cell") and w["cell"][2] > 0 and not w.get("flyout")]


def group_pair(s, first, second):
    s.control("organise", "group", f"{second},{first}")
    time.sleep(0.3)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--size", default="1280x720")
    args = parser.parse_args()
    host_args = argparse.Namespace(size=args.size, debug=False, no_animations=False, demo=False, headless=False)
    s = m33.Suite(host_args)
    s.start()
    time.sleep(1.0)
    s.control("theme", "scheme", "BlackSwanDark")
    s.control("desktop", "composition", "floating-islands")
    s.control("desktop", "height", "104")
    s.control("desktop", "layout", "flat")
    wallpaper = ROOT / "wallpapers/DSC_0080.JPG"
    if wallpaper.exists():
        s.control("wallpaper", "image", str(wallpaper))
    procs = [
        launch("kate-a", ["kate", "--startanon", str(ROOT / "src/shell/PresentationShell.qml")]),
        launch("kate-b", ["kate", "--startanon", str(ROOT / "README.md")]),
        launch("dolphin-a", ["dolphin", "--new-window", "/home/repo"]),
        launch("dolphin-b", ["dolphin", "--new-window", "/home/repo/docs"]),
        launch("konsole-a", ["konsole", "--separate", "--hide-menubar", "-e", "bash", "-lc",
                             "cd /home/repo && printf 'Black Swan Linux\\n' && ls && git status --short; exec bash"]),
        launch("konsole-b", ["konsole", "--separate", "--hide-menubar", "-e", "bash", "-lc",
                             "cd /home/repo && printf 'Second Konsole\\n'; exec bash"]),
        launch("systemsettings", ["systemsettings"]),
    ]
    glwork = ROOT / "build/workloads/glwork"
    if glwork.exists():
        procs.append(launch("glwork", [str(glwork), "cube", "--size", "480x320", "--fps", "30"]))
    wait_for(lambda: len(s.control.windows()) >= 8, 25)
    script = (
        "for (const w of workspace.windowList()) {"
        "  if (!w.normalWindow) continue;"
        "  w.setMaximize(false, false);"
        "  const t = String(w.caption);"
        "  if (t.indexOf('PresentationShell') >= 0)"
        "    w.frameGeometry = {x: 24, y: 16, width: 560, height: 340};"
        "  else if (t.indexOf('README') >= 0)"
        "    w.frameGeometry = {x: 80, y: 70, width: 420, height: 320};"
        "  else if (t.indexOf('docs') >= 0)"
        "    w.frameGeometry = {x: 140, y: 120, width: 520, height: 300};"
        "  else if (t.indexOf('Dolphin') >= 0)"
        "    w.frameGeometry = {x: 48, y: 160, width: 540, height: 320};"
        "  else if (t.indexOf('Konsole') >= 0 && t.indexOf('Second') < 0)"
        "    w.frameGeometry = {x: 620, y: 16, width: 600, height: 260};"
        "  else if (t.indexOf('Second Konsole') >= 0 || t.indexOf('Konsole') >= 0)"
        "    w.frameGeometry = {x: 680, y: 70, width: 520, height: 240};"
        "  else if (t.indexOf('Settings') >= 0 || t.indexOf('System Settings') >= 0)"
        "    w.frameGeometry = {x: 500, y: 140, width: 700, height: 360};"
        "  else if (t.indexOf('glwork') >= 0 || t.indexOf('cube') >= 0)"
        "    w.frameGeometry = {x: 360, y: 90, width: 480, height: 320};"
        "}"
    )
    for _ in range(6):
        time.sleep(1)
        try:
            m33.m31.kwin_script(script)
        except Exception as error:
            print(f"placement retry: {error}", flush=True)
    windows = s.control.windows()
    kate = [w["id"] for w in windows if "kate" in (w.get("app_id") or "").lower()]
    dolphin = [w["id"] for w in windows if "dolphin" in (w.get("app_id") or "").lower()]
    if len(kate) >= 2:
        group_pair(s, kate[0], kate[1])
    if len(dolphin) >= 2:
        group_pair(s, dolphin[0], dolphin[1])
    s.control("services", "close")
    s.control("tray", "quick", "0")
    inventory = s.control("inventory")
    print("M3.9.4 review desktop ready", flush=True)
    print({"windows": [w.get("title") for w in windows],
           "stacks": inventory.get("stacks"),
           "logicalTaskCount": inventory.get("logicalTaskCount"),
           "visibleTasks": inventory.get("visibleTasks")}, flush=True)
    try:
        while s.host.proc.poll() is None:
            time.sleep(2)
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
