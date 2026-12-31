#!/usr/bin/env python3
"""Capture M3.6 production desktop views for visual comparison.

  m36_capture.py --size 1280x720 --label before
"""

import argparse
import json
import os
import shutil
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tests/desktop"), str(ROOT / "tools")]
import compositor  # noqa: E402
import m33  # noqa: E402
from m33 import place, screenshot, wait_for  # noqa: E402
from m3_hosts import spawn  # noqa: E402

HERE = "tests/desktop"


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
    c("services", "close")
    c("key", "escape")
    time.sleep(0.2)


def inner(args):
    dest = Path(os.environ["BLACKSWAN_RUN"]) / "m36-capture"
    dest.mkdir(parents=True, exist_ok=True)
    s = m33.Suite(args)
    result = {"size": args.size, "label": args.label, "scale": args.scale, "shots": [], "error": None}
    try:
        s.start()
        if args.scale and abs(args.scale - 1) > 0.01:
            compositor.set_scale(args.scale)
            time.sleep(1.0)
            s.size = tuple(int(v) for v in args.size.split("x"))
            logical = s.control("layout").get("desktop") or list(s.size)
            s.size = (int(logical[0]), int(logical[1]))
            result["logical"] = list(s.size)
        close_overlays(s)
        result["shots"].append(str(shot(dest, "empty-dark")))
        s.control("desktop", "menu", "48,48")
        time.sleep(0.25)
        result["shots"].append(str(shot(dest, "desktop-context-menu")))
        s.control("desktop", "menu", "0")

        windows = populate(s)
        result["windows"] = windows
        wait_live(s)
        result["shots"].append(str(shot(dest, "populated-dark")))

        listing = s.control("list").get("windows", [])
        cell = next((w for w in listing if w.get("id") == windows["konsole"] and w.get("cell")), None)
        if not cell:
            cell = next((w for w in listing if w.get("cell")), None)
        if cell and cell.get("cell"):
            s.control("activate", windows["konsole"])
            time.sleep(0.3)
            result["shots"].append(str(shot(dest, "active-window-preview")))
            s.control("pointer", 1)
            x, y, w, h = cell["cell"]
            s.control("move", f"{x + w / 2},{y + h / 2}")
            time.sleep(0.45)
            result["shots"].append(str(shot(dest, "hovered-preview")))
            click(s, cell["cell"], "right")
            time.sleep(0.3)
            result["shots"].append(str(shot(dest, "window-context-menu")))
            s.control("key", "escape")
            s.control("pointer", 0)

        state = s.control("services", "list")
        click(s, state["button"])
        wait_for(lambda: s.control("services", "list").get("open") or s.control("manager").get("open"), 4)
        result["shots"].append(str(shot(dest, "direct-services")))
        s.control("key", "escape")
        s.control("manager", "close")
        s.control("services", "close")

        for view, label in (("Overview", "services-overview"), ("Programs", "programs"),
                            ("Settings", "settings"), ("Performance", "performance")):
            s.control("manager", "view", view)
            wait_for(lambda: s.control("manager").get("open") and s.control("manager").get("view") == view, 4)
            time.sleep(2.4 if view in ("Overview", "Performance") else 0.4)
            result["shots"].append(str(shot(dest, label)))
        s.control("manager", "panel", "Appearance")
        wait_for(lambda: s.control("manager").get("panel") == "Appearance", 3)
        time.sleep(0.35)
        result["shots"].append(str(shot(dest, "appearance")))
        s.control("manager", "panel", "Wallpaper")
        wait_for(lambda: s.control("manager").get("panel") == "Wallpaper", 3)
        time.sleep(0.35)
        result["shots"].append(str(shot(dest, "wallpaper")))
        s.control("manager", "panel", "Taskbar")
        wait_for(lambda: s.control("manager").get("panel") == "Taskbar", 3)
        time.sleep(0.25)
        result["shots"].append(str(shot(dest, "taskbar-settings")))
        s.control("manager", "close")

        s.control("tray", "quick", "1")
        wait_for(lambda: s.control("tray").get("quick", {}).get("open"), 3)
        result["shots"].append(str(shot(dest, "quick-settings")))
        s.control("tray", "quick", "0")

        for wid in windows.values():
            s.control("representation", wid, "icon")
        time.sleep(0.4)
        wait_live(s)
        result["shots"].append(str(shot(dest, "icon-presentation")))
        for wid in windows.values():
            s.control("representation", wid, "preview")
        time.sleep(0.4)

        extras = []
        for i in range(8):
            extras.append(launch_named(s, f"overflow-{i}",
                                       ["konsole", "--separate", "--hide-menubar", "-e", "sleep", "90"]))
        wait_live(s, 10)
        result["shots"].append(str(shot(dest, "taskbar-overflow")))
        for i in range(8):
            s.apps.stop(f"overflow-{i}")
        wait_for(lambda: len([w for w in s.control("list").get("windows", [])
                              if "Konsole" in str(w.get("title", ""))]) <= 2, 8)
        wait_live(s)
        close_overlays(s)

        s.control("theme", "scheme", "BlackSwanLight")
        time.sleep(0.7)
        # A running Konsole keeps its current scheme until it reloads the profile.
        if windows.get("konsole"):
            s.apps.stop("konsole")
            wait_for(lambda: not any("Konsole" in str(w.get("title", "")) for w in s.control.windows()), 6)
            windows["konsole"] = launch_named(s, "konsole",
                                              ["konsole", "--separate", "--hide-menubar", "-e", "bash", "-lc",
                                               "cd /home/repo && printf 'Black Swan Linux\\n'; exec bash"])
            if windows["konsole"]:
                place(windows["konsole"], 640, 20, 600, 300)
        wait_live(s)
        result["shots"].append(str(shot(dest, "populated-light")))
        s.control("manager", "view", "Overview")
        time.sleep(1.2)
        result["shots"].append(str(shot(dest, "services-overview-light")))
        s.control("manager", "close")
        for w in list(s.control.windows()):
            s.control("close", w["id"])
        wait_for(lambda: not s.control.windows(), 8)
        result["shots"].append(str(shot(dest, "empty-light")))
        s.control("theme", "scheme", "BlackSwanDark")
        time.sleep(0.5)

        s.control("wallpaper", "image", "none")
        time.sleep(0.5)
        result["shots"].append(str(shot(dest, "solid-background")))
        windows = populate(s)
        wait_live(s)
        result["shots"].append(str(shot(dest, "populated-solid")))
        for w in list(s.control.windows()):
            s.control("close", w["id"])
        wait_for(lambda: not s.control.windows(), 8)
        s.control("wallpaper", "restore")
        time.sleep(0.4)

        windows = populate(s)
        wait_live(s)
        def theme_ready(scheme=None, focus=None):
            theme = (s.control("theme") or {}).get("theme") or {}
            if theme.get("applying"):
                return None
            if scheme and theme.get("scheme") != scheme:
                return None
            if focus and theme.get("colors", {}).get("focus") != list(focus):
                return None
            return theme

        s.control("theme", "scheme", "BreezeDark")
        wait_for(lambda: theme_ready("BreezeDark"), 8)
        wait_live(s)
        result["shots"].append(str(shot(dest, "breeze-dark")))
        s.control("theme", "scheme", "BreezeLight")
        wait_for(lambda: theme_ready("BreezeLight"), 8)
        wait_live(s)
        result["shots"].append(str(shot(dest, "breeze-light")))
        s.control("theme", "scheme", "BlackSwanDark")
        wait_for(lambda: theme_ready("BlackSwanDark"), 8)
        s.control("theme", "accent", "#3d7eff")
        wait_for(lambda: theme_ready(focus=(61, 126, 255)), 8)
        wait_live(s)
        result["shots"].append(str(shot(dest, "custom-accent")))
        result["theme_after_accent"] = theme_ready()
        s.control("theme", "font", "Noto Sans:11")
        time.sleep(0.5)
        result["shots"].append(str(shot(dest, "custom-font")))
        s.control("theme", "scheme", "BlackSwanDark")
        time.sleep(0.4)

        result["layout"] = s.control("layout")
        result["theme"] = s.control("theme")
        s.control("theme", "font", "Noto Sans:16")
        time.sleep(0.5)
        result["shots"].append(str(shot(dest, "large-font")))
        s.control("theme", "font", "Noto Sans:10")

        log = Path(os.environ["BLACKSWAN_RUN"], "logs/shell.log").read_text(errors="replace")
        result["qml"] = [line for line in log.splitlines() if ".qml:" in line][:12]
    except Exception as error:
        import traceback
        traceback.print_exc()
        result["error"] = f"{type(error).__name__}: {error}"
    finally:
        (Path(os.environ["BLACKSWAN_RUN"]) / "m36-capture.json").write_text(json.dumps(result, indent=2) + "\n")
        s.cleanup()
    print(json.dumps({"shots": len([p for p in result["shots"] if p]), "error": result.get("error")}))
    return 1 if result.get("error") else 0


def session(args):
    name = f"m36-capture-{args.label}-{args.size}-{time.strftime('%Y%m%d-%H%M%S')}"
    out = args.out if args.out else ROOT / "experiments/m3.6-results" / args.label / args.size
    cmd = [sys.executable, str(ROOT / "tools/sandbox.py"), "kwin", "--name", name,
           "--size", args.size, "--env", "KDE_FULL_SESSION=true", "--setup", "src/platform/kwin/setup.sh",
           "--env", "QT_PLUGIN_PATH=/home/repo/build/workloads/monitor/plugins",
           "--timeout", "900", "--headless",
           "--", "python3", f"/home/repo/{HERE}/m36_capture.py", "--inside", "--size", args.size,
           "--label", args.label, "--scale", str(args.scale)]
    code = m33.m3.run_sandbox(cmd)
    return code, ROOT / ".sandbox" / name, out


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--size", default="1280x720")
    parser.add_argument("--label", default="before")
    parser.add_argument("--scale", type=float, default=1.0)
    parser.add_argument("--inside", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--no-build", action="store_true")
    parser.add_argument("--out", type=Path, help="directory for captures; default is experiments/m3.6-results/<label>/<size>")
    args = parser.parse_args()
    args.mode = "capture"
    args.headless = True
    args.debug = args.no_animations = args.demo = False
    if args.inside:
        return inner(args)
    if not args.no_build:
        m33.build(argparse.Namespace(mode="test", demo=False, no_build=False))
    code, run, out = session(args)
    if args.scale and abs(args.scale - 1) > 0.01:
        out = out / f"scale-{args.scale:g}"
    produced = run / "m36-capture.json"
    shots = run / "m36-capture"
    out.mkdir(parents=True, exist_ok=True)
    if produced.exists():
        shutil.copy2(produced, out / "capture.json")
    if shots.exists():
        for path in shots.glob("*.png"):
            shutil.copy2(path, out / path.name)
    return code


if __name__ == "__main__":
    sys.exit(main())
