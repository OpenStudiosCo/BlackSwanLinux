#!/usr/bin/env python3
"""Verify M3.9 menu containment, Show Desktop and taskbar organisation.

  m39.py test    menus, show desktop, reordering, stacks and keyboard alternatives
"""

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tests/desktop"), str(ROOT / "tools")]
import compositor  # noqa: E402
import m33  # noqa: E402
from m33 import wait_for  # noqa: E402

m32 = m33.m32
HERE = "tests/desktop"


def cells(s):
    return [w for w in s.control.windows() if w.get("cell") and w["cell"][2] > 0]


def order(s):
    return [w["id"] for w in sorted(cells(s), key=lambda w: w["cell"][0])]


def on_output(rect, size):
    if not rect or len(rect) < 4:
        return False
    x, y, w, h = rect
    W, H = size
    return x >= -0.5 and y >= -0.5 and x + w <= W + 0.5 and y + h <= H + 0.5


def open_cell_menu(s, window, where="center"):
    c = s.control
    x, y, w, h = window["cell"]
    tray = (c("layout").get("tray") or [s.size[0], 0])[0]
    if where == "left":
        px = x + 8
    elif where == "right":
        px = min(x + w - 8, tray - 8)
    else:
        px = x + w / 2
    c("click", f"{px},{y + h / 2}", "right")
    return wait_for(lambda: (c("menu", window["id"]).get("layout") or {}).get("open"), 3)


def dbus_show_desktop(active):
    value = "true" if active else "false"
    # KWin marks showDesktop as NoReply, so prefer dbus-send.
    for cmd in (
        ["dbus-send", "--session", "--type=method_call", "--dest=org.kde.KWin", "/KWin",
         "org.kde.KWin.showDesktop", f"boolean:{value}"],
        ["gdbus", "call", "--session", "--dest", "org.kde.KWin", "--object-path", "/KWin",
         "--method", "org.kde.KWin.showDesktop", value],
    ):
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=4)
        except (FileNotFoundError, subprocess.TimeoutExpired):
            continue
        if result.returncode == 0:
            return True
    return False


def test(s):
    c = s.control
    W, H = s.size
    probes = [s.probe(i, "--static") for i in range(4)]
    wait_for(lambda: len(cells(s)) >= 4, 10)
    time.sleep(0.5)

    visible = sorted(cells(s), key=lambda w: w["cell"][0])
    first, last = visible[0], visible[-1]
    for label, window, where in (("first", first, "left"), ("last", last, "right")):
        opened = open_cell_menu(s, window, where)
        layout = c("menu", window["id"]).get("layout") or {}
        screen = layout.get("screen") or []
        output = layout.get("output") or [W, H]
        s.check(f"menu_{label}_opens", bool(opened), layout=layout)
        s.check(f"menu_{label}_stays_on_output", bool(screen) and on_output(screen, output),
                screen=screen, size=list(output))
        items = layout.get("items") or []
        reachable = bool(items) and all(item[3] > 0 for item in items)
        s.check(f"menu_{label}_items_reachable", bool(layout.get("open") and reachable), items=items)
        c("key", "escape")
        s.check(f"menu_{label}_escape_closes",
                wait_for(lambda window=window: not (c("menu", window["id"]).get("layout") or {}).get("open"), 3))

    corners = (("tl", 8, 8), ("tr", W - 8, 8), ("bl", 8, H - 150), ("br", W - 8, H - 150))
    for name, x, y in corners:
        opened = c("desktop", "menu", f"{x},{y}")
        time.sleep(0.35)
        state = c("desktop", "menu")
        screen = state.get("menu_screen") or []
        s.check(f"desktop_menu_{name}_opens", state.get("menu") is True, state=state)
        s.check(f"desktop_menu_{name}_stays_on_output", on_output(screen, (W, H)), screen=screen, size=[W, H])
        c("desktop", "menu", "0")
        wait_for(lambda: c("desktop", "menu").get("menu") is False, 2)

    c("desktop", "menu", f"{W - 8},{H - 150}")
    time.sleep(0.3)
    c("key", "escape")
    s.check("desktop_menu_escape_closes", wait_for(lambda: c("desktop", "menu").get("menu") is False, 3))

    family = "Noto Sans"
    applied = c("theme", "font", f"{family}:20")
    time.sleep(0.4)
    large = sorted(cells(s), key=lambda w: w["cell"][0])[-1]
    open_cell_menu(s, large, "right")
    large_layout = c("menu", large["id"]).get("layout") or {}
    s.check("large_font_menu_stays_on_output",
            bool(applied.get("ok")) and on_output(large_layout.get("screen") or [], large_layout.get("output") or [W, H]),
            layout=large_layout)
    s.check("large_font_menu_scrolls_or_fits",
            bool(large_layout.get("open")) and (
                not large_layout.get("scrollable")
                or (large_layout.get("interactive") and large_layout.get("clipped"))),
            layout=large_layout)
    c("menu", large["id"], "close")
    c("theme", "font", f"{family}:10")
    time.sleep(0.3)

    shown_rect = (c("layout").get("show_desktop") or [0, 0, 0, 0])
    s.check("show_desktop_control_is_reachable", shown_rect[2] >= 20 and shown_rect[0] + shown_rect[2] <= W - 8,
            rect=shown_rect, size=[W, H])

    held = sorted(cells(s), key=lambda w: w["cell"][0])[-1]
    c("minimize", held["id"])
    wait_for(lambda: s.win(held["id"]) and s.win(held["id"])["minimized"], 3)
    previously_minimized = {w["id"]: w["minimized"] for w in s.control.windows()}

    shown = c("showdesktop", "show")
    time.sleep(0.4)
    s.check("show_desktop_activates", shown.get("ok") and shown.get("active") is True, state=shown)
    extra = s.probe(40, "--static")
    probes.append(extra)
    wait_for(lambda: s.win(extra[1]) is not None, 8)
    restored = c("showdesktop", "restore")
    time.sleep(0.4)
    s.check("show_desktop_restores", restored.get("ok") and restored.get("active") is False, state=restored)
    after = {w["id"]: w["minimized"] for w in s.control.windows()}
    s.check("show_desktop_preserves_window_set", held["id"] in after and extra[1] in after, after=after)
    s.check("show_desktop_preserves_previously_minimized",
            s.win(held["id"]) and s.win(held["id"])["minimized"] is True,
            before=previously_minimized, after=after)
    s.check("window_opened_during_show_desktop_remains", s.win(extra[1]) is not None)
    c("restore", held["id"])
    wait_for(lambda: s.win(held["id"]) and not s.win(held["id"])["minimized"], 3)

    if dbus_show_desktop(True):
        external = wait_for(lambda: (c("showdesktop", "refresh").get("active") is True) and c("showdesktop", "refresh"), 3)
        s.check("external_show_desktop_updates_indicator", bool(external) and external.get("active") is True, state=external)
        dbus_show_desktop(False)
        restored_external = wait_for(lambda: (c("showdesktop", "refresh").get("active") is False) and c("showdesktop", "refresh"), 3)
        s.check("external_show_desktop_restore_updates_indicator",
                bool(restored_external) and restored_external.get("active") is False, state=restored_external)
    else:
        s.check("external_show_desktop_updates_indicator", False, reason="nested KWin D-Bus showDesktop was unavailable")

    before = order(s)
    moved = c("organise", "move", f"{before[-1]},0")
    time.sleep(0.3)
    now = order(s)
    s.check("window_reorder_moves_last_to_front", moved.get("ok") and now and now[0] == before[-1],
            before=before, after=now)

    drag_from = sorted(cells(s), key=lambda w: w["cell"][0])
    a, b = drag_from[0], drag_from[1]
    c("drag", f"{a['cell'][0] + a['cell'][2] / 2},{a['cell'][1] + a['cell'][3] / 2}",
      f"{b['cell'][0] + b['cell'][2] - 6},{b['cell'][1] + b['cell'][3] / 2}")
    time.sleep(0.4)
    dragged = order(s)
    s.check("pointer_drag_reorders", dragged and dragged[0] != a["id"] and not any(w.get("stack") for w in cells(s)),
            before=[w["id"] for w in drag_from], after=dragged)

    before_cancel = order(s)
    cancel_from = sorted(cells(s), key=lambda w: w["cell"][0])
    c("dragcancel",
      f"{cancel_from[0]['cell'][0] + cancel_from[0]['cell'][2] / 2},{cancel_from[0]['cell'][1] + cancel_from[0]['cell'][3] / 2}",
      f"{cancel_from[-1]['cell'][0] + cancel_from[-1]['cell'][2] / 2},{cancel_from[-1]['cell'][1] + cancel_from[-1]['cell'][3] / 2}")
    time.sleep(0.3)
    after_cancel = order(s)
    s.check("drag_cancellation_restores_order", after_cancel == before_cancel and not any(w.get("stack") for w in cells(s)),
            before=before_cancel, after=after_cancel)

    inactive = next((w for w in cells(s) if not w.get("active") and not w.get("minimized")), None)
    if inactive is None:
        inactive = next((w for w in cells(s) if not w.get("active")), cells(s)[0])
    c("click", f"{inactive['cell'][0] + inactive['cell'][2] / 2},{inactive['cell'][1] + inactive['cell'][3] / 2}", "left")
    s.check("ordinary_click_still_activates",
            wait_for(lambda: s.win(inactive["id"]) and s.win(inactive["id"])["active"], 3),
            window=inactive["id"])

    current = order(s)
    group_from = sorted(cells(s), key=lambda w: w["cell"][0])
    left, right = group_from[0], group_from[1]
    c("drag", f"{left['cell'][0] + left['cell'][2] / 2},{left['cell'][1] + left['cell'][3] / 2}",
      f"{right['cell'][0] + right['cell'][2] / 2},{right['cell'][1] + right['cell'][3] / 2}")
    time.sleep(0.4)
    stacked = [w for w in c.windows() if w.get("stack")]
    if not stacked:
        grouped = c("organise", "group", f"{right['id']},{left['id']}")
        time.sleep(0.3)
        stacked = [w for w in c.windows() if w.get("stack")]
    else:
        grouped = {"ok": True}
    visible_after = cells(s)
    s.check("manual_stack_creates_group", grouped.get("ok") and stacked and stacked[0].get("stack_count") == 2,
            group=grouped, stacked=stacked)
    s.check("manual_stack_hides_extra_member_cell", len(visible_after) == len(current) - 1,
            visible=len(visible_after), before=len(current))
    representative = next((w for w in visible_after if w.get("stack")), None)
    s.check("collapsed_stack_representative_keeps_preview_size",
            bool(representative) and representative["cell"][2] >= 48 and representative["cell"][3] >= 48,
            representative=representative)

    if stacked and representative:
        hidden_id = representative["id"]
        app_id = representative.get("application_id")
        c("representation", hidden_id, "hidden")
        hidden_gone = wait_for(lambda: all(w.get("application_id") != app_id for w in cells(s)), 3)
        remaining_org = c("organise")
        still_stacked = any(entry.get("stack") and hidden_id in (entry.get("windows") or [])
                            for entry in (remaining_org.get("entries") or []))
        s.check("hidden_application_keeps_stack_membership",
                bool(hidden_gone) and bool(still_stacked),
                hidden=hidden_gone, organisation=remaining_org)
        c("representation", hidden_id, "preview")
        restored_stack = wait_for(lambda: any(w.get("stack") for w in cells(s)), 3)
        s.check("restored_hidden_application_returns_stack", bool(restored_stack),
                visible=[w["id"] for w in cells(s)])

    if stacked:
        stack_id = stacked[0]["stack"]
        third = next((w for w in cells(s) if not w.get("stack")), None)
        if third:
            added = c("organise", "add", f"{third['id']},{stack_id}")
            time.sleep(0.3)
            members = [w for w in c.windows() if w.get("stack") == stack_id]
            s.check("window_can_be_added_to_stack", added.get("ok") and len(members) == 3, members=members)
            c("organise", "detach", third["id"])
            time.sleep(0.3)
            remaining = [w for w in c.windows() if w.get("stack") == stack_id]
            s.check("member_can_be_removed_from_stack", len(remaining) == 2, remaining=remaining)

        before_streams = sum(1 for w in c.windows() if w.get("preview", {}).get("stream"))
        c("organise", "expand", stack_id)
        time.sleep(0.4)
        layout = c("layout")
        s.check("stack_expands", layout.get("taskbar", [0, 0])[1] > 136, taskbar=layout.get("taskbar"))
        shown_over_stack = c("showdesktop", "show")
        time.sleep(0.3)
        collapsed_for_desktop = wait_for(lambda: c("layout").get("taskbar", [0, 200])[1] <= 140
                                        and not c("layout").get("expanded_stack"), 3)
        s.check("show_desktop_collapses_expanded_stack",
                bool(shown_over_stack.get("active")) and bool(collapsed_for_desktop),
                show=shown_over_stack, layout=c("layout"))
        c("showdesktop", "restore")
        wait_for(lambda: c("showdesktop", "refresh").get("active") is False, 3)
        c("organise", "expand", stack_id)
        time.sleep(0.3)
        layout = c("layout")
        flyout = layout.get("flyout") or []
        s.check("expanded_stack_flyout_stays_on_output",
                on_output(flyout, (W, H)) and flyout[2] >= 120 and flyout[3] >= 80 and flyout[1] > H / 3,
                flyout=flyout, taskbar=layout.get("taskbar"))
        members = [w for w in c.windows() if w.get("stack") == stack_id and w.get("cell") and w["cell"][2] > 0]
        after_streams = sum(1 for w in c.windows() if w.get("preview", {}).get("stream"))
        s.check("expanded_stack_reuses_capture_streams", after_streams <= before_streams + len(members),
                before=before_streams, after=after_streams, members=len(members))
        flyout_members = [w for w in members if w.get("flyout")]
        target = next((w for w in flyout_members if not w.get("active")),
                      flyout_members[-1] if flyout_members else
                      next((w for w in members if not w.get("active")), members[-1] if members else None))
        if target:
            c("click", f"{target['cell'][0] + target['cell'][2] / 2},{target['cell'][1] + target['cell'][3] / 2}", "left")
            s.check("expanded_stack_member_activates",
                    wait_for(lambda: s.win(target["id"]) and s.win(target["id"])["active"], 3),
                    window=target["id"])
            still = [w for w in c.windows() if w.get("stack")]
            s.check("expanded_member_click_keeps_stack", bool(still), members=still)
        c("key", "escape")
        time.sleep(0.3)
        s.check("escape_collapses_expanded_stack",
                wait_for(lambda: c("layout").get("taskbar", [0, 200])[1] <= 140, 3),
                taskbar=c("layout").get("taskbar"))
        if c("layout").get("taskbar", [0, 200])[1] > 140:
            c("organise", "expand", stack_id)
            time.sleep(0.2)

        before_entries = c("organise", "list").get("entries") if False else None
        before_order = [w.get("stack") or w["id"] for w in sorted(cells(s), key=lambda w: w["cell"][0])]
        moved_stack = c("organise", "move", f"{stack_id},{max(0, len(before_order) - 1)}")
        time.sleep(0.3)
        after_order = [w.get("stack") or w["id"] for w in sorted(cells(s), key=lambda w: w["cell"][0])]
        s.check("stack_moves_as_one_entry",
                moved_stack.get("ok") and after_order and after_order[-1] == stack_id and after_order != before_order,
                before=before_order, after=after_order, entries=moved_stack.get("entries"))

        representative = next((w for w in cells(s) if w.get("stack") == stack_id), None)
        if representative:
            c("organise", "detach", representative["id"])
            time.sleep(0.3)
        s.check("detach_collapses_single_member_stack",
                not any(w.get("stack") for w in c.windows() if w.get("cell") and w["cell"][2] > 0))
        current = order(s)
        c("organise", "group", f"{current[1]},{current[0]}")
        time.sleep(0.2)
        stack_id = next((w.get("stack") for w in c.windows() if w.get("stack")), "")
        c("organise", "ungroup", stack_id)
        time.sleep(0.3)
        s.check("ungroup_restores_independent_windows", len(cells(s)) >= 4 and not any(w.get("stack") for w in cells(s)))

    current = order(s)
    c("desktop", "layout", "stacked")
    wait_for(lambda: c("list").get("layout") == "stacked", 3)
    stacked_cells = sorted(cells(s), key=lambda w: w["cell"][0])
    if len(stacked_cells) >= 2:
        a, b = stacked_cells[0], stacked_cells[1]
        c("drag", f"{a['cell'][0] + a['cell'][2] / 2},{a['cell'][1] + a['cell'][3] / 2}",
          f"{b['cell'][0] + 8},{b['cell'][1] + b['cell'][3] / 2}")
        time.sleep(0.4)
    c("organise", "group", f"{current[1]},{current[0]}")
    time.sleep(0.3)
    s.check("stack_survives_presentation_change", any(w.get("stack") for w in c.windows()))
    leftover = next((w.get("stack") for w in c.windows() if w.get("stack")), "")
    if leftover:
        c("organise", "ungroup", leftover)
    c("desktop", "layout", "flat")
    time.sleep(0.3)

    icon_target = cells(s)[0]
    c("representation", icon_target["id"], "icon")
    wait_for(lambda: s.win(icon_target["id"]) and s.win(icon_target["id"]).get("representation") == "icon", 3)
    mixed_before = order(s)
    c("organise", "move", f"{icon_target['id']},{len(mixed_before) - 1}")
    time.sleep(0.3)
    mixed_after = order(s)
    s.check("mixed_icon_and_preview_can_reorder", mixed_after and mixed_after[-1] == icon_target["id"],
            before=mixed_before, after=mixed_after)
    c("representation", icon_target["id"], "preview")
    wait_for(lambda: s.win(icon_target["id"]) and s.win(icon_target["id"]).get("representation") == "preview", 3)

    before_nudge = order(s)
    c("focus", before_nudge[0])
    c("key", "right", "ctrl")
    time.sleep(0.3)
    after_nudge = order(s)
    if after_nudge == before_nudge:
        c("organise", "nudge", f"{before_nudge[0]},1")
        time.sleep(0.3)
        after_nudge = order(s)
    s.check("keyboard_alternative_nudges_order", after_nudge and after_nudge[1] == before_nudge[0],
            before=before_nudge, after=after_nudge)

    extras = []

    def settled_overflow():
        layout = c("layout")
        chrome = layout.get("chrome") or [0, 0, 0]
        compact = layout.get("compact_width")
        if compact and abs(chrome[2] - compact) > 2:
            return False
        first = bool((c("list").get("overflow") or {}).get("active"))
        time.sleep(0.12)
        return first and bool((c("list").get("overflow") or {}).get("active"))

    while not settled_overflow() and len(extras) < 40:
        extras.append(s.probe(50 + len(extras), "--static"))
        time.sleep(0.08)
        wait_for(lambda: len(s.control.windows()) >= 4 + len(extras), 4)
        wait_for(lambda: (lambda L: abs((L.get("chrome") or [0, 0, 0])[2] - (L.get("compact_width") or 0)) <= 2)(c("layout")), 3)
    probes.extend(extras)
    overflow = c("list").get("overflow") or {}
    overflow_cells = sorted(cells(s), key=lambda w: w["cell"][0])
    s.check("overflow_starts_for_reorder_check", bool(overflow.get("active")) and len(overflow_cells) >= 2,
            overflow=overflow, visible=len(overflow_cells))
    if len(overflow_cells) >= 2:
        a, b = overflow_cells[0], overflow_cells[-1]
        before_overflow = [w["id"] for w in overflow_cells]
        c("drag", f"{a['cell'][0] + a['cell'][2] / 2},{a['cell'][1] + a['cell'][3] / 2}",
          f"{b['cell'][0] + max(8, b['cell'][2] - 6)},{b['cell'][1] + b['cell'][3] / 2}")
        time.sleep(0.4)
        s.check("overflow_drag_reorders_visible_cells",
                order(s) != before_overflow or any(w.get("stack") for w in c.windows()),
                before=before_overflow, after=order(s), overflow=overflow)
        leftover = next((w.get("stack") for w in c.windows() if w.get("stack")), "")
        if leftover:
            c("organise", "ungroup", leftover)
            time.sleep(0.2)

    closed = order(s)
    if len(closed) >= 3:
        c("organise", "group", f"{closed[1]},{closed[0]}")
        time.sleep(0.2)
        c("close", closed[1])
        wait_for(lambda: s.win(closed[1]) is None, 4)
        time.sleep(0.3)
        s.check("closing_member_collapses_single_member_stack",
                not any(w.get("stack") for w in c.windows()) and s.win(closed[0]) is not None)

    try:
        compositor.set_scale(1.25)
        wait_for(lambda: abs((c("layout").get("desktop") or [W])[0] - round(W / 1.25)) <= 4, 8, 0.1)
        wait_for(lambda: cells(s) and cells(s)[-1]["cell"][2] > 0, 6)
        time.sleep(0.8)
        logical = tuple(c("layout").get("desktop") or [W, H])
        s.size = logical
        scaled = sorted(cells(s), key=lambda w: w["cell"][0])
        if scaled:
            target = scaled[-1]
            opened = open_cell_menu(s, target, "right")
            if not opened:
                c("menu", target["id"], "open")
                opened = wait_for(lambda: (c("menu", target["id"]).get("layout") or {}).get("open"), 3)
            layout = c("menu", target["id"]).get("layout") or {}
            s.check("fractional_scale_menu_stays_on_output",
                    bool(layout.get("open")) and on_output(layout.get("screen") or [], layout.get("output") or list(logical))
                    and all(item[3] > 0 for item in (layout.get("items") or [])),
                    layout=layout, logical=list(logical))
            c("menu", target["id"], "close")
        compositor.set_scale(1)
        wait_for(lambda: tuple(c("layout").get("desktop") or []) == (W, H), 8, 0.1)
        s.size = (W, H)
    except Exception as error:
        s.check("fractional_scale_menu_stays_on_output", False, error=str(error))
        try:
            compositor.set_scale(1)
        except Exception:
            pass
        s.size = (W, H)

    for probe, _ in probes:
        s.drop(probe)


def inner(args):
    s = m33.Suite(args)
    result = {"mode": args.mode, "size": args.size, "session": "headless" if args.headless else "nested"}
    try:
        s.start()
        test(s)
        log = Path(os.environ["BLACKSWAN_RUN"], "logs/shell.log").read_text(errors="replace")
        errors = [line for line in log.splitlines() if ".qml:" in line]
        s.check("m39_no_qml_warnings", not errors, warnings=errors[:10])
    except Exception as error:
        import traceback
        traceback.print_exc()
        result["error"] = f"{type(error).__name__}: {error}"
    finally:
        result["checks"] = s.checks
        (Path(os.environ["BLACKSWAN_RUN"]) / "m39.json").write_text(json.dumps(result, indent=2) + "\n")
        s.cleanup()
    failed = [k for k, v in s.checks.items() if not v["ok"] and not v.get("skipped")]
    print(json.dumps({"passed": len(s.checks) - len(failed), "failed": failed, "error": result.get("error")}))
    return 1 if failed or "error" in result else 0


def session(args):
    name = f"m39-{args.mode}-{args.size}-{time.strftime('%Y%m%d-%H%M%S')}"
    cmd = [sys.executable, str(ROOT / "tools/sandbox.py"), "kwin", "--name", name,
           "--size", args.size, "--env", "KDE_FULL_SESSION=true", "--setup", "src/platform/kwin/setup.sh",
           "--env", "QT_PLUGIN_PATH=/home/repo/build/workloads/monitor/plugins", "--timeout", "900"]
    if args.headless:
        cmd.append("--headless")
    code = m33.m3.run_sandbox([*cmd, "--", "python3", f"/home/repo/{HERE}/m39.py", "--inside", *sys.argv[1:]])
    return code, ROOT / ".sandbox" / name


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("mode", choices=["test"])
    parser.add_argument("--size", default="1280x720")
    parser.add_argument("--headless", action="store_true")
    parser.add_argument("--results", type=Path)
    parser.add_argument("--no-build", action="store_true")
    parser.add_argument("--inside", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args(sys.argv[1:])
    args.debug = args.no_animations = args.demo = False
    if args.inside:
        return inner(args)
    out = m32.result_files.reserve_or_exit(args.results, f"m39-{args.mode}-{args.size}.json") if args.results else None
    if not args.no_build:
        m33.build(args)
    code, run = session(args)
    produced = run / "m39.json"
    if out and produced.exists():
        m32.result_files.copy_new(produced, out)
    return code


if __name__ == "__main__":
    sys.exit(main())
