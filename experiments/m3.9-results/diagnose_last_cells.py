#!/usr/bin/env python3
"""Diagnose why some last or overflow taskbar cells do not open a menu."""

import argparse
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tests/desktop"), str(ROOT / "tools")]
import m33  # noqa: E402
from m33 import wait_for  # noqa: E402
from m3_hosts import spawn  # noqa: E402


def cells(s):
    return [w for w in s.control.windows() if w.get("cell") and w["cell"][2] > 0]


def try_open(s, window, px, py, label):
    s.control("menu", window["id"], "close")
    time.sleep(0.15)
    s.control("click", f"{px},{py}", "right")
    time.sleep(0.45)
    layout = s.control("menu", window["id"]).get("layout") or {}
    opened = [w["id"] for w in cells(s) if (s.control("menu", w["id"]).get("layout") or {}).get("open")]
    return {
        "label": label,
        "click": [px, py],
        "target": window["id"],
        "open": bool(layout.get("open")),
        "opened": opened,
        "layout": s.control("layout"),
    }


def inner(args):
    host_args = argparse.Namespace(size=args.size, debug=False, no_animations=False, demo=False, headless=True)
    s = m33.Suite(host_args)
    s.start()
    procs = [
        spawn("kate-a", ["kate", "--startanon", str(ROOT / "src/shell/PresentationShell.qml")], m33.app_env()),
        spawn("kate-b", ["kate", "--startanon", str(ROOT / "README.md")], m33.app_env()),
        spawn("konsole", ["konsole", "--separate", "--hide-menubar", "-e", "bash", "-lc", "exec bash"], m33.app_env()),
        spawn("dolphin", ["dolphin", "--new-window", "/home/repo"], m33.app_env()),
        spawn("settings", ["systemsettings"], m33.app_env()),
    ]
    wait_for(lambda: len(cells(s)) >= 5, 18)
    time.sleep(1.0)
    report = {"size": args.size, "cases": []}

    s.control("desktop", "layout", "stacked")
    wait_for(lambda: s.control("list").get("layout") == "stacked", 3)
    time.sleep(0.4)
    visible = sorted(cells(s), key=lambda w: w["cell"][0])
    last = visible[-1]
    x, y, w, h = last["cell"]
    report["stacked_cells"] = [{"id": c["id"], "title": c["title"], "cell": c["cell"]} for c in visible]
    report["cases"].append(try_open(s, last, x + w / 2, y + h / 2, "stacked-last-centre"))
    report["cases"].append(try_open(s, last, x + 8, y + h / 2, "stacked-last-left"))
    report["cases"].append(try_open(s, last, x + w - 4, y + h / 2, "stacked-last-right"))
    opened = s.control("menu", last["id"], "open")
    time.sleep(0.3)
    report["cases"].append({"label": "stacked-last-command", "reply_open": (opened.get("layout") or {}).get("open"),
                            "layout": s.control("menu", last["id"]).get("layout")})
    s.control("menu", last["id"], "close")

    s.control("desktop", "layout", "flat")
    extras = [s.probe(30 + i, "--static") for i in range(10)]
    wait_for(lambda: (s.control("list").get("overflow") or {}).get("active"), 8)
    overflow = s.control("list").get("overflow") or {}
    if overflow.get("active"):
        s.control("scroll", overflow.get("max") or 0)
        time.sleep(0.35)
    visible = sorted(cells(s), key=lambda w: w["cell"][0])
    shown = [w for w in visible if w["cell"][0] + w["cell"][2] > 0]
    first = shown[0]
    x, y, w, h = first["cell"]
    report["overflow"] = overflow
    report["overflow_first"] = {"id": first["id"], "title": first["title"], "cell": first["cell"]}
    report["cases"].append(try_open(s, first, x + w / 2, y + h / 2, "overflow-first-centre"))
    report["cases"].append(try_open(s, first, x + 4, y + h / 2, "overflow-first-left"))
    opened = s.control("menu", first["id"], "open")
    time.sleep(0.3)
    report["cases"].append({"label": "overflow-first-command", "reply_open": (opened.get("layout") or {}).get("open"),
                            "layout": s.control("menu", first["id"]).get("layout")})

    out = Path(os.environ.get("BLACKSWAN_RUN", "/run/blackswan")) / "diagnose-last-cells.json"
    out.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps([{k: c.get(k) for k in ("label", "open", "opened", "click", "reply_open")} for c in report["cases"]]), flush=True)
    for probe, _ in extras:
        s.drop(probe)
    for proc in procs:
        if proc.poll() is None:
            proc.terminate()
    s.cleanup()
    return 0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--size", default="1024x600")
    parser.add_argument("--inside", action="store_true")
    args = parser.parse_args()
    if args.inside:
        return inner(args)
    name = f"m39-diagnose-{args.size}"
    cmd = [sys.executable, str(ROOT / "tools/sandbox.py"), "kwin", "--name", name,
           "--size", args.size, "--headless", "--env", "KDE_FULL_SESSION=true",
           "--setup", "src/platform/kwin/setup.sh",
           "--env", "QT_PLUGIN_PATH=/home/repo/build/workloads/monitor/plugins", "--timeout", "180"]
    code = m33.m3.run_sandbox([*cmd, "--", "python3", "/home/repo/experiments/m3.9-results/diagnose_last_cells.py",
                               "--inside", "--size", args.size])
    dest = ROOT / "experiments/m3.9-results" / f"diagnose-last-cells-{args.size}.json"
    run = ROOT / ".sandbox" / name
    for src in (run / "diagnose-last-cells.json", run / "runtime" / "diagnose-last-cells.json"):
        if src.exists():
            dest.write_text(src.read_text())
            break
    else:
        found = list(run.rglob("diagnose-last-cells.json")) if run.exists() else []
        if found:
            dest.write_text(found[0].read_text())
        else:
            print("missing diagnose json", flush=True)
    return code


if __name__ == "__main__":
    sys.exit(main())
