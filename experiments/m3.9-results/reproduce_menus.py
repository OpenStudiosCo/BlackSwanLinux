#!/usr/bin/env python3
"""Reproduce taskbar and shell menu placement on the current production desktop."""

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


def desktop_shot(name):
    path = screenshot(name)
    return str(path) if path else ""


def bar_shot(s, name):
    path = Path(os.environ["BLACKSWAN_RUN"]) / f"{name}.png"
    reply = s.control("screenshot", str(path))
    return str(path) if reply.get("ok") and path.exists() else ""


def visible_span(s, window):
    x, y, w, h = window["cell"]
    layout = s.control("layout")
    tray_x = (layout.get("tray") or [layout["taskbar"][0]])[0]
    left = max(x, 8)
    right = min(x + w, tray_x - 6)
    if right - left < 8:
        left, right = x, x + w
    return left, right, y, h


def open_cell_menu(s, window, where="centre"):
    left, right, y, h = visible_span(s, window)
    if where == "left":
        px = left + 6
    elif where == "right":
        px = right - 6
    else:
        px = (left + right) / 2
    px = min(max(px, left + 2), max(left + 2, right - 2))
    s.control("click", f"{px},{y + h / 2}", "right")
    opened = wait_for(lambda: (s.control("menu", window["id"]).get("layout") or {}).get("open"), 3)
    if not opened:
        s.control("menu", window["id"], "open")
        wait_for(lambda: (s.control("menu", window["id"]).get("layout") or {}).get("open"), 3)
    time.sleep(0.45)
    return s.control("menu", window["id"])["layout"]


def close_cell_menu(s, wid):
    s.control("menu", wid, "close")
    wait_for(lambda: not s.control("menu", wid)["layout"]["open"], 3)
    time.sleep(0.2)


def screen_rect(layout, menu):
    """Prefer the compositor-mapped screen rect when the shell reports it."""
    W, H = layout["desktop"]
    tw, th = layout["taskbar"]
    origin_x = (W - tw) / 2
    origin_y = H - th
    if menu.get("screen") and len(menu["screen"]) == 4:
        screen = list(menu["screen"])
        rect = menu.get("rect") or []
        # Older shells reported window-local mapToGlobal values as "screen".
        if rect and abs(screen[1] - rect[1]) < 1 and origin_y > 1:
            return [origin_x + rect[0], origin_y + rect[1], screen[2], screen[3]]
        return screen
    x, y, w, h = menu["rect"]
    return [origin_x + x, origin_y + y, w, h]


def overflow_flags(layout, screen):
    W, H = layout["desktop"]
    x, y, w, h = screen
    return {
        "left": x < -0.5,
        "top": y < -0.5,
        "right": x + w > W + 0.5,
        "bottom": y + h > H + 0.5,
        "off_output": x < -0.5 or y < -0.5 or x + w > W + 0.5 or y + h > H + 0.5,
    }


def record_menu(s, name, window, layout_name, where="centre"):
    menu = open_cell_menu(s, window, where)
    layout = s.control("layout")
    screen = screen_rect(layout, menu)
    items_off = []
    origin_x = (layout["desktop"][0] - layout["taskbar"][0]) / 2
    origin_y = layout["desktop"][1] - layout["taskbar"][1]
    for item in menu.get("items") or []:
        ix, iy, iw, ih = item
        sx, sy = origin_x + ix, origin_y + iy
        if sx < -0.5 or sy < -0.5 or sx + iw > layout["desktop"][0] + 0.5 or sy + ih > layout["desktop"][1] + 0.5:
            items_off.append(item)
    entry = {
        "name": name,
        "layout": layout_name,
        "window": window["id"],
        "title": window.get("title"),
        "cell": window["cell"],
        "where": where,
        "menu": menu,
        "taskbar": layout["taskbar"],
        "desktop": layout["desktop"],
        "chrome": layout["chrome"],
        "screen": screen,
        "flags": overflow_flags(layout, screen),
        "items_off_output": items_off,
        "desktop_shot": desktop_shot(name),
        "bar_shot": bar_shot(s, name + "-bar"),
    }
    close_cell_menu(s, window["id"])
    return entry


def launch_apps():
    return [
        spawn("kate-a", ["kate", "--startanon", str(ROOT / "src/shell/PresentationShell.qml")], m33.app_env()),
        spawn("kate-b", ["kate", "--startanon", str(ROOT / "README.md")], m33.app_env()),
        spawn("konsole", ["konsole", "--separate", "--hide-menubar", "-e", "bash", "-lc",
                          "cd /home/repo && printf 'Black Swan Linux\\n' && ls; exec bash"], m33.app_env()),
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
    time.sleep(1.2)
    out = Path(os.environ["BLACKSWAN_RUN"])
    report = {"size": args.size, "desktop": desktop_shot("baseline-desktop"), "cases": []}

    visible = sorted(cells(s), key=lambda w: w["cell"][0])
    for layout in ("flat", "stacked", "angled"):
        s.control("desktop", "layout", layout)
        wait_for(lambda layout=layout: s.control("list").get("layout") == layout, 3)
        time.sleep(0.5)
        visible = sorted(cells(s), key=lambda w: w["cell"][0])
        if not visible:
            continue
        report["cases"].append(record_menu(s, f"{layout}-first", visible[0], layout, "left"))
        report["cases"].append(record_menu(s, f"{layout}-last", visible[-1], layout, "right"))
        if len(visible) > 2:
            report["cases"].append(record_menu(s, f"{layout}-middle", visible[len(visible) // 2], layout))

    s.control("desktop", "layout", "flat")
    extras = []
    for i in range(10):
        extras.append(s.probe(30 + i, "--static"))
        time.sleep(0.05)
    wait_for(lambda: (s.control("list").get("overflow") or {}).get("active"), 8)
    overflow = s.control("list").get("overflow") or {}
    if overflow.get("active"):
        s.control("scroll", overflow.get("max") or 0)
        time.sleep(0.35)
    visible = sorted(cells(s), key=lambda w: w["cell"][0])
    shown = [w for w in visible if w["cell"][0] + w["cell"][2] > 0]
    if shown:
        report["cases"].append(record_menu(s, "overflow-last-visible", shown[-1], "flat", "right"))
        report["cases"].append(record_menu(s, "overflow-first-visible", shown[0], "flat", "left"))
    for probe, _ in extras:
        s.drop(probe)
    wait_for(lambda: len(cells(s)) <= 6, 8)

    s.control("theme", "font", "Noto Sans:20")
    time.sleep(0.6)
    visible = sorted(cells(s), key=lambda w: w["cell"][0])
    if visible:
        report["cases"].append(record_menu(s, "large-font-last", visible[-1], "flat", "right"))
    s.control("theme", "font", "Noto Sans:10")
    time.sleep(0.4)

    W, H = s.size
    for name, at in (("desktop-tl", "8,8"), ("desktop-tr", f"{W - 8},8"),
                     ("desktop-bl", f"8,{H - 150}"), ("desktop-br", f"{W - 8},{H - 150}")):
        s.control("desktop", "menu", at)
        time.sleep(0.5)
        report["cases"].append({
            "name": name,
            "desktop_menu": at,
            "desktop_shot": desktop_shot(name),
        })
        s.control("desktop", "menu", "0")
        time.sleep(0.2)

    s.control("tray", "config", "1")
    time.sleep(0.4)
    report["config_open"] = desktop_shot("taskbar-config")
    s.control("tray", "config", "0")
    s.control("tray", "quick", "1")
    time.sleep(0.4)
    report["quick_open"] = desktop_shot("quick-settings")
    s.control("tray", "quick", "0")

    s.control("manager", "open", "Programs")
    time.sleep(0.8)
    report["services"] = desktop_shot("services-programs")
    s.control("manager", "close")

    report["off_output"] = [c["name"] for c in report["cases"] if c.get("flags", {}).get("off_output")]
    report["window_local_negative"] = [
        c["name"] for c in report["cases"]
        if c.get("menu") and (c["menu"]["rect"][0] < -0.5 or c["menu"]["rect"][1] < -0.5)
    ]
    (out / "reproduce-menus.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"off_output": report["off_output"],
                      "window_local_negative": report["window_local_negative"],
                      "cases": len(report["cases"])}), flush=True)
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
    parser.add_argument("--phase", default="before", choices=("before", "after"))
    args = parser.parse_args()
    if args.inside:
        return inner(args)
    dest = ROOT / "experiments/m3.9-results" / args.phase / args.size
    dest.mkdir(parents=True, exist_ok=True)
    name = f"m39-{args.phase}-{args.size}-{time.strftime('%Y%m%d-%H%M%S')}"
    cmd = [sys.executable, str(ROOT / "tools/sandbox.py"), "kwin", "--name", name,
           "--size", args.size, "--env", "KDE_FULL_SESSION=true", "--setup", "src/platform/kwin/setup.sh",
           "--env", "QT_PLUGIN_PATH=/home/repo/build/workloads/monitor/plugins", "--timeout", "700"]
    if args.headless:
        cmd.append("--headless")
    code = m33.m3.run_sandbox([*cmd, "--", "python3", "/home/repo/experiments/m3.9-results/reproduce_menus.py",
                               "--inside", "--size", args.size, "--phase", args.phase,
                               *(["--headless"] if args.headless else [])])
    run = ROOT / ".sandbox" / name
    for path in list(run.glob("*.png")) + list((run / "shots").glob("*.png")):
        (dest / path.name).write_bytes(path.read_bytes())
    if (run / "reproduce-menus.json").exists():
        (dest / "reproduce-menus.json").write_text((run / "reproduce-menus.json").read_text())
    return code


if __name__ == "__main__":
    sys.exit(main())
