#!/usr/bin/env python3
"""Capture genuine nested desktop examples of M3.8 presentation layouts."""

import argparse
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tests/desktop"), str(ROOT / "tools")]
import m33  # noqa: E402
from m3_hosts import spawn  # noqa: E402
from m33 import screenshot, wait_for  # noqa: E402


def shot(s, name):
    path = Path(os.environ["BLACKSWAN_RUN"]) / f"{name}.png"
    reply = s.control("screenshot", str(path))
    return str(path) if reply.get("ok") and path.exists() else ""


def desktop_shot(name):
    path = screenshot(name)
    return str(path) if path else ""


def launch_apps():
    return [
        spawn("kate-a", ["kate", "--startanon", str(ROOT / "src/shell/PresentationShell.qml")], m33.app_env()),
        spawn("kate-b", ["kate", "--startanon", str(ROOT / "README.md")], m33.app_env()),
        spawn("konsole", ["konsole", "--separate", "--hide-menubar", "-e", "bash", "-lc",
                          "cd /home/repo && printf 'Black Swan Linux\\n' && ls; exec bash"], m33.app_env()),
        spawn("dolphin", ["dolphin", "--new-window", "/home/repo"], m33.app_env()),
        spawn("settings", ["systemsettings"], m33.app_env()),
    ]


def place():
    script = (
        "for (const w of workspace.windowList()) {"
        "  if (!w.normalWindow) continue;"
        "  w.setMaximize(false, false);"
        "  const t = String(w.caption);"
        "  if (t.indexOf('PresentationShell') >= 0)"
        "    w.frameGeometry = {x: 24, y: 20, width: 620, height: 400};"
        "  else if (t.indexOf('README') >= 0)"
        "    w.frameGeometry = {x: 80, y: 80, width: 280, height: 420};"
        "  else if (t.indexOf('Konsole') >= 0)"
        "    w.frameGeometry = {x: 640, y: 20, width: 600, height: 300};"
        "  else if (t.indexOf('Dolphin') >= 0)"
        "    w.frameGeometry = {x: 48, y: 180, width: 560, height: 340};"
        "  else if (t.indexOf('Settings') >= 0 || t.indexOf('System Settings') >= 0)"
        "    w.frameGeometry = {x: 520, y: 160, width: 700, height: 380};"
        "}"
    )
    for _ in range(6):
        time.sleep(0.8)
        try:
            m33.m31.kwin_script(script)
        except Exception as error:
            print(f"placement retry: {error}", flush=True)


def inner(args):
    host_args = argparse.Namespace(size=args.size, debug=False, no_animations=False, demo=False,
                                   headless=args.headless)
    s = m33.Suite(host_args)
    s.start()
    procs = launch_apps()
    wait_for(lambda: len([w for w in s.control.windows() if w.get("cell")]) >= 5, 16)
    place()
    time.sleep(1.8)
    out = Path(os.environ["BLACKSWAN_RUN"])
    shots = {}
    for layout in ("flat", "stacked", "angled"):
        s.control("desktop", "layout", layout)
        wait_for(lambda layout=layout: s.control("list").get("layout") == layout, 3)
        time.sleep(0.6)
        shots[f"{layout}-four"] = shot(s, f"{layout}-four-{args.size}")
        shots[f"{layout}-desktop"] = desktop_shot(f"{layout}-desktop-{args.size}")
        windows = [w for w in s.control.windows() if w.get("cell")]
        if windows:
            s.control("hover", windows[min(1, len(windows) - 1)]["id"])
            time.sleep(0.4)
            shots[f"{layout}-hover"] = shot(s, f"{layout}-hover-{args.size}")
            s.control("focus", windows[0]["id"])
            time.sleep(0.3)
            shots[f"{layout}-focus"] = shot(s, f"{layout}-focus-{args.size}")
        s.control("hover", "-")
    s.control("desktop", "layout", "stacked")
    extras = []
    for i in range(8):
        extras.append(s.probe(20 + i, "--static"))
        time.sleep(0.05)
    wait_for(lambda: len([w for w in s.control.windows() if w.get("cell")]) >= 10, 8)
    time.sleep(0.5)
    shots["stacked-many"] = shot(s, f"stacked-many-{args.size}")
    s.control("desktop", "layout", "angled")
    time.sleep(0.5)
    shots["angled-many"] = shot(s, f"angled-many-{args.size}")
    s.control("desktop", "layout", "flat")
    time.sleep(0.4)
    shots["flat-many"] = shot(s, f"flat-many-{args.size}")
    s.control("desktop", "layout", "stacked")
    time.sleep(0.4)
    s.control("manager", "open", "Settings")
    s.control("manager", "panel", "Taskbar")
    time.sleep(0.6)
    shots["taskbar-config"] = desktop_shot(f"taskbar-config-{args.size}")
    s.control("manager", "view", "Overview")
    time.sleep(3.2)
    shots["services-overview"] = desktop_shot(f"services-overview-{args.size}")
    s.control("manager", "expand", "org.kde.kate")
    time.sleep(0.3)
    shots["services-expanded"] = desktop_shot(f"services-expanded-{args.size}")
    s.control("manager", "select", "org.kde.kate")
    time.sleep(0.6)
    shots["services-details"] = desktop_shot(f"services-details-{args.size}")
    s.control("manager", "close")
    s.control("theme", "scheme", "BlackSwanLight")
    time.sleep(1.0)
    s.control("desktop", "layout", "stacked")
    time.sleep(0.5)
    shots["stacked-light"] = shot(s, f"stacked-light-{args.size}")
    s.control("theme", "scheme", "BlackSwanDark")
    report = {"size": args.size, "shots": shots, "layout": s.control("list").get("layout"),
              "windows": len(s.control.windows())}
    (out / "capture.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report), flush=True)
    for proc in procs:
        if proc.poll() is None:
            proc.terminate()
    s.cleanup()
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--size", default="1280x720")
    parser.add_argument("--headless", action="store_true")
    parser.add_argument("--inside", action="store_true")
    args = parser.parse_args()
    if args.inside:
        return inner(args)
    dest = ROOT / "experiments/m3.8-results/visual" / args.size
    dest.mkdir(parents=True, exist_ok=True)
    name = f"m38-capture-{args.size}-{time.strftime('%Y%m%d-%H%M%S')}"
    cmd = [sys.executable, str(ROOT / "tools/sandbox.py"), "kwin", "--name", name,
           "--size", args.size, "--env", "KDE_FULL_SESSION=true", "--setup", "src/platform/kwin/setup.sh",
           "--env", "QT_PLUGIN_PATH=/home/repo/build/workloads/monitor/plugins", "--timeout", "600"]
    if args.headless:
        cmd.append("--headless")
    code = m33.m3.run_sandbox([*cmd, "--", "python3", "/home/repo/experiments/m3.8-results/capture.py",
                               "--inside", "--size", args.size, *(["--headless"] if args.headless else [])])
    run = ROOT / ".sandbox" / name
    for path in list(run.glob("*.png")) + list((run / "shots").glob("*.png")):
        (dest / path.name).write_bytes(path.read_bytes())
    if (run / "capture.json").exists():
        (dest / "capture.json").write_text((run / "capture.json").read_text())
    return code


if __name__ == "__main__":
    sys.exit(main())
