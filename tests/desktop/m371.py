#!/usr/bin/env python3
"""Verify M3.7.1 application launching and preferred-application integration.

  m371.py test    launch, terminal, file manager, resources and missing applications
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


def windows_named(s, needle):
    return [w for w in s.control.windows() if needle.lower() in str(w.get("title", "")).lower()
            or needle.lower() in str(w.get("app_id", "")).lower()]


def test(s):
    c = s.control
    programs = c("manager", "view", "Programs")
    s.check("programs_open_for_launch", programs.get("view") == "Programs", programs=programs)
    launched = c("services", "launch", "org.kde.kate")
    kate = wait_for(lambda: windows_named(s, "kate") or windows_named(s, "Kate"), 8)
    s.check("launch_application_from_services", bool(launched.get("ok")) and bool(kate),
            launched=launched, windows=[w.get("title") for w in s.control.windows()])
    c("manager", "close")

    first = len(windows_named(s, "konsole") + windows_named(s, "Konsole"))
    terminal = c("launch", "terminal", "")
    konsole = wait_for(lambda: len(windows_named(s, "konsole") + windows_named(s, "Konsole")) > first, 8)
    s.check("launch_preferred_terminal", bool(terminal.get("ok")) and bool(konsole),
            terminal=terminal, preferred=terminal.get("terminal"))
    second = c("launch", "terminal", "/home/repo")
    more = wait_for(lambda: len(windows_named(s, "konsole") + windows_named(s, "Konsole")) >= first + 2, 8)
    s.check("launch_terminal_in_working_directory", bool(second.get("ok")) and bool(more),
            terminal=second)

    files = c("launch", "preferred", "filemanager")
    dolphin = wait_for(lambda: windows_named(s, "dolphin") or windows_named(s, "Dolphin"), 8)
    s.check("launch_preferred_file_manager", bool(files.get("ok")) and bool(dolphin),
            files=files, preferred=files.get("files"))

    resource = Path(os.environ.get("BLACKSWAN_REPO", "/home/repo")) / "README.md"
    opened = c("launch", "resource", str(resource))
    handler = wait_for(lambda: windows_named(s, "kate") or windows_named(s, "README")
                       or windows_named(s, "Kate"), 8)
    s.check("open_resource_with_preferred_application", bool(opened.get("ok")) and bool(handler),
            opened=opened)

    again = c("launch", "application", "org.kde.konsole")
    extra = wait_for(lambda: len(windows_named(s, "konsole") + windows_named(s, "Konsole")) >= first + 3, 8)
    s.check("launch_second_application_window", bool(again.get("ok")) and bool(extra), launched=again)

    missing = c("launch", "application", "org.example.missing")
    s.check("missing_application_is_rejected", missing.get("ok") is False, missing=missing)

    hidden = c("manager", "view", "Programs")
    listing = c("services", "list")
    names = [row.get("id") for row in listing.get("applications", [])]
    firefox_desktop = Path("/usr/share/applications/firefox.desktop")
    firefox_listed_ok = True
    if firefox_desktop.exists():
        text = firefox_desktop.read_text(errors="replace")
        firefox_hidden = "NoDisplay=true" in text or "\nHidden=true" in text
        firefox_listed_ok = ("firefox" not in names) if firefox_hidden else True
    else:
        firefox_listed_ok = "firefox" not in names
    s.check("hidden_applications_stay_omitted",
            hidden.get("programs", 0) >= 3 and firefox_listed_ok
            and "com.openstudiosco.blackswan.shell" not in names,
            applications=names, programs=hidden.get("programs"),
            firefox_desktop=firefox_desktop.exists())
    c("manager", "close")

    menu = c("desktop", "action", "terminal")
    s.check("desktop_menu_opens_preferred_terminal", bool(menu.get("ok")), menu=menu)
    files_menu = c("desktop", "action", "files")
    s.check("desktop_menu_opens_preferred_file_manager", bool(files_menu.get("ok")), menu=files_menu)

    scheme = c("theme", "scheme", "BlackSwanLight")
    wait_for(lambda: "BlackSwanLight" in Path(os.environ["XDG_CONFIG_HOME"], "kdeglobals").read_text(), 8)
    time.sleep(0.8)
    profile = Path(os.environ["XDG_DATA_HOME"]) / "konsole" / "BlackSwan.profile"
    text = profile.read_text() if profile.exists() else ""
    kde = Path(os.environ["XDG_CONFIG_HOME"], "kdeglobals").read_text()
    s.check("konsole_profile_follows_light_scheme", "ColorScheme=BlackSwanLight" in text,
            profile=text, scheme=scheme, kde=kde[-200:])
    c("theme", "scheme", "BlackSwanDark")
    wait_for(lambda: "BlackSwanDark" in Path(os.environ["XDG_CONFIG_HOME"], "kdeglobals").read_text(), 8)
    time.sleep(0.8)
    text = profile.read_text() if profile.exists() else ""
    s.check("konsole_profile_follows_dark_scheme", "ColorScheme=BlackSwanDark" in text, profile=text)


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
        (Path(os.environ["BLACKSWAN_RUN"]) / "m371.json").write_text(json.dumps(result, indent=2) + "\n")
        s.cleanup()
    failed = [k for k, v in s.checks.items() if not v["ok"] and "skipped" not in v]
    print(json.dumps({"passed": len(s.checks) - len(failed), "failed": failed, "error": result.get("error")}))
    return 1 if failed or "error" in result else 0


def session(args):
    name = f"m371-{args.mode}-{args.size}-{time.strftime('%Y%m%d-%H%M%S')}"
    cmd = [sys.executable, str(ROOT / "tools/sandbox.py"), "kwin", "--name", name,
           "--size", args.size, "--env", "KDE_FULL_SESSION=true", "--setup", "src/platform/kwin/setup.sh",
           "--env", "QT_PLUGIN_PATH=/home/repo/build/workloads/monitor/plugins", "--timeout", "900"]
    if args.headless:
        cmd.append("--headless")
    code = m33.m3.run_sandbox([*cmd, "--", "python3", f"/home/repo/{HERE}/m371.py", "--inside", *sys.argv[1:]])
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
    out = m32.result_files.reserve_or_exit(args.results, f"m371-{args.mode}-{args.size}.json") if args.results else None
    if not args.no_build:
        m33.build(args)
    code, run = session(args)
    produced = run / "m371.json"
    if out and produced.exists():
        m32.result_files.copy_new(produced, out)
    return code


if __name__ == "__main__":
    sys.exit(main())
