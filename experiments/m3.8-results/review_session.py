#!/usr/bin/env python3
"""Keep a populated 1280x720 nested production desktop open for M3.8 review."""

import argparse
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tests/desktop"), str(ROOT / "tools")]
import m33  # noqa: E402
from m3_hosts import spawn  # noqa: E402


def launch(name, command):
    return spawn(name, command, m33.app_env())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--size", default="1280x720")
    args = parser.parse_args()
    host_args = argparse.Namespace(size=args.size, debug=False, no_animations=False, demo=False, headless=False)
    host = m33.PresentationHost(host_args, test=False)
    host.start()
    time.sleep(1.5)
    procs = [
        launch("kate-a", ["kate", "--startanon", str(ROOT / "src/shell/PresentationShell.qml")]),
        launch("kate-b", ["kate", "--startanon", str(ROOT / "README.md")]),
        launch("konsole", ["konsole", "--separate", "--hide-menubar", "-e", "bash", "-lc",
                           "cd /home/repo && printf 'Black Swan Linux\\n' && ls && git status --short; exec bash"]),
        launch("dolphin", ["dolphin", "--new-window", "/home/repo"]),
        launch("systemsettings", ["systemsettings"]),
    ]
    script = (
        "for (const w of workspace.windowList()) {"
        "  if (!w.normalWindow) continue;"
        "  w.setMaximize(false, false);"
        "  const t = String(w.caption);"
        "  if (t.indexOf('PresentationShell') >= 0)"
        "    w.frameGeometry = {x: 24, y: 20, width: 620, height: 400};"
        "  else if (t.indexOf('README') >= 0)"
        "    w.frameGeometry = {x: 90, y: 90, width: 280, height: 420};"
        "  else if (t.indexOf('Konsole') >= 0)"
        "    w.frameGeometry = {x: 640, y: 20, width: 600, height: 300};"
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
    print("M3.8 review session running. Leave this nested desktop open for inspection.", flush=True)
    print("Open Services, then Settings → Taskbar, and choose Flat, Stacked or Angled.", flush=True)
    print("The default remains Flat. Overlay controls appear on hover or keyboard focus.", flush=True)
    print("Services Overview groups confirmed applications. Details shows related windows and processes.", flush=True)
    try:
        while host.proc.poll() is None:
            time.sleep(0.5)
    finally:
        for proc in procs:
            proc.terminate()
    return 0


if __name__ == "__main__":
    sys.exit(main())
