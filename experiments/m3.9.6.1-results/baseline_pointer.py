#!/usr/bin/env python3
"""Record M3.9.6.1 Isometric pointer baseline before any production correction.

The existing nested suites disable pointer hover and inject clicks into the
taskbar window. This probe keeps hover enabled and delivers compositor-level
EIS clicks so missed events, slow activation and incorrect targets can be
distinguished.
"""

import argparse
import json
import math
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tests/desktop"), str(ROOT / "tools"), str(ROOT / "benchmarks/scripts")]
import m33  # noqa: E402
from m33 import wait_for  # noqa: E402
from m3_hosts import spawn  # noqa: E402
from nested_eis import NestedEis  # noqa: E402
import m3  # noqa: E402

HERE = "experiments/m3.9.6.1-results"


def taskbar_cells(s):
    return [w for w in s.control.windows() if w.get("cell") and w["cell"][2] > 0 and not w.get("flyout")]


def active_id(s):
    current = [w["id"] for w in s.control.windows() if w.get("active")]
    return current[0] if current else ""


def screen_point(layout, cell, local_x, local_y):
    origin = layout.get("origin") or [0, 0]
    x, y, _, _ = cell
    return origin[0] + x + local_x, origin[1] + y + local_y


def contains(polygon, x, y):
    inside = False
    count = len(polygon)
    if count < 3:
        return False
    j = count - 1
    for i in range(count):
        xi, yi = polygon[i]
        xj, yj = polygon[j]
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / ((yj - yi) or 1e-9) + xi):
            inside = not inside
        j = i
    return inside


def face_polygon(width, height, face_deg=30, thickness=3.5):
    face = math.radians(face_deg)
    cosine, sine = math.cos(face), math.sin(face)
    origin_y = thickness * sine
    face_x = [0, width * cosine, width * cosine, 0]
    face_y = [origin_y, origin_y + width * sine, origin_y + width * sine + height, origin_y + height]
    back_x = [value + thickness * cosine for value in face_x]
    back_y = [value - thickness * sine for value in face_y]
    min_x = min(face_x + back_x)
    min_y = min(face_y + back_y)
    return [(face_x[i] - min_x, face_y[i] - min_y) for i in range(4)]


def centroid(polygon):
    return sum(p[0] for p in polygon) / len(polygon), sum(p[1] for p in polygon) / len(polygon)


def move(eis, x, y):
    if not eis.absolute:
        raise RuntimeError("nested KWin did not offer an absolute EIS pointer")
    eis.pump(0.02)
    eis.ei.ei_device_pointer_motion_absolute(eis.absolute, float(x), float(y))
    eis._frame(eis.absolute)


def click_eis(eis, x, y, settle=0.05):
    move(eis, x, y)
    time.sleep(settle)
    button = eis.pointer or eis.absolute
    eis.ei.ei_device_button_button(button, eis.BTN_LEFT, True)
    eis._frame(button)
    eis.ei.ei_device_button_button(button, eis.BTN_LEFT, False)
    eis._frame(button)


def activate_away(s, keep):
    others = [w for w in taskbar_cells(s) if w["id"] != keep]
    if others:
        s.control("activate", others[0]["id"])
        time.sleep(0.25)


def record_click(s, eis, layout, window, label, local_x, local_y, settle, hover_first=None):
    cell = window["cell"]
    sx, sy = screen_point(layout, cell, local_x, local_y)
    activate_away(s, window["id"])
    before = active_id(s)
    started = time.monotonic()
    if hover_first:
        hx, hy = screen_point(layout, cell, hover_first[0], hover_first[1])
        move(eis, hx, hy)
        time.sleep(0.22)
    click_eis(eis, sx, sy, settle=settle)
    wait_for(lambda: active_id(s) == window["id"], 1.2)
    elapsed = round((time.monotonic() - started) * 1000)
    actual = active_id(s)
    outcome = "activated" if actual == window["id"] else ("unchanged" if actual == before else "other")
    result = {
        "label": label,
        "intended": window["id"],
        "title": window.get("title"),
        "before": before,
        "actual": actual,
        "pointer": [round(sx, 1), round(sy, 1)],
        "local": [round(local_x, 1), round(local_y, 1)],
        "cell": [round(v, 1) for v in cell],
        "settle_ms": int(settle * 1000),
        "elapsed_ms": elapsed,
        "outcome": outcome,
        "missed": actual != window["id"],
        "layout": layout.get("layout"),
        "angled": layout.get("angled_style"),
        "edge": layout.get("edge"),
    }
    print(json.dumps(result), flush=True)
    return result


def investigate(s):
    c = s.control
    W, H = s.size
    c("desktop", "composition", "floating-islands")
    c("desktop", "height", "136")
    c("desktop", "layout", "angled")
    c("desktop", "angled", "isometric")
    c("desktop", "edge", "bottom")
    c("desktop", "sizing", "manual")
    c("desktop", "appearance", "dark")
    c("desktop", "effects", "subtle")
    time.sleep(0.45)
    # Existing suites disable pointer hover. Restore it for this probe.
    c("pointer", 1)
    apps = [
        spawn("kate-a", ["kate", "--startanon", str(ROOT / "src/shell/PresentationShell.qml")], m33.app_env()),
        spawn("kate-b", ["kate", "--startanon", str(ROOT / "README.md")], m33.app_env()),
        spawn("konsole-a", ["konsole", "--separate", "--hide-menubar", "-e", "bash", "-lc",
                            "cd /home/repo && printf 'baseline\\n'; exec bash"], m33.app_env()),
        spawn("dolphin", ["dolphin", "--new-window", "/home/repo"], m33.app_env()),
    ]
    wait_for(lambda: len(taskbar_cells(s)) >= 3, 18)
    time.sleep(0.8)
    layout = c("layout")
    cells = taskbar_cells(s)
    chrome = layout.get("chrome") or [0, 0, 0, 0]
    origin = layout.get("origin") or [0, 0]
    geometry = []
    for window in cells:
        x, y, w, h = window["cell"]
        face_w = max(28, w / math.cos(math.radians(30)))
        face_h = max(24, h - face_w * math.sin(math.radians(30)))
        polygon = [(x + px, y + py) for px, py in face_polygon(face_w, face_h)]
        cx, cy = centroid(polygon)
        geometry.append({
            "id": window["id"],
            "title": window.get("title"),
            "cell": window["cell"],
            "face_polygon_window": [[round(px, 1), round(py, 1)] for px, py in polygon],
            "centroid_window": [round(cx, 1), round(cy, 1)],
            "overhang_above_chrome": round(chrome[1] - y, 1),
            "cell_top_in_chrome": y >= chrome[1] - 1,
            "centroid_in_chrome": (origin[1] * 0 + cy) >= chrome[1],
        })
    m33.screenshot("baseline-isometric")
    eis = NestedEis()
    results = []
    try:
        target = cells[min(1, len(cells) - 1)]
        x, y, w, h = target["cell"]
        record = geometry[min(1, len(geometry) - 1)]
        cx = record["centroid_window"][0] - x
        cy = record["centroid_window"][1] - y
        results.append(record_click(s, eis, layout, target, "resting_centroid", cx, cy, 0.08))
        results.append(record_click(s, eis, layout, target, "visible_top_strip", cx, 8, 0.08))
        results.append(record_click(s, eis, layout, target, "immediate_enter", cx, cy, 0.01))
        hover = (cx, cy)
        results.append(record_click(s, eis, layout, target, "after_hover_settled", cx, cy - 10, 0.05,
                                    hover_first=hover))
        results.append(record_click(s, eis, layout, target, "hover_lifted_top", cx, 2, 0.05,
                                    hover_first=hover))
        # Harness click uses the same window-local coordinate the older suites use.
        activate_away(s, target["id"])
        c("click", f"{x + w / 2},{y + h / 2}", "left")
        wait_for(lambda: active_id(s) == target["id"], 1.2)
        results.append({
            "label": "harness_cell_centre",
            "intended": target["id"],
            "actual": active_id(s),
            "pointer": [round(x + w / 2, 1), round(y + h / 2, 1)],
            "outcome": "activated" if active_id(s) == target["id"] else "missed",
            "missed": active_id(s) != target["id"],
            "delivery": "window-event",
        })
        print(json.dumps(results[-1]), flush=True)
        if len(cells) >= 2:
            neighbour = cells[0] if cells[0]["id"] != target["id"] else cells[1]
            nx, ny, nw, nh = neighbour["cell"]
            results.append(record_click(s, eis, layout, neighbour, "neighbour_centroid",
                                        nw / 2, nh / 2, 0.08))
        # Transparent gap: move onto empty desktop above the cards.
        gap_x = origin[0] + (chrome[0] + chrome[2] / 2)
        gap_y = origin[1] + max(8, chrome[1] - 40)
        before = active_id(s)
        click_eis(eis, gap_x, gap_y, settle=0.05)
        time.sleep(0.2)
        results.append({
            "label": "transparent_gap_above_cards",
            "intended": "click-through",
            "actual": active_id(s),
            "before": before,
            "pointer": [round(gap_x, 1), round(gap_y, 1)],
            "outcome": "unchanged" if active_id(s) == before else "activated",
        })
        print(json.dumps(results[-1]), flush=True)
    finally:
        eis.close()
        for proc in apps:
            if proc and proc.poll() is None:
                proc.terminate()
    report = {
        "size": [W, H],
        "layout": layout,
        "pointer_hover": True,
        "geometry": geometry,
        "results": results,
        "missed": [row["label"] for row in results if row.get("missed")],
    }
    out = Path(os.environ["BLACKSWAN_RUN"]) / "baseline.json"
    out.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"missed": report["missed"], "geometry": geometry}), flush=True)
    return 0


def inner(args):
    s = m33.Suite(args)
    try:
        s.start()
        return investigate(s)
    finally:
        s.cleanup()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--size", default="1920x1080")
    parser.add_argument("--inside", action="store_true")
    args = parser.parse_args()
    args.debug = args.no_animations = args.demo = False
    if args.inside:
        return inner(args)
    name = f"m3961-baseline-{args.size}-{time.strftime('%Y%m%d-%H%M%S')}"
    cmd = [sys.executable, str(ROOT / "tools/sandbox.py"), "kwin", "--name", name,
           "--size", args.size, "--env", "KDE_FULL_SESSION=true", "--setup", "src/platform/kwin/setup.sh",
           "--env", "QT_PLUGIN_PATH=/home/repo/build/workloads/monitor/plugins", "--timeout", "180",
           "--", "python3", f"/home/repo/{HERE}/baseline_pointer.py", "--inside", "--size", args.size]
    code = m3.run_sandbox(cmd)
    produced = ROOT / ".sandbox" / name / "baseline.json"
    dest = ROOT / HERE
    dest.mkdir(parents=True, exist_ok=True)
    if produced.exists():
        (dest / "baseline.json").write_text(produced.read_text())
    shots = ROOT / ".sandbox" / name / "shots"
    if shots.exists():
        for path in shots.glob("*.png"):
            (dest / path.name).write_bytes(path.read_bytes())
    return code


if __name__ == "__main__":
    sys.exit(main())
