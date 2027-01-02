#!/usr/bin/env python3
"""Capture the M3.9.6.1 Top and Bottom Isometric baseline before M3.9.6.2.

  m3962_baseline.py --size 1920x1080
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
from m3_hosts import spawn  # noqa: E402

HERE = "tests/desktop"


def inner(args):
    s = m33.Suite(args)
    result = {"size": args.size, "shots": [], "geometry": {}}
    apps = None
    try:
        s.start()
        c = s.control
        c("pointer", 1)
        docs = Path(os.environ["HOME"]) / "baseline"
        docs.mkdir(exist_ok=True)
        (docs / "README.md").write_text("Black Swan Linux baseline notes.\n")
        (docs / "CONVENTIONS.md").write_text("Function informs form.\n")
        apps = [
            spawn("kate-readme", ["kate", "--startanon", str(docs / "README.md")], m33.app_env()),
            spawn("kate-conventions", ["kate", "--startanon", str(docs / "CONVENTIONS.md")], m33.app_env()),
            spawn("kate-shell", ["kate", "--startanon", "/home/repo/src/shell/PresentationShell.qml"], m33.app_env()),
            spawn("dolphin-repo", ["dolphin", "/home/repo"], m33.app_env()),
        ]
        wait_for(lambda: any("dolphin" in (w.get("app_id") or "").lower() for w in s.control.windows()), 12)
        time.sleep(1.2)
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
                            effects="subtle")
        for edge in ("top", "bottom", "left", "right"):
            m3961.apply_desktop(c, edge=edge)
            time.sleep(0.5)
            name = f"baseline-{edge}"
            result["shots"].append({"name": name, "ok": bool(m33.screenshot(name))})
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
                    "cell": window.get("cell"),
                })
            result["geometry"][edge] = {
                "origin": m3961.layout(s).get("origin"),
                "chrome": m3961.layout(s).get("chrome"),
                "faces": faces,
                "top_span": (max(f["top"] for f in faces) - min(f["top"] for f in faces)) if faces else None,
                "bottom_span": (max(f["bottom"] for f in faces) - min(f["bottom"] for f in faces)) if faces else None,
            }
    except Exception as error:
        import traceback
        traceback.print_exc()
        result["error"] = f"{type(error).__name__}: {error}"
    finally:
        if apps:
            m3961.stop_apps(apps)
        (Path(os.environ["BLACKSWAN_RUN"]) / "m3962-baseline.json").write_text(json.dumps(result, indent=2) + "\n")
        s.cleanup()
    print(json.dumps({"shots": result.get("shots"), "geometry": result.get("geometry"), "error": result.get("error")}))
    return 1 if result.get("error") else 0


def session(args):
    name = f"m3962-baseline-{args.size}-{time.strftime('%Y%m%d-%H%M%S')}"
    cmd = [sys.executable, str(ROOT / "tools/sandbox.py"), "kwin", "--name", name,
           "--size", args.size, "--env", "KDE_FULL_SESSION=true", "--setup", "src/platform/kwin/setup.sh",
           "--env", "QT_PLUGIN_PATH=/home/repo/build/workloads/monitor/plugins", "--timeout", "180",
           "--", "python3", f"/home/repo/{HERE}/m3962_baseline.py", "--inside", "--size", args.size]
    code = m33.m3.run_sandbox(cmd)
    return code, ROOT / ".sandbox" / name


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--size", default="1920x1080")
    parser.add_argument("--inside", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    args.mode = "baseline"
    args.headless = False
    args.debug = args.no_animations = args.demo = False
    if args.inside:
        return inner(args)
    dest = args.out if args.out else ROOT / "experiments/m3.9.6.2-results/baseline"
    dest.mkdir(parents=True, exist_ok=True)
    code, run = session(args)
    shots = run / "shots"
    if shots.exists():
        for path in shots.glob("*.png"):
            shutil.copy2(path, dest / path.name)
    produced = run / "m3962-baseline.json"
    if produced.exists():
        shutil.copy2(produced, dest / "baseline.json")
    return code


if __name__ == "__main__":
    sys.exit(main())
