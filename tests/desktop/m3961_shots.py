#!/usr/bin/env python3
"""Capture genuine nested M3.9.6.1 title and presentation screenshots.

  m3961_shots.py --size 1920x1080
"""

import argparse
import json
import os
import shutil
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tests/desktop")]
import m33  # noqa: E402
import m3961  # noqa: E402
from m33 import wait_for  # noqa: E402

HERE = "tests/desktop"


def inner(args):
    s = m33.Suite(args)
    result = {"size": args.size, "shots": []}
    apps = None
    try:
        s.start()
        c = s.control
        c("pointer", 1)
        apps = []
        docs = Path(os.environ["HOME"]) / "shots"
        docs.mkdir(exist_ok=True)
        (docs / "README.md").write_text("Black Swan Linux screenshot notes.\n")
        (docs / "CONVENTIONS.md").write_text("Function informs form.\n")
        (docs / "PresentationShell.qml").write_text("// screenshot source\n")
        from m3_hosts import spawn
        apps = [
            spawn("kate-readme", ["kate", "--startanon", str(docs / "README.md")], m33.app_env()),
            spawn("kate-conventions", ["kate", "--startanon", str(docs / "CONVENTIONS.md")], m33.app_env()),
            spawn("kate-shell", ["kate", "--startanon", "/home/repo/src/shell/PresentationShell.qml"], m33.app_env()),
            spawn("dolphin-repo", ["dolphin", "/home/repo"], m33.app_env()),
        ]
        wait_for(lambda: any("dolphin" in (w.get("app_id") or "").lower()
                             and "failed to create" not in (w.get("title") or "").lower()
                             for w in s.control.windows()), 12)
        time.sleep(1.6)
        apps.append(spawn("dolphin-docs", ["dolphin", "--new-window", "/home/repo/docs"], m33.app_env()))
        apps.extend([
            spawn("konsole-a", ["konsole", "--separate", "--hide-menubar", "-e", "bash", "-lc",
                                "cd /home/repo && printf 'paul@nested\\n'; exec bash"], m33.app_env()),
            spawn("settings", ["systemsettings"], m33.app_env()),
        ])
        wait_for(lambda: len(m3961.taskbar_cells(s)) >= 6, 20)
        wait_for(lambda: sum(1 for w in s.control.windows()
                             if "dolphin" in (w.get("app_id") or "").lower()
                             and "failed to create" not in (w.get("title") or "").lower()) >= 2, 12)
        for window in list(s.control.windows()):
            if "failed to create" in (window.get("title") or "").lower():
                c("close", window["id"])
        time.sleep(0.3)
        c("wallpaper", "image", "DSC_0080.JPG")
        m3961.apply_desktop(c, composition="floating-islands", height="136", layout="angled",
                            angled="isometric", edge="bottom", sizing="manual", titles="1",
                            appearance="dark", effects="subtle")
        time.sleep(0.5)
        shots = [
            ("dark-titles", dict(appearance="dark", effects="subtle", layout="angled", angled="isometric", edge="bottom")),
            ("light-titles", dict(appearance="light", effects="subtle")),
            ("neon-titles", dict(appearance="neon", effects="cinematic", glow="0.85", reactive="1")),
            ("isometric-titles", dict(appearance="dark", effects="subtle", layout="angled", angled="isometric")),
        ]
        for name, desktop in shots:
            m3961.apply_desktop(c, **desktop)
            time.sleep(0.45)
            path = m33.screenshot(name)
            result["shots"].append({"name": name, "ok": bool(path)})

        m3961.apply_desktop(c, appearance="dark", edge="left", composition="floating-islands",
                            layout="angled", angled="isometric", titles="1")
        time.sleep(0.5)
        result["shots"].append({"name": "vertical-titles", "ok": bool(m33.screenshot("vertical-titles"))})

        m3961.apply_desktop(c, edge="bottom")
        time.sleep(0.4)
        kates = [w for w in s.control.windows() if "kate" in (w.get("app_id") or "").lower()]
        named = [w for w in kates if any(name in (w.get("title") or "") for name in ("README.md", "CONVENTIONS.md"))]
        pair = named if len(named) >= 2 else kates
        if len(pair) >= 2:
            c("organise", "group", f"{pair[1]['id']},{pair[0]['id']}")
            wait_for(lambda: any((w.get("stack_count") or 0) >= 2 for w in m3961.taskbar_cells(s)), 6)
            stacked = next((w for w in m3961.taskbar_cells(s) if (w.get("stack_count") or 0) >= 2), None)
            if stacked and stacked.get("stack"):
                c("organise", "expand", stacked["stack"])
                wait_for(lambda: bool(m3961.layout(s).get("expanded_stack")), 3)
        result["shots"].append({"name": "expanded-stack-titles", "ok": bool(m33.screenshot("expanded-stack-titles"))})
        c("collapse")
        wait_for(lambda: not m3961.layout(s).get("expanded_stack"), 3)
        m3961.restore_tasks(s)

        result["shots"].append({"name": "same-application-titles", "ok": bool(m33.screenshot("same-application-titles"))})
        m3961.apply_desktop(c, titles="0")
        time.sleep(0.4)
        result["shots"].append({"name": "titles-disabled", "ok": bool(m33.screenshot("titles-disabled"))})
        m3961.apply_desktop(c, titles="1", appearance="dark", layout="angled", angled="isometric",
                            composition="floating-islands", height="136", edge="bottom", effects="subtle")
        time.sleep(0.45)
        result["shots"].append({"name": "signature-titles", "ok": bool(m33.screenshot("signature-titles"))})
        m3961.apply_desktop(c, appearance="light")
        time.sleep(0.4)
        result["shots"].append({"name": "appearance-light", "ok": bool(m33.screenshot("appearance-light"))})
        m3961.apply_desktop(c, appearance="neon", effects="cinematic")
        time.sleep(0.4)
        result["shots"].append({"name": "appearance-neon", "ok": bool(m33.screenshot("appearance-neon"))})
        for edge in ("top", "left", "right"):
            m3961.apply_desktop(c, appearance="dark", effects="subtle", edge=edge)
            time.sleep(0.45)
            result["shots"].append({"name": f"placement-{edge}", "ok": bool(m33.screenshot(f"placement-{edge}"))})
    except Exception as error:
        import traceback
        traceback.print_exc()
        result["error"] = f"{type(error).__name__}: {error}"
    finally:
        if apps:
            m3961.stop_apps(apps)
        (Path(os.environ["BLACKSWAN_RUN"]) / "m3961-shots.json").write_text(json.dumps(result, indent=2) + "\n")
        s.cleanup()
    print(json.dumps({"shots": result.get("shots"), "error": result.get("error")}))
    return 1 if result.get("error") or not all(item.get("ok") for item in result.get("shots") or []) else 0


def session(args):
    name = f"m3961-shots-{args.size}-{time.strftime('%Y%m%d-%H%M%S')}"
    cmd = [sys.executable, str(ROOT / "tools/sandbox.py"), "kwin", "--name", name,
           "--size", args.size, "--env", "KDE_FULL_SESSION=true", "--setup", "src/platform/kwin/setup.sh",
           "--env", "QT_PLUGIN_PATH=/home/repo/build/workloads/monitor/plugins", "--timeout", "600",
           "--", "python3", f"/home/repo/{HERE}/m3961_shots.py", "--inside", "--size", args.size]
    code = m33.m3.run_sandbox(cmd)
    return code, ROOT / ".sandbox" / name


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--size", default="1920x1080")
    parser.add_argument("--inside", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    args.mode = "shots"
    args.headless = False
    args.debug = args.no_animations = args.demo = False
    if args.inside:
        return inner(args)
    dest = args.out if args.out else ROOT / "experiments/m3.9.6.1-results/screenshots"
    dest.mkdir(parents=True, exist_ok=True)
    code, run = session(args)
    shots = run / "shots"
    if shots.exists():
        for path in shots.glob("*.png"):
            shutil.copy2(path, dest / path.name)
    produced = run / "m3961-shots.json"
    if produced.exists():
        shutil.copy2(produced, dest / "shots.json")
    return code


if __name__ == "__main__":
    sys.exit(main())
