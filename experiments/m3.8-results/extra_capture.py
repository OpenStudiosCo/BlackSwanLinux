#!/usr/bin/env python3
"""Capture remaining M3.8 presentation and Services states."""

import argparse
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tests/desktop"), str(ROOT / "tools")]
import compositor  # noqa: E402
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


def cells(s):
    return [w for w in s.control.windows() if w.get("cell")]


def by_title(s, needle):
    for window in cells(s):
        if needle.lower() in str(window.get("title", "")).lower():
            return window
    return None


def inner(args):
    host_args = argparse.Namespace(size=args.size, debug=False, no_animations=False, demo=False,
                                   headless=args.headless)
    s = m33.Suite(host_args)
    s.start()
    shots = {}
    procs = [
        spawn("kate-a", ["kate", "--startanon", str(ROOT / "src/shell/PresentationShell.qml")], m33.app_env()),
        spawn("konsole", ["konsole", "--separate", "--hide-menubar", "-e", "bash", "-lc",
                          "cd /home/repo && printf 'Black Swan Linux\\n'; exec bash"], m33.app_env()),
    ]
    wait_for(lambda: len(cells(s)) >= 2, 16)
    time.sleep(1.2)
    for layout in ("flat", "stacked", "angled"):
        s.control("desktop", "layout", layout)
        wait_for(lambda layout=layout: s.control("list").get("layout") == layout, 3)
        time.sleep(0.5)
        shots[f"{layout}-two"] = shot(s, f"{layout}-two-{args.size}")
    procs += [
        spawn("kate-b", ["kate", "--startanon", str(ROOT / "README.md")], m33.app_env()),
        spawn("dolphin", ["dolphin", "--new-window", "/home/repo"], m33.app_env()),
        spawn("settings", ["systemsettings"], m33.app_env()),
    ]
    wait_for(lambda: len(cells(s)) >= 5, 16)
    time.sleep(1.0)
    for i in range(3):
        s.probe(40 + i, "--static")
        time.sleep(0.05)
    wait_for(lambda: len(cells(s)) >= 8, 10)
    time.sleep(0.6)
    for layout in ("flat", "stacked", "angled"):
        s.control("desktop", "layout", layout)
        wait_for(lambda layout=layout: s.control("list").get("layout") == layout, 3)
        time.sleep(0.5)
        shots[f"{layout}-eight"] = shot(s, f"{layout}-eight-{args.size}")

    s.control("desktop", "layout", "stacked")
    dolphin = by_title(s, "Dolphin")
    if dolphin:
        s.control("representation", dolphin["id"], "icon")
        wait_for(lambda: s.win(dolphin["id"]) and s.win(dolphin["id"]).get("representation") == "icon", 3)
        time.sleep(0.4)
        shots["stacked-mixed-icon"] = shot(s, f"stacked-mixed-icon-{args.size}")
        s.control("desktop", "layout", "angled")
        time.sleep(0.4)
        shots["angled-mixed-icon"] = shot(s, f"angled-mixed-icon-{args.size}")
        s.control("representation", dolphin["id"], "preview")
        wait_for(lambda: s.win(dolphin["id"]) and s.win(dolphin["id"]).get("representation") == "preview", 3)

    konsole = by_title(s, "Konsole")
    s.control("desktop", "layout", "stacked")
    if konsole:
        s.control("minimize", konsole["id"])
        wait_for(lambda: s.win(konsole["id"]) and s.win(konsole["id"]).get("minimized"), 4)
        time.sleep(0.6)
        shots["stacked-minimized"] = shot(s, f"stacked-minimized-{args.size}")
        shots["stacked-minimized-desktop"] = desktop_shot(f"stacked-minimized-desktop-{args.size}")
        s.control("activate", konsole["id"])
        wait_for(lambda: s.win(konsole["id"]) and not s.win(konsole["id"]).get("minimized"), 4)
        time.sleep(0.5)
        shots["stacked-restored"] = shot(s, f"stacked-restored-{args.size}")

    try:
        compositor.set_scale(1.25)
        time.sleep(1.0)
        s.control("desktop", "layout", "stacked")
        time.sleep(0.5)
        shots["stacked-scale-125"] = shot(s, f"stacked-scale-125-{args.size}")
        compositor.set_scale(1)
        time.sleep(0.8)
    except Exception as error:
        shots["stacked-scale-125"] = f"unavailable: {error}"

    s.control("manager", "open", "Overview")
    time.sleep(3.2)
    shots["services-overview"] = desktop_shot(f"services-overview-{args.size}")
    relations = s.control("services", "relations")
    shots["relations"] = relations
    s.control("manager", "select", "org.kde.kate")
    time.sleep(0.6)
    shots["services-details"] = desktop_shot(f"services-details-{args.size}")
    s.control("manager", "close")

    report = {"size": args.size, "shots": {k: v for k, v in shots.items() if k != "relations"},
              "relations": shots.get("relations"), "windows": len(cells(s)),
              "layout": s.control("list").get("layout")}
    Path(os.environ["BLACKSWAN_RUN"], "extra-capture.json").write_text(json.dumps(report, indent=2) + "\n")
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
    name = f"m38-extra-{args.size}-{time.strftime('%Y%m%d-%H%M%S')}"
    cmd = [sys.executable, str(ROOT / "tools/sandbox.py"), "kwin", "--name", name,
           "--size", args.size, "--env", "KDE_FULL_SESSION=true", "--setup", "src/platform/kwin/setup.sh",
           "--env", "QT_PLUGIN_PATH=/home/repo/build/workloads/monitor/plugins", "--timeout", "600"]
    if args.headless:
        cmd.append("--headless")
    code = m33.m3.run_sandbox([*cmd, "--", "python3", "/home/repo/experiments/m3.8-results/extra_capture.py",
                               "--inside", "--size", args.size, *(["--headless"] if args.headless else [])])
    run = ROOT / ".sandbox" / name
    for path in list(run.glob("*.png")) + list((run / "shots").glob("*.png")):
        (dest / path.name).write_bytes(path.read_bytes())
    if (run / "extra-capture.json").exists():
        (dest / "extra-capture.json").write_text((run / "extra-capture.json").read_text())
    return code


if __name__ == "__main__":
    sys.exit(main())
