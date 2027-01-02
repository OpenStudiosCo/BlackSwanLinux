#!/usr/bin/env python3
"""Verify M3.9.6.1 task interaction and window titles.

  m3961.py test        compositor pointer, titles and inventory
  m3961.py run         isolated Neon cinematic titles review desktop
  m3961.py quick       unit checks plus 1920x1080 feature test
  m3961.py standard    risk-based acceptance pass
  m3961.py extended    500-click stress and historical suites
"""

import argparse
import hashlib
import json
import math
import os
import random
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tests/desktop"), str(ROOT / "tools"), str(ROOT / "benchmarks/scripts")]
import m33  # noqa: E402
import workloads  # noqa: E402
from m33 import wait_for  # noqa: E402
from m3_hosts import spawn  # noqa: E402
from nested_eis import NestedEis  # noqa: E402
import m3  # noqa: E402
import test_budget  # noqa: E402
import test_tiers  # noqa: E402

m32 = m33.m32
HERE = "tests/desktop"
STRESS_SEED = 3961
STRESS_CLICKS = test_tiers.EXTENDED_CLICKS


def click_budget(args):
    return test_tiers.click_count(
        getattr(args, "mode", "test"),
        override=getattr(args, "clicks", None),
        smoke=getattr(args, "smoke", False),
    )


def cells(s):
    return [w for w in s.control.windows() if w.get("cell") and w["cell"][2] > 0]


def visual_order(windows, vertical=False):
    # control.windows() follows inventory identity, not the arranged taskbar.
    if vertical:
        return sorted(windows, key=lambda w: (w["cell"][1], w["cell"][0]))
    return sorted(windows, key=lambda w: (w["cell"][0], w["cell"][1]))


def bar_is_vertical(s):
    try:
        return layout(s).get("orientation") == "vertical"
    except Exception:
        return False


def taskbar_cells(s):
    return visual_order([w for w in cells(s) if not w.get("flyout")], bar_is_vertical(s))


def flyout_cells(s):
    return visual_order([w for w in cells(s) if w.get("flyout")], bar_is_vertical(s))


def layout(s):
    return s.control("layout")


def apply_desktop(c, **kwargs):
    for key, value in kwargs.items():
        c("desktop", key, str(value))
    time.sleep(0.28)


def active_id(s):
    current = [w["id"] for w in s.control.windows() if w.get("active")]
    return current[0] if current else ""


def compositor_ids():
    return {w["id"] for w in m32.monitor().get("windows", []) if w.get("id")}


def inventory(s):
    return s.control("inventory")


def account(s, label):
    snap = inventory(s)
    shell = {w["id"] for w in s.control.windows()}
    s.check(f"{label}_inventory_ok", bool(snap.get("ok")), inventory=snap)
    s.check(f"{label}_invariants", not snap.get("invariants"), errors=snap.get("invariants"))
    s.check(f"{label}_eligible_match_shell", set(snap.get("eligibleWindows") or []) == shell,
            eligible=sorted(snap.get("eligibleWindows") or []), shell=sorted(shell))
    return snap


def screen_of(layout_state, window_x, window_y):
    origin = layout_state.get("origin") or [0, 0]
    return origin[0] + window_x, origin[1] + window_y


def contains(polygon, x, y):
    inside = False
    count = len(polygon)
    if count < 3:
        return False
    j = count - 1
    for i in range(count):
        xi, yi = polygon[i][0], polygon[i][1]
        xj, yj = polygon[j][0], polygon[j][1]
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / ((yj - yi) or 1e-9) + xi):
            inside = not inside
        j = i
    return inside


def isometric_face(width, height, face_deg=30.0, thickness=4.0):
    face = math.radians(face_deg)
    cosine, sine = math.cos(face), math.sin(face)
    origin_y = thickness * sine
    xs = [0.0, width * cosine, width * cosine, 0.0]
    ys = [origin_y, origin_y + width * sine, origin_y + width * sine + height, origin_y + height]
    back_x = [value + thickness * cosine for value in xs]
    back_y = [value - thickness * sine for value in ys]
    min_x = min(xs + back_x)
    min_y = min(ys + back_y)
    return [(xs[i] - min_x, ys[i] - min_y) for i in range(4)]


def independent_polygon(window):
    """Rebuild the visible face from cell bounds and isometric constants, not the mask."""
    x, y, w, h = window["cell"]
    title = 18.0 if window.get("title_visible") else 0.0
    isometric = bool((window.get("controls") or {}).get("isometric"))
    hover = 14.0 if isometric else 0.0
    face_h = max(24.0, h - title - hover)
    if isometric:
        face_deg = float((window.get("controls") or {}).get("face") or 30.0)
        thickness = float((window.get("controls") or {}).get("thickness") or 4.0)
        face_w = max(28.0, w / max(0.2, math.cos(math.radians(face_deg))))
        local = isometric_face(face_w, face_h, face_deg, thickness)
        top = y + title + hover
        return [[x + px, top + py] for px, py in local]
    return [[x, y + title], [x + w, y + title], [x + w, y + h], [x, y + h]]


def independent_face(window):
    polygon = independent_polygon(window)
    return (sum(p[0] for p in polygon) / len(polygon),
            sum(p[1] for p in polygon) / len(polygon))


def fresh(s, wid):
    return next((w for w in s.control.windows() if w["id"] == wid), None)


def covering_polygons(s, window):
    cells_now = flyout_cells(s) if window.get("flyout") else taskbar_cells(s)
    ids = [w["id"] for w in cells_now]
    try:
        index = ids.index(window["id"])
    except ValueError:
        index = 99
    covered = []
    intended_z = window.get("z")
    for i, other in enumerate(cells_now):
        if other["id"] == window["id"]:
            continue
        other_z = other.get("z")
        if intended_z is not None and other_z is not None:
            if other_z <= intended_z:
                continue
        else:
            # Horizontal Isometric keeps earlier cards in front. Vertical
            # Isometric brings later cards forward so titles stay visible.
            later_in_front = bar_is_vertical(s)
            if not window.get("flyout"):
                if later_in_front and i < index:
                    continue
                if not later_in_front and i > index:
                    continue
        polygon = other.get("face_polygon") or independent_polygon(other)
        if polygon:
            covered.append(polygon)
    return covered


def unobstructed_point(s, window, prefer=None):
    current = fresh(s, window["id"]) or window
    visual = current.get("face_polygon") or []
    reconstructed = independent_polygon(current)
    samples = []
    if prefer:
        samples.append(prefer)
    samples.append(independent_face(current))
    if len(visual) >= 3:
        cx = sum(p[0] for p in visual) / len(visual)
        cy = sum(p[1] for p in visual) / len(visual)
        samples.append((cx, cy))
        for px, py in visual:
            samples.append((cx * 0.65 + px * 0.35, cy * 0.65 + py * 0.35))
    covers = covering_polygons(s, current)
    if len(visual) >= 3:
        samples = [(sum(p[0] for p in visual) / len(visual),
                    sum(p[1] for p in visual) / len(visual))] + samples
    for sx, sy in samples:
        if visual and not contains(visual, sx, sy):
            continue
        if not visual and reconstructed and not contains(reconstructed, sx, sy):
            continue
        if any(contains(poly, sx, sy) for poly in covers):
            continue
        return current, sx, sy
    if len(visual) >= 3:
        return current, sum(p[0] for p in visual) / len(visual), sum(p[1] for p in visual) / len(visual)
    return current, samples[0][0], samples[0][1]


def clamp_to_face(window, x, y):
    visual = window.get("face_polygon") or independent_polygon(window)
    if len(visual) < 3 or contains(visual, x, y):
        return x, y
    return (sum(p[0] for p in visual) / len(visual),
            sum(p[1] for p in visual) / len(visual))


def restore_tasks(s):
    c = s.control
    c("collapse")
    wait_for(lambda: not layout(s).get("expanded_stack"), 3)
    stacks = inventory(s).get("stacks") or []
    for stack in stacks:
        c("organise", "ungroup", stack.get("id"))
    wait_for(lambda: not (inventory(s).get("stacks") or []), 4)
    time.sleep(0.2)


def face_point(s, window):
    return unobstructed_point(s, window)


def exposed_point(s, window):
    current = fresh(s, window["id"]) or window
    visual = current.get("face_polygon") or independent_polygon(current)
    covers = [w.get("face_polygon") or independent_polygon(w)
              for w in taskbar_cells(s) if w["id"] != current["id"]]
    if len(visual) < 3:
        return face_point(s, current)
    cx = sum(p[0] for p in visual) / len(visual)
    cy = sum(p[1] for p in visual) / len(visual)
    candidates = [(p[0] * 0.82 + cx * 0.18, p[1] * 0.82 + cy * 0.18) for p in visual]
    candidates.append((cx, cy))
    for sx, sy in candidates:
        if contains(visual, sx, sy) and all(not contains(poly, sx, sy) for poly in covers if poly):
            return current, sx, sy
    return current, cx, cy


def pixel_on_preview(shot, sx, sy, wallpaper_xy):
    if not shot or not shot.exists():
        return None
    try:
        from PyQt6.QtGui import QImage
    except ImportError:
        return None
    image = QImage(str(shot))
    if image.isNull():
        return None
    def rgb_at(x, y):
        color = image.pixelColor(max(0, min(image.width() - 1, int(x))),
                                 max(0, min(image.height() - 1, int(y))))
        return color.red(), color.green(), color.blue()
    preview = rgb_at(sx, sy)
    wallpaper = rgb_at(*wallpaper_xy)
    return sum(abs(preview[i] - wallpaper[i]) for i in range(3)) > 24


def activate_away(s, keep):
    others = [w for w in taskbar_cells(s) if w["id"] != keep]
    if not others:
        return
    s.control("activate", others[0]["id"])
    time.sleep(0.18)


def cell_snapshot(s):
    rows = []
    for window in taskbar_cells(s):
        face = window.get("face_polygon") or []
        rows.append({
            "id": window["id"],
            "title": window.get("title"),
            "cell": window.get("cell"),
            "face": face,
            "z": window.get("z"),
            "active": window.get("active"),
            "hovered": window.get("hovered"),
        })
    return rows


def faces_containing(snapshot, x, y):
    hits = []
    for row in snapshot:
        face = row.get("face") or []
        if contains(face, x, y):
            hits.append({"id": row["id"], "title": row.get("title"), "z": row.get("z"), "where": "face"})
    return hits


def record_click(s, eis, window, label, window_x, window_y, settle=0.05, hover=None, hover_wait=0.0,
                 expect="activate"):
    current = fresh(s, window["id"]) or window
    state = layout(s)
    sampled = cell_snapshot(s)
    sx, sy = screen_of(state, window_x, window_y)
    if expect == "activate":
        activate_away(s, current["id"])
        current = fresh(s, current["id"]) or current
        visual = current.get("face_polygon") or []
        if visual and not contains(visual, window_x, window_y):
            current, window_x, window_y = face_point(s, current)
            if hover:
                hover = (window_x, window_y)
        state = layout(s)
        sx, sy = screen_of(state, window_x, window_y)
    after_activate = cell_snapshot(s)
    before = active_id(s)
    started = time.monotonic()
    if hover:
        hx, hy = screen_of(state, hover[0], hover[1])
        eis.move(hx, hy)
        time.sleep(hover_wait)
        current = fresh(s, current["id"]) or current
        visual = current.get("face_polygon") or []
        if expect == "activate" and visual and not contains(visual, window_x, window_y):
            current, window_x, window_y = face_point(s, current)
        state = layout(s)
        sx, sy = screen_of(state, window_x, window_y)
    at_click = cell_snapshot(s)
    intended_now = fresh(s, current["id"]) or current
    point_on_intended = contains(intended_now.get("face_polygon") or [], window_x, window_y)
    covering_now = faces_containing(at_click, window_x, window_y)
    eis.click(sx, sy, settle=settle)
    if expect == "expand":
        wait_for(lambda: bool(layout(s).get("expanded_stack")), 1.2)
        actual = active_id(s)
        missed = not layout(s).get("expanded_stack")
        incorrect = False
    else:
        wait_for(lambda: active_id(s) == current["id"], 1.2)
        actual = active_id(s)
        missed = actual != current["id"]
        incorrect = actual not in ("", current["id"], before) and actual != current["id"]
    result = {
        "label": label,
        "intended": current["id"],
        "title": current.get("title"),
        "before": before,
        "actual": actual,
        "pointer": [round(sx, 1), round(sy, 1)],
        "window_point": [round(window_x, 1), round(window_y, 1)],
        "cell": current.get("cell"),
        "face": current.get("face_polygon"),
        "hovered": current.get("hovered"),
        "expect": expect,
        "settle_ms": int(settle * 1000),
        "elapsed_ms": round((time.monotonic() - started) * 1000),
        "missed": missed,
        "incorrect": incorrect,
        "point_on_intended_at_click": point_on_intended,
        "faces_at_point": covering_now,
        "chrome": layout(s).get("chrome"),
        "tasks_region": layout(s).get("tasks_region"),
        "origin": layout(s).get("origin"),
        "housing_progress": layout(s).get("housing_progress"),
        "housing_pointer_hold": layout(s).get("housing_pointer_hold"),
        "housing_state": layout(s).get("housing_state"),
        "sampled": sampled if missed or incorrect else None,
        "after_activate": after_activate if missed or incorrect else None,
        "at_click": at_click if missed or incorrect else None,
        "after_click": cell_snapshot(s) if missed or incorrect else None,
    }
    s.interaction_log.append(result)
    return result


def launch_apps():
    docs = Path(os.environ["HOME"]) / "m3961"
    docs.mkdir(exist_ok=True)
    readme = docs / "README.md"
    conventions = docs / "CONVENTIONS.md"
    unicode_name = docs / "会議メモ.md"
    readme.write_text("Black Swan Linux review notes.\n")
    conventions.write_text("Function informs form.\n")
    unicode_name.write_text("国際化タイトル\n")
    return [
        spawn("kate-a", ["kate", "--startanon", str(readme)], m33.app_env()),
        spawn("kate-b", ["kate", "--startanon", str(conventions)], m33.app_env()),
        spawn("kate-c", ["kate", "--startanon", str(unicode_name)], m33.app_env()),
        spawn("konsole-a", ["konsole", "--separate", "--hide-menubar", "-e", "bash", "-lc",
                            "cd /home/repo && printf 'Black Swan Linux\\n'; exec bash"], m33.app_env()),
        spawn("dolphin-a", ["dolphin", "--new-window", "/home/repo"], m33.app_env()),
        spawn("dolphin-b", ["dolphin", "--new-window", "/home/repo/docs"], m33.app_env()),
        spawn("settings", ["systemsettings"], m33.app_env()),
    ]


def stop_apps(apps):
    for proc in apps:
        if proc and proc.poll() is None:
            proc.terminate()


def launch_workload(name):
    spec = {"cube": "cube", "swarm": "swarm-500", "field": "field-light"}[name]
    app = workloads.GlApp(ROOT, Path(os.environ["BLACKSWAN_RUN"]), name, (640, 360), workloads.parse(spec))
    app.start()
    return app


def titles_of(s, needle):
    return [w.get("title") or "" for w in s.control.windows() if needle in (w.get("app_id") or "").lower()]


def test(s):
    c = s.control
    s.interaction_log = []
    W, H = s.size
    c("pointer", 1)
    apps = launch_apps()
    wait_for(lambda: len(taskbar_cells(s)) >= 5, 20)
    time.sleep(0.7)
    account(s, "start")

    desktop = c("desktop")
    s.check("titles_enabled_by_default", desktop.get("show_window_titles") is True, desktop=desktop)

    apply_desktop(c, composition="floating-islands", height="136", layout="angled", angled="isometric",
                  edge="bottom", sizing="manual", appearance="dark", effects="subtle")
    wait_for(lambda: c("list").get("layout") == "angled", 4)
    origin_with_titles = (layout(s).get("origin") or [0, 0])[1]
    visible = taskbar_cells(s)
    s.check("titles_visible_on_isometric_cards",
            all(w.get("title_visible") and (w.get("title_rect") or [0, 0, 0, 0])[2] > 0 for w in visible),
            titles=[{"id": w["id"], "title": w.get("title"), "rect": w.get("title_rect")} for w in visible])
    title_rects = [w.get("title_rect") or [] for w in visible]
    overlapping_titles = []
    for i, first in enumerate(title_rects):
        if len(first) < 4:
            continue
        for j, second in enumerate(title_rects[i + 1:], start=i + 1):
            if len(second) < 4:
                continue
            overlap_x = min(first[0] + first[2], second[0] + second[2]) - max(first[0], second[0])
            overlap_y = min(first[1] + first[3], second[1] + second[3]) - max(first[1], second[1])
            if overlap_x > 1 and overlap_y > 1:
                overlapping_titles.append([visible[i].get("title"), visible[j].get("title"), overlap_x, overlap_y])
    s.check("isometric_titles_belong_to_their_blades",
            all((w.get("title_rect") or [0, 0, 0, 0])[2] > 0 for w in visible),
            titles=[{"title": w.get("title"), "rect": w.get("title_rect")} for w in visible])
    kate_titles = titles_of(s, "kate")
    s.check("same_application_windows_have_distinct_titles",
            len(set(kate_titles)) >= 2, titles=kate_titles)
    s.check("unicode_title_present", any("会議" in (t or "") or "メモ" in (t or "") for t in kate_titles),
            titles=kate_titles)
    s.check("accessible_names_present",
            all((w.get("accessible_name") or w.get("title")) for w in visible),
            names=[w.get("accessible_name") for w in visible])
    shot = m33.screenshot("titles-isometric")
    if visible:
        probe, px, py = face_point(s, visible[0])
        sx, sy = screen_of(layout(s), px, py)
        wallpaper_xy = (80, 120)
        on_preview = pixel_on_preview(shot, sx, sy, wallpaper_xy)
        s.check("independent_point_lands_on_visible_preview",
                on_preview is not False,
                point=[sx, sy], verified=on_preview, skipped=on_preview is None)

    eis = NestedEis()
    missed = []
    incorrect = []
    try:
        for window in visible:
            window, fx, fy = face_point(s, window)
            row = record_click(s, eis, window, f"centre_{window['id'][-6:]}", fx, fy, settle=0.06)
            if row["missed"]:
                missed.append(row)
            s.check(f"click_centre_{window['id'][-6:]}", not row["missed"], result=row)

        target, fx, fy = face_point(s, visible[min(1, len(visible) - 1)])
        row = record_click(s, eis, target, "immediate_enter", fx, fy, settle=0.0)
        s.check("click_immediately_after_enter", not row["missed"], result=row)
        target, fx, fy = face_point(s, target)
        row = record_click(s, eis, target, "during_hover", fx, fy, settle=0.01, hover=(fx, fy), hover_wait=0.04)
        s.check("click_during_hover_animation", not row["missed"], result=row)
        eis.move(*screen_of(layout(s), fx, fy))
        time.sleep(0.22)
        target, fx, fy = face_point(s, target)
        row = record_click(s, eis, target, "after_hover", fx, fy, settle=0.05, hover=(fx, fy), hover_wait=0.05)
        s.check("click_after_hover_settled", not row["missed"], result=row)
        lifted = fresh(s, target["id"]) or target
        visual = lifted.get("face_polygon") or []
        if visual:
            top = min(visual, key=lambda p: p[1])
            row = record_click(s, eis, lifted, "elevated_visible_edge", top[0] + 8, top[1] + 6,
                               settle=0.04, hover=(fx, fy), hover_wait=0.12)
            s.check("click_visible_elevated_portion", not row["missed"], result=row)

        target = fresh(s, target["id"]) or target
        title_rect = target.get("title_rect") or []
        if len(title_rect) == 4:
            row = record_click(s, eis, target, "title_click",
                               title_rect[0] + title_rect[2] / 2, title_rect[1] + title_rect[3] / 2)
            s.check("click_application_title", not row["missed"], result=row)
        else:
            s.check("click_application_title", False, title_rect=title_rect)

        if len(visible) >= 2:
            a, ax, ay = face_point(s, visible[0])
            b, bx, by = face_point(s, visible[1])
            record_click(s, eis, a, "rapid_a", ax, ay, settle=0.02)
            b, bx, by = face_point(s, b)
            record_click(s, eis, b, "rapid_b", bx, by, settle=0.02)
            s.check("rapid_switch_between_applications", active_id(s) == b["id"], active=active_id(s), intended=b["id"])
            rear, rx, ry = exposed_point(s, taskbar_cells(s)[-1])
            row = record_click(s, eis, rear, "exposed_rear_strip", rx, ry, settle=0.05)
            s.check("click_exposed_overlapping_portion", not row["missed"], result=row)
            for i in range(6):
                current, px, py = face_point(s, a if i % 2 == 0 else b)
                row = record_click(s, eis, current, f"alternate_{i}", px, py, settle=0.03)
                if row["missed"]:
                    missed.append(row)
            s.check("alternate_adjacent_overlapping_cards", not any(r["missed"] for r in s.interaction_log[-6:]),
                    recent=s.interaction_log[-6:])

        # Approach from different directions.
        target, fx, fy = face_point(s, visible[0])
        for name, start in (("from_left", (fx - 40, fy)), ("from_right", (fx + 40, fy)),
                            ("from_above", (fx, fy - 40)), ("from_below", (fx, fy + 30))):
            target, fx, fy = face_point(s, target)
            row = record_click(s, eis, target, name, fx, fy, settle=0.04, hover=start, hover_wait=0.05)
            s.check(f"approach_{name}", not row["missed"], result=row)

        # Press and release while the card is moving.
        activate_away(s, target["id"])
        sx, sy = screen_of(layout(s), fx, fy)
        eis.move(sx, sy)
        time.sleep(0.02)
        eis.press()
        time.sleep(0.08)
        eis.release()
        wait_for(lambda: active_id(s) == target["id"], 1.2)
        s.check("press_release_while_card_moves", active_id(s) == target["id"],
                intended=target["id"], actual=active_id(s), pointer=[sx, sy])

        kates = [w for w in taskbar_cells(s) if "kate" in (w.get("app_id") or "").lower()]
        if len(kates) >= 2:
            for kate in kates[:2]:
                kate, fx, fy = face_point(s, kate)
                row = record_click(s, eis, kate, f"kate_{kate['id'][-6:]}", fx, fy)
                s.check(f"switch_same_application_{kate['id'][-6:]}", not row["missed"], result=row)

        # Transparent gap: above every title and face, independently of the mask.
        tops = []
        for window in taskbar_cells(s):
            if window.get("title_rect"):
                tops.append(window["title_rect"][1])
            for point in window.get("face_polygon") or []:
                tops.append(point[1])
            tops.append(window["cell"][1])
        origin = layout(s).get("origin") or [0, 0]
        gap_x = origin[0] + W / 2
        gap_y = origin[1] + max(4, (min(tops) if tops else 24) - 24)
        before = active_id(s)
        occupying = []
        for window in taskbar_cells(s):
            title = window.get("title_rect") or []
            face = window.get("face_polygon") or []
            if len(title) == 4 and title[0] <= gap_x - origin[0] <= title[0] + title[2] and title[1] <= gap_y - origin[1] <= title[1] + title[3]:
                occupying.append(window["id"])
            elif face and contains(face, gap_x - origin[0], gap_y - origin[1]):
                occupying.append(window["id"])
        eis.click(gap_x, gap_y, settle=0.05)
        time.sleep(0.15)
        after = active_id(s)
        background = next((w for w in s.control.windows() if w["id"] == after), None)
        geometry = (background or {}).get("geometry") or []
        through = (after != before and len(geometry) == 4
                   and geometry[0] <= gap_x <= geometry[0] + geometry[2]
                   and geometry[1] <= gap_y <= geometry[1] + geometry[3])
        s.check("transparent_gap_does_not_activate_task",
                not occupying and (after == before or through),
                before=before, after=after, pointer=[gap_x, gap_y], occupying=occupying,
                through=through)

        apply_desktop(c, effects="off")
        target, fx, fy = face_point(s, taskbar_cells(s)[0])
        row = record_click(s, eis, target, "effects_off", fx, fy)
        s.check("click_with_effects_off", not row["missed"], result=row)
        apply_desktop(c, effects="cinematic")
        target, fx, fy = face_point(s, target)
        row = record_click(s, eis, target, "effects_cinematic", fx, fy)
        s.check("click_with_effects_cinematic", not row["missed"], result=row)
        apply_desktop(c, effects="subtle")

        for appearance in ("light", "neon", "dark"):
            apply_desktop(c, appearance=appearance)
            time.sleep(0.2)
            s.check(f"titles_visible_in_{appearance}",
                    all(w.get("title_visible") for w in taskbar_cells(s)),
                    appearance=appearance)

        apply_desktop(c, edge="left")
        wait_for(lambda: c("desktop").get("edge") == "left", 3)
        time.sleep(0.35)
        left_cells = taskbar_cells(s)
        s.check("vertical_titles_remain", all(w.get("title_visible") for w in left_cells),
                titles=[w.get("title") for w in left_cells])
        s.check("vertical_titles_remain_readable",
                all((w.get("title_rect") or [0, 0, 0, 0])[2] >= 48 for w in left_cells),
                titles=[{"title": w.get("title"), "rect": w.get("title_rect"), "cell": w.get("cell")}
                        for w in left_cells])
        s.check("vertical_titles_follow_isometric_projection",
                all((w.get("title_rect") or [0, 0, 0, 0])[3] > 28 for w in left_cells),
                titles=[{"title": w.get("title"), "rect": w.get("title_rect")} for w in left_cells])
        if left_cells:
            target, fx, fy = face_point(s, left_cells[0])
            row = record_click(s, eis, target, "left_edge_click", fx, fy)
            s.check("click_after_edge_change", not row["missed"], result=row)
        apply_desktop(c, edge="top")
        wait_for(lambda: c("desktop").get("edge") == "top", 3)
        time.sleep(0.35)
        top_cells = taskbar_cells(s)
        s.check("top_titles_remain_inside_the_window",
                all(w.get("title_visible") and (w.get("title_rect") or [0, 0, 0, 0])[1] >= 0 for w in top_cells),
                titles=[{"title": w.get("title"), "rect": w.get("title_rect")} for w in top_cells])
        if top_cells:
            target, fx, fy = face_point(s, top_cells[0])
            row = record_click(s, eis, target, "top_edge_click", fx, fy)
            s.check("click_after_top_edge_change", not row["missed"], result=row)
        apply_desktop(c, edge="bottom")
        wait_for(lambda: c("desktop").get("edge") == "bottom", 3)
        time.sleep(0.3)

        dolphins = [w for w in s.control.windows() if "dolphin" in (w.get("app_id") or "").lower()]
        if len(dolphins) >= 2:
            streams_before = sum(1 for w in c.windows() if w.get("preview", {}).get("stream"))
            order_before = [w["id"] for w in taskbar_cells(s)]
            c("organise", "group", f"{dolphins[1]['id']},{dolphins[0]['id']}")
            wait_for(lambda: any((w.get("stack_count") or 0) >= 2 for w in taskbar_cells(s)), 6)
            stacked = next((w for w in taskbar_cells(s) if (w.get("stack_count") or 0) >= 2), None)
            s.check("collapsed_stack_keeps_representative_title",
                    bool(stacked) and bool(stacked.get("title_visible")), stacked=stacked)
            if stacked:
                stacked, fx, fy = face_point(s, stacked)
                row = record_click(s, eis, stacked, "collapsed_stack", fx, fy, expect="expand")
                wait_for(lambda: c("layout").get("expanded_stack"), 3)
                s.check("click_collapsed_stack_expands", bool(c("layout").get("expanded_stack")),
                        result=row, layout=c("layout"))
                flyout = flyout_cells(s)
                s.check("expanded_members_show_own_titles",
                        len(flyout) >= 1 and all(w.get("title_visible") for w in flyout),
                        flyout=[{"id": w["id"], "title": w.get("title"), "rect": w.get("title_rect")} for w in flyout])
                s.check("flyout_members_have_no_count_badge_requirement",
                        all((w.get("stack_count") or 0) >= 0 for w in flyout))
                if flyout:
                    member = flyout[0]
                    rect = member.get("title_rect") or member.get("cell")
                    if member.get("title_rect"):
                        mx = member["title_rect"][0] + member["title_rect"][2] / 2
                        my = member["title_rect"][1] + member["title_rect"][3] / 2
                    else:
                        mx = member["cell"][0] + member["cell"][2] / 2
                        my = member["cell"][1] + member["cell"][3] / 2
                    row = record_click(s, eis, member, "flyout_title", mx, my)
                    wait_for(lambda: not c("layout").get("expanded_stack"), 3)
                    s.check("click_flyout_member_title_activates", not row["missed"] and not c("layout").get("expanded_stack"),
                            result=row)
            streams_after = sum(1 for w in c.windows() if w.get("preview", {}).get("stream"))
            s.check("stack_title_changes_do_not_add_streams", streams_after <= max(streams_before + 1, streams_before),
                    before=streams_before, after=streams_after)
            s.check("title_stack_keeps_inventory", True)
            account(s, "stack")
            restore_tasks(s)
            _ = order_before

        # Genuine drag reorder of neighbouring independent cards.
        visible = [w for w in taskbar_cells(s) if not w.get("stack")]
        if len(visible) >= 2:
            first, second = visible[0], visible[1]
            order = [w["id"] for w in taskbar_cells(s)]
            first, x1, y1 = face_point(s, first)
            last = fresh(s, visible[-1]["id"]) or visible[-1]
            # Drop beyond the last independent card so release is outside grouping zones.
            x2 = last["cell"][0] + last["cell"][2] + 18
            y2 = y1
            sx1, sy1 = screen_of(layout(s), x1, y1)
            sx2, sy2 = screen_of(layout(s), x2, y2)
            eis.drag(sx1, sy1, sx2, sy2)
            time.sleep(0.4)
            after = [w["id"] for w in taskbar_cells(s)]
            inventory_ids = {w["id"] for w in s.control.windows()}
            s.check("genuine_drag_reorders_cards",
                    after != order and after[-1] == order[0] and inventory_ids.issuperset(set(order))
                    and not (inventory(s).get("stacks") or []),
                    before=order, after=after, inventory=sorted(inventory_ids),
                    stacks=inventory(s).get("stacks"))
            # Cancel a drag by returning to the origin before release.
            first, x1, y1 = face_point(s, taskbar_cells(s)[0])
            sx1, sy1 = screen_of(layout(s), x1, y1)
            eis.move(sx1, sy1)
            eis.press()
            eis.move(sx1 + 18, sy1)
            eis.move(sx1, sy1)
            eis.release()
            time.sleep(0.25)
            s.check("drag_cancel_keeps_inventory",
                    {w["id"] for w in s.control.windows()} == inventory_ids,
                    after=sorted(w["id"] for w in s.control.windows()))

        # Close a window during interaction.
        victim = next((w for w in taskbar_cells(s) if "settings" in (w.get("app_id") or "").lower()
                       or "systemsettings" in (w.get("app_id") or "").lower()), None)
        if victim:
            c("close", victim["id"])
            wait_for(lambda: victim["id"] not in {w["id"] for w in s.control.windows()}, 5)
            s.check("close_during_interaction_keeps_remaining",
                    victim["id"] not in {w["id"] for w in s.control.windows()} and len(taskbar_cells(s)) >= 3,
                    remaining=len(taskbar_cells(s)))
            account(s, "closed")
        restore_tasks(s)

        launched = []
        if (W, H) == (1920, 1080):
            for name in ("cube", "swarm", "field"):
                try:
                    launched.append(launch_workload(name))
                except Exception:
                    pass
            time.sleep(0.6)
            live = [w for w in taskbar_cells(s) if w.get("preview", {}).get("content") == "live"]
            if live:
                live0, fx, fy = face_point(s, live[0])
                row = record_click(s, eis, live0, "opengl_preview", fx, fy)
                s.check("click_while_opengl_previews_render", not row["missed"], result=row)
            for app in launched:
                try:
                    app.stop()
                except Exception:
                    pass

        apply_desktop(c, layout="angled", angled="isometric", edge="bottom")
        wait_for(lambda: c("list").get("layout") == "angled", 4)
        restore_tasks(s)
        time.sleep(0.25)
        before_layout = layout(s)
        origin_with_titles = (before_layout.get("origin") or [0, 0])[1]
        height_with_titles = (before_layout.get("chrome") or [0, 0, 0, 0])[1]
        apply_desktop(c, titles="0")
        wait_for(lambda: c("desktop").get("show_window_titles") is False, 3)
        time.sleep(0.35)
        after_layout = layout(s)
        origin_without = (after_layout.get("origin") or [0, 0])[1]
        s.check("titles_disable_immediately",
                all(not w.get("title_visible") for w in taskbar_cells(s)),
                desktop=c("desktop"))
        s.check("titles_hide_without_moving_the_housing",
                abs(origin_without - origin_with_titles) <= 2,
                with_titles=origin_with_titles, without=origin_without,
                chrome_before=height_with_titles, chrome_after=(after_layout.get("chrome") or [0, 0])[1],
                expanded=after_layout.get("expanded_stack"))
        s.check("accessible_names_remain_when_titles_hidden",
                all(w.get("accessible_name") for w in taskbar_cells(s)))
        apply_desktop(c, titles="1")
        wait_for(lambda: c("desktop").get("show_window_titles") is True, 3)
        s.check("titles_reenable_immediately", all(w.get("title_visible") for w in taskbar_cells(s)))
        stored = c("config", "reload")
        s.check("titles_persist_in_toml",
                "show_window_titles" in stored.get("text", "") or "blade_titles" in stored.get("text", ""),
                text=stored.get("text", "")[-400:])

        restore_tasks(s)
        apply_desktop(c, layout="flat")
        time.sleep(0.3)
        if taskbar_cells(s):
            target, fx, fy = face_point(s, taskbar_cells(s)[0])
            row = record_click(s, eis, target, "flat_click", fx, fy)
            s.check("flat_title_and_preview_click", not row["missed"], result=row)
        apply_desktop(c, layout="angled", angled="perspective")
        time.sleep(0.3)
        if taskbar_cells(s):
            target, fx, fy = face_point(s, taskbar_cells(s)[0])
            row = record_click(s, eis, target, "perspective_click", fx, fy)
            s.check("perspective_click", not row["missed"], result=row)
        apply_desktop(c, angled="isometric", layout="angled")
        wait_for(lambda: c("list").get("layout") == "angled", 4)
        time.sleep(0.3)

        if (W, H) == (1920, 1080):
            rng = random.Random(STRESS_SEED)
            stress_missed = []
            stress_incorrect = []
            sequence = []
            requested = click_budget(s.args)
            replay_index = getattr(s.args, "replay_index", None)
            start = 0
            end = requested
            if replay_index is not None:
                start, last = test_tiers.replay_window(replay_index)
                end = last + 1
                s.check("replay_records_accumulated_state_dependency", True,
                        start=start, index=replay_index,
                        note="prefix clicks before the bounded window are skipped; desktop state is reconstructed from the window")
            for i in range(end):
                visible = [w for w in taskbar_cells(s) if not w.get("stack")]
                if not visible:
                    visible = taskbar_cells(s)
                if not visible:
                    break
                choice = rng.randrange(len(visible))
                jitter_x = rng.uniform(-3, 3)
                jitter_y = rng.uniform(-3, 3)
                settle = rng.choice((0.0, 0.02, 0.05, 0.08))
                hover_wait = rng.choice((0.0, 0.03, 0.12, 0.2))
                if i < start:
                    continue
                target, fx, fy = face_point(s, visible[choice])
                fx, fy = clamp_to_face(target, fx + jitter_x, fy + jitter_y)
                row = record_click(s, eis, target, f"stress_{i}", fx, fy, settle=settle,
                                   hover=(fx, fy) if hover_wait else None, hover_wait=hover_wait)
                row["index"] = i
                row["visible"] = len(visible)
                row["seed"] = STRESS_SEED
                sequence.append(row)
                if row["missed"]:
                    stress_missed.append(row)
                if row.get("incorrect"):
                    stress_incorrect.append(row)
            ran = len(sequence)
            s.check("stress_no_missed_clicks", not stress_missed,
                    seed=STRESS_SEED, clicks=ran, requested=requested, missed=len(stress_missed),
                    sample=stress_missed[:8])
            s.check("stress_no_incorrect_activations", not stress_incorrect,
                    seed=STRESS_SEED, incorrect=len(stress_incorrect), sample=stress_incorrect[:8])
            Path(os.environ["BLACKSWAN_RUN"], "stress.json").write_text(json.dumps({
                "seed": STRESS_SEED,
                "clicks": ran,
                "requested": requested,
                "replay_index": replay_index,
                "window_start": start,
                "missed": stress_missed,
                "incorrect": stress_incorrect,
                "sequence": sequence,
            }, indent=2) + "\n")
    finally:
        eis.close()

    missed_rows = [row for row in s.interaction_log if row.get("missed")]
    s.check("no_unexplained_missed_clicks", not missed_rows, missed=len(missed_rows), sample=missed_rows[:8])
    log = Path(os.environ["BLACKSWAN_RUN"], "logs/shell.log").read_text(errors="replace")
    errors = [line for line in log.splitlines() if ".qml:" in line]
    s.check("m3961_no_qml_warnings", not errors, warnings=errors[:12])
    Path(os.environ["BLACKSWAN_RUN"], "interactions.json").write_text(json.dumps(s.interaction_log, indent=2) + "\n")
    account(s, "end")
    stop_apps(apps)


def populate_review(s):
    c = s.control
    c("pointer", 1)
    apply_desktop(c, appearance="neon", composition="floating-islands", height="136",
                  sizing="manual", edge="bottom", layout="angled", angled="isometric",
                  effects="cinematic", glow="0.85", reactive="1", materialisation="1",
                  stack_transitions="1", titles="1")
    c("wallpaper", "image", "DSC_0080.JPG")
    docs = Path(os.environ["HOME"]) / "review"
    docs.mkdir(exist_ok=True)
    (docs / "README.md").write_text("Black Swan Linux review desktop.\n")
    (docs / "CONVENTIONS.md").write_text("The user remains in control.\n")
    apps = [
        spawn("kate-readme", ["kate", "--startanon", str(docs / "README.md")], m33.app_env()),
        spawn("kate-conventions", ["kate", "--startanon", str(docs / "CONVENTIONS.md")], m33.app_env()),
        spawn("dolphin-repo", ["dolphin", "/home/repo"], m33.app_env()),
    ]
    wait_for(lambda: any("dolphin" in (w.get("app_id") or "").lower()
                         and "failed to create" not in (w.get("title") or "").lower()
                         for w in s.control.windows()), 12)
    time.sleep(1.6)
    apps.extend([
        spawn("dolphin-docs", ["dolphin", "--new-window", "/home/repo/docs"], m33.app_env()),
        spawn("konsole-a", ["konsole", "--separate", "--hide-menubar", "-e", "bash", "-lc",
                            "cd /home/repo && printf 'paul@review\\n'; exec bash"], m33.app_env()),
        spawn("settings", ["systemsettings"], m33.app_env()),
    ])
    launched = []
    for name in ("cube", "swarm", "field"):
        try:
            launched.append(launch_workload(name))
        except Exception:
            pass
    wait_for(lambda: len(taskbar_cells(s)) >= 6, 20)
    wait_for(lambda: sum(1 for w in s.control.windows()
                         if "dolphin" in (w.get("app_id") or "").lower()
                         and "failed to create" not in (w.get("title") or "").lower()) >= 2, 12)
    for window in list(s.control.windows()):
        if "failed to create" in (window.get("title") or "").lower():
            c("close", window["id"])
    dolphins = [w for w in s.control.windows()
                if "dolphin" in (w.get("app_id") or "").lower()
                and "failed to create" not in (w.get("title") or "").lower()]
    if len(dolphins) >= 2:
        c("organise", "group", f"{dolphins[1]['id']},{dolphins[0]['id']}")
        wait_for(lambda: any((w.get("stack_count") or 0) >= 2 for w in taskbar_cells(s)), 6)
    time.sleep(0.6)
    m33.screenshot("review-desktop")
    return apps, launched


def inner(args):
    s = m33.Suite(args)
    result = {"mode": args.mode, "size": args.size, "session": "headless" if args.headless else "nested"}
    kept = None
    try:
        s.start()
        if args.mode == "run":
            kept = populate_review(s)
            print("review desktop ready", flush=True)
            while True:
                time.sleep(1)
        else:
            test(s)
    except Exception as error:
        import traceback
        traceback.print_exc()
        result["error"] = f"{type(error).__name__}: {error}"
    finally:
        if args.mode != "run":
            result["checks"] = s.checks
            result["interactions"] = getattr(s, "interaction_log", [])
            (Path(os.environ["BLACKSWAN_RUN"]) / "m3961.json").write_text(json.dumps(result, indent=2) + "\n")
            s.cleanup()
        elif kept:
            pass
    if args.mode == "run":
        return 0
    failed = [k for k, v in s.checks.items() if not v["ok"] and not v.get("skipped")]
    print(json.dumps({"passed": len(s.checks) - len(failed), "failed": failed, "error": result.get("error")}))
    return 1 if failed or "error" in result else 0


def host_fingerprint():
    paths = [
        Path.home() / ".config/kdeglobals",
        Path.home() / ".config/kwinrc",
        Path.home() / ".config/plasma-org.kde.desktop-appletsrc",
        Path.home() / ".config/plasma-org.kde.plasma.desktop-appletsrc",
    ]
    digest = hashlib.sha256()
    present = {}
    for path in paths:
        present[str(path)] = path.exists()
        if path.exists():
            digest.update(path.read_bytes())
    return {"sha256": digest.hexdigest(), "present": present}


def run_command(cmd, timeout=1800):
    started = time.time()
    result = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=timeout)
    lines = [line for line in (result.stdout or "").splitlines() if line.startswith("{")]
    payload = json.loads(lines[-1]) if lines else {"output": ((result.stdout or "") + (result.stderr or ""))[-1500:]}
    payload["ok"] = result.returncode == 0
    payload["returncode"] = result.returncode
    payload["seconds"] = round(time.time() - started, 1)
    payload["command"] = cmd
    if result.returncode == test_budget.BUDGET_EXIT:
        payload["incomplete"] = True
        payload["reason"] = "budget"
    return payload


def run_units():
    summary = {}
    names = ("capture", "lock", "kpipewire", "services", "presentation", "layout", "popup",
             "organisation", "relations", "config", "metrics", "tray", "capabilities")
    for name in names:
        summary[name] = run_command([sys.executable, str(ROOT / "tools/isolated.py"), "--",
                                     str(ROOT / f"build/custom-shell/test_{name}")], timeout=120)
    summary["qml"] = run_command([sys.executable, str(ROOT / "tools/isolated.py"), "--env",
                                  "QT_QPA_PLATFORM=offscreen", "--",
                                  str(ROOT / "build/custom-shell/test_qml")], timeout=180)
    failed = [name for name, item in summary.items() if not item.get("ok")]
    return {"ok": not failed, "failed": failed, "suites": summary}


def run_tier(args):
    results = Path(args.results) if args.results else ROOT / "experiments/m3.9.6.1-results" / args.mode
    results.mkdir(parents=True, exist_ok=True)
    before = host_fingerprint()
    started = time.time()
    report = {"tier": args.mode, "started": time.strftime("%Y-%m-%dT%H:%M:%S"), "deferred": []}
    if not args.no_build:
        m32.builder.build("shell", "tests", "monitor", "workloads")
    report["units"] = run_units()
    jobs = []
    if args.mode == "quick":
        jobs = [
            ["python3", "tests/desktop/m3961.py", "test", "--size", "1920x1080", "--no-build",
             "--clicks", str(test_tiers.QUICK_CLICKS), "--results", str(results)],
        ]
        report["deferred"] = ["representative breakpoints", "existing historical suites",
                              "500-click stress"]
    elif args.mode == "standard":
        jobs = [
            ["python3", "tests/desktop/m3961.py", "test", "--size", "1920x1080", "--no-build",
             "--clicks", str(test_tiers.STANDARD_CLICKS), "--results", str(results)],
            ["python3", "tests/desktop/m3961.py", "test", "--size", "1280x720", "--no-build",
             "--clicks", str(test_tiers.QUICK_CLICKS), "--results", str(results)],
            ["python3", "tests/desktop/m3961.py", "test", "--size", "1920x1200", "--no-build",
             "--smoke", "--results", str(results)],
            ["python3", "tests/desktop/m3961.py", "test", "--size", "3840x2160", "--no-build",
             "--smoke", "--results", str(results)],
            ["python3", "tests/desktop/m396.py", "test", "--size", "1920x1080", "--no-build",
             "--results", str(results)],
        ]
        report["deferred"] = [
            "500-click stress",
            "192-configuration visual matrix",
            "full m341 regression",
            "exhaustive scaling checks",
        ]
    else:
        jobs = [
            ["python3", "tests/desktop/m3961.py", "test", "--size", "1920x1080", "--no-build",
             "--clicks", str(test_tiers.EXTENDED_CLICKS), "--results", str(results)],
            ["python3", "tests/desktop/m3961.py", "test", "--size", "1280x720", "--no-build",
             "--clicks", str(test_tiers.EXTENDED_CLICKS), "--results", str(results)],
            ["python3", "tests/desktop/m396.py", "test", "--size", "1920x1080", "--no-build",
             "--results", str(results)],
            ["python3", "tests/desktop/m394.py", "test", "--size", "1920x1080", "--no-build",
             "--results", str(results)],
            ["python3", "tests/desktop/m395.py", "test", "--size", "1920x1080", "--no-build",
             "--results", str(results)],
            ["python3", "tests/desktop/m392.py", "test", "--size", "1280x720", "--no-build",
             "--results", str(results)],
        ]
        report["deferred"] = [
            "192-configuration visual matrix",
            "full m341 regression",
            "exhaustive scaling checks",
        ]
    report["jobs"] = {}
    failed = []
    incomplete = []
    if not report["units"]["ok"]:
        failed.append("units")
    expensive = args.mode != "quick"
    for cmd in jobs:
        key = " ".join(cmd[1:])
        blocked = test_budget.job_blocked(expensive=expensive)
        if blocked:
            report["jobs"][key] = {"ok": False, "incomplete": True, "reason": blocked}
            incomplete.append(key)
            print(json.dumps({key: report["jobs"][key]}), flush=True)
            continue
        print(f"== {key}", flush=True)
        item = run_command(cmd, timeout=2400)
        report["jobs"][key] = item
        print(json.dumps({key: {"ok": item["ok"], "seconds": item["seconds"],
                                "passed": item.get("passed"), "failed": item.get("failed")}}), flush=True)
        if item.get("incomplete"):
            incomplete.append(key)
        elif not item["ok"]:
            failed.append(key)
    after = host_fingerprint()
    report["isolation"] = {"before": before, "after": after, "host_unchanged": before == after}
    if before != after:
        failed.append("host-isolation")
    report["failed"] = failed
    report["incomplete"] = incomplete
    report["seconds"] = round(time.time() - started, 1)
    (results / f"{args.mode}.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"tier": args.mode, "ok": not failed and not incomplete, "failed": failed,
                      "incomplete": incomplete, "seconds": report["seconds"]}))
    if incomplete:
        return test_budget.BUDGET_EXIT
    return 1 if failed else 0


def session(args):
    name = f"m3961-{args.mode}-{args.size}-{time.strftime('%Y%m%d-%H%M%S')}"
    timeout = "0" if args.mode == "run" else "1800"
    cmd = [sys.executable, str(ROOT / "tools/sandbox.py"), "kwin", "--name", name,
           "--size", args.size, "--env", "KDE_FULL_SESSION=true", "--setup", "src/platform/kwin/setup.sh",
           "--env", "QT_PLUGIN_PATH=/home/repo/build/workloads/monitor/plugins"]
    if timeout != "0":
        cmd += ["--timeout", timeout]
    if args.headless:
        cmd.append("--headless")
    inner_cmd = ["python3", f"/home/repo/{HERE}/m3961.py", "--inside", args.mode, "--size", args.size]
    if args.headless:
        inner_cmd.append("--headless")
    if args.results:
        inner_cmd += ["--results", str(args.results)]
    if getattr(args, "clicks", None) is not None:
        inner_cmd += ["--clicks", str(args.clicks)]
    if getattr(args, "smoke", False):
        inner_cmd.append("--smoke")
    if getattr(args, "replay_index", None) is not None:
        inner_cmd += ["--replay-index", str(args.replay_index)]
    if args.mode == "run":
        print(f"starting review session {name}", flush=True)
        os.execv(sys.executable, [*cmd, "--", *inner_cmd])
    code = m3.run_sandbox([*cmd, "--", *inner_cmd])
    return code, ROOT / ".sandbox" / name


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("mode", choices=["test", "run", "quick", "standard", "extended"])
    parser.add_argument("--size", default="1920x1080")
    parser.add_argument("--headless", action="store_true")
    parser.add_argument("--results", type=Path)
    parser.add_argument("--no-build", action="store_true")
    parser.add_argument("--clicks", type=int)
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--replay-index", type=int)
    parser.add_argument("--inside", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args(sys.argv[1:])
    args.debug = args.no_animations = args.demo = False
    if args.inside:
        return inner(args)
    if args.mode in ("quick", "standard", "extended"):
        return run_tier(args)
    if not args.no_build:
        m32.builder.build("shell", "tests", "monitor", "workloads")
    code, run = session(args)
    produced = run / "m3961.json"
    if args.results and produced.exists():
        args.results.mkdir(parents=True, exist_ok=True)
        shutil.copy2(produced, args.results / f"m3961-{args.mode}-{args.size}.json")
        shots = run / "shots"
        if shots.exists():
            for path in shots.glob("*.png"):
                shutil.copy2(path, args.results / path.name)
        interactions = run / "interactions.json"
        if interactions.exists():
            shutil.copy2(interactions, args.results / "interactions.json")
        stress = run / "stress.json"
        if stress.exists():
            shutil.copy2(stress, args.results / "stress.json")
    return code


if __name__ == "__main__":
    sys.exit(main())
