#!/usr/bin/env python3
"""Reproduce M3.9 stack usability defects on the current production desktop."""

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


def shot(name):
    path = screenshot(name)
    return str(path) if path else ""


def launch_apps():
    return [
        spawn("kate-a", ["kate", "--startanon", str(ROOT / "src/shell/PresentationShell.qml")], m33.app_env()),
        spawn("kate-b", ["kate", "--startanon", str(ROOT / "README.md")], m33.app_env()),
        spawn("konsole-a", ["konsole", "--separate", "--hide-menubar", "-e", "bash", "-lc",
                            "cd /home/repo && printf 'Black Swan Linux\\n'; exec bash"], m33.app_env()),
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
    wait_for(lambda: len(cells(s)) >= 4, 18)
    time.sleep(1.0)
    out = Path(os.environ["BLACKSWAN_RUN"]) / "m391-before.json"
    report = {"size": args.size, "shots": {}, "observations": {}}
    report["shots"]["before-grouping"] = shot("before-grouping")
    visible = sorted(cells(s), key=lambda w: w["cell"][0])
    report["before"] = [{"id": w["id"], "title": w.get("title"), "cell": w.get("cell")} for w in visible]
    if len(visible) >= 3:
        a, b = visible[0], visible[1]
        s.control("drag",
                  f"{a['cell'][0] + a['cell'][2] / 2},{a['cell'][1] + a['cell'][3] / 2}",
                  f"{b['cell'][0] + b['cell'][2] / 2},{b['cell'][1] + b['cell'][3] / 2}")
        time.sleep(0.5)
    stacked = [w for w in s.control.windows() if w.get("stack")]
    if stacked and stacked[0].get("stack_count") == 2:
        third = next((w for w in cells(s) if not w.get("stack")), None)
        if third:
            s.control("organise", "add", f"{third['id']},{stacked[0]['stack']}")
            time.sleep(0.4)
    report["shots"]["after-grouping"] = shot("after-grouping")
    collapsed = [w for w in cells(s) if w.get("stack")]
    report["collapsed"] = [{"id": w["id"], "title": w.get("title"), "cell": w.get("cell"),
                            "count": w.get("stack_count")} for w in collapsed]
    report["neighbours_before_expand"] = [w["cell"][0] for w in sorted(cells(s), key=lambda w: w["cell"][0])]
    if collapsed:
        click_cell(s, collapsed[0])
        time.sleep(0.6)
        layout = s.control("layout")
        after = cells(s)
        report["observations"]["expanded_layout"] = layout
        report["observations"]["visible_after_expand"] = [
            {"id": w["id"], "title": w.get("title"), "cell": w.get("cell"), "stack": w.get("stack")}
            for w in after
        ]
        report["observations"]["stack_anchor_missing"] = not any(
            w.get("stack") and w.get("cell") and w["cell"][1] > 80 for w in after
        )
        report["shots"]["expanded"] = shot("expanded")
        s.control("manager", "open", "Overview")
        time.sleep(0.6)
        report["shots"]["expanded-with-services"] = shot("expanded-with-services")
        services = next((w for w in m33.m32.monitor()["windows"]
                         if "Services" in (w.get("title") or w.get("caption") or "")), None)
        report["observations"]["services"] = services
        if services and services.get("geometry"):
            gx, gy, gw, gh = services["geometry"]
            eis = NestedEis()
            eis.click(gx + gw / 2, gy + gh / 2)
            time.sleep(0.5)
            eis.close()
        after_click = s.control("layout")
        report["observations"]["after_services_click"] = after_click
        report["observations"]["flyout_survived_services_click"] = bool(after_click.get("expanded_stack"))
        report["shots"]["after-services-click"] = shot("after-services-click")
    out.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"ok": True, "observations": report["observations"]}, default=str)[:4000], flush=True)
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
    name = f"m391-before-{args.size}-{time.strftime('%Y%m%d-%H%M%S')}"
    cmd = [sys.executable, str(ROOT / "tools/sandbox.py"), "kwin", "--name", name,
           "--size", args.size, "--env", "KDE_FULL_SESSION=true", "--setup", "src/platform/kwin/setup.sh",
           "--env", "QT_PLUGIN_PATH=/home/repo/build/workloads/monitor/plugins", "--timeout", "180"]
    if args.headless:
        cmd.append("--headless")
    code = m33.m3.run_sandbox([*cmd, "--", "python3", "/home/repo/experiments/m3.9.1-results/reproduce_before.py",
                               "--inside", "--size", args.size, *(["--headless"] if args.headless else [])])
    run = ROOT / ".sandbox" / name
    dest = ROOT / "experiments/m3.9.1-results/before" / args.size
    dest.mkdir(parents=True, exist_ok=True)
    shots = run / "shots"
    if shots.exists():
        for path in shots.glob("*.png"):
            target = dest / path.name
            if not target.exists():
                target.write_bytes(path.read_bytes())
    produced = run / "m391-before.json"
    if produced.exists() and not (dest / "report.json").exists():
        (dest / "report.json").write_text(produced.read_text())
    return code


if __name__ == "__main__":
    sys.exit(main())
