#!/usr/bin/env python3
"""Capture M3.9.6.2 mounting and bezel probes at 1920x1080."""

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
from m3_hosts import spawn  # noqa: E402

HERE = "tests/desktop"


def faces_of(s):
    cells = m3961.taskbar_cells(s)
    faces = []
    for window in cells:
        polygon = window.get("face_polygon") or []
        if len(polygon) < 3:
            continue
        ys = [p[1] for p in polygon]
        xs = [p[0] for p in polygon]
        faces.append({
            "title": window.get("title"),
            "top": min(ys),
            "bottom": max(ys),
            "left": min(xs),
            "right": max(xs),
            "title_visible": window.get("title_visible"),
            "title_rect": window.get("title_rect"),
            "cell": window.get("cell"),
        })
    return faces


def inner(args):
    s = m33.Suite(args)
    result = {"size": args.size, "shots": [], "geometry": {}, "layout": {}}
    apps = None
    try:
        s.start()
        c = s.control
        c("pointer", 0)
        docs = Path(os.environ["HOME"]) / "probe"
        docs.mkdir(exist_ok=True)
        (docs / "README.md").write_text("Black Swan Linux probe notes.\n")
        (docs / "CONVENTIONS.md").write_text("Function informs form.\n")
        apps = [
            spawn("kate-readme", ["kate", "--startanon", str(docs / "README.md")], m33.app_env()),
            spawn("kate-conventions", ["kate", "--startanon", str(docs / "CONVENTIONS.md")], m33.app_env()),
            spawn("kate-shell", ["kate", "--startanon", "/home/repo/src/shell/PresentationShell.qml"], m33.app_env()),
            spawn("dolphin-repo", ["dolphin", "/home/repo"], m33.app_env()),
        ]
        wait_for(lambda: any("dolphin" in (w.get("app_id") or "").lower() for w in s.control.windows()), 12)
        time.sleep(1.0)
        apps.extend([
            spawn("dolphin-docs", ["dolphin", "--new-window", "/home/repo/docs"], m33.app_env()),
            spawn("konsole-a", ["konsole", "--separate", "--hide-menubar", "-e", "bash", "-lc",
                                "cd /home/repo && printf 'paul@nested\\n'; exec bash"], m33.app_env()),
            spawn("settings", ["systemsettings"], m33.app_env()),
        ])
        wait_for(lambda: len(m3961.taskbar_cells(s)) >= 6, 20)
        c("wallpaper", "image", "DSC_0080.JPG")
        m3961.apply_desktop(c, composition="floating-islands", height="136", layout="angled",
                            angled="isometric", sizing="manual", titles="1", appearance="dark",
                            effects="subtle", visibility="always")
        for edge in ("top", "bottom", "left", "right"):
            m3961.apply_desktop(c, edge=edge)
            time.sleep(0.55)
            name = f"probe-{edge}"
            result["shots"].append({"name": name, "ok": bool(m33.screenshot(name))})
            faces = faces_of(s)
            result["geometry"][edge] = {
                "origin": m3961.layout(s).get("origin"),
                "chrome": m3961.layout(s).get("chrome"),
                "faces": faces,
                "top_span": (max(f["top"] for f in faces) - min(f["top"] for f in faces)) if faces else None,
                "bottom_span": (max(f["bottom"] for f in faces) - min(f["bottom"] for f in faces)) if faces else None,
                "left_span": (max(f["left"] for f in faces) - min(f["left"] for f in faces)) if faces else None,
                "right_span": (max(f["right"] for f in faces) - min(f["right"] for f in faces)) if faces else None,
            }
        m3961.apply_desktop(c, edge="top", blade_titles="always")
        time.sleep(0.4)
        result["shots"].append({"name": "probe-top-titles", "ok": bool(m33.screenshot("probe-top-titles"))})
        result["layout"] = m3961.layout(s)
        result["desktop"] = c("desktop")
    except Exception as error:
        import traceback
        traceback.print_exc()
        result["error"] = f"{type(error).__name__}: {error}"
    finally:
        if apps:
            m3961.stop_apps(apps)
        (Path(os.environ["BLACKSWAN_RUN"]) / "m3962-probe.json").write_text(json.dumps(result, indent=2) + "\n")
        s.cleanup()
    print(json.dumps({"shots": result.get("shots"), "geometry": {
        edge: {k: v for k, v in data.items() if k != "faces"}
        for edge, data in (result.get("geometry") or {}).items()
    }, "error": result.get("error")}))
    return 1 if result.get("error") else 0


def session(args):
    name = f"m3962-probe-{args.size}-{time.strftime('%Y%m%d-%H%M%S')}"
    cmd = [sys.executable, str(ROOT / "tools/sandbox.py"), "kwin", "--name", name,
           "--size", args.size, "--env", "KDE_FULL_SESSION=true", "--setup", "src/platform/kwin/setup.sh",
           "--env", "QT_PLUGIN_PATH=/home/repo/build/workloads/monitor/plugins", "--timeout", "180",
           "--", "python3", f"/home/repo/{HERE}/m3962_probe.py", "--inside", "--size", args.size]
    code = m33.m3.run_sandbox(cmd)
    return code, ROOT / ".sandbox" / name


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--size", default="1920x1080")
    parser.add_argument("--inside", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    args.mode = "probe"
    args.headless = False
    args.debug = args.no_animations = args.demo = False
    if args.inside:
        return inner(args)
    dest = args.out if args.out else ROOT / "experiments/m3.9.6.2-results/probe"
    dest.mkdir(parents=True, exist_ok=True)
    code, run = session(args)
    shots = run / "shots"
    if shots.exists():
        for path in shots.glob("*.png"):
            shutil.copy2(path, dest / path.name)
    produced = run / "m3962-probe.json"
    if produced.exists():
        shutil.copy2(produced, dest / "probe.json")
        log = run / "shell.log"
        if log.exists():
            shutil.copy2(log, dest / "shell.log")
    return code


if __name__ == "__main__":
    sys.exit(main())
