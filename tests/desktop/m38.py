#!/usr/bin/env python3
"""Verify M3.8 window presentation layouts and application relationships.

  m38.py test    layout selection, overlay access, persistence and Services relations
"""

import argparse
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tests/desktop"))
import m33  # noqa: E402
from m33 import wait_for  # noqa: E402
from m3_hosts import spawn  # noqa: E402

m32 = m33.m32
HERE = "tests/desktop"


def cells(s):
    return [w for w in s.control.windows() if w.get("cell")]


def streams(s):
    return sum(1 for w in s.control.windows() if w.get("preview", {}).get("stream"))


def overlaps(windows):
    ordered = sorted(windows, key=lambda w: w["cell"][0])
    for left, right in zip(ordered, ordered[1:]):
        if left["cell"][0] + left["cell"][2] > right["cell"][0] + 1:
            return True
    return False


def test(s):
    c = s.control
    listing = c("list")
    s.check("layout_defaults_to_flat", listing.get("layout") == "flat", layout=listing.get("layout"))

    _, wa = s.window_probe(0, (40, 30, 520, 320))
    _, wb = s.window_probe(1, (580, 40, 280, 420))
    _, wc = s.window_probe(2, (80, 280, 360, 220))
    _, wd = s.window_probe(3, (500, 300, 420, 240))
    wait_for(lambda: len(cells(s)) >= 4, 6)
    flat = cells(s)
    s.check("flat_keeps_independent_windows", len(flat) >= 4, count=len(flat))
    s.check("flat_cells_do_not_overlap", not overlaps(flat), cells=[w["cell"] for w in flat])
    before_streams = streams(s)

    switched = c("desktop", "layout", "stacked")
    wait_for(lambda: c("list").get("layout") == "stacked", 3)
    time.sleep(0.3)
    stacked = cells(s)
    s.check("stacked_layout_applies_without_restart", bool(switched.get("ok")) and c("list").get("layout") == "stacked",
            listing=c("list").get("layout"))
    s.check("stacked_previews_overlap", overlaps(stacked), cells=[w["cell"] for w in stacked])
    s.check("stacked_keeps_one_cell_per_window", len(stacked) == len(flat), count=len(stacked))
    s.check("stacked_reuses_capture_streams", streams(s) <= before_streams + 1, before=before_streams, after=streams(s))

    target = stacked[1]
    c("hover", target["id"])
    time.sleep(0.25)
    hovered = s.win(target["id"])
    s.check("stacked_hover_keeps_window_identity", hovered and hovered["id"] == target["id"], window=hovered)
    shown = hovered.get("controls", {}) if hovered else {}
    s.check("stacked_hover_reveals_close", bool(shown.get("shown") and shown.get("close")), controls=shown)
    if shown.get("close") and not shown.get("menu"):
        s.check("narrow_or_overlapped_cell_keeps_menu_access", bool(shown.get("more") or shown.get("menu")),
                controls=shown)
    else:
        s.check("narrow_or_overlapped_cell_keeps_menu_access", True, controls=shown)

    c("desktop", "layout", "angled")
    wait_for(lambda: c("list").get("layout") == "angled", 3)
    time.sleep(0.3)
    angled = cells(s)
    yaws = [abs((w.get("controls") or {}).get("yaw") or 0) for w in angled]
    s.check("angled_layout_applies", c("list").get("layout") == "angled", layout=c("list").get("layout"))
    s.check("angled_previews_remain_accessible", len(angled) >= 4, count=len(angled))
    pitches = [abs((w.get("controls") or {}).get("pitch") or 0) for w in angled]
    s.check("angled_yaw_stays_restrained", all(y <= 50.5 for y in yaws), yaws=yaws)
    faces = [abs((w.get("controls") or {}).get("face") or (w.get("look") or {}).get("face") or 0) for w in angled]
    isometric = (c("desktop").get("angled_style") or "isometric") != "perspective"
    rotated = any(y >= 8 for y in yaws) and any(p >= 4 for p in pitches)
    projected = isometric and any(f >= 8 for f in faces) and all(y <= 1.5 for y in yaws)
    s.check("angled_cards_use_depth_rotation", rotated or projected,
            yaws=yaws, pitches=pitches, faces=faces, style=c("desktop").get("angled_style"))
    s.check("layout_change_preserves_active_window",
            any(w.get("active") for w in s.control.windows()), windows=[w.get("id") for w in s.control.windows()])

    config = c("config", "reload")
    s.check("layout_persists_in_desktop_toml", "layout = \"angled\"" in config.get("text", ""), text=config.get("text", "")[-200:])

    c("desktop", "layout", "flat")
    wait_for(lambda: c("list").get("layout") == "flat", 3)
    time.sleep(0.2)
    restored = cells(s)
    s.check("flat_layout_can_be_restored", c("list").get("layout") == "flat" and not overlaps(restored),
            cells=[w["cell"] for w in restored])

    kate = spawn("kate-a", ["kate", "--startanon", str(ROOT / "README.md")], m33.app_env())
    kate2 = spawn("kate-b", ["kate", "--startanon", str(ROOT / "docs/vision.md")], m33.app_env())
    konsole = spawn("konsole", ["konsole", "--separate", "--hide-menubar", "-e", "bash", "-lc", "sleep 30"], m33.app_env())
    wait_for(lambda: len([w for w in s.control.windows() if "kate" in str(w.get("app_id", "")).lower()
                          or "Kate" in str(w.get("title", ""))]) >= 2, 10)
    c("manager", "open", "Overview")
    wait_for(lambda: c("manager", "list").get("open") or c("services", "list").get("open"), 5)
    time.sleep(1.2)
    relations = c("services", "relations")
    overview = relations.get("overview") or []
    kate_group = next((g for g in overview if g.get("kind") == "application"
                       and "kate" in str(g.get("id", "")).lower()), None)
    s.check("services_groups_multiple_windows_of_one_application",
            bool(kate_group) and kate_group.get("window_count", 0) >= 2, overview=overview)
    if kate_group:
        s.check("grouped_measurements_count_unique_processes",
                kate_group.get("process_count", 0) >= 1
                and "unique" in str(kate_group.get("measurement", "")), group=kate_group)
    else:
        s.check("grouped_measurements_count_unique_processes", False, overview=overview)
    unresolved = [g for g in overview if g.get("kind") == "unresolved"]
    assigned_ids = {w.get("id") for g in overview if g.get("kind") == "application" for w in g.get("windows") or []}
    unresolved_ids = {w.get("id") for g in unresolved for w in g.get("windows") or []}
    s.check("unresolved_windows_are_not_silently_assigned",
            bool(unresolved) and assigned_ids.isdisjoint(unresolved_ids),
            assigned=sorted(assigned_ids), unresolved=sorted(unresolved_ids))
    background = [g for g in overview if g.get("kind") == "background"]
    s.check("background_processes_remain_separate", bool(background), kinds=[g.get("kind") for g in overview])
    c("manager", "select", kate_group.get("id") if kate_group else "org.kde.kate")
    details = c("manager", "list")
    s.check("services_details_opens", details.get("view") == "Details", state=details)
    related = details.get("details") or {}
    s.check("services_details_shows_application_windows",
            related.get("kind") == "application" and related.get("window_count", 0) >= 2,
            details=related)
    c("manager", "close")

    for proc in (kate, kate2, konsole):
        if proc.poll() is None:
            proc.terminate()


def inner(args):
    s = m33.Suite(args)
    result = {"mode": args.mode, "size": args.size, "session": "headless" if args.headless else "nested"}
    try:
        s.start()
        test(s)
        log = Path(os.environ["BLACKSWAN_RUN"], "logs/shell.log").read_text(errors="replace")
        errors = [line for line in log.splitlines() if ".qml:" in line]
        s.check("layout_no_qml_warnings", not errors, warnings=errors[:10])
    except Exception as error:
        import traceback
        traceback.print_exc()
        result["error"] = f"{type(error).__name__}: {error}"
    finally:
        result["checks"] = s.checks
        (Path(os.environ["BLACKSWAN_RUN"]) / "m38.json").write_text(json.dumps(result, indent=2) + "\n")
        s.cleanup()
    failed = [k for k, v in s.checks.items() if not v["ok"] and not v.get("skipped")]
    print(json.dumps({"passed": len(s.checks) - len(failed), "failed": failed, "error": result.get("error")}))
    return 1 if failed or "error" in result else 0


def session(args):
    name = f"m38-{args.mode}-{args.size}-{time.strftime('%Y%m%d-%H%M%S')}"
    cmd = [sys.executable, str(ROOT / "tools/sandbox.py"), "kwin", "--name", name,
           "--size", args.size, "--env", "KDE_FULL_SESSION=true", "--setup", "src/platform/kwin/setup.sh",
           "--env", "QT_PLUGIN_PATH=/home/repo/build/workloads/monitor/plugins", "--timeout", "900"]
    if args.headless:
        cmd.append("--headless")
    code = m33.m3.run_sandbox([*cmd, "--", "python3", f"/home/repo/{HERE}/m38.py", "--inside", *sys.argv[1:]])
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
    out = m32.result_files.reserve_or_exit(args.results, f"m38-{args.mode}-{args.size}.json") if args.results else None
    if not args.no_build:
        m33.build(args)
    code, run = session(args)
    produced = run / "m38.json"
    if out and produced.exists():
        m32.result_files.copy_new(produced, out)
    return code


if __name__ == "__main__":
    sys.exit(main())
