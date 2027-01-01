#!/usr/bin/env python3
"""Capture M3.9.1 baseline desktops before M3.9.2 layout changes."""

import argparse
import json
import os
import shutil
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tests/desktop"), str(ROOT / "tools")]
import m33  # noqa: E402
from m33 import screenshot, wait_for  # noqa: E402
from m3_hosts import spawn  # noqa: E402

SIZES = ("1280x720", "1920x1080", "1920x1200", "3840x2160")


def cells(s):
    return [w for w in s.control.windows() if w.get("cell") and w["cell"][2] > 0 and not w.get("flyout")]


def launch_apps():
    return [
        spawn("kate", ["kate", "--startanon", str(ROOT / "src/shell/PresentationShell.qml")], m33.app_env()),
        spawn("konsole", ["konsole", "--separate", "--hide-menubar", "-e", "bash", "-lc",
                          "cd /home/repo && printf 'Black Swan Linux\\n' && ls; exec bash"], m33.app_env()),
        spawn("dolphin", ["dolphin", "--new-window", "/home/repo"], m33.app_env()),
    ]


def place(size):
    width, height = (int(v) for v in size.split("x"))
    usable = max(240, height - 160)
    script = (
        "for (const w of workspace.windowList()) {"
        "  if (!w.normalWindow) continue;"
        "  w.setMaximize(false, false);"
        "  const t = String(w.caption);"
        f"  const W = {width}; const H = {usable};"
        "  if (t.indexOf('PresentationShell') >= 0)"
        "    w.frameGeometry = {x: Math.round(W*0.04), y: 24, width: Math.round(W*0.46), height: Math.round(H*0.55)};"
        "  else if (t.indexOf('Konsole') >= 0)"
        "    w.frameGeometry = {x: Math.round(W*0.50), y: 36, width: Math.round(W*0.44), height: Math.round(H*0.42)};"
        "  else if (t.indexOf('Dolphin') >= 0)"
        "    w.frameGeometry = {x: Math.round(W*0.18), y: Math.round(H*0.38), width: Math.round(W*0.50), height: Math.round(H*0.48)};"
        "}"
    )
    for _ in range(6):
        time.sleep(0.8)
        try:
            m33.m31.kwin_script(script)
            return
        except Exception as error:
            print(f"placement retry: {error}", flush=True)


def output_info():
    try:
        import subprocess
        env = dict(os.environ, QT_QPA_PLATFORM="wayland")
        env.pop("QT_PLUGIN_PATH", None)
        listing = json.loads(subprocess.run(["kscreen-doctor", "-j"], env=env, capture_output=True, text=True,
                                            timeout=20, check=True).stdout)
        outputs = listing.get("outputs") or []
        if not outputs:
            return {}
        output = outputs[0]
        current = output.get("currentModeId")
        mode = next((m for m in output.get("modes") or [] if m.get("id") == current), {})
        size = mode.get("size") or {}
        return {
            "name": output.get("name"),
            "scale": output.get("scale"),
            "size": [size.get("width"), size.get("height")],
            "refresh": mode.get("refreshRate"),
        }
    except Exception as error:
        return {"error": str(error)}


def inner(args):
    host_args = argparse.Namespace(size=args.size, debug=False, no_animations=False, demo=False, headless=False)
    s = m33.Suite(host_args)
    s.start()
    wait_for(lambda: s.control("layout").get("ok"), 12)
    empty = screenshot(f"{args.size}-empty")
    procs = launch_apps()
    wait_for(lambda: len(cells(s)) >= 3, 20)
    place(args.size)
    time.sleep(1.2)
    populated = screenshot(f"{args.size}-populated")
    layout = s.control("layout")
    services = s.control("services", "list")
    tray = s.control("tray")
    report = {
        "size": args.size,
        "output": output_info(),
        "layout": layout,
        "services_button": services.get("button"),
        "tray": tray.get("rect"),
        "clock": tray.get("clock"),
        "windows": len(cells(s)),
        "empty": str(empty) if empty else "",
        "populated": str(populated) if populated else "",
        "host": os.uname().nodename,
    }
    Path(os.environ["BLACKSWAN_RUN"], "baseline.json").write_text(json.dumps(report, indent=2) + "\n")
    for proc in procs:
        if proc.poll() is None:
            proc.terminate()
    s.cleanup()
    return 0 if populated else 1


def outer(args):
    dest = ROOT / "experiments/m3.9.2-results/baseline" / args.size
    dest.mkdir(parents=True, exist_ok=True)
    name = f"m392-baseline-{args.size}-{time.strftime('%Y%m%d-%H%M%S')}"
    cmd = [sys.executable, str(ROOT / "tools/sandbox.py"), "kwin", "--name", name,
           "--size", args.size, "--env", "KDE_FULL_SESSION=true", "--setup", "src/platform/kwin/setup.sh",
           "--env", "QT_PLUGIN_PATH=/home/repo/build/workloads/monitor/plugins", "--timeout", "240"]
    extra = ["--inside", "--size", args.size]
    code = m33.m3.run_sandbox([*cmd, "--", "python3", "/home/repo/experiments/m3.9.2-results/capture_baseline.py", *extra])
    run = ROOT / ".sandbox" / name
    shots = run / "shots"
    if shots.exists():
        for path in shots.glob("*.png"):
            shutil.copy2(path, dest / path.name)
    produced = run / "baseline.json"
    if produced.exists():
        shutil.copy2(produced, dest / "report.json")
    return code


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--size", default="")
    parser.add_argument("--inside", action="store_true")
    args = parser.parse_args()
    if args.inside:
        return inner(args)
    sizes = [args.size] if args.size else list(SIZES)
    failed = 0
    for size in sizes:
        print(f"baseline {size}", flush=True)
        code = outer(argparse.Namespace(size=size))
        if code:
            failed += 1
            print(f"baseline {size} failed: {code}", flush=True)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
