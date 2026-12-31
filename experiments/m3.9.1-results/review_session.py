#!/usr/bin/env python3
"""Keep a populated 1280x720 nested production desktop open for M3.9.1 review."""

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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--size", default="1280x720")
    args = parser.parse_args()
    host_args = argparse.Namespace(size=args.size, debug=False, no_animations=False, demo=False, headless=False)
    s = m33.Suite(host_args)
    s.start()
    time.sleep(1.0)
    procs = [
        launch("kate-a", ["kate", "--startanon", str(ROOT / "src/shell/PresentationShell.qml")]),
        launch("kate-b", ["kate", "--startanon", str(ROOT / "README.md")]),
        launch("konsole-a", ["konsole", "--separate", "--hide-menubar", "-e", "bash", "-lc",
                             "cd /home/repo && printf 'Black Swan Linux\\n' && ls && git status --short; exec bash"]),
        launch("konsole-b", ["konsole", "--separate", "--hide-menubar", "-e", "bash", "-lc",
                             "cd /home/repo && printf 'Second Konsole\\n'; exec bash"]),
        launch("dolphin", ["dolphin", "--new-window", "/home/repo"]),
        launch("systemsettings", ["systemsettings"]),
    ]
    wait_for(lambda: len(cells(s)) >= 5, 20)
    script = (
        "for (const w of workspace.windowList()) {"
        "  if (!w.normalWindow) continue;"
        "  w.setMaximize(false, false);"
        "  const t = String(w.caption);"
        "  if (t.indexOf('PresentationShell') >= 0)"
        "    w.frameGeometry = {x: 24, y: 20, width: 620, height: 400};"
        "  else if (t.indexOf('README') >= 0)"
        "    w.frameGeometry = {x: 90, y: 90, width: 280, height: 420};"
        "  else if (t.indexOf('Konsole') >= 0 && t.indexOf('Second') < 0)"
        "    w.frameGeometry = {x: 640, y: 20, width: 600, height: 300};"
        "  else if (t.indexOf('Second Konsole') >= 0 || t.indexOf('Konsole') >= 0)"
        "    w.frameGeometry = {x: 700, y: 80, width: 520, height: 280};"
        "  else if (t.indexOf('Dolphin') >= 0)"
        "    w.frameGeometry = {x: 48, y: 180, width: 560, height: 340};"
        "  else if (t.indexOf('Settings') >= 0 || t.indexOf('System Settings') >= 0)"
        "    w.frameGeometry = {x: 520, y: 160, width: 700, height: 380};"
        "}"
    )
    for _ in range(6):
        time.sleep(1)
        try:
            m33.m31.kwin_script(script)
        except Exception as error:
            print(f"placement retry: {error}", flush=True)
    windows = cells(s)
    kate = [w["id"] for w in windows if "kate" in (w.get("app_id") or "").lower() or "Kate" in (w.get("title") or "")]
    konsole = [w["id"] for w in windows if "konsole" in (w.get("app_id") or "").lower() or "Konsole" in (w.get("title") or "")]
    if len(kate) >= 1 and len(konsole) >= 2:
        s.control("organise", "group", f"{konsole[0]},{kate[0]}")
        time.sleep(0.3)
        stacked = next((w for w in s.control.windows() if w.get("stack")), None)
        if stacked:
            s.control("organise", "add", f"{konsole[1]},{stacked['stack']}")
            time.sleep(0.3)
    elif len(kate) >= 1 and len(konsole) >= 1:
        s.control("organise", "group", f"{konsole[0]},{kate[0]}")
        time.sleep(0.3)
    s.control("manager", "open", "Overview")
    print("M3.9.1 review desktop ready", flush=True)
    try:
        while s.host.proc.poll() is None:
            time.sleep(2)
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
