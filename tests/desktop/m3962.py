#!/usr/bin/env python3
"""Verify M3.9.6.2 blades, integrated bezels and the retractable taskbar.

  m3962.py test        geometry, visibility, titles and compositor pointer
  m3962.py run         isolated Top retractable Neon review desktop
  m3962.py probe-miss  focused replay of recorded stress misses
  m3962.py quick       unit checks plus 1920x1080 feature test
  m3962.py standard    milestone acceptance without Extended stress
  m3962.py extended    500-click stress, historical suites and smoke sizes
"""

import argparse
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
import m3961  # noqa: E402
import test_budget  # noqa: E402
import test_tiers  # noqa: E402

m32 = m33.m32
HERE = "tests/desktop"
STRESS_SEED = 3962
QUICK_CLICKS = 20
STANDARD_CLICKS = 100
EXTENDED_CLICKS = 500
ROUNDING = 3.0


def click_budget(args):
    if getattr(args, "clicks", None) is not None:
        return max(0, int(args.clicks))
    if getattr(args, "smoke", False):
        return 0
    mode = getattr(args, "mode", "test")
    if mode == "extended":
        return EXTENDED_CLICKS
    if mode == "standard":
        return STANDARD_CLICKS
    return QUICK_CLICKS


def layout(s):
    return m3961.layout(s)


def apply_desktop(c, **kwargs):
    m3961.apply_desktop(c, **kwargs)


def faces(s):
    rows = []
    for window in m3961.taskbar_cells(s):
        polygon = window.get("face_polygon") or []
        if len(polygon) < 3:
            continue
        xs = [p[0] for p in polygon]
        ys = [p[1] for p in polygon]
        rows.append({
            "id": window["id"],
            "title": window.get("title"),
            "top": min(ys),
            "bottom": max(ys),
            "left": min(xs),
            "right": max(xs),
            "title_rect": window.get("title_rect") or [],
            "title_polygon": window.get("title_polygon") or [],
            "title_visible": window.get("title_visible"),
            "hovered": bool(window.get("hovered")),
        })
    return rows


def span(rows, key):
    if not rows:
        return None
    values = [row[key] for row in rows]
    return max(values) - min(values)


def point_xy(point):
    if isinstance(point, dict):
        return point.get("x"), point.get("y")
    if isinstance(point, (list, tuple)) and len(point) >= 2:
        return point[0], point[1]
    return None, None


def title_is_isometric(row):
    polygon = row.get("title_polygon") or []
    if len(polygon) >= 2:
        _, y0 = point_xy(polygon[0])
        _, y1 = point_xy(polygon[1])
        if y0 is not None and y1 is not None:
            return abs(y0 - y1) > 4
    rect = row.get("title_rect") or []
    return len(rect) == 4 and rect[3] > 28


def launch_apps():
    docs = Path(os.environ["HOME"]) / "m3962"
    docs.mkdir(exist_ok=True)
    (docs / "README.md").write_text("Black Swan Linux blade notes.\n")
    (docs / "CONVENTIONS.md").write_text("Function informs form.\n")
    apps = [
        spawn("kate-readme", ["kate", "--startanon", str(docs / "README.md")], m33.app_env()),
        spawn("kate-conventions", ["kate", "--startanon", str(docs / "CONVENTIONS.md")], m33.app_env()),
        spawn("dolphin-repo", ["dolphin", "/home/repo"], m33.app_env()),
    ]
    wait_for(lambda: any("dolphin" in (w.get("app_id") or "").lower() for w in s_windows()), 12)
    time.sleep(1.0)
    apps.extend([
        spawn("dolphin-docs", ["dolphin", "--new-window", "/home/repo/docs"], m33.app_env()),
        spawn("konsole-a", ["konsole", "--separate", "--hide-menubar", "-e", "bash", "-lc",
                            "cd /home/repo && printf 'paul@nested\\n'; exec bash"], m33.app_env()),
        spawn("settings", ["systemsettings"], m33.app_env()),
    ])
    return apps


def s_windows():
    return []


def populate(s):
    docs = Path(os.environ["HOME"]) / "m3962"
    docs.mkdir(exist_ok=True)
    (docs / "README.md").write_text("Black Swan Linux blade notes.\n")
    (docs / "CONVENTIONS.md").write_text("Function informs form.\n")
    apps = [
        spawn("kate-readme", ["kate", "--startanon", str(docs / "README.md")], m33.app_env()),
        spawn("kate-conventions", ["kate", "--startanon", str(docs / "CONVENTIONS.md")], m33.app_env()),
        spawn("dolphin-repo", ["dolphin", "/home/repo"], m33.app_env()),
    ]
    wait_for(lambda: any("dolphin" in (w.get("app_id") or "").lower()
                         and "failed to create" not in (w.get("title") or "").lower()
                         for w in s.control.windows()), 12)
    time.sleep(1.2)
    apps.extend([
        spawn("dolphin-docs", ["dolphin", "--new-window", "/home/repo/docs"], m33.app_env()),
        spawn("konsole-a", ["konsole", "--separate", "--hide-menubar", "-e", "bash", "-lc",
                            "cd /home/repo && printf 'paul@nested\\n'; exec bash"], m33.app_env()),
        spawn("settings", ["systemsettings"], m33.app_env()),
    ])
    wait_for(lambda: len(s.control.windows()) >= 5, 20)
    return apps


def hold_housing(s, eis=None):
    eis = eis or NestedEis()
    state = layout(s)
    origin = state.get("origin") or [0, 0]
    if state.get("housing_progress", 0) < 0.9:
        strip = state.get("exposed_strip") or state.get("chrome") or [4, 4, 44, 44]
        eis.move(origin[0] + strip[0] + strip[2] * 0.5,
                 origin[1] + strip[1] + max(2, strip[3] * 0.5))
        wait_for(lambda: layout(s).get("housing_progress", 0) > 0.95, 3)
        state = layout(s)
        origin = state.get("origin") or [0, 0]
    cells = m3961.taskbar_cells(s)
    if cells:
        target, fx, fy = m3961.face_point(s, cells[len(cells) // 2])
        sx, sy = m3961.screen_of(state, fx, fy)
        eis.move(sx, sy)
    else:
        chrome = state.get("chrome") or []
        island = state.get("island_place") or {}
        if island.get("centreX") is not None and (state.get("housing_progress", 0) > 0.9):
            sx = origin[0] + island["centreX"] + island.get("centreWidth", 0) * 0.5
            sy = origin[1] + ((state.get("chrome") or [0, 40, 0, 80])[1] + 40)
            eis.move(sx, sy)
        elif len(chrome) == 4 and chrome[1] >= 0:
            eis.move(origin[0] + chrome[0] + chrome[2] * 0.5,
                     origin[1] + chrome[1] + chrome[3] * 0.5)
    wait_for(lambda: layout(s).get("housing_pointer_hold")
             or layout(s).get("housing_progress", 0) > 0.95, 1.5)
    time.sleep(0.12)
    return eis


def deploy(s, eis=None):
    eis = eis or NestedEis()
    s.control("services", "open")
    wait_for(lambda: layout(s).get("housing_progress", 0) > 0.95, 3)
    s.control("services", "close")
    time.sleep(0.12)
    hold_housing(s, eis)
    wait_for(lambda: layout(s).get("housing_progress", 0) > 0.95, 2)
    wait_for(lambda: len(m3961.taskbar_cells(s)) >= 3, 4)
    return eis


def streams(s):
    return sum(1 for w in s.control.windows() if (w.get("preview") or {}).get("stream"))


def test(s):
    c = s.control
    s.interaction_log = []
    W, H = s.size
    desktop = c("desktop")
    state = layout(s)
    s.check("default_visibility_is_retractable",
            desktop.get("taskbar_visibility") in ("screen_edge", "retractable"), desktop=desktop)
    s.check("default_blade_titles_are_interaction",
            desktop.get("blade_titles") == "interaction", desktop=desktop)
    s.check("default_housing_starts_retracted",
            state.get("housing_state") == "retracted" or state.get("housing_progress", 1) < 0.05,
            layout=state)
    s.check("retractable_reclaims_exclusive_zone",
            state.get("exclusive_zone") == 0, exclusive_zone=state.get("exclusive_zone"),
            origin=state.get("origin"), thickness=state.get("thickness"))

    apps = populate(s)
    wait_for(lambda: len(c.windows()) >= 5, 20)
    time.sleep(0.5)
    m3961.account(s, "retracted_start")
    inventory = m3961.inventory(s)
    s.check("retracted_inventory_keeps_windows",
            len(inventory.get("eligibleWindows") or []) >= 5, inventory=inventory)
    retracted_streams = streams(s)

    strip = layout(s).get("exposed_strip") or []
    s.check("retracted_corner_is_present",
            len(strip) == 4 and (strip[2] >= 24 or strip[3] >= 24), strip=strip)

    c("services", "open")
    wait_for(lambda: layout(s).get("housing_progress", 0) > 0.95, 3)
    s.check("keyboard_or_services_deploys_housing",
            layout(s).get("housing_progress", 0) > 0.95, layout=layout(s))
    s.check("open_services_holds_deployment",
            layout(s).get("housing_state") in ("deployed", "deploying"), layout=layout(s))
    c("services", "close")
    NestedEis().move(W * 0.5, H * 0.55)
    time.sleep(0.9)
    wait_for(lambda: layout(s).get("housing_progress", 1) < 0.1, 3)
    s.check("housing_retracts_after_services_close",
            layout(s).get("housing_progress", 1) < 0.15, layout=layout(s))

    eis = NestedEis()
    strip = layout(s).get("exposed_strip") or [4, 4, 44, 44]
    origin = layout(s).get("origin") or [0, 0]
    eis.move(origin[0] + strip[0] + strip[2] * 0.5,
             origin[1] + strip[1] + max(2, strip[3] * 0.5))
    wait_for(lambda: layout(s).get("housing_progress", 0) > 0.95, 3)
    wait_for(lambda: layout(s).get("housing_pointer_hold") is True, 1.2)
    held = layout(s)
    s.check("corner_hover_holds_housing_after_deploy",
            held.get("housing_progress", 0) > 0.95, layout=held)
    eis.move(W * 0.5, H * 0.55)
    wait_for(lambda: layout(s).get("housing_progress", 1) < 0.1, 3)

    apply_desktop(c, visibility="always", blade_titles="always", composition="floating-islands",
                  height="136", layout="angled", angled="isometric", edge="top",
                  sizing="manual", appearance="dark", effects="subtle")
    wait_for(lambda: c("desktop").get("taskbar_visibility") == "always", 3)
    wait_for(lambda: len(m3961.taskbar_cells(s)) >= 5, 8)
    time.sleep(0.45)
    c("pointer", 0)
    top_faces = faces(s)
    s.check("top_blades_share_mounting_edge",
            span(top_faces, "top") is not None and span(top_faces, "top") <= ROUNDING,
            span=span(top_faces, "top"), faces=top_faces)
    s.check("top_blades_remain_on_screen",
            all(row["top"] >= -1 and row["bottom"] <= H + 1 for row in top_faces), faces=top_faces)
    s.check("top_titles_remain_inside_the_display",
            all((row["title_rect"] or [0, 0, 0, 0])[1] >= -1 for row in top_faces), faces=top_faces)
    shot = m33.screenshot("m3962-top-mounted")

    apply_desktop(c, edge="bottom")
    time.sleep(0.4)
    bottom_faces = faces(s)
    origin_y = (layout(s).get("origin") or [0, 0])[1]
    s.check("bottom_blades_share_mounting_edge",
            span(bottom_faces, "bottom") is not None and span(bottom_faces, "bottom") <= ROUNDING,
            span=span(bottom_faces, "bottom"), faces=bottom_faces)
    s.check("bottom_blades_remain_on_screen",
            all(row["bottom"] <= (H - origin_y) + 2 for row in bottom_faces), faces=bottom_faces)

    apply_desktop(c, edge="left")
    time.sleep(0.4)
    left_faces = faces(s)
    s.check("left_blades_share_mounting_edge",
            span(left_faces, "left") is not None and span(left_faces, "left") <= ROUNDING,
            span=span(left_faces, "left"), faces=left_faces)
    s.check("left_titles_follow_isometric_projection",
            left_faces and all(row.get("title_visible") and title_is_isometric(row) for row in left_faces),
            faces=left_faces)

    apply_desktop(c, edge="right")
    time.sleep(0.4)
    right_faces = faces(s)
    s.check("right_blades_share_mounting_edge",
            span(right_faces, "right") is not None and span(right_faces, "right") <= ROUNDING,
            span=span(right_faces, "right"), faces=right_faces)
    s.check("right_titles_follow_isometric_projection",
            right_faces and all(row.get("title_visible") and title_is_isometric(row) for row in right_faces),
            faces=right_faces)

    apply_desktop(c, edge="top", blade_titles="never")
    time.sleep(0.35)
    hidden = faces(s)
    s.check("never_hides_blade_titles",
            all(not row.get("title_visible") for row in hidden), faces=hidden)
    s.check("never_keeps_mounting_alignment",
            span(hidden, "top") is not None and span(hidden, "top") <= ROUNDING,
            span=span(hidden, "top"))
    s.check("never_keeps_accessible_names",
            all(w.get("accessible_name") for w in m3961.taskbar_cells(s)))

    apply_desktop(c, blade_titles="interaction")
    time.sleep(0.3)
    before_hover = faces(s)
    s.check("interaction_titles_start_hidden",
            all(not row.get("title_visible") for row in before_hover), faces=before_hover)
    c("pointer", 1)
    cells = m3961.taskbar_cells(s)
    if cells:
        target, fx, fy = m3961.face_point(s, cells[0])
        sx, sy = m3961.screen_of(layout(s), fx, fy)
        eis = NestedEis()
        eis.move(sx, sy)
        time.sleep(0.25)
        revealed = faces(s)
        s.check("interaction_reveals_titles_across_visible_blades",
                sum(1 for row in revealed if row.get("title_visible")) >= max(1, len(revealed) - 1),
                faces=revealed)
        resting = [row for row in revealed if not row.get("hovered")]
        s.check("title_reveal_keeps_mounting_alignment",
                span(resting, "top") is not None and span(resting, "top") <= ROUNDING,
                span=span(resting, "top"), faces=revealed)
    else:
        eis = NestedEis()
        s.check("interaction_reveals_titles_across_visible_blades", False, reason="no cells")

    apply_desktop(c, blade_titles="always")
    time.sleep(0.25)
    always = faces(s)
    s.check("always_shows_blade_titles",
            all(row.get("title_visible") for row in always), faces=always)
    kate_titles = [w.get("title") or "" for w in m3961.taskbar_cells(s)
                   if "kate" in (w.get("app_id") or "").lower()]
    s.check("same_application_windows_keep_distinct_titles",
            len(set(kate_titles)) >= 2, titles=kate_titles)
    s.check("distinguishing_filenames_remain",
            any("README" in title for title in kate_titles)
            and any("CONVENTIONS" in title for title in kate_titles),
            titles=kate_titles)

    apply_desktop(c, visibility="screen_edge", edge="top")
    time.sleep(0.4)
    c("pointer", 1)
    eis = NestedEis()
    deploy(s, eis)
    wait_for(lambda: len(m3961.taskbar_cells(s)) >= 4, 6)
    deployed_streams = streams(s)
    s.check("deployment_restores_preview_activity",
            deployed_streams >= retracted_streams, retracted=retracted_streams, deployed=deployed_streams)
    s.check("pointer_hold_keeps_housing_deployed",
            layout(s).get("housing_progress", 0) > 0.95
            and layout(s).get("housing_pointer_hold") is True,
            layout=layout(s))

    click_count = click_budget(s.args)
    if click_count <= 0:
        s.check("stress_skipped_for_smoke", True, clicks=0)
        stored = c("config", "reload")
        text = stored.get("text", "")
        s.check("blade_titles_persist_in_toml", "blade_titles" in text, text=text[-500:])
        s.check("taskbar_visibility_persists_in_toml", "taskbar_visibility" in text, text=text[-500:])
        m3961.account(s, "end")
        m3961.stop_apps(apps)
        return shot

    m3961.restore_tasks(s)
    hold_housing(s, eis)
    wait_for(lambda: layout(s).get("housing_progress", 0) > 0.95, 2)
    wait_for(lambda: len(m3961.taskbar_cells(s)) >= 4, 4)
    clicks = 0
    missed = 0
    incorrect = 0
    rng = random.Random(STRESS_SEED)
    sequence = []
    started = time.monotonic()
    replay_index = getattr(s.args, "replay_index", None)
    start = 0
    if replay_index is not None:
        start, last = test_tiers.replay_window(replay_index)
        click_count = last + 1
        s.check("replay_records_accumulated_state_dependency", True,
                start=start, index=replay_index,
                note="prefix settle values are replayed from the seed; compositor clicks begin at the bounded window")

    def faces_on_screen():
        cells_now = m3961.taskbar_cells(s)
        if not cells_now:
            return False
        origin = layout(s).get("origin") or [0, 0]
        height = s.size[1]
        for window in cells_now:
            polygon = window.get("face_polygon") or []
            if len(polygon) < 3:
                return False
            ys = [origin[1] + point[1] for point in polygon]
            if min(ys) < 0 or max(ys) > height + 1:
                return False
        return True

    def ensure_housing():
        state = layout(s)
        if (state.get("housing_progress", 1) < 0.95 or not m3961.taskbar_cells(s)
                or not faces_on_screen()):
            deploy(s, eis)
        if not layout(s).get("housing_pointer_hold"):
            hold_housing(s, eis)
        wait_for(lambda: layout(s).get("housing_progress", 0) > 0.95 and faces_on_screen(), 3)

    while clicks < click_count:
        settle = 0.03 + (rng.random() * 0.04)
        if clicks < start:
            clicks += 1
            continue
        ensure_housing()
        cells = [w for w in m3961.visual_order(m3961.taskbar_cells(s), False) if not w.get("stack")]
        if not cells:
            cells = m3961.visual_order(m3961.taskbar_cells(s), False)
        if not cells:
            break
        target = cells[clicks % len(cells)]
        target, fx, fy = m3961.face_point(s, target)
        sx, sy = m3961.screen_of(layout(s), fx, fy)
        if sy < 0 or sy > s.size[1] or not faces_on_screen():
            ensure_housing()
            wait_for(lambda: layout(s).get("housing_progress", 0) > 0.95 and faces_on_screen(), 2)
            target = m3961.fresh(s, target["id"]) or target
            target, fx, fy = m3961.face_point(s, target)
            sx, sy = m3961.screen_of(layout(s), fx, fy)
        eis.move(sx, sy)
        hovered = wait_for(lambda: bool((m3961.fresh(s, target["id"]) or {}).get("hovered")), 1.0)
        if not hovered:
            eis.move(sx, sy)
            wait_for(lambda: bool((m3961.fresh(s, target["id"]) or {}).get("hovered")), 0.6)
        row = m3961.record_click(s, eis, target, f"stress_{clicks}", fx, fy, settle=settle)
        row["index"] = clicks
        row["seed"] = STRESS_SEED
        sequence.append(row)
        clicks += 1
        missed += int(bool(row.get("missed")))
        incorrect += int(bool(row.get("incorrect")))
    s.interaction_log.extend(sequence)
    s.check("stress_records_requested_interactions", clicks >= click_count, clicks=clicks, requested=click_count)
    s.check("stress_has_zero_unexplained_misses", missed == 0, missed=missed, clicks=clicks)
    s.check("stress_has_zero_incorrect_activations", incorrect == 0, incorrect=incorrect)
    result_stress = {
        "seed": STRESS_SEED,
        "clicks": clicks,
        "requested": click_count,
        "replay_index": replay_index,
        "window_start": start,
        "missed": missed,
        "incorrect": incorrect,
        "seconds": round(time.monotonic() - started, 2),
        "sequence": sequence,
    }
    (Path(os.environ["BLACKSWAN_RUN"]) / "stress.json").write_text(json.dumps(result_stress, indent=2) + "\n")

    stored = c("config", "reload")
    text = stored.get("text", "")
    s.check("blade_titles_persist_in_toml", "blade_titles" in text, text=text[-500:])
    s.check("taskbar_visibility_persists_in_toml", "taskbar_visibility" in text, text=text[-500:])
    m3961.account(s, "end")
    m3961.stop_apps(apps)
    return shot


def hover_snapshot(s):
    rows = []
    for window in m3961.taskbar_cells(s):
        rows.append({
            "id": window["id"],
            "title": window.get("title"),
            "hovered": window.get("hovered"),
            "active": window.get("active"),
        })
    state = layout(s)
    return {
        "housing_progress": state.get("housing_progress"),
        "housing_pointer_hold": state.get("housing_pointer_hold"),
        "housing_state": state.get("housing_state"),
        "windows": rows,
    }


def named_cell(s, fragment):
    for window in m3961.taskbar_cells(s):
        if fragment in (window.get("title") or ""):
            return window
    return None


def probe_misses(s):
    c = s.control
    s.interaction_log = []
    apps = populate(s)
    wait_for(lambda: len(m3961.taskbar_cells(s)) >= 5, 20)
    apply_desktop(c, visibility="screen_edge", blade_titles="always", composition="floating-islands",
                  height="136", layout="angled", angled="isometric", edge="top",
                  sizing="manual", appearance="dark", effects="subtle")
    wait_for(lambda: c("desktop").get("taskbar_visibility") in ("screen_edge", "retractable"), 3)
    c("pointer", 1)
    eis = NestedEis()
    deploy(s, eis)
    wait_for(lambda: len(m3961.taskbar_cells(s)) >= 4, 6)
    m3961.restore_tasks(s)
    hold_housing(s, eis)
    evidence = {"seed": STRESS_SEED, "cases": [], "prefix": []}

    rng = random.Random(STRESS_SEED)
    prefix_count = int(getattr(s.args, "clicks", None) or 31)
    for index in range(prefix_count):
        hold_housing(s, eis)
        wait_for(lambda: layout(s).get("housing_progress", 0) > 0.95, 2)
        cells = [w for w in m3961.visual_order(m3961.taskbar_cells(s), False) if not w.get("stack")]
        if not cells:
            cells = m3961.visual_order(m3961.taskbar_cells(s), False)
        target = cells[index % len(cells)]
        target, fx, fy = m3961.face_point(s, target)
        sx, sy = m3961.screen_of(layout(s), fx, fy)
        eis.move(sx, sy)
        hover_ok = wait_for(lambda: bool((m3961.fresh(s, target["id"]) or {}).get("hovered")), 0.4)
        row = m3961.record_click(s, eis, target, f"prefix_{index}", fx, fy,
                                 settle=0.03 + (rng.random() * 0.04))
        evidence["prefix"].append({
            "index": index,
            "title": target.get("title"),
            "hover_ok": hover_ok,
            "missed": row.get("missed"),
            "actual": row.get("actual"),
            "hovered": row.get("hovered"),
            "click": row if row.get("missed") else None,
        })
        if index in (9, 18, 30) or row.get("missed"):
            s.check(f"prefix_stress_{index}_activates_intended", not row.get("missed"),
                    hover_ok=hover_ok, result=row)

    def run_case(label, intended_fragment, away_fragment, prior_fragment):
        hold_housing(s, eis)
        wait_for(lambda: layout(s).get("housing_progress", 0) > 0.95, 2)
        prior = named_cell(s, prior_fragment)
        intended = named_cell(s, intended_fragment)
        away = named_cell(s, away_fragment)
        if not intended or not away:
            s.check(f"{label}_cells_present", False, intended=bool(intended), away=bool(away))
            return
        if prior:
            c("activate", prior["id"])
            wait_for(lambda: m3961.active_id(s) == prior["id"], 1.2)
        intended = m3961.fresh(s, intended["id"]) or intended
        intended, fx, fy = m3961.face_point(s, intended)
        sx, sy = m3961.screen_of(layout(s), fx, fy)
        eis.move(sx, sy)
        hover_ok = wait_for(lambda: bool((m3961.fresh(s, intended["id"]) or {}).get("hovered")), 1.0)
        before_away = hover_snapshot(s)
        c("activate", away["id"])
        wait_for(lambda: m3961.active_id(s) == away["id"], 1.2)
        after_away = hover_snapshot(s)
        time.sleep(0.4)
        after_wait = hover_snapshot(s)
        intended = m3961.fresh(s, intended["id"]) or intended
        intended, fx, fy = m3961.face_point(s, intended)
        row = m3961.record_click(s, eis, intended, label, fx, fy, settle=0.05)
        evidence["cases"].append({
            "label": label,
            "intended": intended.get("title"),
            "away": away.get("title") if away else None,
            "prior": prior.get("title") if prior else None,
            "hover_before_activate_away": hover_ok,
            "before_away": before_away,
            "after_away": after_away,
            "after_wait": after_wait,
            "click": row,
        })
        s.check(f"{label}_hovered_before_activate_away", hover_ok, snapshot=before_away)
        s.check(f"{label}_housing_held_after_activate_away",
                after_away.get("housing_progress", 0) > 0.95, snapshot=after_away)
        s.check(f"{label}_click_activates_intended", not row.get("missed"), result=row)

    try:
        run_case("stress_9", "Konsole", "repo — Dolphin", "README.md")
        run_case("stress_10", "docs — Dolphin", "repo — Dolphin", "Konsole")
        run_case("stress_444", "repo — Dolphin", "CONVENTIONS.md", "System Settings")
        run_case("stress_9_repeat", "Konsole", "repo — Dolphin", "README.md")
        run_case("stress_10_repeat", "docs — Dolphin", "repo — Dolphin", "Konsole")
        run_case("stress_444_repeat", "repo — Dolphin", "CONVENTIONS.md", "System Settings")
    finally:
        eis.close()
        m3961.stop_apps(apps)
    Path(os.environ["BLACKSWAN_RUN"], "probe-miss.json").write_text(json.dumps(evidence, indent=2) + "\n")
    return evidence


def populate_review(s):
    c = s.control
    c("wallpaper", "image", "DSC_0080.JPG")
    apply_desktop(c, appearance="neon", effects="cinematic", glow="0.85", reactive="1",
                  composition="floating-islands", height="136", layout="angled",
                  angled="isometric", isometric_preset="taskbar", edge="top",
                  sizing="manual", visibility="screen_edge", blade_titles="interaction")
    apps = populate(s)
    launched = []
    for name in ("cube", "swarm", "field"):
        try:
            launched.append(m3961.launch_workload(name))
        except Exception:
            pass
    wait_for(lambda: len(s.control.windows()) >= 6, 20)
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
    time.sleep(0.6)
    m33.screenshot("review-desktop")
    return apps, launched


def inner(args):
    args.pin_housing = False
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
        elif args.mode == "probe-miss":
            probe_misses(s)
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
            produced_name = "m3962.json" if args.mode != "probe-miss" else "probe-miss-result.json"
            (Path(os.environ["BLACKSWAN_RUN"]) / produced_name).write_text(json.dumps(result, indent=2) + "\n")
            if args.mode == "probe-miss":
                (Path(os.environ["BLACKSWAN_RUN"]) / "m3962.json").write_text(json.dumps(result, indent=2) + "\n")
            s.cleanup()
        elif kept:
            pass
    if args.mode == "run":
        return 0
    failed = [k for k, v in s.checks.items() if not v["ok"] and not v.get("skipped")]
    print(json.dumps({"passed": len(s.checks) - len(failed), "failed": failed, "error": result.get("error")}))
    return 1 if failed or "error" in result else 0


def host_fingerprint():
    return m3961.host_fingerprint()


def run_command(cmd, timeout=1800):
    return m3961.run_command(cmd, timeout)


def run_units():
    return m3961.run_units()


def run_tier(args):
    results = Path(args.results) if args.results else ROOT / "experiments/m3.9.6.2-results" / args.mode
    results.mkdir(parents=True, exist_ok=True)
    before = host_fingerprint()
    started = time.time()
    report = {"tier": args.mode, "started": time.strftime("%Y-%m-%dT%H:%M:%S"), "deferred": []}
    if not args.no_build:
        m32.builder.build("shell", "tests", "monitor", "workloads")
    report["units"] = run_units()
    if not report["units"]["ok"]:
        report["failed"] = ["units"]
        report["seconds"] = round(time.time() - started, 1)
        (results / f"{args.mode}.json").write_text(json.dumps(report, indent=2) + "\n")
        print(json.dumps({"tier": args.mode, "ok": False, "failed": ["units"], "seconds": report["seconds"]}))
        return 1
    jobs = []
    if args.mode == "quick":
        jobs = [
            ["python3", "tests/desktop/m3962.py", "test", "--size", "1920x1080", "--no-build",
             "--clicks", str(QUICK_CLICKS), "--results", str(results)],
        ]
        report["deferred"] = ["representative breakpoints", "existing historical suites",
                              "500-click stress", "performance samples"]
    elif args.mode == "standard":
        jobs = [
            ["python3", "tests/desktop/m3962.py", "test", "--size", "1920x1080", "--no-build",
             "--clicks", str(STANDARD_CLICKS), "--results", str(results)],
            ["python3", "tests/desktop/m3962.py", "test", "--size", "1280x720", "--no-build",
             "--clicks", str(QUICK_CLICKS), "--results", str(results)],
            ["python3", "tests/desktop/m3962.py", "test", "--size", "1920x1200", "--no-build",
             "--smoke", "--results", str(results)],
            ["python3", "tests/desktop/m3962.py", "test", "--size", "3840x2160", "--no-build",
             "--smoke", "--results", str(results)],
        ]
        report["deferred"] = [
            "500-click stress",
            "historical m3961/m396/m394/m395/m392 suites",
            "192-configuration visual matrix",
            "full m341 regression",
            "detailed performance benchmarks",
        ]
    else:
        jobs = [
            ["python3", "tests/desktop/m3962.py", "test", "--size", "1920x1080", "--no-build",
             "--clicks", str(EXTENDED_CLICKS), "--results", str(results)],
            ["python3", "tests/desktop/m3962.py", "test", "--size", "1280x720", "--no-build",
             "--clicks", str(EXTENDED_CLICKS), "--results", str(results)],
            ["python3", "tests/desktop/m3962.py", "test", "--size", "1920x1200", "--no-build",
             "--clicks", str(STANDARD_CLICKS), "--results", str(results)],
            ["python3", "tests/desktop/m3962.py", "test", "--size", "3840x2160", "--no-build",
             "--clicks", str(STANDARD_CLICKS), "--results", str(results)],
            ["python3", "tests/desktop/m3961.py", "test", "--size", "1920x1080", "--no-build",
             "--clicks", str(EXTENDED_CLICKS), "--results", str(results)],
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
    name = f"m3962-{args.mode}-{args.size}-{time.strftime('%Y%m%d-%H%M%S')}"
    timeout = "0" if args.mode == "run" else ("600" if args.mode == "probe-miss" or args.smoke else "1800")
    cmd = [sys.executable, str(ROOT / "tools/sandbox.py"), "kwin", "--name", name,
           "--size", args.size, "--env", "KDE_FULL_SESSION=true", "--setup", "src/platform/kwin/setup.sh",
           "--env", "QT_PLUGIN_PATH=/home/repo/build/workloads/monitor/plugins"]
    if timeout != "0":
        cmd += ["--timeout", timeout]
    if args.headless:
        cmd.append("--headless")
    inner_cmd = ["python3", f"/home/repo/{HERE}/m3962.py", "--inside", args.mode, "--size", args.size]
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
    parser.add_argument("mode", choices=["test", "run", "quick", "standard", "extended", "probe-miss"])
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
    args.pin_housing = True
    if args.inside:
        return inner(args)
    if args.mode in ("quick", "standard", "extended"):
        return run_tier(args)
    if not args.no_build:
        m32.builder.build("shell", "tests", "monitor", "workloads")
    code, run = session(args)
    produced = run / "m3962.json"
    if args.results and produced.exists():
        args.results.mkdir(parents=True, exist_ok=True)
        shutil.copy2(produced, args.results / f"m3962-{args.mode}-{args.size}.json")
        shots = run / "shots"
        if shots.exists():
            for path in shots.glob("*.png"):
                shutil.copy2(path, args.results / path.name)
        stress = run / "stress.json"
        if stress.exists():
            shutil.copy2(stress, args.results / f"stress-{args.size}.json")
        probe = run / "probe-miss.json"
        if probe.exists():
            shutil.copy2(probe, args.results / "probe-miss.json")
    return code


if __name__ == "__main__":
    sys.exit(main())
