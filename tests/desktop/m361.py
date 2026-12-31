#!/usr/bin/env python3
"""M3.6.1 appearance, resource and capture checks.

  m361.py apps [--size 1280x720]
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
sys.path[:0] = [str(ROOT / "tests/desktop"), str(ROOT / "tools")]
import m33  # noqa: E402
from m33 import place, screenshot, wait_for  # noqa: E402
from m3_hosts import spawn  # noqa: E402

HERE = "tests/desktop"


def shot(dest, name):
    path = screenshot(name)
    if not path:
        return None
    dest.mkdir(parents=True, exist_ok=True)
    target = dest / f"{name}.png"
    shutil.copy2(path, target)
    return str(target)


def launch_named(s, name, command):
    before = {w["id"] for w in s.control.windows()}
    proc = spawn(name, command, m33.app_env())
    s.apps.procs[name] = proc

    def found():
        new = [w for w in s.control.windows() if w["id"] not in before]
        mine = [w for w in new if w.get("pid") == proc.pid]
        return (mine or new or [None])[0]

    window = wait_for(found, 20, 0.1)
    if not window:
        raise RuntimeError(f"{name} opened no window")
    return window


def fc_match(pattern):
    out = subprocess.run(["fc-match", "-f", "%{family}\n", pattern], capture_output=True, text=True)
    return out.stdout.strip()


def kde_read(group, key):
    return subprocess.check_output(["kreadconfig6", "--file", "kdeglobals", "--group", group, "--key", key],
                                   text=True).strip()


def switch(s, ident):
    wait_for(lambda: not s.control("theme", "list")["theme"]["applying"], 8)
    s.control("theme", "scheme", ident)
    return wait_for(lambda: (lambda t: t if t["scheme"] == ident and not t["applying"] else None)(
        s.control("theme", "list")["theme"]), 8)


def apps(s, dest):
    W, H = s.size
    usable = H - 136
    result = {
        "fonts": {
            "sans": fc_match("sans-serif"),
            "mono": fc_match("monospace"),
            "dm_sans": fc_match("DM Sans"),
            "dm_mono": fc_match("DM Mono"),
            "bodoni": fc_match("Bodoni Moda"),
            "kde_font": kde_read("General", "font"),
            "kde_fixed": kde_read("General", "fixed"),
        },
        "appearance": {
            "scheme": kde_read("General", "ColorScheme"),
            "widget_style": kde_read("KDE", "widgetStyle"),
            "icons": kde_read("Icons", "Theme"),
            "decoration": subprocess.check_output(
                ["kreadconfig6", "--file", "kwinrc", "--group", "org.kde.kdecoration2", "--key", "library"],
                text=True).strip(),
        },
        "shots": [],
        "windows": {},
    }
    kate = launch_named(s, "kate", ["kate", "--startanon", str(ROOT / "src/shell/PresentationShell.qml")])
    konsole = launch_named(s, "konsole",
                           ["konsole", "--separate", "-e", "bash", "-lc",
                            "cd /home/repo && printf 'Black Swan Linux\\n' && ls src | head; exec bash"])
    dolphin = launch_named(s, "dolphin", ["dolphin", "--new-window", "/home/repo"])
    settings = launch_named(s, "systemsettings", ["systemsettings"])
    kcalc = launch_named(s, "kcalc", ["kcalc"])
    place(kate["id"], 24, 20, 620, 400)
    place(konsole["id"], 660, 20, 580, 280)
    place(dolphin["id"], 40, 200, 560, 320)
    place(settings["id"], 520, 150, min(700, W - 540), min(400, usable - 170))
    place(kcalc["id"], 980 if W > 1200 else 700, 40, 260, 320)
    time.sleep(1.2)
    result["windows"] = {name: {"title": win.get("title"), "id": win.get("id")}
                         for name, win in (("kate", kate), ("konsole", konsole), ("dolphin", dolphin),
                                           ("systemsettings", settings), ("kcalc", kcalc))}
    result["shots"].append(shot(dest, "native-dark"))

    s.control("activate", kate["id"])
    time.sleep(0.3)
    kx, ky, kw, kh = next(w["geometry"] for w in s.control.windows() if w["id"] == kate["id"])
    s.control("click", f"{kx + 22},{ky + 48}", "left")
    time.sleep(0.4)
    result["shots"].append(shot(dest, "kate-menu-dark"))
    s.control("key", "escape")
    time.sleep(0.2)

    s.control("click", f"{kx + 180},{ky + 160}", "right")
    time.sleep(0.4)
    result["shots"].append(shot(dest, "kate-context-dark"))
    s.control("key", "escape")
    time.sleep(0.2)

    s.control("click", f"{kx + 78},{ky + 78}", "left")
    time.sleep(0.8)
    result["shots"].append(shot(dest, "kate-open-dialog-dark"))
    s.control("key", "escape")
    time.sleep(0.2)

    if switch(s, "BlackSwanLight"):
        time.sleep(0.6)
        result["shots"].append(shot(dest, "native-light"))
    if switch(s, "BreezeDark"):
        time.sleep(0.6)
        result["shots"].append(shot(dest, "native-breeze-dark"))
    if switch(s, "BreezeLight"):
        time.sleep(0.6)
        result["shots"].append(shot(dest, "native-breeze-light"))
    if switch(s, "BlackSwanDark"):
        time.sleep(0.4)
    subprocess.check_call(["plasma-apply-colorscheme", "--accent-color", "#3d7eff", "BlackSwanDark"],
                          stdout=subprocess.DEVNULL)
    wait_for(lambda: s.control("theme", "list")["theme"]["colors"]["focus"] == [61, 126, 255], 8)
    time.sleep(0.5)
    result["shots"].append(shot(dest, "native-custom-accent"))
    result["theme_after_accent"] = s.control("theme", "list")["theme"]
    return result


def inner(args):
    dest = Path(os.environ["BLACKSWAN_RUN"]) / "m361-apps"
    dest.mkdir(parents=True, exist_ok=True)
    s = m33.Suite(args)
    result = {"mode": args.mode, "size": args.size}
    try:
        s.start()
        result.update(apps(s, dest))
    except Exception as error:
        import traceback
        traceback.print_exc()
        result["error"] = f"{type(error).__name__}: {error}"
    finally:
        (Path(os.environ["BLACKSWAN_RUN"]) / "m361.json").write_text(json.dumps(result, indent=2) + "\n")
        s.cleanup()
    return 1 if result.get("error") else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("mode", choices=["apps"])
    parser.add_argument("--size", default="1280x720")
    parser.add_argument("--headless", action="store_true")
    parser.add_argument("--results", type=Path)
    parser.add_argument("--no-build", action="store_true")
    parser.add_argument("--inside", action="store_true", help=argparse.SUPPRESS)
    argv = sys.argv[1:]
    args = parser.parse_args(argv)
    args.debug = args.no_animations = args.demo = False
    if args.inside:
        return inner(args)
    if not args.no_build:
        m33.build(args)
    name = f"m361-{args.mode}-{args.size}-{time.strftime('%Y%m%d-%H%M%S')}"
    cmd = [sys.executable, str(ROOT / "tools/sandbox.py"), "kwin", "--name", name,
           "--size", args.size, "--env", "KDE_FULL_SESSION=true", "--setup", "src/platform/kwin/setup.sh",
           "--env", "QT_PLUGIN_PATH=/home/repo/build/workloads/monitor/plugins", "--timeout", "900"]
    if args.headless:
        cmd.append("--headless")
    cmd += ["--", "python3", f"/home/repo/{HERE}/m361.py", "--inside", *argv]
    code = m33.m3.run_sandbox(cmd)
    run = ROOT / ".sandbox" / name
    produced = run / "m361.json"
    if args.results and produced.exists():
        args.results.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(produced, args.results)
        shots = run / "m361-apps"
        if shots.exists():
            dest = args.results.parent / f"{args.results.stem}-shots"
            if dest.exists():
                shutil.rmtree(dest)
            shutil.copytree(shots, dest)
    return code


if __name__ == "__main__":
    sys.exit(main())
