#!/usr/bin/env python3
"""Verify M3.9.1 stack usability, persistent anchors and flyout dismissal.

  m391.py test    pointer and keyboard checks for expanded stacks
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
from nested_eis import NestedEis  # noqa: E402

m32 = m33.m32
HERE = "tests/desktop"


def cells(s):
    return [w for w in s.control.windows() if w.get("cell") and w["cell"][2] > 0]


def taskbar_cells(s):
    return [w for w in cells(s) if not w.get("flyout")]


def flyout_cells(s):
    return [w for w in cells(s) if w.get("flyout")]


def stack_anchor(s):
    return next((w for w in taskbar_cells(s) if w.get("stack_anchor") or (w.get("stack") and w.get("stack_count", 0) > 1)), None)


def on_output(rect, size):
    if not rect or len(rect) < 4:
        return False
    x, y, w, h = rect
    W, H = size
    return x >= -0.5 and y >= -0.5 and x + w <= W + 0.5 and y + h <= H + 0.5


def click_cell(s, window):
    x, y, w, h = window["cell"]
    s.control("click", f"{x + w / 2},{y + h / 2}", "left")


def collapsed(s):
    layout = s.control("layout")
    return (not layout.get("expanded_stack")) and layout.get("taskbar", [0, 200])[1] <= 140


def monitor_window(title):
    return next((w for w in m32.monitor()["windows"]
                 if title.lower() in ((w.get("title") or w.get("caption") or "").lower())), None)


def eis_click_window(title):
    window = monitor_window(title)
    if not window or not window.get("geometry"):
        return False
    x, y, w, h = window["geometry"]
    eis = NestedEis()
    eis.click(x + w / 2, y + max(24, h / 3))
    time.sleep(0.35)
    eis.close()
    return True


def eis_click(x, y):
    eis = NestedEis()
    eis.click(x, y)
    time.sleep(0.35)
    eis.close()


def eis_escape():
    eis = NestedEis()
    eis.escape()
    time.sleep(0.3)
    eis.close()


def launch_apps():
    return [
        spawn("kate-a", ["kate", "--startanon", str(ROOT / "src/shell/PresentationShell.qml")], m33.app_env()),
        spawn("kate-b", ["kate", "--startanon", str(ROOT / "README.md")], m33.app_env()),
        spawn("konsole-a", ["konsole", "--separate", "--hide-menubar", "-e", "bash", "-lc",
                            "cd /home/repo && printf 'Black Swan Linux\\n'; exec bash"], m33.app_env()),
        spawn("dolphin", ["dolphin", "--new-window", "/home/repo"], m33.app_env()),
        spawn("settings", ["systemsettings"], m33.app_env()),
    ]


def group_three(s):
    visible = sorted(taskbar_cells(s), key=lambda w: w["cell"][0])
    if len(visible) < 3:
        return ""
    s.control("organise", "group", f"{visible[1]['id']},{visible[0]['id']}")
    time.sleep(0.3)
    stacked = next((w for w in s.control.windows() if w.get("stack")), None)
    if not stacked:
        return ""
    s.control("organise", "add", f"{visible[2]['id']},{stacked['stack']}")
    time.sleep(0.3)
    return stacked["stack"]


def expand_stack(s, stack_id):
    anchor = stack_anchor(s)
    if anchor:
        click_cell(s, anchor)
    else:
        s.control("organise", "expand", stack_id)
    return wait_for(lambda: s.control("layout").get("expanded_stack") == stack_id, 3)


def test(s):
    c = s.control
    W, H = s.size
    apps = launch_apps()
    wait_for(lambda: len(taskbar_cells(s)) >= 4, 18)
    time.sleep(0.8)

    before_order = [w["id"] for w in sorted(taskbar_cells(s), key=lambda w: w["cell"][0])]
    stack_id = group_three(s)
    time.sleep(0.3)
    collapsed_cells = sorted(taskbar_cells(s), key=lambda w: w["cell"][0])
    anchor = stack_anchor(s)
    s.check("group_stays_collapsed_after_create", bool(stack_id) and collapsed(s) and bool(anchor),
            stack=stack_id, layout=c("layout"), cells=collapsed_cells)
    s.check("collapsed_stack_count_is_visible", bool(anchor) and anchor.get("stack_count") == 3, anchor=anchor)

    neighbour_before = {w["id"]: w["cell"][0] for w in collapsed_cells}
    anchor_x = anchor["cell"][0] if anchor else None
    streams_before = sum(1 for w in c.windows() if w.get("preview", {}).get("stream"))
    opened = expand_stack(s, stack_id)
    time.sleep(0.4)
    layout = c("layout")
    after_expand = taskbar_cells(s)
    flyout = flyout_cells(s)
    expanded_anchor = stack_anchor(s)
    s.check("stack_anchor_remains_visible_after_expansion",
            bool(opened) and bool(expanded_anchor) and expanded_anchor["cell"][2] > 0,
            anchor=expanded_anchor, layout=layout)
    s.check("stack_anchor_keeps_original_position",
            bool(expanded_anchor) and anchor_x is not None and abs(expanded_anchor["cell"][0] - anchor_x) <= 3,
            before=anchor_x, after=(expanded_anchor or {}).get("cell"))
    neighbour_after = {w["id"]: w["cell"][0] for w in after_expand}
    neighbours_stable = all(abs(neighbour_after.get(wid, -999) - x) <= 4
                            for wid, x in neighbour_before.items() if wid in neighbour_after)
    s.check("neighbouring_cells_keep_their_position", neighbours_stable,
            before=neighbour_before, after=neighbour_after)
    s.check("expanded_stack_count_remains_visible",
            bool(expanded_anchor) and expanded_anchor.get("stack_count") == 3, anchor=expanded_anchor)
    s.check("expanded_members_are_individually_accessible", len(flyout) >= 2,
            flyout=[{"id": w["id"], "cell": w.get("cell")} for w in flyout])
    flyout_rect = layout.get("flyout") or []
    s.check("flyout_bounds_remain_on_screen", on_output(flyout_rect, (W, H)), flyout=flyout_rect)
    streams_after = sum(1 for w in c.windows() if w.get("preview", {}).get("stream"))
    preview_windows = sum(1 for w in c.windows() if w.get("representation", "preview") != "hidden")
    s.check("expand_creates_no_duplicate_capture_streams",
            streams_after <= max(streams_before, preview_windows),
            before=streams_before, after=streams_after, windows=preview_windows)

    if expanded_anchor:
        click_cell(s, expanded_anchor)
    s.check("clicking_originating_stack_collapses_it", wait_for(lambda: collapsed(s), 3), layout=c("layout"))
    s.check("taskbar_surface_returns_to_closed_height", collapsed(s), layout=c("layout"))

    expand_stack(s, stack_id)
    time.sleep(0.3)
    other = next((w for w in taskbar_cells(s) if not w.get("stack")), None)
    if other:
        click_cell(s, other)
    s.check("clicking_unrelated_taskbar_entry_dismisses_flyout", wait_for(lambda: collapsed(s), 3),
            other=other, layout=c("layout"))

    expand_stack(s, stack_id)
    time.sleep(0.3)
    eis_click(24, 24)
    s.check("clicking_desktop_dismisses_flyout", wait_for(lambda: collapsed(s), 3), layout=c("layout"))

    expand_stack(s, stack_id)
    time.sleep(0.3)
    clicked_app = eis_click_window("Dolphin") or eis_click_window("Kate") or eis_click_window("Konsole")
    s.check("clicking_native_application_dismisses_flyout",
            bool(clicked_app) and wait_for(lambda: collapsed(s), 3), layout=c("layout"))

    c("manager", "open", "Overview")
    wait_for(lambda: c("manager", "list").get("visible") or monitor_window("Services"), 4)
    expand_stack(s, stack_id)
    time.sleep(0.4)
    s.check("stack_can_expand_above_open_services", bool(c("layout").get("expanded_stack")), layout=c("layout"))
    eis_click_window("Services")
    s.check("clicking_services_dismisses_flyout", wait_for(lambda: collapsed(s), 3), layout=c("layout"))
    s.check("services_remains_open_after_outside_click",
            bool(monitor_window("Services")) and bool(c("manager", "list").get("visible", True)),
            manager=c("manager", "list"))
    s.check("collapsed_stack_remains_after_services_click", bool(stack_anchor(s)), anchor=stack_anchor(s))
    expand_stack(s, stack_id)
    time.sleep(0.3)
    if stack_anchor(s):
        click_cell(s, stack_anchor(s))
    s.check("origin_click_collapses_stack_after_services", wait_for(lambda: collapsed(s), 3), layout=c("layout"))
    eis_click_window("Services")
    time.sleep(0.3)
    s.check("services_remains_interactive_after_dismissal",
            bool(monitor_window("Services")) and not c("layout").get("expanded_stack"),
            services=bool(monitor_window("Services")), layout=c("layout"))

    independents = [w for w in taskbar_cells(s) if not w.get("stack")]
    second_id = ""
    if len(independents) >= 2:
        c("organise", "group", f"{independents[1]['id']},{independents[0]['id']}")
        time.sleep(0.3)
        second = next((w for w in s.control.windows() if w.get("stack") and w.get("stack") != stack_id), None)
        second_id = (second or {}).get("stack") or ""
    expand_stack(s, stack_id)
    time.sleep(0.3)
    other_anchor = next((w for w in taskbar_cells(s) if w.get("stack") == second_id), None)
    if other_anchor:
        click_cell(s, other_anchor)
    s.check("clicking_another_stack_switches_groups",
            bool(second_id) and wait_for(lambda: c("layout").get("expanded_stack") == second_id, 3),
            first=stack_id, second=second_id, layout=c("layout"))
    if second_id:
        c("organise", "collapse")
        wait_for(lambda: collapsed(s), 3)
        c("organise", "ungroup", second_id)
        time.sleep(0.2)

    expand_stack(s, stack_id)
    time.sleep(0.3)
    other = next((w for w in taskbar_cells(s) if not w.get("stack")), None)
    if other:
        x, y, w, h = other["cell"]
        c("click", f"{x + w / 2},{y + h / 2}", "right")
        time.sleep(0.3)
    s.check("opening_window_menu_dismisses_flyout",
            wait_for(lambda: not c("layout").get("expanded_stack"), 3),
            other=other, layout=c("layout"), menu=(c("menu", other["id"]) if other else None))
    if other:
        c("menu", other["id"], "close")
        wait_for(lambda: collapsed(s), 3)

    expand_stack(s, stack_id)
    time.sleep(0.3)
    c("manager", "open", "Overview")
    s.check("opening_services_dismisses_expanded_stack", wait_for(lambda: collapsed(s), 3), layout=c("layout"))
    c("manager", "close")
    wait_for(lambda: not monitor_window("Services"), 3)

    expand_stack(s, stack_id)
    time.sleep(0.3)
    c("tray", "quick", "1")
    s.check("opening_quick_settings_dismisses_flyout",
            wait_for(lambda: not c("layout").get("expanded_stack") and not c("layout").get("flyout")
                     and bool(((c("tray") or {}).get("quick") or {}).get("open")), 3),
            layout=c("layout"), tray=c("tray"))
    c("tray", "quick", "0")
    wait_for(lambda: collapsed(s), 3)

    expand_stack(s, stack_id)
    time.sleep(0.3)
    c("manager", "open", "Overview")
    wait_for(lambda: not c("layout").get("expanded_stack"), 2)
    expand_stack(s, stack_id)
    time.sleep(0.3)
    c("key", "escape")
    time.sleep(0.2)
    if c("layout").get("expanded_stack"):
        eis_escape()
    s.check("escape_dismisses_flyout_only",
            wait_for(lambda: not c("layout").get("expanded_stack"), 3) and bool(monitor_window("Services")),
            layout=c("layout"), services=bool(monitor_window("Services")))
    c("manager", "close")

    expand_stack(s, stack_id)
    time.sleep(0.3)
    c("showdesktop", "show")
    s.check("show_desktop_dismisses_flyout", wait_for(lambda: collapsed(s), 3), layout=c("layout"))
    c("showdesktop", "restore")
    wait_for(lambda: c("showdesktop", "refresh").get("active") is False, 3)

    compositor.add_workspace("M391")
    expand_stack(s, stack_id)
    time.sleep(0.3)
    compositor.switch_workspace(1)
    s.check("workspace_change_dismisses_flyout", wait_for(lambda: collapsed(s), 3), layout=c("layout"))
    compositor.switch_workspace(0)
    time.sleep(0.4)

    expand_stack(s, stack_id)
    time.sleep(0.3)
    member = next((w for w in flyout_cells(s) if not w.get("active")), flyout_cells(s)[0] if flyout_cells(s) else None)
    if member:
        click_cell(s, member)
    s.check("member_activation_dismisses_flyout",
            bool(member) and wait_for(lambda: s.win(member["id"]) and s.win(member["id"])["active"] and collapsed(s), 3),
            member=member, layout=c("layout"))

    expand_stack(s, stack_id)
    time.sleep(0.3)
    c("organise", "ungroup", stack_id)
    time.sleep(0.3)
    s.check("ungroup_while_expanded_cleans_up",
            collapsed(s) and not any(w.get("stack") for w in c.windows()) and not flyout_cells(s),
            layout=c("layout"), windows=c.windows())

    stack_id = group_three(s)
    expand_stack(s, stack_id)
    time.sleep(0.3)
    victim = flyout_cells(s)[0] if flyout_cells(s) else stack_anchor(s)
    if victim:
        c("close", victim["id"])
    s.check("window_closure_while_expanded_cleans_up",
            wait_for(lambda: (collapsed(s) and stack_anchor(s) or not any(w.get("stack") for w in c.windows()))
                     or (c("layout").get("expanded_stack") and stack_anchor(s) and flyout_cells(s)), 4)
            and not any(w.get("flyout") and not (w.get("cell") and w["cell"][2] > 0) for w in c.windows()),
            layout=c("layout"))
    leftover = next((w.get("stack") for w in c.windows() if w.get("stack")), "")
    if leftover:
        c("organise", "ungroup", leftover)
        time.sleep(0.2)

    wait_for(lambda: len(taskbar_cells(s)) >= 3, 8)
    stack_id = group_three(s)
    hidden = stack_anchor(s)
    if hidden:
        c("representation", hidden["id"], "hidden")
        time.sleep(0.4)
    org = c("organise")
    s.check("hidden_members_retain_stack_organisation",
            any(entry.get("stack") and hidden and hidden["id"] in (entry.get("windows") or [])
                for entry in (org.get("entries") or [])),
            organisation=org)
    if hidden:
        c("representation", hidden["id"], "preview")
        wait_for(lambda: stack_anchor(s), 3)

    visible_ids = {w["id"] for w in cells(s)}
    s.check("no_orphaned_or_invisible_taskbar_cells",
            all((w.get("cell") or [0, 0, 0, 0])[2] > 0 for w in cells(s))
            and not any(w.get("flyout") for w in taskbar_cells(s) if w["id"] in visible_ids),
            cells=cells(s))
    s.check("closed_taskbar_has_no_stale_expanded_input_region",
            collapsed(s) and (c("layout").get("taskbar") or [0, 200])[1] <= 140
            and not c("layout").get("flyout"),
            layout=c("layout"))

    for proc in apps:
        if proc.poll() is None:
            proc.terminate()
    return before_order


def inner(args):
    s = m33.Suite(args)
    result = {"mode": args.mode, "size": args.size, "session": "headless" if args.headless else "nested"}
    try:
        s.start()
        test(s)
        log = Path(os.environ["BLACKSWAN_RUN"], "logs/shell.log").read_text(errors="replace")
        errors = [line for line in log.splitlines() if ".qml:" in line]
        s.check("m391_no_qml_warnings", not errors, warnings=errors[:10])
    except Exception as error:
        import traceback
        traceback.print_exc()
        result["error"] = f"{type(error).__name__}: {error}"
    finally:
        result["checks"] = s.checks
        (Path(os.environ["BLACKSWAN_RUN"]) / "m391.json").write_text(json.dumps(result, indent=2) + "\n")
        s.cleanup()
    failed = [k for k, v in s.checks.items() if not v["ok"] and not v.get("skipped")]
    print(json.dumps({"passed": len(s.checks) - len(failed), "failed": failed, "error": result.get("error")}))
    return 1 if failed or "error" in result else 0


def session(args):
    name = f"m391-{args.mode}-{args.size}-{time.strftime('%Y%m%d-%H%M%S')}"
    cmd = [sys.executable, str(ROOT / "tools/sandbox.py"), "kwin", "--name", name,
           "--size", args.size, "--env", "KDE_FULL_SESSION=true", "--setup", "src/platform/kwin/setup.sh",
           "--env", "QT_PLUGIN_PATH=/home/repo/build/workloads/monitor/plugins", "--timeout", "900"]
    if args.headless:
        cmd.append("--headless")
    code = m33.m3.run_sandbox([*cmd, "--", "python3", f"/home/repo/{HERE}/m391.py", "--inside", *sys.argv[1:]])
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
    out = m32.result_files.reserve_or_exit(args.results, f"m391-{args.mode}-{args.size}.json") if args.results else None
    if not args.no_build:
        m33.build(args)
    code, run = session(args)
    produced = run / "m391.json"
    if out and produced.exists():
        m32.result_files.copy_new(produced, out)
    return code


if __name__ == "__main__":
    sys.exit(main())
