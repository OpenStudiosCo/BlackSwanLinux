#!/usr/bin/env python3
"""Inner nested-session driver for the desktop showcase."""

import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tests/desktop"), str(ROOT / "tools")]
import compositor  # noqa: E402
import m33  # noqa: E402
from m33 import wait_for  # noqa: E402
from m3_hosts import spawn  # noqa: E402

RUN = Path(os.environ["BLACKSWAN_RUN"])
HEIGHT_NAMES = {80: "small", 104: "medium", 136: "large", 168: "spacious"}
COMPOSITIONS = ("compact", "full-width", "floating-islands")
HEIGHTS = (80, 104, 136, 168)
LAYOUTS = ("flat", "stacked", "angled-isometric", "angled-perspective")


def screenshot(name):
    out = RUN / "shots"
    out.mkdir(exist_ok=True)
    target = out / f"{name}.png"
    try:
        result = subprocess.run(["spectacle", "-b", "-n", "-f", "-o", str(target)],
                                capture_output=True, timeout=90)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return target if result.returncode == 0 and target.exists() else None


def cells(s):
    return [w for w in s.control.windows() if w.get("cell") and w["cell"][2] > 0 and not w.get("flyout")]


def stacks(s):
    seen = []
    for window in s.control.windows():
        stack = window.get("stack")
        if stack and stack not in seen:
            seen.append(stack)
    return seen


def output_info():
    try:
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


def git_state():
    try:
        revision = subprocess.check_output(["git", "-C", str(ROOT), "rev-parse", "HEAD"], text=True).strip()
        dirty = subprocess.check_output(["git", "-C", str(ROOT), "status", "--porcelain"], text=True)
        return {"revision": revision, "dirty": bool(dirty.strip())}
    except Exception as error:
        return {"error": str(error)}


def rss_kb(name):
    total = 0
    for entry in Path("/proc").iterdir():
        if not entry.name.isdigit():
            continue
        try:
            comm = (entry / "comm").read_text().strip()
            if name not in comm:
                continue
            for line in (entry / "status").read_text().splitlines():
                if line.startswith("VmRSS:"):
                    total += int(line.split()[1])
        except (OSError, ValueError):
            continue
    return total


def launch_comparison():
    return [
        spawn("kate-a", ["kate", "--startanon", str(ROOT / "src/shell/PresentationShell.qml")], m33.app_env()),
        spawn("kate-b", ["kate", "--startanon", str(ROOT / "README.md")], m33.app_env()),
        spawn("konsole-a", ["konsole", "--separate", "--hide-menubar", "-e", "bash", "--noprofile", "--norc", "-lc",
                            "cd /home/repo && sleep 0.8 && export PS1='repo$ ' && clear && printf 'Black Swan Linux\\n\\n' && ls src docs; exec bash --noprofile --norc"],
              m33.app_env()),
        spawn("konsole-b", ["konsole", "--separate", "--hide-menubar", "-e", "bash", "--noprofile", "--norc", "-lc",
                            "cd /home/repo && sleep 0.8 && export PS1='repo$ ' && clear && printf 'Workspace notes\\n'; exec bash --noprofile --norc"], m33.app_env()),
        spawn("dolphin", ["dolphin", "--new-window", "/home/repo"], m33.app_env()),
        spawn("settings", ["systemsettings"], m33.app_env()),
    ]


def place_windows(size):
    if isinstance(size, (tuple, list)) and len(size) >= 2:
        width, height = int(size[0]), int(size[1])
    else:
        width, height = (int(v) for v in str(size).split("x"))
    usable = max(240, height - 180)
    script = (
        "for (const w of workspace.windowList()) {"
        "  if (!w.normalWindow) continue;"
        "  w.setMaximize(false, false);"
        "  const t = String(w.caption);"
        f"  const W = {width}; const H = {usable};"
        "  if (t.indexOf('PresentationShell') >= 0)"
        "    w.frameGeometry = {x: Math.round(W*0.04), y: 24, width: Math.round(W*0.42), height: Math.round(H*0.58)};"
        "  else if (t.indexOf('README') >= 0)"
        "    w.frameGeometry = {x: Math.round(W*0.10), y: Math.round(H*0.18), width: Math.round(W*0.34), height: Math.round(H*0.50)};"
        "  else if (t.indexOf('Second Konsole') >= 0)"
        "    w.frameGeometry = {x: Math.round(W*0.52), y: Math.round(H*0.22), width: Math.round(W*0.40), height: Math.round(H*0.36)};"
        "  else if (t.indexOf('Konsole') >= 0)"
        "    w.frameGeometry = {x: Math.round(W*0.48), y: 28, width: Math.round(W*0.46), height: Math.round(H*0.40)};"
        "  else if (t.indexOf('Dolphin') >= 0)"
        "    w.frameGeometry = {x: Math.round(W*0.16), y: Math.round(H*0.36), width: Math.round(W*0.48), height: Math.round(H*0.46)};"
        "  else if (t.indexOf('Settings') >= 0 || t.indexOf('System Settings') >= 0)"
        "    w.frameGeometry = {x: Math.round(W*0.40), y: Math.round(H*0.28), width: Math.round(W*0.50), height: Math.round(H*0.50)};"
        "}"
    )
    for _ in range(8):
        time.sleep(0.6)
        try:
            m33.m31.kwin_script(script)
            return
        except Exception as error:
            print(f"placement retry: {error}", flush=True)


def group_stack(s):
    windows = cells(s)
    kate = [w["id"] for w in windows if "kate" in (w.get("app_id") or "").lower() or "Kate" in (w.get("title") or "")]
    konsole = [w["id"] for w in windows if "konsole" in (w.get("app_id") or "").lower() or "Konsole" in (w.get("title") or "")]
    if len(konsole) >= 1 and len(kate) >= 1:
        s.control("organise", "group", f"{konsole[0]},{kate[0]}")
        time.sleep(0.25)
        stacked = next((w for w in s.control.windows() if w.get("stack")), None)
        if stacked and len(konsole) >= 2:
            s.control("organise", "add", f"{konsole[1]},{stacked['stack']}")
            time.sleep(0.25)
        return stacked["stack"] if stacked else ""
    return ""


def apply(s, composition, height, presentation):
    s.control("manager", "close")
    s.control("desktop", "composition", composition)
    s.control("desktop", "height", str(height))
    layout_name = "angled" if presentation.startswith("angled") else presentation
    s.control("desktop", "layout", layout_name)
    if presentation in ("angled", "angled-isometric"):
        s.control("desktop", "angled", "isometric")
    elif presentation == "angled-perspective":
        s.control("desktop", "angled", "perspective")
    wait_for(lambda: (lambda L: L.get("composition") == composition and L.get("taskbar", [0, 0])[1] == height)(s.control("layout")), 5)
    wait_for(lambda: all(s.pres(w["id"]).get("known") for w in cells(s)) if cells(s) else True, 6)
    wait_for(lambda: (s.control("tray") or {}).get("clock") and (s.control("tray").get("clock") or [0, 0, 0])[2] > 40, 4)
    time.sleep(0.35)
    return s.control("layout")


def logical_size(size, scale):
    width, height_px = (int(v) for v in size.split("x"))
    if abs(scale - 1.0) <= 0.01:
        return width, height_px
    return int(round(width / scale)), int(round(height_px / scale))


def verify(s, size, composition, height, presentation, layout, shot, scale=1.0):
    width, height_px = (int(v) for v in size.split("x"))
    logical_w, logical_h = logical_size(size, scale)
    reasons = []
    output = output_info()
    actual = output.get("size") or [0, 0]
    if actual[0] and (abs(actual[0] - width) > 1 or abs(actual[1] - height_px) > 1):
        reasons.append(f"output {actual} != requested {size}")
    reported_scale = float(output.get("scale") or 1)
    if abs(reported_scale - float(scale)) > 0.05:
        reasons.append(f"scale {reported_scale} != requested {scale}")
    desktop = layout.get("desktop") or []
    if desktop and (abs(desktop[0] - logical_w) > 2 or abs(desktop[1] - logical_h) > 2):
        reasons.append(f"logical {desktop} != {[logical_w, logical_h]}")
    if layout.get("composition") != composition:
        reasons.append(f"composition {layout.get('composition')}")
    if layout.get("taskbar", [0, 0])[1] != height:
        reasons.append(f"height {layout.get('taskbar')}")
    desktop = s.control("desktop")
    expected_layout = "angled" if presentation.startswith("angled") else presentation
    if desktop.get("layout") != expected_layout:
        reasons.append(f"presentation {desktop.get('layout')}")
    if expected_layout == "angled":
        wanted = "perspective" if presentation == "angled-perspective" else "isometric"
        if desktop.get("angled_style") != wanted:
            reasons.append(f"angled_style {desktop.get('angled_style')}")
    services = layout.get("services_region") or []
    system = layout.get("system_region") or []
    if not services or services[2] <= 0:
        reasons.append("services hidden")
    if not system or system[2] <= 0:
        reasons.append("system hidden")
    windows = cells(s)
    if windows and not any(w.get("cell") and w["cell"][2] > 8 for w in windows):
        reasons.append("previews missing")
    if composition == "floating-islands":
        tasks = layout.get("tasks_region") or []
        if windows and (not tasks or tasks[2] <= 1):
            reasons.append("tasks island missing")
        if tasks and services and tasks[2] > 1 and services[0] + services[2] > tasks[0] + 1:
            reasons.append("islands overlap")
        if tasks and system and tasks[2] > 1 and tasks[0] + tasks[2] > system[0] + 1:
            reasons.append("islands overlap system")
    if composition == "full-width" and abs((layout.get("taskbar") or [0])[0] - logical_w) > 2:
        reasons.append("full-width surface")
    if composition == "compact" and (layout.get("chrome") or [0, 0, width])[2] > width - 20:
        # Compact chrome may approach the surface but must remain inside it.
        chrome = layout.get("chrome") or [0, 0, 0]
        if chrome[0] < -1 or chrome[0] + chrome[2] > (layout.get("taskbar") or [width])[0] + 2:
            reasons.append("compact chrome overflow")
    if shot is None:
        reasons.append("screenshot missing")
    elif shot.exists():
        try:
            from PIL import Image
            with Image.open(shot) as image:
                if image.size != (width, height_px):
                    reasons.append(f"screenshot {image.size}")
                elif not clock_painted(image, layout, s.control("tray") or {}, scale):
                    reasons.append("clock not painted")
        except Exception as error:
            reasons.append(f"screenshot unreadable: {error}")
    return reasons, output


def clock_painted(image, layout, tray, scale):
    clock = tray.get("clock") or []
    origin = layout.get("origin") or [0, 0]
    logical = layout.get("desktop") or [image.size[0], image.size[1]]
    if len(clock) < 4 or clock[2] <= 8:
        return False
    factor = image.size[0] / max(1, logical[0])
    x = int((origin[0] + clock[0]) * factor)
    y = int((origin[1] + clock[1]) * factor)
    w = max(1, int(clock[2] * factor))
    h = max(1, int(clock[3] * factor))
    crop = image.crop((max(0, x), max(0, y), min(image.size[0], x + w), min(image.size[1], y + h)))
    bright = 0
    pixels = crop.get_flattened_data() if hasattr(crop, "get_flattened_data") else crop.getdata()
    for pixel in pixels:
        if pixel[0] > 170 and pixel[1] > 170 and pixel[2] > 170:
            bright += 1
            if bright >= 24:
                return True
    return False


def capture_one(s, dest, size, composition, height, presentation, scenario="comparison", scale=1.0):
    dest.mkdir(parents=True, exist_ok=True)
    layout = apply(s, composition, height, presentation)
    stem = f"{size}-{composition}-{HEIGHT_NAMES.get(height, height)}-{presentation}"
    if abs(scale - 1.0) > 0.01:
        stem += f"-scale{str(scale).replace('.', '_')}"
    shot = screenshot(stem)
    reasons, output = verify(s, size, composition, height, presentation, layout, shot, scale)
    if reasons:
        time.sleep(0.6)
        layout = s.control("layout") or layout
        shot = screenshot(stem + "-retry") or shot
        reasons, output = verify(s, size, composition, height, presentation, layout, shot, scale)
    target = dest / f"{stem}.png"
    if shot and shot.exists():
        shutil.copy2(shot, target)
        try:
            from PIL import Image
            with Image.open(target) as image:
                record_size = list(image.size)
        except Exception:
            record_size = None
    else:
        record_size = None
    tray = s.control("tray")
    windows = cells(s)
    record = {
        "id": stem,
        "resolution": size,
        "logical": list(layout.get("desktop") or s.size),
        "requested_scale": scale,
        "aspect": "16:10" if size.endswith("1200") else "16:9",
        "scale": output.get("scale", scale),
        "refresh": output.get("refresh"),
        "output": output,
        "composition": composition,
        "height_preset": HEIGHT_NAMES.get(height, str(height)),
        "height": height,
        "presentation": presentation,
        "scenario": scenario,
        "applications": len(windows),
        "stacks": len(stacks(s)),
        "previews": sum(1 for w in windows if (w.get("presentation") or {}).get("mode") != "icon"),
        "layout": layout,
        "work_area": [logical_size(size, scale)[0], max(0, logical_size(size, scale)[1] - height)],
        "reserved_percent": round(100.0 * height / max(1, logical_size(size, scale)[1]), 2),
        "status": "passed" if not reasons else "failed",
        "reasons": reasons,
        "screenshot": str(target.name),
        "screenshot_size": record_size,
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "git": git_state(),
        "shell_rss_kb": rss_kb("blackswan-shell"),
        "kwin_rss_kb": rss_kb("kwin_wayland"),
        "clock": tray.get("clock"),
        "services": s.control("services", "list").get("button"),
    }
    (dest / f"{stem}.json").write_text(json.dumps(record, indent=2) + "\n")
    print(json.dumps({"id": stem, "status": record["status"], "reasons": reasons}), flush=True)
    return record


def populate(s, size, extra=0):
    procs = launch_comparison()
    if extra:
        for i in range(extra):
            procs.append(spawn(f"kate-extra-{i}",
                               ["kate", "--startanon", str(ROOT / "docs/specification.md")], m33.app_env()))
            procs.append(spawn(f"konsole-extra-{i}",
                               ["konsole", "--separate", "--hide-menubar", "-e", "bash", "--noprofile", "--norc", "-lc",
                                f"cd /home/repo && sleep 0.8 && export PS1='repo$ ' && clear && printf 'Power user {i + 1}\\n'; exec bash --noprofile --norc"],
                               m33.app_env()))
    wanted = 6 + extra * 2
    wait_for(lambda: len(cells(s)) >= min(wanted, 6), 28)
    place_windows(size)
    time.sleep(0.8)
    group_stack(s)
    if extra:
        windows = cells(s)
        kates = [w["id"] for w in windows if "kate" in (w.get("app_id") or "").lower()]
        if len(kates) >= 3:
            s.control("organise", "group", f"{kates[1]},{kates[2]}")
            time.sleep(0.25)
    wait_for(lambda: any(w.get("stack") for w in s.control.windows()), 4)
    time.sleep(1.0)
    return procs


def apply_scale(s, size, scale):
    if abs(scale - 1.0) <= 0.01:
        return True, ""
    compositor.set_scale(scale)
    logical_w, logical_h = logical_size(size, scale)
    changed = wait_for(lambda: abs(((s.control("layout") or {}).get("desktop") or [0, 0])[0] - logical_w) <= 2
                       and abs(float((output_info() or {}).get("scale") or 0) - scale) < 0.05, 8, 0.2)
    layout = s.control("layout") or {}
    reported = float((output_info() or {}).get("scale") or 0)
    if not changed:
        return False, f"scale {reported} logical {layout.get('desktop')} did not reach {scale} / {[logical_w, logical_h]}"
    s.size = tuple(int(v) for v in (layout.get("desktop") or [logical_w, logical_h]))
    return True, ""


def capture_interactions(s, size, out):
    records = []

    def grab(name):
        shot = screenshot(f"{size}-{name}")
        path = out / f"{size}-{name}.png"
        if shot:
            shutil.copy2(shot, path)
        record = {
            "id": f"{size}-{name}",
            "status": "passed" if shot else "failed",
            "screenshot": path.name,
            "scenario": "interactions",
            "resolution": size,
            "composition": "floating-islands",
            "height": 104,
            "presentation": "flat",
            "scale": 1,
        }
        (out / f"{size}-{name}.json").write_text(json.dumps(record, indent=2) + "\n")
        records.append(record)

    s.control("manager", "open", "Overview")
    time.sleep(0.5)
    grab("services")
    s.control("manager", "close")
    stacked = next((w for w in cells(s) if w.get("stack")), None)
    if stacked:
        x, y, w, h = stacked["cell"]
        s.control("click", f"{x + w / 2},{y + h / 2}", "left")
        time.sleep(0.4)
        grab("stack")
        s.control("organise", "collapse")
    s.control("tray", "config", "1")
    time.sleep(0.4)
    grab("taskbar-settings")
    s.control("tray", "config", "0")
    s.control("tray", "quick", "1")
    time.sleep(0.4)
    grab("quick-settings")
    s.control("tray", "quick", "0")
    target = next((w for w in cells(s) if not w.get("stack")), cells(s)[0] if cells(s) else None)
    if target:
        s.control("menu", target["id"], "open")
        time.sleep(0.4)
        grab("task-menu")
        s.control("desktop", "menu", "0")
        try:
            s.control("click", "40,40", "left")
        except Exception:
            pass
    s.control("manager", "open", "Overview")
    time.sleep(0.3)
    s.control("manager", "view", "Inspect")
    time.sleep(0.2)
    try:
        s.control("manager", "query", "Kate")
    except Exception:
        pass
    time.sleep(0.4)
    grab("inspect")
    s.control("manager", "close")
    extras = []
    try:
        for i in range(10):
            extras.append(spawn(f"overflow-{i}",
                                ["kate", "--startanon", str(ROOT / "README.md")], m33.app_env()))
        wait_for(lambda: len(cells(s)) >= 10, 20)
        time.sleep(0.6)
        grab("overflow")
    finally:
        for proc in extras:
            if proc.poll() is None:
                proc.terminate()
    return records


def run_matrix(args):
    headless = abs(args.scale - 1.0) > 0.01
    host_args = __import__("argparse").Namespace(size=args.size, debug=False, no_animations=False, demo=False, headless=headless)
    s = m33.Suite(host_args)
    s.start()
    wait_for(lambda: s.control("layout").get("ok"), 12)
    scale_ok, scale_reason = apply_scale(s, args.size, args.scale)
    shots = RUN / "shots"
    shots.mkdir(exist_ok=True)
    records = []
    procs = []
    try:
        if not scale_ok:
            records.append({
                "id": f"{args.size}-scale{str(args.scale).replace('.', '_')}",
                "resolution": args.size,
                "scale": args.scale,
                "status": "blocked",
                "reasons": [scale_reason],
                "screenshot": "",
                "scenario": args.scenario,
            })
            (RUN / "matrix.json").write_text(json.dumps({"size": args.size, "records": records, "output": output_info()}, indent=2) + "\n")
            return 1
        if args.scenario != "minimal":
            logical = s.control("layout").get("desktop") or list(logical_size(args.size, args.scale))
            procs = populate(s, logical, extra=4 if args.scenario == "power" else 0)
        compositions = [args.composition] if args.composition else list(COMPOSITIONS)
        heights = [int(args.height)] if args.height else list(HEIGHTS)
        presentations = [args.presentation] if args.presentation else list(LAYOUTS)
        wanted = set(args.only.split(",")) if args.only else None
        out = RUN / "matrix"
        for composition in compositions:
            for height in heights:
                for presentation in presentations:
                    stem = f"{args.size}-{composition}-{HEIGHT_NAMES[height]}-{presentation}"
                    if wanted and stem not in wanted:
                        continue
                    records.append(capture_one(s, out, args.size, composition, height, presentation, args.scenario, args.scale))
        (RUN / "matrix.json").write_text(json.dumps({"size": args.size, "records": records, "output": output_info()}, indent=2) + "\n")
    finally:
        if not args.leave_running:
            for proc in procs:
                if proc.poll() is None:
                    proc.terminate()
            s.cleanup()
        else:
            print("showcase session left running", flush=True)
            while s.host.proc.poll() is None:
                time.sleep(2)
    return 0 if records and all(r.get("status") == "passed" for r in records) else 1


def run_showcase(args):
    headless = abs(args.scale - 1.0) > 0.01
    host_args = __import__("argparse").Namespace(size=args.size, debug=False, no_animations=False, demo=False, headless=headless)
    s = m33.Suite(host_args)
    s.start()
    wait_for(lambda: s.control("layout").get("ok"), 12)
    scale_ok, scale_reason = apply_scale(s, args.size, args.scale)
    out = RUN / "scenarios"
    out.mkdir(exist_ok=True)
    records = []
    procs = []
    try:
        if not scale_ok:
            records.append({
                "id": f"{args.size}-showcase-scale",
                "resolution": args.size,
                "scale": args.scale,
                "status": "blocked",
                "reasons": [scale_reason],
                "screenshot": "",
                "scenario": args.scenario,
            })
        elif args.scenario == "minimal":
            apply(s, "floating-islands", 104, "flat")
            shot = screenshot(f"{args.size}-minimal")
            if shot:
                shutil.copy2(shot, out / f"{args.size}-minimal.png")
            record = {"id": f"{args.size}-minimal", "status": "passed" if shot else "failed",
                            "screenshot": f"{args.size}-minimal.png", "scenario": "minimal", "resolution": args.size,
                            "composition": "floating-islands", "height": 104, "presentation": "flat",
                            "scale": (output_info() or {}).get("scale", 1),
                            "logical": (s.control("layout") or {}).get("desktop")}
            (out / f"{args.size}-minimal.json").write_text(json.dumps(record, indent=2) + "\n")
            records.append(record)
        else:
            logical = s.control("layout").get("desktop") or list(logical_size(args.size, args.scale))
            procs = populate(s, logical, extra=4 if args.scenario == "power" else 0)
            composition = args.composition or "floating-islands"
            height = int(args.height or 104)
            presentation = args.presentation or "flat"
            records.append(capture_one(s, out, args.size, composition, height, presentation, args.scenario, args.scale))
            if args.scenario == "interactions":
                records.extend(capture_interactions(s, args.size, out))
        if args.leave_running:
            s.control("manager", "close")
            s.control("tray", "config", "0")
            s.control("tray", "quick", "0")
            s.control("organise", "collapse")
            print("showcase session left running", flush=True)
            while s.host.proc.poll() is None:
                time.sleep(2)
        (RUN / "showcase.json").write_text(json.dumps({"size": args.size, "records": records}, indent=2) + "\n")
    finally:
        if not args.leave_running:
            for proc in procs:
                if proc.poll() is None:
                    proc.terminate()
            s.cleanup()
    failed = [r for r in records if r.get("status") not in ("passed",)]
    return 1 if failed or not records else 0


def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--inside", action="store_true")
    parser.add_argument("--mode", default="matrix")
    parser.add_argument("--size", default="1280x720")
    parser.add_argument("--composition", default="")
    parser.add_argument("--height", default="")
    parser.add_argument("--presentation", default="")
    parser.add_argument("--scale", type=float, default=1.0)
    parser.add_argument("--scenario", default="comparison")
    parser.add_argument("--only", default="")
    parser.add_argument("--resume-dir", default="")
    parser.add_argument("--failed", action="store_true")
    parser.add_argument("--leave-running", action="store_true")
    args = parser.parse_args()
    if args.mode == "showcase":
        return run_showcase(args)
    return run_matrix(args)


if __name__ == "__main__":
    sys.exit(main())
