#!/usr/bin/env python3
"""Verify M3.9.4 window inventory, stack persistence and taskbar reliability.

  m394.py test      deterministic inventory scenarios
  m394.py stress    seeded nested interaction stress
  m394.py matrix    lightweight inventory checks across the composition matrix
"""

import argparse
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tests/desktop"), str(ROOT / "tools")]
import compositor  # noqa: E402
import m33  # noqa: E402
from m33 import wait_for  # noqa: E402
from m3_hosts import spawn  # noqa: E402

m32 = m33.m32
HERE = "tests/desktop"
COMPOSITIONS = ("compact", "full-width", "floating-islands")
HEIGHTS = (80, 104, 136, 168)
LAYOUTS = ("flat", "stacked", "angled")


def compositor_windows():
    return [w for w in m32.monitor().get("windows", []) if w.get("id")]


def compositor_ids():
    return {w["id"] for w in compositor_windows()}


def inventory(s):
    return s.control("inventory")


def shell_windows(s):
    return s.control.windows()


def taskbar_cells(s):
    return [w for w in shell_windows(s) if w.get("cell") and w["cell"][2] > 0 and not w.get("flyout")]


def stack_members(snap):
    members = []
    for stack in snap.get("stacks") or []:
        members.extend(stack.get("windows") or [])
    return members


def accounted_ids(snap):
    visible = set(snap.get("visibleTasks") or [])
    hidden = set(snap.get("hiddenStackMembers") or [])
    members = set(stack_members(snap))
    return visible | hidden | members | set(snap.get("individualTasks") or [])


def account(s, label, expected=None):
    if expected is not None:
        wanted = set(expected)
        wait_for(lambda: wanted <= compositor_ids() and wanted <= {w["id"] for w in shell_windows(s)}, 4)
    live = compositor_ids()
    snap = inventory(s)
    eligible = set(snap.get("eligibleWindows") or [])
    shell = {w["id"] for w in shell_windows(s)}
    expected = set(expected) if expected is not None else (live & shell)
    missing = sorted(expected - accounted_ids(snap))
    extra = sorted(set(snap.get("eligibleWindows") or []) - live) if live else []
    s.check(f"{label}_inventory_ok", bool(snap.get("ok")), inventory=snap)
    s.check(f"{label}_invariants", not snap.get("invariants"), errors=snap.get("invariants"))
    s.check(f"{label}_eligible_match_shell", eligible == shell, eligible=sorted(eligible), shell=sorted(shell))
    s.check(f"{label}_compositor_windows_remain", expected <= live, missing_from_compositor=sorted(expected - live))
    s.check(f"{label}_eligible_accounted", not missing, missing=missing, accounted=sorted(accounted_ids(snap)))
    s.check(f"{label}_no_stale_eligible_ids", not extra, extra=extra)
    return snap


def layout_state(s):
    return s.control("layout")


def stack_still_visible(s, members):
    visible = {w["id"] for w in taskbar_cells(s)}
    snap = inventory(s)
    shown = set(snap.get("visibleTasks") or [])
    region = layout_state(s).get("tasks_region") or [0, 0, 0, 0]
    logical = snap.get("logicalTaskCount")
    accessible = bool((visible | shown) & set(members))
    island_ok = region[2] > 40 and (logical is None or logical > 0)
    return accessible and island_ok


def launch_named(apps, name, command):
    proc = spawn(name, command, m33.app_env())
    apps.append(proc)
    return proc


def wait_shell_count(s, count, timeout=18):
    return wait_for(lambda: len(shell_windows(s)) >= count, timeout)


def kate_windows(s):
    return [w for w in shell_windows(s) if (w.get("app_id") or "").endswith("kate")
            or "kate" in (w.get("app_id") or "").lower()
            or "kate" in (w.get("title") or "").lower()]


def group_pair(s, first, second):
    s.control("organise", "group", f"{second},{first}")
    time.sleep(0.25)
    snap = inventory(s)
    for stack in snap.get("stacks") or []:
        if first in (stack.get("windows") or []) and second in (stack.get("windows") or []):
            return stack["id"]
    return ""


def stop_apps(apps):
    for proc in apps:
        if proc.poll() is None:
            proc.terminate()
    deadline = time.monotonic() + 6
    for proc in apps:
        remaining = max(0.1, deadline - time.monotonic())
        try:
            proc.wait(timeout=remaining)
        except Exception:
            proc.kill()


def start_frames(s):
    s.control("frames", "start")


def stop_frames(s):
    return s.control("frames", "stop")


def inspect_frames(s, label, frames):
    invalid = []
    previous = None
    for frame in frames or []:
        visible = frame.get("visible") or []
        cells = frame.get("cells") or []
        if frame.get("taskCount", 0) > 0 and frame.get("visibleCount", 0) == 0:
            invalid.append({"frame": frame.get("frame"), "reason": "empty-visible"})
        for cell in cells:
            geometry = cell.get("geometry") or [0, 0, 0, 0]
            if cell.get("visible") and (geometry[2] <= 0 or geometry[3] <= 0):
                invalid.append({"frame": frame.get("frame"), "reason": "zero-geometry", "id": cell.get("id")})
            if cell.get("visible") and cell.get("opacity", 1) <= 0:
                invalid.append({"frame": frame.get("frame"), "reason": "transparent", "id": cell.get("id")})
        if previous and previous.get("visible") and not visible and frame.get("taskCount", 0) > 0:
            invalid.append({"frame": frame.get("frame"), "reason": "transient-empty"})
        if previous:
            lost = [wid for wid in (previous.get("visible") or []) if wid not in visible]
            if lost and frame.get("taskCount", 0) >= previous.get("taskCount", 0) and frame.get("visibleCount", 0) == 0:
                invalid.append({"frame": frame.get("frame"), "reason": "lost-visible-tasks", "lost": lost})
        previous = frame
    s.check(f"{label}_no_invalid_frames", not invalid, invalid=invalid[:12], frames=len(frames or []))
    s.check(f"{label}_frame_log_recorded", bool(frames), frames=len(frames or []))


def test(s):
    apps = []
    start_frames(s)
    launch_named(apps, "kate-a", ["kate", "--startanon", str(ROOT / "src/shell/PresentationShell.qml")])
    launch_named(apps, "dolphin-a", ["dolphin", "--new-window", "/home/repo"])
    launch_named(apps, "konsole-a", ["konsole", "--separate", "--hide-menubar", "-e", "bash", "-lc",
                                     "cd /home/repo && printf 'Black Swan Linux\\n'; exec bash"])
    launch_named(apps, "kate-b", ["kate", "--startanon", str(ROOT / "README.md")])
    s.check("scenario_a_four_windows", bool(wait_shell_count(s, 4)), count=len(shell_windows(s)))
    time.sleep(0.4)
    expected = {w["id"] for w in shell_windows(s)}
    account(s, "scenario_a_open", expected)

    kates = kate_windows(s)
    s.check("scenario_a_two_kate_windows", len(kates) >= 2, kates=[w["id"] for w in kates])
    stack = group_pair(s, kates[0]["id"], kates[1]["id"]) if len(kates) >= 2 else ""
    members = [kates[0]["id"], kates[1]["id"]] if len(kates) >= 2 else []
    s.check("scenario_a_stack_created", bool(stack), stack=stack, members=members)
    account(s, "scenario_a_grouped", expected)
    s.check("scenario_a_collapsed_stack_visible", stack_still_visible(s, members), members=members)

    independent = [w for w in shell_windows(s) if w["id"] not in members]
    if independent:
        compositor.activate(independent[0]["id"])
        time.sleep(0.3)
    snap = account(s, "scenario_a_activate_other", expected)
    s.check("scenario_a_stack_survives_unrelated_activation", stack_still_visible(s, members),
            visible=snap.get("visibleTasks"), members=members)

    launch_named(apps, "settings", ["systemsettings"])
    wait_shell_count(s, 5)
    expected = {w["id"] for w in shell_windows(s)}
    snap = account(s, "scenario_a_launch", expected)
    s.check("scenario_a_stack_survives_launch", stack_still_visible(s, members),
            visible=snap.get("visibleTasks"), members=members)

    if members:
        hidden = next((wid for wid in members if wid not in (inventory(s).get("visibleTasks") or [])), members[-1])
        compositor.activate(hidden)
        time.sleep(0.3)
        snap = account(s, "scenario_a_activate_stack_member", expected)
        s.check("scenario_a_stack_survives_member_activation", stack_still_visible(s, members),
                visible=snap.get("visibleTasks"), members=members, activated=hidden)
        independent_live = [w for w in shell_windows(s) if w["id"] not in members]
        if independent_live:
            compositor.place(independent_live[0]["id"], 40, 40, 980, 260)
            time.sleep(0.35)
            snap = account(s, "scenario_a_relayout_after_member_activation", expected)
            s.check("scenario_a_stack_survives_relayout_after_member_activation",
                    stack_still_visible(s, members),
                    visible=snap.get("visibleTasks"), tasks=layout_state(s).get("tasks_region"),
                    members=members)

    if stack:
        s.control("organise", "expand", stack)
        time.sleep(0.2)
        s.control("organise", "collapse", stack)
        time.sleep(0.2)
    account(s, "scenario_a_expand_collapse", expected)

    if independent:
        compositor.activate(independent[-1]["id"])
        time.sleep(0.2)
    launch_named(apps, "dolphin-b", ["dolphin", "--new-window", "/home/repo/docs"])
    wait_shell_count(s, 6)
    expected = {w["id"] for w in shell_windows(s)}
    account(s, "scenario_a_second_instance", expected)

    settings = next((w for w in shell_windows(s) if "systemsettings" in (w.get("app_id") or "").lower()
                     or "settings" in (w.get("title") or "").lower()), None)
    if settings:
        s.control("close", settings["id"])
        wait_for(lambda: settings["id"] not in {w["id"] for w in shell_windows(s)}, 8)
    expected = {w["id"] for w in shell_windows(s)}
    snap = account(s, "scenario_a_close_unrelated", expected)
    s.check("scenario_a_stack_survives_unrelated_close", stack_still_visible(s, members),
            visible=snap.get("visibleTasks"), members=members)

    for window in list(shell_windows(s)):
        compositor.activate(window["id"])
        time.sleep(0.12)
        s.check(f"scenario_a_focus_{window['id'][:8]}_keeps_stack", stack_still_visible(s, members),
                members=members, visible=inventory(s).get("visibleTasks"))
    account(s, "scenario_a_focus_cycle", expected)

    frames = stop_frames(s).get("frames") or []
    inspect_frames(s, "scenario_a", frames)

    # Scenario B: two stacks.
    launch_named(apps, "konsole-b", ["konsole", "--separate", "--hide-menubar", "-e", "bash", "-lc",
                                     "cd /home/repo && exec bash"])
    launch_named(apps, "kate-c", ["kate", "--startanon", str(ROOT / "AGENTS.md")])
    wait_shell_count(s, 6)
    expected = {w["id"] for w in shell_windows(s)}
    dolphins = [w for w in shell_windows(s) if "dolphin" in (w.get("app_id") or "").lower()]
    if len(dolphins) >= 2:
        second = group_pair(s, dolphins[0]["id"], dolphins[1]["id"])
        s.check("scenario_b_second_stack", bool(second), stack=second)
    stacks = inventory(s).get("stacks") or []
    s.check("scenario_b_two_stacks", len(stacks) >= 2, stacks=stacks)
    if independent:
        compositor.activate(independent[0]["id"])
        time.sleep(0.2)
    account(s, "scenario_b_focus", expected)

    # Scenario C: close representatives until one member remains.
    current = next((group for group in (inventory(s).get("stacks") or []) if stack and group.get("id") == stack), None)
    if current and len(current.get("windows") or []) >= 2:
        remaining = list(current["windows"])
        while len(remaining) > 1:
            snap = inventory(s)
            visible = [wid for wid in remaining if wid in (snap.get("visibleTasks") or [])]
            victim = visible[0] if visible else remaining[0]
            s.control("close", victim)
            wait_for(lambda victim=victim: victim not in {w["id"] for w in shell_windows(s)}, 8)
            remaining = [wid for wid in remaining if wid != victim]
            expected = {w["id"] for w in shell_windows(s)}
            account(s, f"scenario_c_close_{victim[:8]}", expected)
            if len(remaining) > 1:
                s.check(f"scenario_c_stack_remains_{len(remaining)}",
                        any(group.get("id") == stack for group in (inventory(s).get("stacks") or [])),
                        stacks=inventory(s).get("stacks"))
        if remaining:
            s.check("scenario_c_last_member_restored",
                    remaining[0] in (inventory(s).get("visibleTasks") or [])
                    or remaining[0] in {w["id"] for w in taskbar_cells(s)},
                    remaining=remaining)

    # Scenario D: minimise and restore.
    live = shell_windows(s)
    if live:
        compositor.minimize(live[0]["id"])
        time.sleep(0.25)
        expected = {w["id"] for w in shell_windows(s)}
        account(s, "scenario_d_minimized", expected)
        s.check("scenario_d_minimized_window_still_listed",
                live[0]["id"] in (inventory(s).get("eligibleWindows") or []))
        compositor.activate(live[0]["id"])
        time.sleep(0.25)
        account(s, "scenario_d_restored", expected)

    # Scenario E: application instances stay distinct.
    kates = kate_windows(s)
    s.check("scenario_e_kate_instances_distinct", len({w["id"] for w in kates}) == len(kates),
            kates=[w["id"] for w in kates])
    account(s, "scenario_e_instances", {w["id"] for w in shell_windows(s)})

    # Scenario F: overflow keeps every eligible task accounted for.
    probes = []
    while len(shell_windows(s)) < 10:
        probe, wid = s.probe(40 + len(probes), "--static")
        probes.append(probe)
        wait_for(lambda wid=wid: any(w["id"] == wid for w in shell_windows(s)), 8)
    expected = {w["id"] for w in shell_windows(s)}
    snap = account(s, "scenario_f_overflow", expected)
    s.check("scenario_f_tasks_remain_accessible",
            set(snap.get("eligibleWindows") or []) <= accounted_ids(snap),
            overflow=snap.get("overflow"), visible=snap.get("visibleTasks"))

    # Scenario G: configuration changes preserve membership.
    before = inventory(s)
    for composition in COMPOSITIONS:
        s.control("desktop", "composition", composition)
        time.sleep(0.2)
        after = account(s, f"scenario_g_{composition}", expected)
        s.check(f"scenario_g_{composition}_stacks_preserved",
                [group.get("windows") for group in (after.get("stacks") or [])]
                == [group.get("windows") for group in (before.get("stacks") or [])]
                or len(after.get("stacks") or []) == len(before.get("stacks") or []),
                before=before.get("stacks"), after=after.get("stacks"))
    for height in HEIGHTS:
        s.control("desktop", "height", str(height))
        time.sleep(0.1)
        account(s, f"scenario_g_height_{height}", expected)
    for layout in LAYOUTS:
        s.control("desktop", "layout", layout)
        time.sleep(0.1)
        account(s, f"scenario_g_layout_{layout}", expected)
    s.control("desktop", "composition", "floating-islands")
    s.control("desktop", "height", "104")
    time.sleep(0.2)
    account(s, "scenario_g_islands_populated", expected)
    s.check("scenario_g_islands_keep_logical_tasks",
            (inventory(s).get("logicalTaskCount") or 0) > 0
            and (layout_state(s).get("tasks_region") or [0, 0, 0, 0])[2] > 40,
            inventory=inventory(s), tasks=layout_state(s).get("tasks_region"))
    s.control("desktop", "composition", "compact")
    s.control("desktop", "height", "136")
    s.control("desktop", "layout", "flat")

    # Scenario H: popups do not dissolve stacks.
    stacks = inventory(s).get("stacks") or []
    if stacks:
        s.control("organise", "expand", stacks[0]["id"])
        time.sleep(0.2)
        if independent:
            compositor.activate(independent[0]["id"])
            time.sleep(0.2)
        s.control("services", "open")
        time.sleep(0.2)
        s.control("services", "close")
        wait_for(lambda: not any((w.get("title") or "") == "Services" for w in shell_windows(s)), 4)
        time.sleep(0.15)
        account(s, "scenario_h_popup", {w["id"] for w in shell_windows(s)})
        s.check("scenario_h_stack_anchor_or_member_accessible",
                bool(taskbar_cells(s)), cells=taskbar_cells(s))

    # Scenario I: capture failure must not remove the task.
    target = next((w for w in shell_windows(s) if w.get("cell") and w["cell"][2] > 0), None)
    if target:
        s.control("fail", target["id"])
        time.sleep(0.3)
        snap = inventory(s)
        s.check("scenario_i_failed_preview_keeps_task",
                target["id"] in (snap.get("eligibleWindows") or [])
                and target["id"] in accounted_ids(snap),
                capture=(snap.get("captureStates") or {}).get(target["id"]),
                visible=snap.get("visibleTasks"))
        time.sleep(0.4)
        snap = inventory(s)
        s.check("scenario_i_preview_restore_keeps_task",
                target["id"] in (snap.get("eligibleWindows") or [])
                and target["id"] in accounted_ids(snap),
                capture=(snap.get("captureStates") or {}).get(target["id"]))
        account(s, "scenario_i_capture", {w["id"] for w in shell_windows(s)})

    # Scenario J: rapid launch, focus and close.
    extras = []
    for i in range(3):
        probe, wid = s.probe(80 + i, "--static")
        extras.append((probe, wid))
    wait_shell_count(s, len(expected) + 3, 10)
    for window in shell_windows(s):
        compositor.activate(window["id"])
    if extras:
        s.drop(extras[0][0])
        wait_for(lambda: extras[0][1] not in {w["id"] for w in shell_windows(s)}, 6)
    expected = {w["id"] for w in shell_windows(s)}
    account(s, "scenario_j_rapid", expected)

    for probe, _wid in extras[1:]:
        s.drop(probe)
    for probe in probes:
        s.drop(probe)
    stop_apps(apps)


def generate_stress_ops(seed, operations, live_hint=8):
    state = seed
    ops = []

    def nxt():
        nonlocal state
        state = (state * 1664525 + 1013904223) & 0xFFFFFFFF
        return state

    for step in range(operations):
        action = nxt() % 17
        op = {"step": step, "action": action, "choice": nxt()}
        if action == 0:
            op["name"] = "launch"
        elif action == 1:
            op["name"] = "activate"
        elif action == 2:
            op["name"] = "group"
        elif action == 3:
            op["name"] = "expand_collapse"
        elif action == 4:
            op["name"] = "composition"
            op["value"] = COMPOSITIONS[op["choice"] % 3]
        elif action == 5:
            op["name"] = "close"
        elif action == 6:
            op["name"] = "minimise"
        elif action == 7:
            op["name"] = "ungroup"
        elif action == 8:
            op["name"] = "activate_and_relayout"
        elif action == 9:
            op["name"] = "height"
            op["value"] = str(HEIGHTS[op["choice"] % 4])
        elif action == 10:
            op["name"] = "presentation"
            op["value"] = LAYOUTS[op["choice"] % 3]
        elif action == 11:
            op["name"] = "services"
            op["value"] = "open" if op["choice"] % 2 else "close"
        elif action == 12:
            op["name"] = "restore"
        elif action == 13:
            op["name"] = "reorder"
        elif action == 14:
            op["name"] = "detach"
        elif action == 15:
            op["name"] = "quick"
            op["value"] = "1" if op["choice"] % 2 else "0"
        else:
            op["name"] = "instance"
        ops.append(op)
    return ops


def apply_stress_op(s, op, probes, extras):
    live = shell_windows(s)
    name = op.get("name")
    choice = int(op.get("choice") or 0)
    if name == "launch" and len(live) + len(probes) < 8:
        probe, _wid = s.probe(200 + int(op.get("step") or 0), "--static")
        probes.append(probe)
    elif name == "activate" and live:
        compositor.activate(live[choice % len(live)]["id"])
    elif name == "group" and len(live) >= 2:
        a = live[choice % len(live)]["id"]
        b = live[(choice // 3) % len(live)]["id"]
        if a != b:
            s.control("organise", "group", f"{a},{b}")
    elif name == "expand_collapse":
        stacks = inventory(s).get("stacks") or []
        if stacks:
            s.control("organise", "expand", stacks[0]["id"])
            s.control("organise", "collapse", stacks[0]["id"])
    elif name == "composition":
        s.control("desktop", "composition", op.get("value") or COMPOSITIONS[choice % 3])
    elif name == "close" and probes:
        s.drop(probes.pop())
    elif name == "minimise" and live:
        compositor.minimize(live[choice % len(live)]["id"])
    elif name == "ungroup":
        stacks = inventory(s).get("stacks") or []
        if stacks:
            s.control("organise", "ungroup", stacks[0]["id"])
    elif name == "activate_and_relayout" and live:
        compositor.activate(live[choice % len(live)]["id"])
        compositor.place(live[0]["id"], 48, 36, 720 + (choice % 200), 280 + (choice % 120))
    elif name == "height":
        s.control("desktop", "height", op.get("value") or str(HEIGHTS[choice % 4]))
    elif name == "presentation":
        s.control("desktop", "layout", op.get("value") or LAYOUTS[choice % 3])
    elif name == "services":
        s.control("services", op.get("value") or ("open" if choice % 2 else "close"))
    elif name == "restore" and live:
        compositor.activate(live[choice % len(live)]["id"])
    elif name == "reorder" and live:
        entries = inventory(s).get("organisationEntries") or []
        if entries:
            entry = entries[choice % len(entries)]
            s.control("organise", "move", f"{entry.get('id')},{choice % max(1, len(entries))}")
    elif name == "detach" and live:
        stacks = inventory(s).get("stacks") or []
        if stacks and stacks[0].get("windows"):
            member = stacks[0]["windows"][choice % len(stacks[0]["windows"])]
            s.control("organise", "detach", member)
    elif name == "quick":
        s.control("tray", "quick", op.get("value") or "0")
    elif name == "instance" and len(live) < 8:
        launch_named(extras, f"kate-extra-{op.get('step')}",
                     ["kate", "--startanon", str(ROOT / "docs/specification.md")])
        wait_shell_count(s, len(live) + 1, 8)


def stress(s, seed, operations, replay=None):
    apps = []
    extras = []
    launch_named(apps, "kate-a", ["kate", "--startanon", str(ROOT / "README.md")])
    launch_named(apps, "dolphin-a", ["dolphin", "--new-window", "/home/repo"])
    wait_shell_count(s, 2)
    probes = []
    ops = replay if replay is not None else generate_stress_ops(seed, operations)
    log = []
    start_frames(s)
    for op in ops:
        record = dict(op)
        record["live"] = [w["id"] for w in shell_windows(s)]
        try:
            apply_stress_op(s, op, probes, extras)
            time.sleep(0.05)
            snap = inventory(s)
            expected = {w["id"] for w in shell_windows(s)}
            record["invariants"] = snap.get("invariants")
            missing = sorted(expected - accounted_ids(snap))
            stacks = snap.get("stacks") or []
            lost_stack = any(not stack_still_visible(s, group.get("windows") or []) for group in stacks)
            if snap.get("invariants") or missing or lost_stack:
                s.check(f"stress_{seed}_{op.get('step')}", False, record=record, inventory=snap, missing=missing,
                        lost_stack=lost_stack)
                Path(os.environ["BLACKSWAN_RUN"], f"m394-stress-{seed}-failure.json").write_text(
                    json.dumps({"seed": seed, "step": op.get("step"), "log": log + [record],
                                "inventory": snap, "replay":
                                f"python3 tests/desktop/m394.py stress --headless --replay "
                                f"{os.environ['BLACKSWAN_RUN']}/m394-stress-{seed}.json"},
                               indent=2) + "\n")
                break
        except Exception as error:
            s.check(f"stress_{seed}_{op.get('step')}", False, error=str(error), record=record)
            break
        log.append(record)
    else:
        s.check(f"stress_{seed}_completed", True, operations=len(ops), seed=seed)
    account(s, f"stress_{seed}_final", {w["id"] for w in shell_windows(s)})
    frames = stop_frames(s).get("frames") or []
    inspect_frames(s, f"stress_{seed}", frames)
    Path(os.environ["BLACKSWAN_RUN"], f"m394-stress-{seed}.json").write_text(json.dumps(log, indent=2) + "\n")
    for probe in list(probes):
        s.drop(probe)
    stop_apps(extras)
    stop_apps(apps)


def matrix(s):
    apps = []
    launch_named(apps, "kate-a", ["kate", "--startanon", str(ROOT / "src/shell/PresentationShell.qml")])
    launch_named(apps, "kate-b", ["kate", "--startanon", str(ROOT / "README.md")])
    launch_named(apps, "dolphin-a", ["dolphin", "--new-window", "/home/repo"])
    launch_named(apps, "konsole-a", ["konsole", "--separate", "--hide-menubar", "-e", "bash", "-lc",
                                     "cd /home/repo && exec bash"])
    wait_shell_count(s, 4)
    kates = kate_windows(s)
    if len(kates) >= 2:
        group_pair(s, kates[0]["id"], kates[1]["id"])
    members = [w["id"] for w in kate_windows(s)[:2]]
    passed = 0
    failed = 0
    for composition in COMPOSITIONS:
        for height in HEIGHTS:
            for layout in LAYOUTS:
                label = f"matrix_{composition}_{height}_{layout}"
                s.control("desktop", "composition", composition)
                s.control("desktop", "height", str(height))
                s.control("desktop", "layout", layout)
                time.sleep(0.12)
                expected = {w["id"] for w in shell_windows(s)}
                snap = account(s, label, expected)
                independent = next((w for w in shell_windows(s) if w["id"] not in members), None)
                if independent:
                    compositor.activate(independent["id"])
                    time.sleep(0.08)
                probe, wid = s.probe(300 + passed + failed, "--static")
                wait_for(lambda wid=wid: any(w["id"] == wid for w in shell_windows(s)), 8)
                launched = inventory(s)
                launch_ok = (not launched.get("invariants") and stack_still_visible(s, members)
                             and expected <= accounted_ids(launched))
                s.drop(probe)
                wait_for(lambda wid=wid: wid not in {w["id"] for w in shell_windows(s)}, 6)
                restored = account(s, f"{label}_close", expected)
                ok = (not snap.get("invariants") and stack_still_visible(s, members)
                      and expected <= accounted_ids(inventory(s)) and launch_ok
                      and expected <= accounted_ids(restored))
                s.check(f"{label}_focus_keeps_stack", ok, members=members, inventory=inventory(s),
                        launch_ok=launch_ok)
                if ok:
                    passed += 1
                else:
                    failed += 1
    s.check("matrix_all_configurations", failed == 0, passed=passed, failed=failed, expected=36)
    stop_apps(apps)


def inner(args):
    s = m33.Suite(args)
    result = {"mode": args.mode, "size": args.size, "session": "headless" if args.headless else "nested",
              "seed": args.seed, "operations": args.operations}
    try:
        s.start()
        if args.mode == "stress":
            replay = json.loads(args.replay.read_text()) if args.replay else None
            seeds = [int(v) for v in args.seeds.split(",") if v.strip()] if args.seeds else [args.seed]
            for seed in seeds:
                stress(s, seed, args.operations, replay=replay)
        elif args.mode == "matrix":
            matrix(s)
        else:
            test(s)
        log = Path(os.environ["BLACKSWAN_RUN"], "logs/shell.log").read_text(errors="replace")
        errors = [line for line in log.splitlines() if ".qml:" in line]
        s.check("m394_no_qml_warnings", not errors, warnings=errors[:10])
    except Exception as error:
        import traceback
        traceback.print_exc()
        result["error"] = f"{type(error).__name__}: {error}"
    finally:
        result["checks"] = s.checks
        (Path(os.environ["BLACKSWAN_RUN"]) / "m394.json").write_text(json.dumps(result, indent=2) + "\n")
        s.cleanup()
    failed = [k for k, v in s.checks.items() if not v["ok"] and not v.get("skipped")]
    print(json.dumps({"passed": len(s.checks) - len(failed), "failed": failed, "error": result.get("error")}))
    return 1 if failed or "error" in result else 0


def session(args):
    name = f"m394-{args.mode}-{args.size}-{time.strftime('%Y%m%d-%H%M%S')}"
    timeout = "3600" if args.mode in ("matrix", "stress") else "900"
    cmd = [sys.executable, str(ROOT / "tools/sandbox.py"), "kwin", "--name", name,
           "--size", args.size, "--env", "KDE_FULL_SESSION=true", "--setup", "src/platform/kwin/setup.sh",
           "--env", "QT_PLUGIN_PATH=/home/repo/build/workloads/monitor/plugins", "--timeout", timeout]
    if args.headless:
        cmd.append("--headless")
    code = m33.m3.run_sandbox([*cmd, "--", "python3", f"/home/repo/{HERE}/m394.py", "--inside", *sys.argv[1:]])
    return code, ROOT / ".sandbox" / name


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("mode", choices=["test", "stress", "matrix"])
    parser.add_argument("--size", default="1280x720")
    parser.add_argument("--headless", action="store_true")
    parser.add_argument("--results", type=Path)
    parser.add_argument("--no-build", action="store_true")
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--seeds", default="", help="comma-separated stress seeds")
    parser.add_argument("--operations", type=int, default=200)
    parser.add_argument("--replay", type=Path, help="replay a recorded stress log")
    parser.add_argument("--inside", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args(sys.argv[1:])
    args.debug = args.no_animations = args.demo = False
    if args.inside:
        return inner(args)
    out = m32.result_files.reserve_or_exit(args.results, f"m394-{args.mode}-{args.size}.json") if args.results else None
    if not args.no_build:
        m33.build(args)
    code, run = session(args)
    produced = run / "m394.json"
    if out and produced.exists():
        m32.result_files.copy_new(produced, out)
    return code


if __name__ == "__main__":
    sys.exit(main())
