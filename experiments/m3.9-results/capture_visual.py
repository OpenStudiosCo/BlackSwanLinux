#!/usr/bin/env python3
"""Capture M3.9 organisation, Show Desktop and appearance states."""

import argparse
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tests/desktop"), str(ROOT / "tools")]
import m33  # noqa: E402
from m33 import screenshot, wait_for  # noqa: E402
from m3_hosts import spawn  # noqa: E402


def cells(s):
    return [w for w in s.control.windows() if w.get("cell") and w["cell"][2] > 0]


def shot(name):
    path = screenshot(name)
    return str(path) if path else ""


def launch_apps():
    return [
        spawn("kate-a", ["kate", "--startanon", str(ROOT / "src/shell/PresentationShell.qml")], m33.app_env()),
        spawn("kate-b", ["kate", "--startanon", str(ROOT / "README.md")], m33.app_env()),
        spawn("konsole-a", ["konsole", "--separate", "--hide-menubar", "-e", "bash", "-lc",
                            "cd /home/repo && printf 'Black Swan Linux\\n'; exec bash"], m33.app_env()),
        spawn("konsole-b", ["konsole", "--separate", "--hide-menubar", "-e", "bash", "-lc",
                            "cd /home/repo && printf 'Second Konsole\\n'; exec bash"], m33.app_env()),
        spawn("dolphin", ["dolphin", "--new-window", "/home/repo"], m33.app_env()),
        spawn("settings", ["systemsettings"], m33.app_env()),
    ]


def inner(args):
    host_args = argparse.Namespace(size=args.size, debug=False, no_animations=False, demo=False,
                                   headless=args.headless)
    s = m33.Suite(host_args)
    s.start()
    procs = launch_apps()
    wait_for(lambda: len(cells(s)) >= 5, 18)
    time.sleep(1.0)
    report = {"size": args.size, "shots": {}}
    report["shots"]["desktop"] = shot("desktop")

    ids = [w["id"] for w in sorted(cells(s), key=lambda w: w["cell"][0])]
    report["initial"] = ids
    if len(ids) >= 2:
        s.control("organise", "move", f"{ids[-1]},0")
        time.sleep(0.4)
        report["shots"]["reordered"] = shot("reordered")
        ids = [w["id"] for w in sorted(cells(s), key=lambda w: w["cell"][0])]
        s.control("organise", "group", f"{ids[1]},{ids[0]}")
        time.sleep(0.4)
        time.sleep(0.4)
        report["collapsed"] = [{"id": w["id"], "title": w.get("title"), "cell": w.get("cell"),
                                "stack": w.get("stack"), "count": w.get("stack_count")}
                               for w in sorted(cells(s), key=lambda w: w["cell"][0])]
        report["shots"]["stack-collapsed"] = shot("stack-collapsed")
        stacked = [w for w in s.control.windows() if w.get("stack")]
        if stacked:
            s.control("organise", "expand", stacked[0]["stack"])
            time.sleep(0.7)
            report["flyout"] = s.control("layout").get("flyout")
            report["shots"]["stack-expanded"] = shot("stack-expanded")
            s.control("organise", "expand", stacked[0]["stack"])
            time.sleep(0.3)
        if len(ids) >= 4:
            s.control("organise", "group", f"{ids[3]},{ids[2]}")
            time.sleep(0.4)
            report["shots"]["two-stacks"] = shot("two-stacks")
        s.control("desktop", "layout", "stacked")
        time.sleep(0.5)
        report["shots"]["stacked-with-stacks"] = shot("stacked-with-stacks")
        s.control("desktop", "layout", "angled")
        time.sleep(0.5)
        report["shots"]["angled-with-stacks"] = shot("angled-with-stacks")
        s.control("desktop", "layout", "flat")
        time.sleep(0.4)

    s.control("showdesktop", "show")
    time.sleep(0.5)
    report["shots"]["show-desktop"] = shot("show-desktop")
    s.control("showdesktop", "restore")
    time.sleep(0.4)
    report["shots"]["show-desktop-restored"] = shot("show-desktop-restored")

    visible = sorted(cells(s), key=lambda w: w["cell"][0])
    if visible:
        s.control("focus", visible[0]["id"])
        time.sleep(0.3)
        report["shots"]["keyboard-focus"] = shot("keyboard-focus")
        s.control("menu", visible[-1]["id"], "open")
        time.sleep(0.45)
        report["menu"] = s.control("menu", visible[-1]["id"]).get("layout")
        report["shots"]["window-menu"] = shot("window-menu")
        s.control("menu", visible[-1]["id"], "close")

    s.control("theme", "scheme", "BlackSwanLight")
    time.sleep(0.6)
    report["shots"]["light"] = shot("light")
    s.control("theme", "scheme", "BlackSwanDark")
    time.sleep(0.4)

    Path(os.environ["BLACKSWAN_RUN"], "visual.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"shots": list(report["shots"]), "menu_open": (report.get("menu") or {}).get("open")}), flush=True)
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
    dest = ROOT / "experiments/m3.9-results/visual" / args.size
    dest.mkdir(parents=True, exist_ok=True)
    name = f"m39-visual-{args.size}-{time.strftime('%Y%m%d-%H%M%S')}"
    cmd = [sys.executable, str(ROOT / "tools/sandbox.py"), "kwin", "--name", name,
           "--size", args.size, "--env", "KDE_FULL_SESSION=true", "--setup", "src/platform/kwin/setup.sh",
           "--env", "QT_PLUGIN_PATH=/home/repo/build/workloads/monitor/plugins", "--timeout", "400"]
    if args.headless:
        cmd.append("--headless")
    code = m33.m3.run_sandbox([*cmd, "--", "python3", "/home/repo/experiments/m3.9-results/capture_visual.py",
                               "--inside", "--size", args.size, *(["--headless"] if args.headless else [])])
    run = ROOT / ".sandbox" / name
    shots = run / "shots"
    for path in shots.glob("*.png"):
        (dest / path.name).write_bytes(path.read_bytes())
    if (run / "visual.json").exists():
        (dest / "visual.json").write_text((run / "visual.json").read_text())
    return code


if __name__ == "__main__":
    sys.exit(main())
