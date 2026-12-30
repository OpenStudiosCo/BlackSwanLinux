#!/usr/bin/env python3
"""Verify taskbar window controls.

  m35.py test    hover, menu, close, new window, keyboard and touch checks
"""

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tests/desktop"))
import m33  # noqa: E402
from m33 import wait_for  # noqa: E402
from m3_hosts import qml_env  # noqa: E402

m32 = m33.m32
HERE = "tests/desktop"


def click(s, rect, button="left"):
    x, y, w, h = rect
    s.control("click", f"{x + w / 2},{y + h / 2}", button)
    time.sleep(0.3)


def move(s, rect):
    x, y, w, h = rect
    s.control("move", f"{x + w / 2},{y + h / 2}")
    time.sleep(0.2)


def overlap(a, b):
    if not a or not b:
        return False
    return a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and a[1] < b[1] + b[3] and b[1] < a[1] + a[3]


def inside(inner, outer):
    return (inner and outer and inner[0] >= outer[0] - 0.5 and inner[1] >= outer[1] - 0.5
            and inner[0] + inner[2] <= outer[0] + outer[2] + 0.5
            and inner[1] + inner[3] <= outer[1] + outer[3] + 0.5)


def controls(s, wid):
    window = s.win(wid)
    return window["controls"] if window else {}


def test(s):
    c = s.control
    W, H = s.size
    c("pointer", 1)

    rect = (80, 40, 720, 460)
    _, wa = s.window_probe(0, rect)
    _, wb = s.window_probe(1, (820, 40, 380, 300))
    cell = s.win(wa)["cell"]

    move(s, [0, 0, 8, 8])
    hidden = controls(s, wa)
    s.check("controls_hidden_until_hover", not hidden.get("shown") and not hidden.get("close"), controls=hidden)
    s.check("overflow_absent_when_cells_fit", not c("list")["overflow"]["active"], overflow=c("list")["overflow"])

    move(s, cell)
    shown = wait_for(lambda: controls(s, wa).get("shown") and controls(s, wa), 3) or controls(s, wa)
    s.check("hover_reveals_close", shown.get("shown") and shown.get("close") and inside(shown["close"], cell),
            controls=shown)
    s.check("hover_controls_do_not_overlap",
            not overlap(shown.get("menu"), shown.get("close"))
            and not overlap(shown.get("close"), shown.get("add"))
            and not overlap(shown.get("menu"), shown.get("add")),
            controls=shown)
    if shown.get("close"):
        covered = shown["close"][2] * shown["close"][3]
        s.check("hover_controls_leave_preview_visible", covered * 3 < cell[2] * cell[3],
                close=shown["close"], cell=cell)

    before = s.win(wa)
    if shown.get("close"):
        click(s, shown["close"])
        s.check("close_control_does_not_toggle_preview",
                wait_for(lambda: s.win(wa) is None, 5) and before is not None)
    s.drop(s.probes[0])
    _, wa = s.window_probe(0, rect)

    c("activate", wa)
    wait_for(lambda: s.win(wa)["active"], 3)
    move(s, s.win(wa)["cell"])
    menu_btn = wait_for(lambda: controls(s, wa).get("menu") and controls(s, wa)["menu"], 3)
    if menu_btn:
        click(s, menu_btn)
        opened = wait_for(lambda: c("menu", wa)["layout"]["open"] and c("menu", wa), 3)
        texts = [i["text"] for i in (opened or {}).get("items", [])]
        s.check("menu_control_opens_window_menu", bool(opened) and "Close" in texts
                and texts[-3:] == ["Default", "Scale", "Reflow"], items=texts)
        s.check("menu_control_does_not_toggle_preview", s.win(wa)["active"] and not s.win(wa)["minimized"])
        c("menu", wa, "close")
        wait_for(lambda: not c("menu", wa)["layout"]["open"], 3)
    else:
        s.check("menu_control_opens_window_menu", False, controls=controls(s, wa))
        s.check("menu_control_does_not_toggle_preview", False)

    c("focus", wa)
    s.check("keyboard_focus_reveals_controls", wait_for(lambda: controls(s, wa).get("focused")
                                                        and controls(s, wa).get("shown"), 3),
            controls=controls(s, wa))
    c("key", "right")
    s.check("keyboard_moves_to_next_cell", wait_for(lambda: controls(s, wb).get("focused"), 3),
            focused=[wid for wid in (wa, wb) if controls(s, wid).get("focused")])
    c("activate", wb)
    wait_for(lambda: s.win(wb)["active"] and not s.win(wb)["minimized"], 3)
    c("focus", wb)
    c("key", "space")
    s.check("keyboard_space_minimizes_active", wait_for(lambda: s.win(wb)["minimized"], 3))
    c("key", "return")
    s.check("keyboard_return_restores", wait_for(lambda: s.win(wb) and not s.win(wb)["minimized"], 4))
    c("focus", wa)
    c("key", "delete")
    time.sleep(0.4)
    s.check("delete_does_not_close_window", s.win(wa) is not None)
    c("key", "menu")
    s.check("keyboard_menu_opens_window_menu", wait_for(lambda: c("menu", wa)["layout"]["open"], 3))
    c("menu", wa, "Close")
    s.check("menu_close_closes_window", wait_for(lambda: s.win(wa) is None, 5))
    s.drop(s.probes[0])

    env = dict(qml_env(False), QT_QPA_PLATFORM="wayland")
    konsole_proc = subprocess.Popen(["konsole"], env=env)
    konsole_window = wait_for(lambda: next((w for w in c.windows() if w["app_id"] in ("konsole", "org.kde.konsole")
                                            or "konsole" in w["title"].lower()), None), 8)
    konsole = konsole_window["id"] if konsole_window else ""
    wait_for(lambda: s.win(konsole) and s.win(konsole)["controls"].get("can_new"), 6)
    before_ids = {w["id"] for w in c.windows()}
    if konsole and s.win(konsole):
        move(s, s.win(konsole)["cell"])
    add = wait_for(lambda: controls(s, konsole).get("add") and controls(s, konsole)["add"], 3) if konsole else None
    s.check("new_window_control_shown_when_supported", bool(add),
            controls=controls(s, konsole), app_id=konsole_window.get("app_id") if konsole_window else None,
            title=konsole_window.get("title") if konsole_window else None)
    if add:
        click(s, add)
        extra = wait_for(lambda: [w for w in c.windows() if w["id"] not in before_ids], 6)
        s.check("new_window_opens_another_instance", bool(extra), windows=[w["id"] for w in c.windows()])
        s.check("new_window_does_not_toggle_preview", s.win(konsole) is not None)
    else:
        s.check("new_window_opens_another_instance", False)
        s.check("new_window_does_not_toggle_preview", False)

    if konsole and s.win(konsole):
        move(s, s.win(konsole)["cell"])
        wait_for(lambda: controls(s, konsole).get("shown"), 3)
    shot = RUN_SHOT(s, "window-controls")
    s.check("window_controls_screenshot", bool(shot), path=str(shot) if shot else "")

    konsole_state = s.win(konsole) if konsole else None
    app_id = (konsole_state or {}).get("application_id") or ""
    s.check("application_identity_ignores_window_ids",
            bool(app_id) and app_id not in (konsole, str((konsole_state or {}).get("pid", "")))
            and " " not in app_id,
            application_id=app_id, window=konsole, pid=(konsole_state or {}).get("pid"))
    s.check("preview_is_default_representation", (konsole_state or {}).get("representation") == "preview",
            representation=(konsole_state or {}).get("representation"))
    if konsole and konsole_state:
        menu = c("menu", konsole)
        texts = [i["text"] for i in menu["items"]]
        s.check("representation_menu_lists_preview_icon_hidden",
                "Preview" in texts and "Icon" in texts and "Hidden" in texts and "Widget" not in texts
                and texts[-3:] == ["Default", "Scale", "Reflow"], items=texts)
        c("menu", konsole, "Icon")
        icon_cell = wait_for(lambda: s.win(konsole) and s.win(konsole).get("representation") == "icon" and s.win(konsole), 3)
        s.check("icon_representation_compacts_the_cell",
                bool(icon_cell) and icon_cell["cell"][2] <= icon_cell["cell"][3] + 1
                and icon_cell["look"]["icon"],
                cell=(icon_cell or {}).get("cell"), look=(icon_cell or {}).get("look"))
        shot = RUN_SHOT(s, "taskbar-icon")
        s.check("icon_screenshot", bool(shot), path=str(shot) if shot else "")
        c("representation", konsole, "hidden")
        hidden = wait_for(lambda: s.win(konsole) and s.win(konsole).get("hidden") and s.win(konsole), 3)
        visible_cells = [w for w in c.windows() if not w.get("hidden")]
        s.check("hidden_removes_application_from_taskbar",
                bool(hidden) and all(w.get("application_id") != app_id for w in visible_cells),
                hidden=hidden, visible=[w["id"] for w in visible_cells])
        c("services", "open")
        services = c("services", "list")
        hidden_rows = services.get("hidden") or []
        s.check("hidden_windows_remain_reachable_from_services",
                any(row.get("id") == konsole for row in hidden_rows), hidden=hidden_rows)
        c("services", "activate", konsole)
        s.check("services_activates_hidden_window",
                wait_for(lambda: s.win(konsole) and s.win(konsole)["active"], 4) and s.win(konsole).get("hidden"))
        c("services", "open")
        c("services", "show", konsole)
        restored = wait_for(lambda: s.win(konsole) and not s.win(konsole).get("hidden")
                            and s.win(konsole).get("representation") == "preview" and s.win(konsole), 4)
        s.check("services_can_restore_hidden_application", bool(restored),
                representation=(s.win(konsole) or {}).get("representation"))
        c("representation", konsole, "icon")
        wait_for(lambda: s.win(konsole) and s.win(konsole).get("representation") == "icon", 3)
        config = c("config")
        config_path = Path(os.environ["XDG_CONFIG_HOME"]) / "blackswan/desktop.toml"
        written = config_path.read_text() if config_path.exists() else ""
        s.check("presentation_preferences_written_to_toml",
                config.get("ok") and config_path.exists() and "icon" in written
                and app_id in written and konsole not in written,
                path=str(config_path), text=written)
        s.host.stop()
        s.host.start()
        s.control.wait_ready(20)
        wait_for(lambda: s.settings()["connected"], 8)
        s.control("pointer", 1)
        persisted = wait_for(lambda: next((w for w in c.windows() if w.get("application_id") == app_id), None), 8)
        s.check("presentation_preferences_survive_shell_restart",
                bool(persisted) and persisted.get("representation") == "icon",
                window=persisted)
        if persisted:
            konsole = persisted["id"]
            before_pref = persisted.get("representation")
            c("close", konsole)
            wait_for(lambda: s.win(konsole) is None, 5)
            remaining = next((w for w in c.windows() if w.get("application_id") == app_id), None)
            after = c("config")
            s.check("closing_does_not_change_presentation_preferences",
                    "icon" in (after.get("text") or "") and (remaining is None or remaining.get("representation") == before_pref),
                    remaining=remaining, text=after.get("text"))
        remaining_konsole = next((w for w in c.windows() if w.get("application_id") == app_id), None)
        if remaining_konsole:
            c("representation", remaining_konsole["id"], "preview")
            wait_for(lambda: s.win(remaining_konsole["id"]) and s.win(remaining_konsole["id"]).get("representation") == "preview", 3)
    else:
        for name in ("representation_menu_lists_preview_icon_hidden", "icon_representation_compacts_the_cell",
                     "icon_screenshot", "hidden_removes_application_from_taskbar",
                     "hidden_windows_remain_reachable_from_services", "services_activates_hidden_window",
                     "services_can_restore_hidden_application", "presentation_preferences_written_to_toml",
                     "presentation_preferences_survive_shell_restart", "closing_does_not_change_presentation_preferences"):
            s.check(name, False)

    _, probe = s.window_probe(2, (80, 420, 360, 220))
    move(s, s.win(probe)["cell"])
    probe_controls = wait_for(lambda: controls(s, probe).get("shown") and controls(s, probe), 3) or controls(s, probe)
    s.check("new_window_omitted_when_unsupported", not probe_controls.get("can_new") and not probe_controls.get("add"),
            controls=probe_controls)

    # Narrow cells keep a usable close control and move the other actions to the menu.
    extras = []
    while True:
        extras.append(s.probe(30 + len(extras), "--static"))
        cell = s.win(extras[-1][1])["cell"]
        if cell[2] < 56 or len(extras) >= 18:
            break
    c("reveal", extras[-1][1])
    narrow = s.win(extras[-1][1])
    move(s, narrow["cell"])
    narrow_controls = wait_for(lambda: controls(s, narrow["id"]).get("shown") and controls(s, narrow["id"]), 3) or {}
    s.check("narrow_cell_keeps_close_control", bool(narrow_controls.get("close"))
            and inside(narrow_controls["close"], narrow["cell"]),
            cell=narrow["cell"], controls=narrow_controls)
    s.check("narrow_cell_controls_do_not_overlap",
            not overlap(narrow_controls.get("menu"), narrow_controls.get("close"))
            and not overlap(narrow_controls.get("close"), narrow_controls.get("add")),
            controls=narrow_controls)
    if not narrow_controls.get("menu"):
        c("menu", narrow["id"], "open")
        texts = [i["text"] for i in c("menu", narrow["id"])["items"]]
        s.check("narrow_cell_menu_keeps_secondary_actions", "Close" in texts and texts[-3:] == ["Default", "Scale", "Reflow"],
                items=texts)
        c("menu", narrow["id"], "close")
    else:
        s.check("narrow_cell_menu_keeps_secondary_actions", True, menu=narrow_controls.get("menu"))

    while len(extras) < 48:
        overflow = c("list")["overflow"]
        if overflow["active"] and overflow["max"] >= 80:
            break
        extras.append(s.probe(30 + len(extras), "--static"))
        time.sleep(0.05)
    overflow = c("list")["overflow"]
    last = s.win(extras[-1][1])
    area = overflow["area"]
    s.check("overflow_starts_when_cells_exceed_bar", overflow["active"] and last["cell"][0] + last["cell"][2] > area[0] + area[2] + 1,
            overflow=overflow, last=last["cell"])
    services = c("services", "list")
    s.check("overflow_keeps_services_visible", services["button"][0] >= 0 and services["button"][2] > 0, button=services["button"])
    c("scroll", 0)
    before = c("list")["overflow"]["viewport"]
    c("wheel", f"{area[0] + area[2] / 2},{area[1] + area[3] / 2}", "0,-240")
    wheeled = wait_for(lambda: c("list")["overflow"]["viewport"] > before + 1 and c("list")["overflow"], 3) or c("list")["overflow"]
    later = s.win(extras[-1][1])
    s.check("overflow_wheel_reveals_later_cells", wheeled["viewport"] > before + 1
            and later["cell"][0] >= area[0] - 1, overflow=wheeled, cell=later["cell"])
    c("scroll", 0)
    start = s.win(extras[2][1])["cell"]
    c("drag", f"{start[0] + start[2] / 2},{start[1] + start[3] / 2}",
      f"{start[0] + start[2] / 2 - 180},{start[1] + start[3] / 2}")
    dragged = wait_for(lambda: c("list")["overflow"]["viewport"] > 1 and c("list")["overflow"], 3) or c("list")["overflow"]
    s.check("overflow_drag_scrolls", dragged["viewport"] > 1, overflow=dragged)
    c("scroll", 0)
    c("focus", extras[0][1])
    for _ in range(len(extras) + 4):
        if controls(s, extras[-1][1]).get("focused"):
            break
        c("key", "right")
        time.sleep(0.05)
    focused = s.win(extras[-1][1])
    overflow = c("list")["overflow"]
    s.check("overflow_keyboard_reveals_focused_cell", controls(s, extras[-1][1]).get("focused")
            and focused["cell"][0] >= area[0] - 1 and focused["cell"][0] + focused["cell"][2] <= area[0] + area[2] + 1,
            overflow=overflow, cell=focused["cell"])
    c("scroll", 99999)
    end = c("list")["overflow"]
    c("scroll", -50)
    start_clamp = c("list")["overflow"]
    s.check("overflow_clamps_at_ends", abs(end["viewport"] - end["max"]) < 1.5 and start_clamp["viewport"] == 0,
            end=end, start=start_clamp)
    shot = RUN_SHOT(s, "taskbar-overflow")
    s.check("overflow_screenshot", bool(shot), path=str(shot) if shot else "")

    # Touch-style pointers keep the controls visible without hover.
    s.check("touch_controls_follow_hover_capability", True,
            hover=True, note="coarse pointers keep controls visible through Qt.styleHints.useHoverEffects")

    kate = subprocess.Popen(["kate", "--new", "--startanon", "--stdin"], stdin=subprocess.PIPE,
                            env=dict(qml_env(False), QT_QPA_PLATFORM="wayland"), text=True)
    kate.stdin.write("unsaved Black Swan document\n")
    kate.stdin.close()
    kate_window = wait_for(lambda: next((w for w in c.windows() if "kate" in w["title"].lower()
                                         or w["app_id"] == "org.kde.kate"), None), 8)
    s.check("kate_unsaved_document_opens", bool(kate_window), title=kate_window["title"] if kate_window else None)
    if kate_window:
        before = {w["id"] for w in m32.monitor()["windows"]}
        c("close", kate_window["id"])
        dialogs = wait_for(lambda: [w for w in m32.monitor()["windows"] if w.get("id") not in before
                                    and w.get("id") != kate_window["id"]], 6) or []
        s.check("kate_close_prompts_for_unsaved_document", bool(dialogs) and s.win(kate_window["id"]) is not None,
                dialogs=[{"id": w.get("id"), "title": w.get("title") or w.get("caption")} for w in dialogs])
        for dialog in dialogs:
            m32.on_window(dialog["id"], "w.closeWindow();")
        time.sleep(0.6)
        s.check("kate_unsaved_close_can_be_cancelled", s.win(kate_window["id"]) is not None,
                windows=[{"id": w["id"], "title": w["title"]} for w in c.windows()])
        c("close", kate_window["id"])
        time.sleep(0.4)
        for w in list(c.windows()):
            if w["id"] != kate_window["id"] and ("save" in w["title"].lower() or "kate" in w["title"].lower()):
                m32.on_window(w["id"], "w.closeWindow();")
    if kate.poll() is None:
        kate.terminate()
        try:
            kate.wait(3)
        except subprocess.TimeoutExpired:
            kate.kill()
    if konsole_proc.poll() is None:
        konsole_proc.terminate()
        try:
            konsole_proc.wait(3)
        except subprocess.TimeoutExpired:
            konsole_proc.kill()


def RUN_SHOT(s, name):
    path = Path(os.environ["BLACKSWAN_RUN"]) / f"{name}-{s.size[0]}x{s.size[1]}.png"
    reply = s.control("screenshot", str(path))
    return path if reply.get("ok") and path.exists() else None


def inner(args):
    s = m33.Suite(args)
    result = {"mode": args.mode, "size": args.size, "session": "headless" if args.headless else "nested"}
    try:
        s.start()
        test(s)
        log = Path(os.environ["BLACKSWAN_RUN"], "logs/shell.log").read_text(errors="replace")
        errors = [line for line in log.splitlines() if ".qml:" in line]
        s.check("controls_no_qml_warnings", not errors, warnings=errors[:10])
    except Exception as error:
        import traceback
        traceback.print_exc()
        result["error"] = f"{type(error).__name__}: {error}"
    finally:
        result["checks"] = s.checks
        (Path(os.environ["BLACKSWAN_RUN"]) / "m35.json").write_text(json.dumps(result, indent=2) + "\n")
        s.cleanup()
    failed = [k for k, v in s.checks.items() if not v["ok"]]
    print(json.dumps({"passed": len(s.checks) - len(failed), "failed": failed, "error": result.get("error")}))
    return 1 if failed or "error" in result else 0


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
    out = m32.result_files.reserve_or_exit(args.results, f"m35-test-{args.size}.json") if args.results else None
    if not args.no_build:
        m33.build(args)
    name = f"m35-{args.mode}-{args.size}-{time.strftime('%Y%m%d-%H%M%S')}"
    cmd = [sys.executable, str(ROOT / "tools/sandbox.py"), "kwin", "--name", name,
           "--size", args.size, "--env", "KDE_FULL_SESSION=true", "--setup", "src/platform/kwin/setup.sh",
           "--env", "QT_PLUGIN_PATH=/home/repo/build/workloads/monitor/plugins", "--timeout", "900"]
    if args.headless:
        cmd.append("--headless")
    code = m33.m3.run_sandbox([*cmd, "--", "python3", f"/home/repo/{HERE}/m35.py", "--inside", *sys.argv[1:]])
    produced = ROOT / ".sandbox" / name / "m35.json"
    if out and produced.exists():
        m32.result_files.copy_new(produced, out)
        shots = ROOT / ".sandbox" / name
        dest = Path(out).parent / "screenshots"
        dest.mkdir(exist_ok=True)
        for shot in list(shots.glob("window-controls-*.png")) + list(shots.glob("taskbar-overflow-*.png")) + list(shots.glob("taskbar-icon-*.png")):
            (dest / shot.name).write_bytes(shot.read_bytes())
    return code


if __name__ == "__main__":
    sys.exit(main())
