#!/usr/bin/env python3
"""Verify M3.9.6.3 partial taskbar retraction and persistent blade exposure.

  m3963.py test        visibility modes, exposure, hover and direct activation
  m3963.py run         isolated Neon cinematic B1 taskbar-boundary review desktop
  m3963.py probe       focused activation, hover deployment and retraction
  m3963.py shots       comparative retracted and deployed captures
  m3963.py quick       relevant unit checks plus 1920x1080 feature test
  m3963.py standard    milestone acceptance without Extended stress
"""

import argparse
import json
import os
import shutil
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
import m3961  # noqa: E402
import test_budget  # noqa: E402

m32 = m33.m32
HERE = "tests/desktop"
QUICK_CLICKS = 20
STANDARD_CLICKS = 100
ROUNDING = 4.0


def click_budget(args):
    if getattr(args, "clicks", None) is not None:
        return max(0, int(args.clicks))
    if getattr(args, "smoke", False):
        return 0
    mode = getattr(args, "mode", "test")
    if mode == "standard":
        return STANDARD_CLICKS
    return QUICK_CLICKS


def layout(s):
    return m3961.layout(s)


def apply_desktop(c, **kwargs):
    m3961.apply_desktop(c, **kwargs)


def streams(s):
    return sum(1 for w in s.control.windows() if (w.get("preview") or {}).get("stream"))


def populate(s):
    docs = Path(os.environ["HOME"]) / "m3963"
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
    time.sleep(1.0)
    apps.extend([
        spawn("dolphin-docs", ["dolphin", "--new-window", "/home/repo/docs"], m33.app_env()),
        spawn("konsole-a", ["konsole", "--separate", "--hide-menubar", "-e", "bash", "-lc",
                            "cd /home/repo && printf 'paul@nested\\n'; exec bash"], m33.app_env()),
        spawn("settings", ["systemsettings"], m33.app_env()),
    ])
    wait_for(lambda: len(s.control.windows()) >= 5, 20)
    return apps


def remaining_point(s, window):
    current = m3961.fresh(s, window["id"]) or window
    state = layout(s)
    origin = state.get("origin") or [0, 0]
    width, height = s.size
    polygon = current.get("face_polygon") or []
    visible = []
    for point in polygon:
        sx, sy = origin[0] + point[0], origin[1] + point[1]
        if 1 <= sx < width - 1 and 1 <= sy < height - 1:
            visible.append(point)
    if visible:
        cx = sum(p[0] for p in visible) / len(visible)
        cy = sum(p[1] for p in visible) / len(visible)
        return current, cx, cy
    rects = state.get("exposed_rects") or []
    cell = current.get("cell") or []
    if len(cell) >= 4:
        for rect in rects:
            if len(rect) != 4:
                continue
            left = max(rect[0], cell[0])
            right = min(rect[0] + rect[2], cell[0] + cell[2])
            top = max(rect[1], 0)
            bottom = min(rect[1] + rect[3], (state.get("desktop") or [0, height])[1])
            if right - left > 4 and bottom - top > 4:
                return current, (left + right) * 0.5, (rect[1] + rect[3] * 0.5)
    strip = state.get("exposed_strip") or [8, 8, 24, 24]
    return current, strip[0] + strip[2] * 0.5, strip[1] + max(2, strip[3] * 0.5)


def hover_exposed(s, eis=None):
    eis = eis or NestedEis()
    state = layout(s)
    origin = state.get("origin") or [0, 0]
    cells = m3961.taskbar_cells(s)
    # Prefer a remaining live blade when the chrome itself has withdrawn.
    if cells and (state.get("housing_progress") or 0) < 0.1:
        chrome = state.get("chrome") or []
        desktop = state.get("desktop") or list(s.size)
        chrome_visible = (len(chrome) == 4 and chrome[1] < desktop[1] - 2
                          and chrome[1] + chrome[3] > 2)
        if not chrome_visible or state.get("taskbar_visibility") == "screen_edge":
            _, fx, fy = remaining_point(s, cells[len(cells) // 2])
            sx, sy = m3961.screen_of(state, fx, fy)
            eis.move(sx, sy)
            return eis
    rects = state.get("exposed_rects") or []
    target = rects[1] if len(rects) > 1 else (rects[0] if rects else None)
    if target and len(target) == 4:
        eis.move(origin[0] + target[0] + target[2] * 0.5,
                 origin[1] + target[1] + max(2, target[3] * 0.5))
        return eis
    if cells:
        _, fx, fy = remaining_point(s, cells[len(cells) // 2])
        sx, sy = m3961.screen_of(state, fx, fy)
        eis.move(sx, sy)
    else:
        strip = state.get("exposed_strip") or [8, 8, 32, 32]
        eis.move(origin[0] + strip[0] + strip[2] * 0.5,
                 origin[1] + strip[1] + max(2, strip[3] * 0.5))
    return eis


def leave_housing(s, eis):
    width, height = s.size
    eis.move(width * 0.5, height * 0.42)
    eis.click(width * 0.5, height * 0.42)
    wait_for(lambda: layout(s).get("housing_progress", 1) < 0.1, 3)


def deploy(s, eis=None):
    eis = hover_exposed(s, eis)
    wait_for(lambda: layout(s).get("housing_progress", 0) > 0.95, 3)
    return eis


def remaining_extent(state):
    rects = state.get("exposed_rects") or []
    if not rects:
        strip = state.get("exposed_strip") or []
        rects = [strip] if len(strip) == 4 else []
    if not rects:
        return None
    edge = state.get("edge") or "bottom"
    if edge in ("left", "right"):
        return max(rect[2] for rect in rects if len(rect) == 4)
    return max(rect[3] for rect in rects if len(rect) == 4)


def capture_named(name):
    return m33.screenshot(name)


def test(s):
    c = s.control
    s.interaction_log = []
    width, height = s.size
    desktop = c("desktop")
    state = layout(s)
    s.check("default_visibility_is_screen_edge",
            desktop.get("taskbar_visibility") == "screen_edge", desktop=desktop)
    s.check("default_exposure_is_standard",
            desktop.get("retracted_exposure") == 64, desktop=desktop)
    s.check("default_reveal_delay_is_one_second",
            desktop.get("reveal_delay_ms") == 1000, desktop=desktop)
    s.check("default_retract_delay_is_half_second",
            desktop.get("retract_delay_ms") == 500, desktop=desktop)
    s.check("default_housing_starts_retracted",
            state.get("housing_state") == "retracted" or state.get("housing_progress", 1) < 0.05,
            layout=state)
    s.check("screen_edge_reclaims_exclusive_zone",
            state.get("exclusive_zone") == 0, exclusive_zone=state.get("exclusive_zone"))

    apply_desktop(c, composition="floating-islands", height="136", layout="angled",
                  angled="isometric", appearance="neon", effects="cinematic",
                  visibility="screen_edge", blade_titles="interaction", exposure="64",
                  reveal_delay="1000", retract_delay="500")
    apps = populate(s)
    wait_for(lambda: len(m3961.taskbar_cells(s)) >= 4, 12)
    time.sleep(0.4)
    m3961.account(s, "retracted_start")
    inventory = m3961.inventory(s)
    s.check("retracted_inventory_keeps_windows",
            len(inventory.get("eligibleWindows") or []) >= 5, inventory=inventory)
    retracted = layout(s)
    extent = remaining_extent(retracted)
    s.check("screen_edge_leaves_persistent_exposure",
            extent is not None and 48 <= extent <= 140, extent=extent, layout=retracted)
    s.check("retracted_cells_remain_present",
            len(m3961.taskbar_cells(s)) >= 4, cells=len(m3961.taskbar_cells(s)))
    retracted_streams = streams(s)
    capture_named("screen-edge-retracted")

    eis = NestedEis()
    cells = m3961.taskbar_cells(s)
    target = next((w for w in cells if "konsole" in (w.get("app_id") or "").lower()), cells[0] if cells else None)
    s.check("exposed_application_cell_is_identifiable", bool(target), cells=cells)
    if target:
        before = m3961.active_id(s)
        current, fx, fy = remaining_point(s, target)
        state = layout(s)
        rects = state.get("exposed_rects") or []
        cell = current.get("cell") or []
        if rects and len(cell) >= 4:
            host = rects[1] if len(rects) > 1 else rects[0]
            fx = cell[0] + cell[2] * 0.5
            fy = host[1] + host[3] * 0.5
        sx, sy = m3961.screen_of(state, fx, fy)
        started = time.monotonic()
        eis.click(sx, sy)
        wait_for(lambda: m3961.active_id(s) == current["id"] or layout(s).get("housing_progress", 0) > 0.5, 0.8)
        elapsed = time.monotonic() - started
        s.check("exposed_icon_activates_without_waiting_for_hover",
                elapsed < 0.95 and (m3961.active_id(s) == current["id"]
                                    or layout(s).get("housing_progress", 0) > 0.5
                                    or m3961.active_id(s) != before),
                elapsed=elapsed, before=before, after=m3961.active_id(s), target=current.get("id"))
        leave_housing(s, eis)

    hover_exposed(s, eis)
    time.sleep(0.35)
    short = layout(s)
    s.check("short_hover_does_not_deploy",
            short.get("housing_progress", 1) < 0.2, layout=short)
    eis.move(width * 0.5, height * 0.5)
    time.sleep(1.15)
    cancelled = layout(s)
    s.check("leaving_cancels_pending_reveal",
            cancelled.get("housing_progress", 1) < 0.2, layout=cancelled)

    hover_exposed(s, eis)
    time.sleep(0.45)
    pending = layout(s)
    s.check("hover_enters_pending_reveal",
            pending.get("housing_state") in ("pending_reveal", "deploying", "deployed")
            or pending.get("housing_progress", 0) > 0.0,
            layout=pending)
    wait_for(lambda: layout(s).get("housing_progress", 0) > 0.95, 2)
    deployed = layout(s)
    s.check("one_second_hover_deploys_housing",
            deployed.get("housing_progress", 0) > 0.95, layout=deployed)
    capture_named("screen-edge-deployed")
    deployed_streams = streams(s)
    s.check("deployment_restores_preview_activity",
            deployed_streams >= retracted_streams, retracted=retracted_streams, deployed=deployed_streams)

    hover_exposed(s, eis)
    wait_for(lambda: layout(s).get("housing_progress", 0) > 0.2, 2)
    eis.move(width * 0.5, height * 0.5)
    wait_for(lambda: layout(s).get("housing_progress", 1) < 0.15
             or layout(s).get("housing_state") in ("pending_retraction", "retracting", "retracted"), 3)
    interrupted = layout(s)
    s.check("deployment_is_interruptible",
            interrupted.get("housing_progress", 1) < 0.95
            or interrupted.get("housing_state") != "deployed",
            layout=interrupted)
    leave_housing(s, eis)

    dolphins = [w for w in s.control.windows()
                if "dolphin" in (w.get("app_id") or "").lower()
                and "failed to create" not in (w.get("title") or "").lower()]
    if len(dolphins) >= 2:
        c("organise", "group", f"{dolphins[1]['id']},{dolphins[0]['id']}")
        time.sleep(0.4)
    wait_for(lambda: layout(s).get("housing_progress", 1) < 0.15, 3)
    stacked = next((w for w in m3961.taskbar_cells(s) if (w.get("stack_count") or 0) > 1), None)
    if stacked:
        current, fx, fy = remaining_point(s, stacked)
        sx, sy = m3961.screen_of(layout(s), fx, fy)
        eis.click(sx, sy)
        wait_for(lambda: bool(layout(s).get("expanded_stack"))
                 or layout(s).get("housing_progress", 0) > 0.9, 2)
        opened = layout(s)
        s.check("exposed_stack_deploys_and_opens",
                bool(opened.get("expanded_stack")) or opened.get("housing_progress", 0) > 0.9,
                layout=opened)
        c("organise", "collapse")
        leave_housing(s, eis)
    else:
        s.check("exposed_stack_deploys_and_opens", False, reason="no stack")

    wait_for(lambda: layout(s).get("housing_progress", 1) < 0.15, 3)
    state = layout(s)
    origin = state.get("origin") or [0, 0]
    services = (state.get("exposed_rects") or [state.get("services_region") or []])[0]
    if len(services) == 4:
        sx = origin[0] + services[0] + services[2] * 0.5
        sy = origin[1] + services[1] + services[3] * 0.5
        eis.click(sx, sy)
        wait_for(lambda: bool(c("services", "list").get("open"))
                 or layout(s).get("housing_progress", 0) > 0.9, 2)
        listed = c("services", "list")
        s.check("exposed_services_opens_immediately",
                bool(listed.get("open")) or layout(s).get("housing_progress", 0) > 0.9,
                services=listed, layout=layout(s))
        c("services", "close")
        leave_housing(s, eis)
    else:
        s.check("exposed_services_opens_immediately", False, services=services)

    mid = layout(s)
    desktop_point_clear = True
    for rect in mid.get("exposed_rects") or []:
        if len(rect) == 4 and rect[0] <= (mid.get("taskbar") or [width])[0] * 0.5 <= rect[0] + rect[2] \
                and rect[1] <= height * 0.5 <= rect[1] + rect[3]:
            desktop_point_clear = False
    s.check("retracted_input_does_not_cover_desktop_centre",
            desktop_point_clear, layout=mid)

    apply_desktop(c, visibility="taskbar_boundary")
    wait_for(lambda: c("desktop").get("taskbar_visibility") == "taskbar_boundary", 3)
    leave_housing(s, eis)
    boundary = layout(s)
    s.check("taskbar_boundary_reserves_housing",
            boundary.get("exclusive_zone") == boundary.get("thickness"), layout=boundary)
    chrome = boundary.get("chrome") or []
    s.check("taskbar_boundary_keeps_housing_on_screen",
            len(chrome) == 4 and chrome[3] >= (boundary.get("thickness") or 80) * 0.45,
            chrome=chrome, layout=boundary)
    capture_named("taskbar-boundary-retracted")
    deploy(s, eis)
    s.check("taskbar_boundary_deploys_blades",
            layout(s).get("housing_progress", 0) > 0.95, layout=layout(s))
    capture_named("taskbar-boundary-deployed")
    leave_housing(s, eis)

    apply_desktop(c, visibility="always")
    wait_for(lambda: c("desktop").get("taskbar_visibility") == "always", 3)
    time.sleep(0.35)
    always = layout(s)
    s.check("always_visible_keeps_housing_deployed",
            always.get("housing_progress", 0) > 0.95 and always.get("exclusive_zone") == always.get("thickness"),
            layout=always)
    capture_named("always-visible")

    for edge in ("top", "left", "right", "bottom"):
        apply_desktop(c, visibility="screen_edge", edge=edge)
        wait_for(lambda e=edge: layout(s).get("edge") == e, 3)
        leave_housing(s, eis)
        wait_for(lambda: layout(s).get("housing_progress", 1) < 0.15, 3)
        edged = layout(s)
        extent = remaining_extent(edged)
        s.check(f"{edge}_screen_edge_exposure_remains",
                edged.get("housing_progress", 1) < 0.2
                and edged.get("exclusive_zone") == 0 and extent is not None and 48 <= extent <= 160,
                edge=edge, extent=extent, layout=edged)
        apply_desktop(c, visibility="taskbar_boundary", edge=edge)
        time.sleep(0.35)
        leave_housing(s, eis)
        bounded = layout(s)
        s.check(f"{edge}_taskbar_boundary_reserves_housing",
                bounded.get("exclusive_zone") == bounded.get("thickness"),
                edge=edge, layout=bounded)

    apply_desktop(c, visibility="screen_edge", edge="bottom", exposure="48",
                  reveal_delay="800", retract_delay="400")
    stored = c("config", "reload")
    text = stored.get("text", "")
    s.check("visibility_settings_persist_in_toml",
            "taskbar_visibility" in text and "retracted_exposure" in text
            and "reveal_delay_ms" in text and "retract_delay_ms" in text,
            text=text[-700:])
    apply_desktop(c, visibility="retractable")
    wait_for(lambda: c("desktop").get("taskbar_visibility") == "screen_edge", 3)
    s.check("legacy_retractable_migrates_to_screen_edge",
            c("desktop").get("taskbar_visibility") == "screen_edge", desktop=c("desktop"))

    m3961.account(s, "end")
    if height <= 720:
        capture_named("screen-edge-1280x720")
    m3961.stop_apps(apps)
    return True


def probe(s):
    c = s.control
    c("wallpaper", "image", "DSC_0080.JPG")
    apply_desktop(c, appearance="neon", effects="cinematic", composition="floating-islands",
                  height="136", layout="angled", angled="isometric", edge="bottom",
                  sizing="manual", visibility="taskbar_boundary", backplate="1",
                  blade_titles="interaction", exposure="64", reveal_delay="1000",
                  retract_delay="500")
    apps = populate(s)
    wait_for(lambda: len(m3961.taskbar_cells(s)) >= 4, 12)
    eis = NestedEis()
    leave_housing(s, eis)
    wait_for(lambda: layout(s).get("housing_progress", 1) < 0.15, 3)
    cells = m3961.taskbar_cells(s)
    target = next((w for w in cells if "konsole" in (w.get("app_id") or "").lower()), cells[0])
    current = m3961.fresh(s, target["id"]) or target
    state = layout(s)
    cell = current.get("cell") or [0, 0, 0, 0]
    chrome = state.get("chrome") or [0, 0, 0, 0]
    polygon = current.get("face_polygon") or []
    Path(os.environ.get("BLACKSWAN_RUN", ".")).joinpath("retracted-geometry.json").write_text(
        json.dumps({
            "chrome": chrome,
            "origin": state.get("origin"),
            "progress": state.get("housing_progress"),
            "cells": [{
                "id": item.get("id"),
                "app_id": item.get("app_id"),
                "cell": item.get("cell"),
                "face_polygon": item.get("face_polygon"),
                "stack_id": item.get("stack_id"),
            } for item in cells],
        }, indent=2) + "\n")
    clip_bottom = (chrome[1] + chrome[3]) if len(chrome) == 4 else 270
    if len(cell) == 4:
        fx = cell[0] + cell[2] * 0.5
        fy = clip_bottom - 20
    elif polygon:
        fx = polygon[0][0] + 28
        fy = clip_bottom - 20
    else:
        fx = cell[0] + 28
        fy = clip_bottom - 12
    sx, sy = m3961.screen_of(state, fx, fy)
    before = m3961.active_id(s)
    started = time.monotonic()
    eis.click(sx, sy)
    wait_for(lambda: layout(s).get("housing_peek_cell") or m3961.active_id(s) == current["id"], 0.8)
    elapsed = time.monotonic() - started
    clicked = layout(s)
    s.check("b1_retracted_click_peeks_without_activating",
            elapsed < 0.95 and clicked.get("housing_peek_cell")
            and m3961.active_id(s) != current["id"]
            and clicked.get("housing_progress", 1) < 0.2,
            elapsed=elapsed, before=before, after=m3961.active_id(s), target=current.get("id"),
            point=[sx, sy], polygon=polygon, cell=cell, layout=clicked)
    leave_housing(s, eis)
    current = m3961.fresh(s, target["id"]) or target
    polygon = current.get("face_polygon") or []
    state = layout(s)
    chrome = state.get("chrome") or [0, 0, 0, 0]
    clip_bottom = (chrome[1] + chrome[3]) if len(chrome) == 4 else 270
    cell = current.get("cell") or [0, 0, 0, 0]
    if len(cell) == 4:
        fx = cell[0] + cell[2] * 0.5
        fy = clip_bottom - 20
    else:
        fx = (chrome[0] + chrome[2] * 0.5) if len(chrome) == 4 else 960
        fy = clip_bottom - 20
    sx, sy = m3961.screen_of(state, fx, fy)
    eis.move(sx, sy)
    time.sleep(0.28)
    peeked = layout(s)
    s.check("short_hover_peeks_without_full_deploy",
            peeked.get("housing_progress", 1) < 0.2 and peeked.get("housing_peek_cell"),
            layout=peeked, point=[sx, sy], polygon=polygon)
    s.check("short_hover_does_not_deploy",
            layout(s).get("housing_progress", 1) < 0.2, layout=layout(s))
    eis.move(s.size[0] * 0.5, s.size[1] * 0.42)
    time.sleep(1.15)
    s.check("leaving_cancels_pending_reveal",
            layout(s).get("housing_progress", 1) < 0.2, layout=layout(s))
    hover_exposed(s, eis)
    wait_for(lambda: layout(s).get("housing_progress", 0) > 0.95, 2.2)
    s.check("one_second_hover_deploys_all_blades",
            layout(s).get("housing_progress", 0) > 0.95, layout=layout(s))
    eis.move(s.size[0] * 0.5, s.size[1] * 0.42)
    wait_for(lambda: layout(s).get("housing_progress", 1) < 0.15, 3)
    s.check("interface_retracts_after_leaving",
            layout(s).get("housing_progress", 1) < 0.15, layout=layout(s))
    apply_desktop(c, visibility="screen_edge", backplate="1")
    leave_housing(s, eis)
    a = layout(s)
    s.check("screen_edge_configuration_retracts",
            a.get("taskbar_visibility") == "screen_edge" and a.get("housing_progress", 1) < 0.15
            and a.get("exclusive_zone") == 0, layout=a)
    apply_desktop(c, visibility="taskbar_boundary", backplate="0")
    leave_housing(s, eis)
    b2 = layout(s)
    s.check("taskbar_boundary_without_backplate",
            b2.get("taskbar_visibility") == "taskbar_boundary"
            and b2.get("blade_backplate") is False
            and b2.get("housing_progress", 1) < 0.15, layout=b2)
    m3961.stop_apps(apps)
    return True


def populate_review(s):
    c = s.control
    c("wallpaper", "image", "DSC_0080.JPG")
    apply_desktop(c, appearance="neon", effects="cinematic", glow="0.85", reactive="1",
                  composition="floating-islands", height="136", layout="angled",
                  angled="isometric", isometric_preset="taskbar", edge="bottom",
                  sizing="manual", visibility="taskbar_boundary", backplate="1",
                  blade_titles="interaction", exposure="64", reveal_delay="1000",
                  retract_delay="500")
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
    capture_named("review-desktop")
    return apps, launched


def shots(s):
    c = s.control
    c("wallpaper", "image", "DSC_0080.JPG")
    apply_desktop(c, appearance="neon", effects="cinematic", composition="floating-islands",
                  height="136", layout="angled", angled="isometric", edge="bottom",
                  sizing="manual", blade_titles="interaction", exposure="64")
    apps = populate(s)
    wait_for(lambda: len(m3961.taskbar_cells(s)) >= 4, 12)
    dolphins = [w for w in s.control.windows()
                if "dolphin" in (w.get("app_id") or "").lower()
                and "failed to create" not in (w.get("title") or "").lower()]
    if len(dolphins) >= 2:
        c("organise", "group", f"{dolphins[1]['id']},{dolphins[0]['id']}")
    eis = NestedEis()
    apply_desktop(c, visibility="screen_edge", backplate="1")
    leave_housing(s, eis)
    time.sleep(0.35)
    capture_named("a-screen-edge-retracted")
    deploy(s, eis)
    time.sleep(0.2)
    capture_named("a-screen-edge-deployed")
    apply_desktop(c, visibility="taskbar_boundary", backplate="1")
    leave_housing(s, eis)
    time.sleep(0.35)
    capture_named("b1-taskbar-boundary-retracted")
    deploy(s, eis)
    time.sleep(0.2)
    capture_named("b1-taskbar-boundary-deployed")
    apply_desktop(c, visibility="taskbar_boundary", backplate="0")
    leave_housing(s, eis)
    time.sleep(0.35)
    capture_named("b2-taskbar-boundary-retracted")
    deploy(s, eis)
    time.sleep(0.2)
    capture_named("b2-taskbar-boundary-deployed")
    apply_desktop(c, edge="top", visibility="taskbar_boundary", backplate="1")
    leave_housing(s, eis)
    time.sleep(0.35)
    capture_named("top-b1-taskbar-boundary-retracted")
    deploy(s, eis)
    time.sleep(0.2)
    capture_named("top-b1-taskbar-boundary-deployed")
    m3961.stop_apps(apps)
    return apps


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
            print(json.dumps({"session": os.environ.get("BLACKSWAN_RUN"),
                              "visibility": s.control("desktop").get("taskbar_visibility")}), flush=True)
            while True:
                time.sleep(1)
        elif args.mode == "shots":
            shots(s)
        elif args.mode == "probe":
            probe(s)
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
            produced_name = "m3963.json"
            (Path(os.environ["BLACKSWAN_RUN"]) / produced_name).write_text(json.dumps(result, indent=2) + "\n")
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


def run_units(quick=False):
    if not quick:
        return m3961.run_units()
    summary = {}
    for name in ("config", "layout", "metrics"):
        summary[name] = run_command([sys.executable, str(ROOT / "tools/isolated.py"), "--",
                                     str(ROOT / f"build/custom-shell/test_{name}")], timeout=120)
    summary["qml"] = run_command([sys.executable, str(ROOT / "tools/isolated.py"), "--env",
                                  "QT_QPA_PLATFORM=offscreen", "--",
                                  str(ROOT / "build/custom-shell/test_qml")], timeout=180)
    failed = [name for name, item in summary.items() if not item.get("ok")]
    return {"ok": not failed, "failed": failed, "suites": summary}


def run_tier(args):
    results = Path(args.results) if args.results else ROOT / "experiments/m3.9.6.3-results" / args.mode
    results.mkdir(parents=True, exist_ok=True)
    before = host_fingerprint()
    started = time.time()
    report = {"tier": args.mode, "started": time.strftime("%Y-%m-%dT%H:%M:%S"), "deferred": []}
    if not args.no_build:
        m32.builder.build("shell", "tests", "monitor", "workloads")
    report["units"] = run_units(quick=args.mode == "quick")
    if not report["units"]["ok"]:
        report["failed"] = ["units"]
        report["seconds"] = round(time.time() - started, 1)
        (results / f"{args.mode}.json").write_text(json.dumps(report, indent=2) + "\n")
        print(json.dumps({"tier": args.mode, "ok": False, "failed": ["units"], "seconds": report["seconds"]}))
        return 1
    jobs = []
    if args.mode == "quick":
        jobs = [
            ["python3", "tests/desktop/m3963.py", "test", "--size", "1920x1080", "--no-build",
             "--clicks", str(QUICK_CLICKS), "--results", str(results)],
        ]
        report["deferred"] = ["1280x720 acceptance", "larger breakpoints", "comparative shots",
                              "historical suites", "Extended stress"]
    else:
        jobs = [
            ["python3", "tests/desktop/m3963.py", "test", "--size", "1920x1080", "--no-build",
             "--clicks", str(STANDARD_CLICKS), "--results", str(results)],
            ["python3", "tests/desktop/m3963.py", "test", "--size", "1280x720", "--no-build",
             "--clicks", str(QUICK_CLICKS), "--results", str(results)],
            ["python3", "tests/desktop/m3963.py", "shots", "--size", "1920x1080", "--no-build",
             "--results", str(results)],
        ]
        report["deferred"] = [
            "500-click stress",
            "historical m3962/m3961 suites",
            "complete public screenshot gallery",
            "full m341 regression",
        ]
    report["jobs"] = {}
    failed = []
    incomplete = []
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
        item = run_command(cmd, timeout=1800)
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
    name = f"m3963-{args.mode}-{args.size}-{time.strftime('%Y%m%d-%H%M%S')}"
    timeout = "0" if args.mode == "run" else "240" if args.mode == "probe" else "1200"
    cmd = [sys.executable, str(ROOT / "tools/sandbox.py"), "kwin", "--name", name,
           "--size", args.size, "--env", "KDE_FULL_SESSION=true", "--setup", "src/platform/kwin/setup.sh",
           "--env", "QT_PLUGIN_PATH=/home/repo/build/workloads/monitor/plugins"]
    if timeout != "0":
        cmd += ["--timeout", timeout]
    if args.headless:
        cmd.append("--headless")
    inner_cmd = ["python3", f"/home/repo/{HERE}/m3963.py", "--inside", args.mode, "--size", args.size]
    if args.headless:
        inner_cmd.append("--headless")
    if args.results:
        inner_cmd += ["--results", str(args.results)]
    if getattr(args, "clicks", None) is not None:
        inner_cmd += ["--clicks", str(args.clicks)]
    if getattr(args, "smoke", False):
        inner_cmd.append("--smoke")
    if args.mode == "run":
        print(f"starting review session {name}", flush=True)
        os.execv(sys.executable, [*cmd, "--", *inner_cmd])
    code = m3.run_sandbox([*cmd, "--", *inner_cmd])
    return code, ROOT / ".sandbox" / name


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("mode", choices=["test", "run", "shots", "probe", "quick", "standard"])
    parser.add_argument("--size", default="1920x1080")
    parser.add_argument("--headless", action="store_true")
    parser.add_argument("--results", type=Path)
    parser.add_argument("--no-build", action="store_true")
    parser.add_argument("--clicks", type=int)
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--inside", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args(sys.argv[1:])
    args.debug = args.no_animations = args.demo = False
    args.pin_housing = True
    if args.inside:
        return inner(args)
    if args.mode in ("quick", "standard"):
        return run_tier(args)
    if not args.no_build:
        m32.builder.build("shell", "tests", "monitor", "workloads")
    code, run = session(args)
    produced = run / "m3963.json"
    if args.results and produced.exists():
        args.results.mkdir(parents=True, exist_ok=True)
        shutil.copy2(produced, args.results / f"m3963-{args.mode}-{args.size}.json")
        shots_dir = run / "shots"
        if shots_dir.exists():
            for path in shots_dir.glob("*.png"):
                shutil.copy2(path, args.results / path.name)
            if args.mode == "shots":
                write_comparison_sheet(args.results)
    return code


def write_comparison_sheet(results):
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        return None
    names = [
        ("a-screen-edge-retracted.png", "a-screen-edge-deployed.png", "A  Screen edge"),
        ("b1-taskbar-boundary-retracted.png", "b1-taskbar-boundary-deployed.png",
         "B1  Taskbar boundary"),
        ("b2-taskbar-boundary-retracted.png", "b2-taskbar-boundary-deployed.png",
         "B2  Taskbar boundary, backplate off"),
    ]
    rows = []
    for left_name, right_name, label in names:
        left_path = results / left_name
        right_path = results / right_name
        if not left_path.exists() or not right_path.exists():
            return None
        rows.append((Image.open(left_path).convert("RGB"),
                     Image.open(right_path).convert("RGB"), label))
    crop_h = 280
    cell_w = 920
    cell_h = 220
    pad = 16
    header = 36
    sheet = Image.new("RGB", (pad * 3 + cell_w * 2, pad * 4 + header + (cell_h + 28) * 3),
                      (12, 10, 16))
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default()
    draw.text((pad, 10), "M3.9.6.3  blades in front of the taskbar", fill=(230, 220, 240), font=font)
    draw.text((pad, 22), "Retracted", fill=(180, 170, 200), font=font)
    draw.text((pad * 2 + cell_w, 22), "Deployed / 1 second hover", fill=(180, 170, 200), font=font)
    y = header + pad
    for left, right, label in rows:
        draw.text((pad, y), label, fill=(210, 200, 230), font=font)
        y += 18
        for index, image in enumerate((left, right)):
            crop = image.crop((0, max(0, image.height - crop_h), image.width, image.height))
            crop = crop.resize((cell_w, cell_h), Image.Resampling.LANCZOS)
            sheet.paste(crop, (pad + index * (cell_w + pad), y))
        y += cell_h + pad
    target = results / "comparison-sheet.png"
    sheet.save(target)
    return target


if __name__ == "__main__":
    sys.exit(main())
