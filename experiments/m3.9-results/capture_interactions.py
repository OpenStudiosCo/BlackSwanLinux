#!/usr/bin/env python3
"""Capture mid-drag insertion, grouping, mixed representations and stack edits."""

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


def centre(cell):
    x, y, w, h = cell
    return f"{x + w / 2},{y + h / 2}"


def shot(name):
    path = screenshot(name)
    return str(path) if path else ""


def inner(args):
    host_args = argparse.Namespace(size=args.size, debug=False, no_animations=False, demo=False,
                                   headless=args.headless)
    s = m33.Suite(host_args)
    s.start()
    procs = [
        spawn("kate-a", ["kate", "--startanon", str(ROOT / "src/shell/PresentationShell.qml")], m33.app_env()),
        spawn("kate-b", ["kate", "--startanon", str(ROOT / "README.md")], m33.app_env()),
        spawn("konsole-a", ["konsole", "--separate", "--hide-menubar", "-e", "bash", "-lc",
                            "cd /home/repo && printf 'Black Swan Linux\\n'; exec bash"], m33.app_env()),
        spawn("dolphin", ["dolphin", "--new-window", "/home/repo"], m33.app_env()),
        spawn("settings", ["systemsettings"], m33.app_env()),
    ]
    wait_for(lambda: len(cells(s)) >= 4, 18)
    time.sleep(0.8)
    report = {"size": args.size, "shots": {}}
    ordered = sorted(cells(s), key=lambda w: w["cell"][0])
    source, neighbour = ordered[0], ordered[1]
    insert_x = neighbour["cell"][0] + 8
    insert_y = neighbour["cell"][1] + neighbour["cell"][3] / 2
    s.control("draghold", centre(source["cell"]), f"{insert_x},{insert_y}")
    time.sleep(0.35)
    report["drag_insert"] = s.control("layout")
    grab = Path(os.environ["BLACKSWAN_RUN"], "shots", "drag-insert-bar.png")
    grab.parent.mkdir(exist_ok=True)
    s.control("screenshot", str(grab))
    report["shots"]["drag-insert"] = shot("drag-insert")
    report["shots"]["drag-insert-bar"] = str(grab)
    s.control("dragrelease", f"{insert_x},{insert_y}")
    time.sleep(0.4)

    ordered = sorted(cells(s), key=lambda w: w["cell"][0])
    source, target = ordered[0], ordered[2] if len(ordered) > 2 else ordered[1]
    s.control("draghold", centre(source["cell"]), centre(target["cell"]))
    time.sleep(0.35)
    report["drag_group"] = s.control("layout")
    grab = Path(os.environ["BLACKSWAN_RUN"], "shots", "drag-group-bar.png")
    s.control("screenshot", str(grab))
    report["shots"]["drag-group"] = shot("drag-group")
    report["shots"]["drag-group-bar"] = str(grab)
    s.control("dragrelease", centre(target["cell"]))
    time.sleep(0.5)
    report["shots"]["stack-after-drop"] = shot("stack-after-drop")

    stacked = [w for w in s.control.windows() if w.get("stack")]
    if stacked:
        stack_id = stacked[0]["stack"]
        s.control("organise", "expand", stack_id)
        time.sleep(0.6)
        report["flyout"] = s.control("layout").get("flyout")
        report["shots"]["expanded-member"] = shot("expanded-member")
        s.control("organise", "expand", stack_id)
        time.sleep(0.3)
        members = [w["id"] for w in s.control.windows() if w.get("stack") == stack_id]
        if members:
            s.control("organise", "detach", members[0])
            time.sleep(0.4)
            report["shots"]["detached"] = shot("detached")

    ordered = sorted(cells(s), key=lambda w: w["cell"][0])
    if ordered:
        s.control("representation", ordered[0]["id"], "icon")
        time.sleep(0.4)
        report["shots"]["mixed-representations"] = shot("mixed-representations")
        s.control("representation", ordered[0]["id"], "preview")
        time.sleep(0.3)

    if len(ordered) >= 2:
        s.control("organise", "group", f"{ordered[0]['id']},{ordered[1]['id']}")
        time.sleep(0.3)
        stacked = [w for w in s.control.windows() if w.get("stack")]
        if stacked:
            s.control("organise", "move", f"{stacked[0]['stack']},0")
            time.sleep(0.4)
            report["shots"]["stack-moved"] = shot("stack-moved")

    Path(os.environ["BLACKSWAN_RUN"], "interactions.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"shots": list(report["shots"])}), flush=True)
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
    name = f"m39-interactions-{args.size}-{time.strftime('%Y%m%d-%H%M%S')}"
    cmd = [sys.executable, str(ROOT / "tools/sandbox.py"), "kwin", "--name", name,
           "--size", args.size, "--env", "KDE_FULL_SESSION=true", "--setup", "src/platform/kwin/setup.sh",
           "--env", "QT_PLUGIN_PATH=/home/repo/build/workloads/monitor/plugins", "--timeout", "300"]
    if args.headless:
        cmd.append("--headless")
    code = m33.m3.run_sandbox([*cmd, "--", "python3", "/home/repo/experiments/m3.9-results/capture_interactions.py",
                               "--inside", "--size", args.size, *(["--headless"] if args.headless else [])])
    run = ROOT / ".sandbox" / name
    shots = run / "shots"
    for path in shots.glob("*.png"):
        (dest / path.name).write_bytes(path.read_bytes())
    if (run / "interactions.json").exists():
        (dest / "interactions.json").write_text((run / "interactions.json").read_text())
    return code


if __name__ == "__main__":
    sys.exit(main())
