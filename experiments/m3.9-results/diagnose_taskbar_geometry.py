#!/usr/bin/env python3
"""Report nested taskbar window geometry while a context menu is open."""

import argparse
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tests/desktop"), str(ROOT / "tools")]
import m33  # noqa: E402
import compositor  # noqa: E402
from m33 import wait_for  # noqa: E402
from m3_hosts import spawn  # noqa: E402


def inner(args):
    host_args = argparse.Namespace(size=args.size, debug=False, no_animations=False, demo=False, headless=True)
    s = m33.Suite(host_args)
    s.start()
    procs = [
        spawn("kate", ["kate", "--startanon", str(ROOT / "README.md")], m33.app_env()),
        spawn("konsole", ["konsole", "--separate", "--hide-menubar"], m33.app_env()),
        spawn("dolphin", ["dolphin", "--new-window", "/home/repo"], m33.app_env()),
        spawn("settings", ["systemsettings"], m33.app_env()),
    ]
    wait_for(lambda: len([w for w in s.control.windows() if w.get("cell")]) >= 4, 16)
    time.sleep(0.8)
    windows = compositor.windows() if hasattr(compositor, "windows") else None
    listing = []
    try:
        listing = compositor.window_list()
    except Exception:
        listing = []
    kwin = m33.m31.kwin_script(
        "var out=[]; for (const w of workspace.windowList()) {"
        " out.push({caption:String(w.caption), x:w.x, y:w.y, width:w.width, height:w.height,"
        "  frame:w.frameGeometry, layer:w.layer}); }"
        " print(JSON.stringify(out));"
    )
    cells = sorted([w for w in s.control.windows() if w.get("cell")], key=lambda w: w["cell"][0])
    last = cells[-1]
    x, y, w, h = last["cell"]
    s.control("click", f"{x + w - 4},{y + h / 2}", "right")
    wait_for(lambda: s.control("menu", last["id"])["layout"]["open"], 3)
    time.sleep(0.4)
    menu = s.control("menu", last["id"])["layout"]
    layout = s.control("layout")
    kwin_open = m33.m31.kwin_script(
        "var out=[]; for (const w of workspace.windowList()) {"
        " out.push({caption:String(w.caption), x:w.x, y:w.y, width:w.width, height:w.height}); }"
        " print(JSON.stringify(out));"
    )
    report = {
        "size": args.size,
        "layout": layout,
        "menu": menu,
        "kwin_closed": kwin,
        "kwin_open": kwin_open,
        "screens": listing,
        "windows_attr": str(type(windows)),
    }
    Path(os.environ["BLACKSWAN_RUN"], "taskbar-geometry.json").write_text(json.dumps(report, indent=2, default=str) + "\n")
    print(json.dumps(report, default=str)[:4000], flush=True)
    s.control("menu", last["id"], "close")
    for proc in procs:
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
    name = f"m39-geom-{args.size}-{time.strftime('%H%M%S')}"
    cmd = [sys.executable, str(ROOT / "tools/sandbox.py"), "kwin", "--name", name, "--size", args.size,
           "--headless", "--env", "KDE_FULL_SESSION=true", "--setup", "src/platform/kwin/setup.sh",
           "--timeout", "180", "--", "python3", "/home/repo/experiments/m3.9-results/diagnose_taskbar_geometry.py",
           "--inside", "--size", args.size]
    code = m33.m3.run_sandbox(cmd)
    src = ROOT / ".sandbox" / name / "taskbar-geometry.json"
    dest = ROOT / "experiments/m3.9-results/before" / args.size
    dest.mkdir(parents=True, exist_ok=True)
    if src.exists():
        (dest / "taskbar-geometry.json").write_text(src.read_text())
    return code


if __name__ == "__main__":
    sys.exit(main())
