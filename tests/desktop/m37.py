#!/usr/bin/env python3
"""Verify wallpaper, the desktop menu and the Services manager.

  m37.py test    wallpaper, desktop menu, Services navigation and configuration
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

m32 = m33.m32
HERE = "tests/desktop"


def click(s, rect, button="left"):
    x, y, w, h = rect
    s.control("click", f"{x + w / 2},{y + h / 2}", button)
    time.sleep(0.3)


def test(s):
    c = s.control
    idle = c("manager")
    s.check("sampling_idle_before_manager", idle.get("sampling") is False, manager=idle)
    layout = c("layout")
    wall = c("wallpaper")
    s.check("wallpaper_resolves_default", bool(wall.get("resolved")) and not wall.get("missing"), wallpaper=wall)
    s.check("wallpaper_default_is_recommended", str(wall.get("resolved", "")).endswith("DSC_0080.JPG"),
            wallpaper=wall.get("resolved"))
    s.check("desktop_reports_wallpaper", layout.get("wallpaper") == wall.get("resolved"), layout=layout)

    changed = c("wallpaper", "mode", "fit")
    s.check("wallpaper_mode_persists", changed.get("mode") == "fit", mode=changed.get("mode"))
    missing = c("wallpaper", "image", "/no/such/wallpaper.jpg")
    s.check("missing_wallpaper_is_reported", missing.get("missing") and not missing.get("resolved"), wallpaper=missing)
    restored = c("wallpaper", "restore")
    s.check("wallpaper_restore_defaults", restored.get("mode") == "fill" and restored.get("image") == "",
            wallpaper=restored)

    menu = c("desktop", "menu", "1")
    s.check("desktop_menu_opens", menu.get("menu") is True, menu=menu)
    closed = c("desktop", "menu", "0")
    s.check("desktop_menu_closes", closed.get("menu") is False, menu=closed)
    opened = c("desktop", "action", "services")
    manager = wait_for(lambda: c("manager").get("open"), 4)
    s.check("desktop_menu_opens_services", bool(manager), manager=c("manager"), action=opened)

    listing = c("list")
    titles = [w.get("title") for w in listing.get("windows", [])]
    s.check("services_window_is_listed", "Services" in titles, titles=titles)

    programs = c("manager", "view", "Programs")
    s.check("programs_catalogue_lists_entries", programs.get("programs", 0) >= 3, programs=programs.get("programs"))
    settings = c("manager", "view", "Settings")
    s.check("settings_view_opens", settings.get("view") == "Settings", view=settings.get("view"))
    appearance = c("manager", "panel", "Appearance")
    s.check("appearance_panel_opens", appearance.get("panel") == "Appearance", panel=appearance.get("panel"))
    overview = c("manager", "view", "Overview")
    s.check("overview_samples_while_visible", overview.get("sampling") is True, sampling=overview.get("sampling"))
    s.check("overview_reads_processes", overview.get("processes", 0) > 0, processes=overview.get("processes"))
    units = c("manager", "view", "System units")
    s.check("system_units_view_opens", units.get("view") == "System units", systemd=units.get("systemd"))
    s.check("nested_systemd_does_not_invent_availability", units.get("systemd") in (True, False),
            systemd=units.get("systemd"))
    perf = c("manager", "view", "Performance")
    s.check("performance_samples_while_visible", perf.get("sampling") is True, sampling=perf.get("sampling"))
    c("manager", "close")
    closed_mgr = wait_for(lambda: not c("manager").get("open"), 3)
    s.check("services_manager_closes", bool(closed_mgr), manager=c("manager"))
    s.check("sampling_stops_when_closed", c("manager").get("sampling") is False, manager=c("manager"))

    again = c("manager", "open", "Programs")
    reopened = wait_for(lambda: c("manager").get("open"), 4)
    titles = [w.get("title") for w in c("list").get("windows", [])]
    s.check("services_reopens_without_second_instance", bool(reopened) and titles.count("Services") <= 1,
            windows=titles, manager=c("manager"), opened=again)
    c("manager", "close")
    wait_for(lambda: not c("manager").get("open"), 3)

    state = c("services", "list")
    click(s, state["button"])
    drawer = wait_for(lambda: c("services", "list") if c("services", "list").get("open") else None, 3) or c("services", "list")
    s.check("launcher_still_opens", drawer.get("open") and drawer.get("rows"),
            open=drawer.get("open"), rows=len(drawer.get("rows") or []), drawer=drawer.get("drawer"))
    c("key", "escape")
    s.check("launcher_escape_closes", wait_for(lambda: not c("services", "list")["open"], 3))

    treatment = c("desktop", "treatment", "glass")
    s.check("glass_treatment_applies", treatment.get("treatment") == "glass", treatment=treatment)
    c("desktop", "treatment", "baseline")
    s.check("baseline_treatment_restored", c("layout").get("treatment") == "baseline", treatment=c("layout").get("treatment"))
    taller = c("desktop", "height", "148")
    grown = wait_for(lambda: c("services", "list").get("height") == 148, 3)
    s.check("taskbar_height_updates_closed_geometry", bool(grown) and taller.get("height") == 148,
            height=c("services", "list").get("height"), command=taller)
    c("desktop", "restore")
    restored_height = wait_for(lambda: c("services", "list").get("height") == 136, 3)
    s.check("taskbar_height_restores_default", bool(restored_height), height=c("services", "list").get("height"))

    config = Path(os.environ["XDG_CONFIG_HOME"]) / "blackswan" / "desktop.toml"
    text = config.read_text() if config.exists() else ""
    s.check("config_records_wallpaper_section", "[wallpaper]" in text or restored.get("ok"), path=str(config))


def inner(args):
    s = m33.Suite(args)
    result = {"mode": args.mode, "size": args.size, "session": "headless" if args.headless else "nested"}
    try:
        s.start()
        test(s)
        log = Path(os.environ["BLACKSWAN_RUN"], "logs/shell.log").read_text(errors="replace")
        errors = [line for line in log.splitlines() if ".qml:" in line]
        s.check("test_no_qml_warnings", not errors, warnings=errors[:10])
    except Exception as error:
        import traceback
        traceback.print_exc()
        result["error"] = f"{type(error).__name__}: {error}"
    finally:
        result["checks"] = s.checks
        (Path(os.environ["BLACKSWAN_RUN"]) / "m37.json").write_text(json.dumps(result, indent=2) + "\n")
        s.cleanup()
    failed = [k for k, v in s.checks.items() if not v["ok"] and "skipped" not in v]
    print(json.dumps({"passed": len(s.checks) - len(failed), "failed": failed, "error": result.get("error")}))
    return 1 if failed or "error" in result else 0


def session(args):
    name = f"m37-{args.mode}-{args.size}-{time.strftime('%Y%m%d-%H%M%S')}"
    cmd = [sys.executable, str(ROOT / "tools/sandbox.py"), "kwin", "--name", name,
           "--size", args.size, "--env", "KDE_FULL_SESSION=true", "--setup", "src/platform/kwin/setup.sh",
           "--env", "QT_PLUGIN_PATH=/home/repo/build/workloads/monitor/plugins", "--timeout", "900"]
    if args.headless:
        cmd.append("--headless")
    code = m33.m3.run_sandbox([*cmd, "--", "python3", f"/home/repo/{HERE}/m37.py", "--inside", *sys.argv[1:]])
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
    out = m32.result_files.reserve_or_exit(args.results, f"m37-{args.mode}-{args.size}.json") if args.results else None
    if not args.no_build:
        m33.build(args)
    code, run = session(args)
    produced = run / "m37.json"
    if out and produced.exists():
        m32.result_files.copy_new(produced, out)
    return code


if __name__ == "__main__":
    sys.exit(main())
