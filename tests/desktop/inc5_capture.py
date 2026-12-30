#!/usr/bin/env python3
"""Capture Increment 5 visual treatments and Services views.

  inc5_capture.py --size 1280x720
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tests/desktop"))
import m33  # noqa: E402
from m33 import place, screenshot, wait_for  # noqa: E402
from m3_hosts import spawn  # noqa: E402

HERE = "tests/desktop"
TREATMENTS = ("baseline", "cygnet", "glass", "classic")


def click(s, rect, button="left"):
    x, y, w, h = rect
    s.control("click", f"{x + w / 2},{y + h / 2}", button)
    time.sleep(0.25)


def shot(dest, name):
    path = screenshot(name)
    if not path:
        return None
    dest.mkdir(parents=True, exist_ok=True)
    target = dest / f"{name}.png"
    shutil.copy2(path, target)
    return target


def wait_live(s, timeout=8):
    time.sleep(0.6)
    wait_for(lambda: all((w.get("look") or {}).get("placeholder") != "..."
                         for w in s.control("list").get("windows", []) if w.get("cell")), timeout)
    time.sleep(0.4)


def launch_named(s, name, command):
    before = {w["id"] for w in s.control.windows()}
    proc = spawn(name, command, m33.app_env())
    s.apps.procs[name] = proc

    def found():
        new = [w for w in s.control.windows() if w["id"] not in before]
        mine = [w for w in new if w["pid"] == proc.pid]
        return (mine or new or [None])[0]

    window = wait_for(found, 20, 0.1)
    if not window:
        raise RuntimeError(f"{name} opened no window")
    return window["id"]


def populate(s):
    W, H = s.size
    usable = H - 136
    kate = launch_named(s, "kate", ["kate", "--startanon", str(ROOT / "src/shell/PresentationShell.qml")])
    konsole = launch_named(s, "konsole",
                           ["konsole", "--separate", "--hide-menubar", "-e", "bash", "-lc",
                            "cd /home/repo && printf 'Black Swan Linux\\n' && ls && git status --short; exec bash"])
    dolphin = launch_named(s, "dolphin", ["dolphin", "--new-window", "/home/repo"])
    settings = launch_named(s, "systemsettings", ["systemsettings"])
    if W >= 1920:
        place(kate, 48, 36, 820, 560)
        place(konsole, 900, 36, 920, 420)
        place(dolphin, 80, 220, 780, 500)
        place(settings, 980, 280, 860, 620)
    else:
        place(kate, 24, 20, 620, 400)
        place(konsole, 640, 20, 600, 300)
        place(dolphin, 48, 180, 560, 340)
        place(settings, 520, 160, 700, min(420, usable - 180))
    wait_live(s)
    return {"kate": kate, "konsole": konsole, "dolphin": dolphin, "settings": settings}


def close_overlays(s):
    c = s.control
    c("manager", "close")
    c("desktop", "menu", "0")
    c("tray", "quick", "0")
    c("key", "escape")
    time.sleep(0.2)


def capture_treatment(s, dest, treatment, windows):
    c = s.control
    close_overlays(s)
    c("desktop", "treatment", treatment)
    time.sleep(0.35)
    wait_live(s)
    names = []
    names.append(shot(dest, f"{treatment}-populated"))
    listing = c("list").get("windows", [])
    cell = next((w for w in listing if w.get("id") == windows["konsole"] and w.get("cell")), None)
    if not cell:
        cell = next((w for w in listing if w.get("cell")), None)
    if cell and cell.get("cell"):
        s.control("pointer", 1)
        x, y, w, h = cell["cell"]
        s.control("move", f"{x + w / 2},{y + h / 2}")
        time.sleep(0.45)
        names.append(shot(dest, f"{treatment}-hover"))
        click(s, cell["cell"], "right")
        time.sleep(0.3)
        names.append(shot(dest, f"{treatment}-window-menu"))
        c("key", "escape")
        s.control("pointer", 0)
    c("desktop", "menu", "96,72")
    time.sleep(0.25)
    names.append(shot(dest, f"{treatment}-desktop-menu"))
    c("desktop", "menu", "0")
    state = c("services", "list")
    click(s, state["button"])
    wait_for(lambda: c("services", "list").get("open"), 3)
    names.append(shot(dest, f"{treatment}-launcher"))
    c("key", "escape")
    for view, label in (("Overview", "overview"), ("Programs", "programs"), ("Settings", "settings"),
                        ("Performance", "performance")):
        c("manager", "view", view)
        wait_for(lambda: c("manager").get("open") and c("manager").get("view") == view, 4)
        time.sleep(3.2 if view in ("Overview", "Performance") else 0.4)
        names.append(shot(dest, f"{treatment}-{label}"))
    c("manager", "panel", "Appearance")
    wait_for(lambda: c("manager").get("panel") == "Appearance", 3)
    time.sleep(0.35)
    names.append(shot(dest, f"{treatment}-appearance"))
    c("manager", "panel", "Taskbar")
    wait_for(lambda: c("manager").get("panel") == "Taskbar", 3)
    time.sleep(0.25)
    names.append(shot(dest, f"{treatment}-taskbar-settings"))
    for view, label in (("System units", "units"), ("Startup", "startup"),
                        ("Users", "users"), ("Details", "details")):
        c("manager", "view", view)
        wait_for(lambda: c("manager").get("open") and c("manager").get("view") == view, 4)
        time.sleep(1.6 if view in ("Users", "Details") else 0.5)
        names.append(shot(dest, f"{treatment}-{label}"))
    c("manager", "view", "Settings")
    time.sleep(0.2)
    names.append(shot(dest, f"{treatment}-settings-categories"))
    c("manager", "close")
    c("tray", "quick", "1")
    wait_for(lambda: c("tray").get("quick", {}).get("open"), 3)
    names.append(shot(dest, f"{treatment}-quick-settings"))
    c("tray", "quick", "0")
    extras = []
    for i in range(8):
        extras.append(launch_named(s, f"overflow-{treatment}-{i}",
                                   ["konsole", "--separate", "--hide-menubar", "-e", "sleep", "120"]))
    wait_live(s, 10)
    names.append(shot(dest, f"{treatment}-overflow"))
    for i in range(8):
        s.apps.stop(f"overflow-{treatment}-{i}")
    wait_for(lambda: len([w for w in c("list").get("windows", []) if "konsole" in str(w.get("app", "")).lower()
                          or "Konsole" in str(w.get("title", ""))]) <= 2, 8)
    wait_live(s)
    close_overlays(s)
    return [str(p) for p in names if p]


def inner(args):
    dest = Path(os.environ["BLACKSWAN_RUN"]) / "increment-5"
    dest.mkdir(parents=True, exist_ok=True)
    s = m33.Suite(args)
    result = {"size": args.size, "shots": [], "error": None}
    try:
        s.start()
        close_overlays(s)
        for treatment in TREATMENTS:
            s.control("desktop", "treatment", treatment)
            time.sleep(0.25)
            result["shots"].append(str(shot(dest, f"{treatment}-empty")))
            s.control("desktop", "menu", "48,48")
            time.sleep(0.25)
            result["shots"].append(str(shot(dest, f"{treatment}-empty-desktop-menu")))
            s.control("desktop", "menu", "0")
        s.control("desktop", "treatment", "baseline")
        windows = populate(s)
        result["windows"] = windows
        for treatment in TREATMENTS:
            result["shots"].extend(capture_treatment(s, dest, treatment, windows))
        s.control("theme", "scheme", "BlackSwanLight")
        time.sleep(0.6)
        s.control("desktop", "treatment", "baseline")
        wait_live(s)
        result["shots"].append(str(shot(dest, "baseline-light-populated")))
        s.control("manager", "view", "Overview")
        time.sleep(1.2)
        result["shots"].append(str(shot(dest, "baseline-light-overview")))
        s.control("manager", "close")
        s.control("theme", "scheme", "BlackSwanDark")
        log = Path(os.environ["BLACKSWAN_RUN"], "logs/shell.log").read_text(errors="replace")
        result["qml"] = [line for line in log.splitlines() if ".qml:" in line][:12]
        loaded = m33.effects()
        result["effects"] = loaded
        result["blur"] = "blur" in str(loaded).lower()
    except Exception as error:
        import traceback
        traceback.print_exc()
        result["error"] = f"{type(error).__name__}: {error}"
    finally:
        (Path(os.environ["BLACKSWAN_RUN"]) / "inc5-capture.json").write_text(json.dumps(result, indent=2) + "\n")
        s.cleanup()
    print(json.dumps({"shots": len(result["shots"]), "error": result.get("error"), "blur": result.get("blur")}))
    return 1 if result.get("error") else 0


def session(args):
    name = f"inc5-capture-{args.size}-{time.strftime('%Y%m%d-%H%M%S')}"
    out = ROOT / "experiments/m3.5-results/increment-5" / args.size
    cmd = [sys.executable, str(ROOT / "tools/sandbox.py"), "kwin", "--name", name,
           "--size", args.size, "--env", "KDE_FULL_SESSION=true", "--setup", "src/platform/kwin/setup.sh",
           "--env", "QT_PLUGIN_PATH=/home/repo/build/workloads/monitor/plugins",
           "--timeout", "1400", "--headless",
           "--", "python3", f"/home/repo/{HERE}/inc5_capture.py", "--inside", "--size", args.size]
    code = m33.m3.run_sandbox(cmd)
    return code, ROOT / ".sandbox" / name, out


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--size", default="1280x720")
    parser.add_argument("--inside", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--no-build", action="store_true")
    args = parser.parse_args()
    args.mode = "capture"
    args.headless = True
    args.debug = args.no_animations = args.demo = False
    if args.inside:
        return inner(args)
    if not args.no_build:
        m33.build(argparse.Namespace(mode="test", demo=False, no_build=False))
    code, run, out = session(args)
    produced = run / "inc5-capture.json"
    shots = run / "increment-5"
    out.mkdir(parents=True, exist_ok=True)
    if produced.exists():
        shutil.copy2(produced, out / "capture.json")
    if shots.exists():
        for path in shots.glob("*.png"):
            shutil.copy2(path, out / path.name)
    return code


if __name__ == "__main__":
    sys.exit(main())
