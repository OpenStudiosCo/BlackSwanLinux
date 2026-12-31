#!/usr/bin/env python3
"""Capture M3.9.1 stack anchor, flyout and dismissal states."""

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
from nested_eis import NestedEis  # noqa: E402
import compositor  # noqa: E402


def cells(s):
    return [w for w in s.control.windows() if w.get("cell") and w["cell"][2] > 0]


def taskbar_cells(s):
    return [w for w in cells(s) if not w.get("flyout")]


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


def click_cell(s, window):
    x, y, w, h = window["cell"]
    s.control("click", f"{x + w / 2},{y + h / 2}", "left")


def inner(args):
    host_args = argparse.Namespace(size=args.size, debug=False, no_animations=False, demo=False,
                                   headless=args.headless)
    s = m33.Suite(host_args)
    s.start()
    procs = launch_apps()
    wait_for(lambda: len(taskbar_cells(s)) >= 5, 18)
    time.sleep(1.0)
    if args.scale and args.scale != "1":
        compositor.set_scale(float(args.scale))
        time.sleep(1.0)
    report = {"size": args.size, "scale": args.scale, "shots": {}}
    report["shots"]["before-grouping"] = shot("before-grouping")
    visible = sorted(taskbar_cells(s), key=lambda w: w["cell"][0])
    if len(visible) >= 3:
        s.control("organise", "group", f"{visible[1]['id']},{visible[0]['id']}")
        time.sleep(0.3)
        stacked = next((w for w in s.control.windows() if w.get("stack")), None)
        if stacked:
            s.control("organise", "add", f"{visible[2]['id']},{stacked['stack']}")
            time.sleep(0.4)
    report["shots"]["immediately-after-grouping"] = shot("immediately-after-grouping")
    report["shots"]["collapsed-stack"] = shot("collapsed-stack")
    anchor = next((w for w in taskbar_cells(s) if w.get("stack_anchor")), None)
    if anchor:
        click_cell(s, anchor)
        time.sleep(0.6)
    report["expanded"] = s.control("layout")
    report["shots"]["expanded-with-anchor"] = shot("expanded-with-anchor")
    s.control("manager", "open", "Overview")
    time.sleep(0.5)
    if not s.control("layout").get("expanded_stack") and anchor:
        click_cell(s, next((w for w in taskbar_cells(s) if w.get("stack_anchor")), anchor))
        time.sleep(0.5)
    report["shots"]["expanded-above-services"] = shot("expanded-above-services")
    services = next((w for w in m33.m32.monitor()["windows"]
                     if "Services" in (w.get("title") or "")), None)
    if services and services.get("geometry"):
        x, y, w, h = services["geometry"]
        eis = NestedEis()
        eis.click(x + w / 2, y + h / 3)
        time.sleep(0.5)
        eis.close()
    report["shots"]["services-after-outside-click"] = shot("services-after-outside-click")
    s.control("manager", "close")
    time.sleep(0.3)
    anchor = next((w for w in taskbar_cells(s) if w.get("stack_anchor")), None)
    if anchor:
        click_cell(s, anchor)
        time.sleep(0.5)
        member = next((w for w in cells(s) if w.get("flyout")), None)
        if member:
            click_cell(s, member)
            time.sleep(0.5)
    report["shots"]["member-activation"] = shot("member-activation")
    remaining = [w for w in taskbar_cells(s) if not w.get("stack")]
    if len(remaining) >= 2:
        s.control("organise", "group", f"{remaining[1]['id']},{remaining[0]['id']}")
        time.sleep(0.4)
    report["shots"]["multiple-stacks"] = shot("multiple-stacks")
    stacked = next((w for w in s.control.windows() if w.get("stack")), None)
    if stacked:
        s.control("organise", "detach", stacked["id"])
        time.sleep(0.4)
    report["shots"]["group-detachment"] = shot("group-detachment")
    leftover = next((w.get("stack") for w in s.control.windows() if w.get("stack")), "")
    if leftover:
        s.control("organise", "ungroup", leftover)
        time.sleep(0.4)
    report["shots"]["group-dissolution"] = shot("group-dissolution")
    if args.scale and args.scale != "1":
        compositor.set_scale(1)
    Path(os.environ["BLACKSWAN_RUN"], "m391-visual.json").write_text(json.dumps(report, indent=2) + "\n")
    for proc in procs:
        if proc.poll() is None:
            proc.terminate()
    s.cleanup()
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--size", default="1280x720")
    parser.add_argument("--scale", default="1")
    parser.add_argument("--headless", action="store_true")
    parser.add_argument("--inside", action="store_true")
    args = parser.parse_args()
    if args.inside:
        return inner(args)
    label = f"{args.size}" + (f"-scale{args.scale}" if args.scale != "1" else "")
    name = f"m391-visual-{label}-{time.strftime('%Y%m%d-%H%M%S')}"
    cmd = [sys.executable, str(ROOT / "tools/sandbox.py"), "kwin", "--name", name,
           "--size", args.size, "--env", "KDE_FULL_SESSION=true", "--setup", "src/platform/kwin/setup.sh",
           "--env", "QT_PLUGIN_PATH=/home/repo/build/workloads/monitor/plugins", "--timeout", "240"]
    if args.headless:
        cmd.append("--headless")
    extra = ["--inside", "--size", args.size, "--scale", args.scale]
    if args.headless:
        extra.append("--headless")
    code = m33.m3.run_sandbox([*cmd, "--", "python3", "/home/repo/experiments/m3.9.1-results/capture_visual.py", *extra])
    run = ROOT / ".sandbox" / name
    dest = ROOT / "experiments/m3.9.1-results/after" / label
    dest.mkdir(parents=True, exist_ok=True)
    shots = run / "shots"
    if shots.exists():
        for path in shots.glob("*.png"):
            target = dest / path.name
            if not target.exists():
                target.write_bytes(path.read_bytes())
    produced = run / "m391-visual.json"
    if produced.exists() and not (dest / "report.json").exists():
        (dest / "report.json").write_text(produced.read_text())
    return code


if __name__ == "__main__":
    sys.exit(main())
