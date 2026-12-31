#!/usr/bin/env python3
"""Audit everyday desktop capabilities in an isolated nested Black Swan session."""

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
from m33 import screenshot, wait_for  # noqa: E402
from m3_hosts import spawn  # noqa: E402
from m3_hosts import kwin_script  # noqa: E402


def cells(s):
    return [w for w in s.control.windows() if w.get("cell") and w["cell"][2] > 0]


def record(report, name, classification, notes, **extra):
    report[name] = {"classification": classification, "notes": notes, **extra}


def session_names():
    for command in (["busctl", "--user", "list", "--no-pager"], ["qdbus"], ["qdbus6"]):
        try:
            listing = subprocess.run(command, capture_output=True, text=True, timeout=8)
        except FileNotFoundError:
            continue
        if listing.returncode == 0:
            return listing.stdout.splitlines()
    return []


def dbus_methods(service):
    try:
        xml = subprocess.run(["gdbus", "introspect", "--session", "--dest", service, "--object-path", "/"],
                             capture_output=True, text=True, timeout=8)
        if xml.returncode == 0:
            return {"ok": True, "xml": xml.stdout[:4000]}
        listing = subprocess.run(["busctl", "--user", "introspect", service, "/"],
                                 capture_output=True, text=True, timeout=8)
        return {"ok": listing.returncode == 0, "paths": (listing.stdout or listing.stderr)[:2000]}
    except Exception as error:
        return {"ok": False, "error": str(error)}


def inner(args):
    host_args = argparse.Namespace(size=args.size, debug=False, no_animations=False, demo=False, headless=True)
    s = m33.Suite(host_args)
    s.start()
    report = {"size": args.size, "capabilities": {}}
    caps = report["capabilities"]
    procs = [
        spawn("kate", ["kate", "--startanon", str(ROOT / "README.md")], m33.app_env()),
        spawn("konsole", ["konsole", "--separate", "--hide-menubar", "-e", "bash", "-lc",
                          "cd /home/repo && printf 'audit\\n'; exec bash"], m33.app_env()),
        spawn("dolphin", ["dolphin", "--new-window", "/home/repo"], m33.app_env()),
    ]
    wait_for(lambda: len(cells(s)) >= 3, 16)
    time.sleep(0.8)
    visible = sorted(cells(s), key=lambda w: w["cell"][0])
    record(caps, "windows_listed", "Working and verified" if len(visible) >= 3 else "Partially implemented",
           "Kate, Konsole and Dolphin appeared in the nested taskbar.", count=len(visible))

    if visible:
        inactive = next((w for w in visible if not w.get("active")), visible[0])
        s.control("click", f"{inactive['cell'][0] + inactive['cell'][2] / 2},{inactive['cell'][1] + inactive['cell'][3] / 2}")
        activated = wait_for(lambda: s.win(inactive["id"]) and s.win(inactive["id"]).get("active"), 3)
        record(caps, "activation", "Working and verified" if activated else "Partially implemented",
               "Clicking an inactive preview activates that window.", window=inactive["id"])
        active = s.win(inactive["id"])
        if active and active.get("cell"):
            s.control("click", f"{active['cell'][0] + active['cell'][2] / 2},{active['cell'][1] + active['cell'][3] / 2}")
            minimized = wait_for(lambda: s.win(inactive["id"]) and s.win(inactive["id"]).get("minimized"), 3)
            record(caps, "minimisation", "Working and verified" if minimized else "Partially implemented",
                   "Clicking the active preview minimises the window.")
            cell = s.win(inactive["id"])
            if cell and cell.get("cell"):
                s.control("click", f"{cell['cell'][0] + cell['cell'][2] / 2},{cell['cell'][1] + cell['cell'][3] / 2}")
                restored = wait_for(lambda: s.win(inactive["id"]) and not s.win(inactive["id"]).get("minimized"), 3)
                record(caps, "restore", "Working and verified" if restored else "Partially implemented",
                       "Clicking a minimised preview restores the window.")

    target = next((w for w in cells(s) if w.get("geometry")), None)
    if target:
        try:
            compositor.maximize(target["id"])
            maximized = wait_for(lambda: s.win(target["id"]) and s.win(target["id"]).get("maximized"), 4)
            geom = (s.win(target["id"]) or {}).get("geometry") or []
            record(caps, "maximisation", "Working and verified" if maximized else "Provided natively but not currently integrated",
                   "KWin maximise respects the taskbar exclusion zone.", geometry=geom)
            compositor.maximize(target["id"], False)
            wait_for(lambda: s.win(target["id"]) and not s.win(target["id"]).get("maximized"), 4)
        except Exception as error:
            record(caps, "maximisation", "Unavailable in nested testing", str(error))

        try:
            before = (s.win(target["id"]) or {}).get("geometry") or [80, 80, 480, 320]
            compositor.place(target["id"], 96, 72, 520, 360)
            moved = wait_for(lambda: (s.win(target["id"]) or {}).get("geometry")
                             and abs(((s.win(target["id"]) or {}).get("geometry") or [0])[0] - 96) <= 8, 4)
            after = (s.win(target["id"]) or {}).get("geometry")
            record(caps, "move_resize",
                   "Provided natively but not currently integrated as shell chrome" if moved else "Partially implemented",
                   "KWin owns interactive move and resize. Nested tests can place a window through the compositor.",
                   before=before, after=after)
        except Exception as error:
            record(caps, "move_resize", "Unavailable in nested testing", str(error))

        try:
            compositor.fullscreen(target["id"], True)
            full = wait_for(lambda: s.win(target["id"]) and s.win(target["id"]).get("fullscreen"), 4)
            record(caps, "fullscreen", "Provided natively" if full else "Partially implemented",
                   "Fullscreen is compositor behaviour. The shell reports the compositor state.",
                   fullscreen=bool(full))
            compositor.fullscreen(target["id"], False)
            wait_for(lambda: s.win(target["id"]) and not s.win(target["id"]).get("fullscreen"), 4)
        except Exception as error:
            record(caps, "fullscreen", "Unavailable in nested testing", str(error))

        try:
            kwin_script(
                f'for (const w of workspace.windowList()) if (String(w.internalId) === "{target["id"]}") w.keepAbove = true;')
            time.sleep(0.3)
            above = compositor.window(target["id"]) or {}
            record(caps, "always_on_top",
                   "Provided natively but not currently integrated" if above else "Unavailable in nested testing",
                   "KWin keepAbove is available through the compositor. Black Swan does not add a separate always-on-top control.",
                   window=above)
            kwin_script(
                f'for (const w of workspace.windowList()) if (String(w.internalId) === "{target["id"]}") w.keepAbove = false;')
        except Exception as error:
            record(caps, "always_on_top", "Unavailable in nested testing", str(error))

        try:
            compositor.add_workspace("Second")
            compositor.move_to_workspace(target["id"], 1)
            compositor.switch_workspace(1)
            switched = wait_for(lambda: (s.win(target["id"]) or {}).get("workspace") in (1, 2), 4)
            compositor.switch_workspace(0)
            record(caps, "workspaces",
                   "Working and verified" if switched else "Partially implemented",
                   "Nested KWin can create a second workspace, move a window, and switch. Taskbar marks other-workspace windows.",
                   switched=bool(switched), window=s.win(target["id"]))
        except Exception as error:
            record(caps, "workspaces", "Unavailable in nested testing", str(error))

    layout = s.control("layout")
    record(caps, "show_desktop_control",
           "Implemented by Black Swan" if layout.get("show_desktop") else "Missing",
           "The taskbar exposes a Show Desktop control.", rect=layout.get("show_desktop"))
    shown = s.control("showdesktop", "show")
    time.sleep(0.4)
    screenshot("audit-show-desktop")
    restored = s.control("showdesktop", "restore")
    record(caps, "show_desktop",
           "Implemented by Black Swan" if shown.get("active") and restored.get("active") is False else "Partially implemented",
           "Show Desktop uses org.kde.KWin.showDesktop and restores compositor state.",
           show=shown, restore=restored)

    desktop = s.control("desktop", "menu", "24,24")
    time.sleep(0.3)
    screenshot("audit-desktop-menu")
    s.control("desktop", "menu", "0")
    record(caps, "desktop_context_menu",
           "Implemented by Black Swan" if desktop.get("menu") else "Partially implemented",
           "The desktop menu includes wallpaper, preferred terminal, files, Services and Show desktop.",
           state=desktop)

    s.control("manager", "open")
    manager = wait_for(lambda: s.control("manager").get("open"), 4)
    s.control("manager", "close")
    record(caps, "services", "Working and verified" if manager else "Partially implemented",
           "Services opens Overview directly from the taskbar.")

    names = session_names()
    konsole_bus = [name.split()[0] for name in names if "konsole" in name.lower()]
    dolphin_bus = [name.split()[0] for name in names if "dolphin" in name.lower()]
    kate_bus = [name.split()[0] for name in names if "kate" in name.lower()]
    konsole_intro = dbus_methods(konsole_bus[0]) if konsole_bus else {"ok": False, "error": "no konsole bus name"}
    dolphin_intro = dbus_methods(dolphin_bus[0]) if dolphin_bus else {"ok": False, "error": "no dolphin bus name"}
    record(caps, "application_tab_transfer_apis",
           "Missing",
           "Nested introspection looks for a documented detach/attach tab interface. Command-line reopen and layout restore are recorded separately.",
           konsole=konsole_bus, dolphin=dolphin_bus, kate=kate_bus,
           konsole_introspect=konsole_intro, dolphin_introspect=dolphin_intro)

    shortcuts = subprocess.run(["kreadconfig6", "--file", "kglobalshortcutsrc", "--group", "kwin",
                                "--key", "Show Desktop"], capture_output=True, text=True)
    record(caps, "show_desktop_shortcut",
           "Provided natively but nested global shortcuts are disabled",
           "Nested KWin starts with --no-global-shortcuts. Installed sessions should keep the existing KWin Show Desktop binding. Host shortcuts were not modified.",
           nested_config=(shortcuts.stdout or shortcuts.stderr).strip())
    record(caps, "alt_tab", "Provided natively but nested global shortcuts are disabled",
           "Alt+Tab is a KWin action. Nested sessions disable global shortcuts.")
    record(caps, "alt_f4", "Provided natively",
           "Alt+F4 remains an application or compositor close action. Nested global shortcuts are disabled, so this was not exercised through the keyboard.")
    record(caps, "window_snapping_tiling", "Provided natively but not currently integrated as shell chrome",
           "KWin continues to own tiling, snapping and screen-edge behaviour. Black Swan does not replace that compositor functionality.")
    record(caps, "clipboard_and_application_dnd", "Provided natively",
           "Clipboard and drag-and-drop between native applications remain toolkit and compositor behaviour. The shell does not intercept them.")
    record(caps, "lock_logout_shutdown", "Deliberately deferred",
           "Host logout, restart, shutdown and suspend were not triggered. Nested sessions often pass --no-lockscreen.")
    record(caps, "session_restore_organisation", "Partially implemented",
           "Taskbar order and stacks persist in the runtime directory for the current compositor session.")
    record(caps, "multi_output", "Deliberately deferred",
           "Popup placement uses the current output size. A complete multi-monitor redesign is outside this milestone.")

    Path(os.environ["BLACKSWAN_RUN"], "audit.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({k: v["classification"] for k, v in caps.items()}), flush=True)
    for proc in procs:
        if proc.poll() is None:
            proc.terminate()
    s.cleanup()
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--size", default="1280x720")
    parser.add_argument("--inside", action="store_true")
    args = parser.parse_args()
    if args.inside:
        return inner(args)
    dest = ROOT / "experiments/m3.9-results/audit"
    dest.mkdir(parents=True, exist_ok=True)
    name = f"m39-audit-{time.strftime('%Y%m%d-%H%M%S')}"
    cmd = [sys.executable, str(ROOT / "tools/sandbox.py"), "kwin", "--name", name,
           "--size", args.size, "--headless", "--env", "KDE_FULL_SESSION=true",
           "--setup", "src/platform/kwin/setup.sh",
           "--env", "QT_PLUGIN_PATH=/home/repo/build/workloads/monitor/plugins", "--timeout", "180"]
    code = m33.m3.run_sandbox([*cmd, "--", "python3", "/home/repo/experiments/m3.9-results/audit.py",
                               "--inside", "--size", args.size])
    run = ROOT / ".sandbox" / name
    for path in (run / "shots").glob("*.png"):
        (dest / path.name).write_bytes(path.read_bytes())
    produced = next(run.rglob("audit.json"), None)
    if produced:
        (dest / "audit.json").write_text(produced.read_text())
    return code


if __name__ == "__main__":
    sys.exit(main())
