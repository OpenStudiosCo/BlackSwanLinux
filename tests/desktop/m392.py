#!/usr/bin/env python3
"""Verify M3.9.2 taskbar arrangement, height presets and responsive geometry.

  m392.py test    composition, height, regions, popups and live preference checks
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
COMPOSITIONS = ("compact", "full-width", "floating-islands")
HEIGHTS = (80, 104, 136, 168)
LAYOUTS = ("flat", "stacked", "angled")


def cells(s):
    return [w for w in s.control.windows() if w.get("cell") and w["cell"][2] > 0 and not w.get("flyout")]


def layout(s):
    return s.control("layout")


def apply(s, composition=None, height=None, presentation=None):
    if composition:
        s.control("desktop", "composition", composition)
    if height is not None:
        s.control("desktop", "height", str(height))
    if presentation:
        s.control("desktop", "layout", presentation)
    wait_for(lambda: layout(s).get("ok") and (not composition or layout(s).get("composition") == composition)
             and (height is None or layout(s).get("taskbar", [0, 0])[1] == height), 4)
    time.sleep(0.25)
    return layout(s)


def on_output(rect, size, pad=1.5):
    if not rect or len(rect) < 4:
        return False
    x, y, w, h = rect
    width, height = size
    return w > 0 and h > 0 and x >= -pad and y >= -pad and x + w <= width + pad and y + h <= height + pad


def separate(a, b, gap=4):
    if not a or not b:
        return False
    return a[0] + a[2] + gap <= b[0] + 0.5 or b[0] + b[2] + gap <= a[0] + 0.5


def launch_apps():
    return [
        spawn("kate", ["kate", "--startanon", str(ROOT / "src/shell/PresentationShell.qml")], m33.app_env()),
        spawn("konsole", ["konsole", "--separate", "--hide-menubar", "-e", "bash", "-lc",
                          "cd /home/repo && printf 'Black Swan Linux\\n'; exec bash"], m33.app_env()),
        spawn("dolphin", ["dolphin", "--new-window", "/home/repo"], m33.app_env()),
    ]


def eis_click(x, y):
    eis = NestedEis()
    eis.click(x, y)
    time.sleep(0.3)
    eis.close()


def test(s):
    c = s.control
    W, H = s.size
    start = apply(s)
    s.check("default_composition_is_compact", start.get("composition") == "compact", layout=start)
    s.check("default_height_is_136", start.get("taskbar", [0, 0])[1] == 136, layout=start)
    s.check("services_region_visible", on_output(s.control("services", "list").get("button"), (W, H)),
            button=s.control("services", "list").get("button"))
    s.check("system_region_visible", on_output(s.control("tray").get("rect"), (W, H)), tray=s.control("tray").get("rect"))

    empty_islands = apply(s, "floating-islands", 104, "flat")
    s.check("empty_tasks_island_hidden",
            empty_islands.get("composition") == "floating-islands"
            and (not empty_islands.get("tasks_region") or empty_islands["tasks_region"][2] <= 1
                 or empty_islands.get("chrome", [0, 0, 0, 0])[2] <= empty_islands.get("services_region", [0, 0, 80])[2] + 24),
            layout=empty_islands)
    s.check("empty_islands_keep_services_and_system",
            on_output(empty_islands.get("services_region"), (W, H))
            and on_output(empty_islands.get("system_region"), (W, H)),
            layout=empty_islands)

    procs = launch_apps()
    wait_for(lambda: len(cells(s)) >= 3, 24)
    launched = len(cells(s))
    s.check("applications_launched", launched >= 3, windows=launched,
            tasks=layout(s).get("tasks_region"))

    compact_few = apply(s, "compact", 136, "flat")
    s.check("compact_is_centred",
            abs((compact_few["chrome"][0] + compact_few["chrome"][2] / 2) - compact_few["taskbar"][0] / 2) <= 8,
            layout=compact_few)
    s.check("compact_stays_inside_surface",
            compact_few["chrome"][0] >= -0.5
            and compact_few["chrome"][0] + compact_few["chrome"][2] <= compact_few["taskbar"][0] + 0.5,
            layout=compact_few)
    width_few = compact_few["chrome"][2]
    extra = spawn("settings", ["systemsettings"], m33.app_env())
    wait_for(lambda: len(cells(s)) >= 4, 12)
    compact_more = apply(s, "compact", 136, "flat")
    s.check("compact_grows_with_windows", compact_more["chrome"][2] + 1 >= width_few, before=width_few,
            after=compact_more["chrome"][2])
    if extra.poll() is None:
        extra.terminate()
    wait_for(lambda: len(cells(s)) <= 3, 8)
    compact_back = apply(s, "compact", 136, "flat")
    s.check("compact_contracts_after_close", compact_back["chrome"][2] <= compact_more["chrome"][2] + 1,
            after=compact_back["chrome"][2], grown=compact_more["chrome"][2])

    full = apply(s, "full-width", 136, "flat")
    s.check("full_width_uses_output_width", abs(full["taskbar"][0] - W) <= 1 and abs(full["chrome"][2] - W) <= 2,
            layout=full)
    s.check("full_width_anchors_services_left", full["services_region"][0] <= 24, layout=full)
    s.check("full_width_anchors_system_right",
            full["system_region"][0] + full["system_region"][2] >= W - 24, layout=full)

    islands = apply(s, "floating-islands", 104, "flat")
    left, tasks, system = islands.get("services_region"), islands.get("tasks_region"), islands.get("system_region")
    place = islands.get("island_place") or {}
    s.check("islands_left_anchored", left and left[0] <= 24, layout=islands)
    s.check("islands_right_anchored", system and system[0] + system[2] >= W - 24, layout=islands)
    s.check("islands_do_not_overlap",
            separate(left, tasks) and separate(tasks, system) and separate(left, system),
            left=left, tasks=tasks, system=system)
    if tasks and tasks[2] > 1:
        centre = tasks[0] + tasks[2] / 2
        s.check("islands_centre_when_space_allows",
                abs(centre - W / 2) <= 48 or bool(place.get("shifted")),
                centre=centre, shifted=place.get("shifted"), tasks=tasks)
    else:
        s.check("islands_centre_when_space_allows", False, tasks=tasks)
    s.check("islands_share_vertical_alignment",
            left and tasks and system and abs(left[1] - system[1]) <= 2 and abs(tasks[1] - left[1]) <= 8,
            left=left, tasks=tasks, system=system)

    for height in HEIGHTS:
        current = apply(s, "floating-islands", height, "flat")
        s.check(f"height_{height}_closed_surface", current.get("taskbar", [0, 0])[1] == height, layout=current)
        s.check(f"height_{height}_launcher_grows",
                s.control("services", "list").get("button", [0, 0, 0, 0])[3] >= 40,
                button=s.control("services", "list").get("button"))
        clock = s.control("tray").get("clock") or []
        s.check(f"height_{height}_clock_visible", on_output(clock, (W, H)), clock=clock)

    medium = apply(s, "compact", 104)
    large = apply(s, "compact", 168)
    s.check("clock_grows_with_height",
            (large.get("metrics") or {}).get("clockPx", 0) > (medium.get("metrics") or {}).get("clockPx", 0),
            medium=(medium.get("metrics") or {}).get("clockPx"),
            large=(large.get("metrics") or {}).get("clockPx"))

    apply(s, "compact", 136, "stacked")
    s.check("presentation_changes_independently",
            c("desktop").get("layout") == "stacked" and c("desktop").get("composition") == "compact"
            and c("desktop").get("height") == 136,
            desktop=c("desktop"))
    apply(s, "floating-islands", 104, "angled")
    s.check("arrangement_does_not_reset_presentation",
            c("desktop").get("layout") == "angled" and c("desktop").get("composition") == "floating-islands"
            and c("desktop").get("height") == 104,
            desktop=c("desktop"))

    apply(s, "compact", 136, "flat")
    c("desktop", "composition", "dock")
    time.sleep(0.2)
    s.check("invalid_composition_is_ignored", c("desktop").get("composition") == "compact", desktop=c("desktop"))

    apply(s, "floating-islands", 104, "flat")
    c("manager", "open", "Overview")
    opened = wait_for(lambda: c("services", "list").get("open"), 4)
    drawer = c("services", "list").get("drawer") or []
    s.check("services_opens_in_islands", bool(opened) and on_output(drawer, (W, H + 8)), drawer=drawer)
    c("manager", "close")
    wait_for(lambda: not c("services", "list").get("open"), 3)

    apply(s, "full-width", 136, "flat")
    tray = c("tray")
    s.check("quick_settings_control_present", bool(tray.get("indicators")), tray=tray)
    settings = tray.get("settings")
    s.check("taskbar_settings_control_present", bool(settings), settings=settings)

    apply(s, "floating-islands", 104, "flat")
    target = next((w for w in cells(s) if not w.get("active")), cells(s)[0] if cells(s) else None)
    if target:
        x, y, w, h = target["cell"]
        c("click", f"{x + w / 2},{y + h / 2}", "left")
        time.sleep(0.3)
    s.check("task_activation_in_islands", bool(target) and s.win(target["id"]) and s.win(target["id"]).get("active"),
            target=target)

    visible = sorted(cells(s), key=lambda w: w["cell"][0])
    if len(visible) >= 2:
        c("organise", "group", f"{visible[0]['id']},{visible[1]['id']}")
        time.sleep(0.3)
    anchor = next((w for w in cells(s) if w.get("stack")), None)
    s.check("manual_stack_visible_in_islands", bool(anchor and anchor.get("cell") and anchor["cell"][2] > 0),
            anchor=anchor)
    if anchor:
        x, y, w, h = anchor["cell"]
        c("click", f"{x + w / 2},{y + h / 2}", "left")
        expanded = wait_for(lambda: layout(s).get("expanded_stack"), 3)
        flyout = layout(s).get("flyout") or []
        s.check("stack_anchor_remains_visible", bool(expanded) and anchor["id"] in {w["id"] for w in cells(s)},
                layout=layout(s))
        s.check("stack_flyout_stays_on_output", on_output(flyout, (W, H)), flyout=flyout)
        c("organise", "collapse")
        wait_for(lambda: not layout(s).get("expanded_stack"), 3)

    apply(s, "floating-islands", 104, "flat")
    current = layout(s)
    left = current.get("services_region") or [0, 0, 0, 0]
    tasks = current.get("tasks_region") or [0, 0, 0, 0]
    origin = current.get("origin") or [0, H - 104]
    gap_x = (left[0] + left[2] + tasks[0]) / 2 if tasks and tasks[2] > 1 else W / 2
    gap_y = origin[1] + left[1] + left[3] / 2
    probe, wid = s.probe(9)
    s.until(wid, m32.live)
    compositor.place(wid, int(max(8, gap_x - 80)), int(max(8, gap_y - 180)), 160, 140)
    wait_for(lambda: compositor.geometry(wid), 3)
    compositor.show(wid)
    eis_click(gap_x, gap_y)
    time.sleep(0.3)
    s.check("island_gap_click_reaches_desktop_or_window",
            bool(s.win(wid) and (s.win(wid).get("active") or compositor.window(wid))),
            gap=[gap_x, gap_y], window=s.win(wid), geometry=compositor.geometry(wid))
    c("close", wid)

    apply(s, "compact", 136, "flat")
    max_id = next((w["id"] for w in cells(s) if "kate" in (w.get("app_id") or "").lower()), cells(s)[0]["id"])
    compositor.maximize(max_id, True)
    geom = wait_for(lambda: compositor.geometry(max_id), 3)
    s.check("maximized_respects_taskbar_height",
            bool(geom) and geom[1] + geom[3] <= H - 136 + 2, geometry=geom)
    compositor.maximize(max_id, False)

    apply(s, "full-width", 168, "stacked")
    s.check("spacious_full_width_stays_usable",
            layout(s)["taskbar"][1] == 168 and on_output(layout(s).get("services_region"), (W, H)),
            layout=layout(s))
    apply(s, "compact", 80, "angled")
    s.check("small_compact_stays_usable",
            layout(s)["taskbar"][1] == 80 and on_output(s.control("services", "list").get("button"), (W, H)),
            layout=layout(s), button=s.control("services", "list").get("button"))

    apply(s, "floating-islands", 104, "flat")
    c("desktop", "composition", "compact")
    s.host.stop()
    s.host.start()
    c.wait_ready(20)
    restored = c("desktop")
    s.check("composition_persists_across_shell_restart", restored.get("composition") == "compact", desktop=restored)
    apply(s, "floating-islands", 104, "angled")
    live = c("desktop")
    s.check("runtime_preferences_apply_without_restart",
            live.get("composition") == "floating-islands" and live.get("height") == 104 and live.get("layout") == "angled",
            desktop=live)
    c("desktop", "restore")
    restored = wait_for(lambda: c("desktop").get("composition") == "compact" and c("desktop").get("height") == 136, 3)
    s.check("restore_defaults_keeps_compact_136", bool(restored), desktop=c("desktop"))

    log = Path(os.environ["BLACKSWAN_RUN"], "logs/shell.log")
    text = log.read_text(errors="replace") if log.exists() else ""
    warnings = [line for line in text.splitlines() if ".qml:" in line]
    s.check("no_qml_warnings", not warnings, warnings=warnings[:8])
    for proc in procs:
        if proc.poll() is None:
            proc.terminate()


def inner(args):
    s = m33.Suite(args)
    result = {"mode": args.mode, "size": args.size, "session": "headless" if args.headless else "nested"}
    try:
        s.start()
        test(s)
    except Exception as error:
        import traceback
        traceback.print_exc()
        result["error"] = f"{type(error).__name__}: {error}"
    finally:
        result["checks"] = s.checks
        Path(os.environ["BLACKSWAN_RUN"], "m392.json").write_text(json.dumps(result, indent=2) + "\n")
        s.cleanup()
    failed = [k for k, v in s.checks.items() if not v["ok"] and not v.get("skipped")]
    print(json.dumps({"passed": len(s.checks) - len(failed), "failed": failed, "error": result.get("error")}))
    return 1 if failed or "error" in result else 0


def session(args):
    name = f"m392-{args.mode}-{args.size}-{time.strftime('%Y%m%d-%H%M%S')}"
    cmd = [sys.executable, str(ROOT / "tools/sandbox.py"), "kwin", "--name", name,
           "--size", args.size, "--env", "KDE_FULL_SESSION=true", "--setup", "src/platform/kwin/setup.sh",
           "--env", "QT_PLUGIN_PATH=/home/repo/build/workloads/monitor/plugins", "--timeout", "900"]
    if args.headless:
        cmd.append("--headless")
    code = m33.m3.run_sandbox([*cmd, "--", "python3", f"/home/repo/{HERE}/m392.py", "--inside", *sys.argv[1:]])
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
    out = m32.result_files.reserve_or_exit(args.results, f"m392-{args.mode}-{args.size}.json") if args.results else None
    if not args.no_build:
        m33.build(args)
    code, run = session(args)
    produced = run / "m392.json"
    if out and produced.exists():
        m32.result_files.copy_new(produced, out)
    return code


if __name__ == "__main__":
    sys.exit(main())
