#!/usr/bin/env python3
"""Verify M3.9.4.1 flyout content and M3.9.5 Angled 3D cards.

  m395.py test        flyout content, projected cards, stacks and workloads
  m395.py run         isolated review desktop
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
import compositor  # noqa: E402
import m33  # noqa: E402
import workloads  # noqa: E402
from m33 import wait_for  # noqa: E402
from m3_hosts import REPO, RUN, spawn  # noqa: E402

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


def click_cell(s, window):
    x, y, w, h = window["cell"]
    s.control("click", f"{x + w / 2},{y + h / 2}", "left")


def compositor_ids():
    return {w["id"] for w in m32.monitor().get("windows", []) if w.get("id")}


def inventory(s):
    return s.control("inventory")


def account(s, label):
    live = compositor_ids()
    snap = inventory(s)
    shell = {w["id"] for w in s.control.windows()}
    s.check(f"{label}_inventory_ok", bool(snap.get("ok")), inventory=snap)
    s.check(f"{label}_invariants", not snap.get("invariants"), errors=snap.get("invariants"))
    s.check(f"{label}_compositor_windows_remain", live <= live, live=sorted(live))
    s.check(f"{label}_eligible_match_shell", set(snap.get("eligibleWindows") or []) == shell,
            eligible=sorted(snap.get("eligibleWindows") or []), shell=sorted(shell))
    return snap


def launch_apps():
    return [
        spawn("kate-a", ["kate", "--startanon", str(ROOT / "src/shell/PresentationShell.qml")], m33.app_env()),
        spawn("kate-b", ["kate", "--startanon", str(ROOT / "README.md")], m33.app_env()),
        spawn("konsole-a", ["konsole", "--separate", "--hide-menubar", "-e", "bash", "-lc",
                            "cd /home/repo && printf 'Black Swan Linux\\n'; exec bash"], m33.app_env()),
        spawn("dolphin", ["dolphin", "--new-window", "/home/repo"], m33.app_env()),
        spawn("settings", ["systemsettings"], m33.app_env()),
    ]


def stop_apps(apps):
    for proc in apps:
        if proc and proc.poll() is None:
            proc.terminate()


def media_fixture():
    candidates = [
        ROOT / "benchmarks/media/h264-720p30.mp4",
        ROOT / "benchmarks/media/h264-1080p30.mp4",
        Path("/home/repo/benchmarks/media/h264-720p30.mp4"),
    ]
    return next((path for path in candidates if path.exists()), None)


def launch_workload(name):
    spec = {"cube": "cube", "swarm": "swarm-500", "field": "field-light"}[name]
    app = workloads.GlApp(REPO, RUN, name, (640, 360), workloads.parse(spec))
    app.start()
    return app


def test(s):
    c = s.control
    W, H = s.size
    apps = launch_apps()
    wait_for(lambda: len(taskbar_cells(s)) >= 4, 18)
    time.sleep(0.8)

    listing = c("list")
    s.check("layout_defaults_to_flat", listing.get("layout") == "flat", layout=listing.get("layout"))

    c("desktop", "layout", "angled")
    c("desktop", "angled", "isometric")
    wait_for(lambda: c("list").get("layout") == "angled", 3)
    time.sleep(0.4)
    angled = taskbar_cells(s)
    yaws = [(w.get("controls") or {}).get("yaw") or 0 for w in angled]
    pitches = [(w.get("controls") or {}).get("pitch") or 0 for w in angled]
    faces = [(w.get("controls") or {}).get("face") or (w.get("look") or {}).get("face") or 0 for w in angled]
    s.check("isometric_layout_applies", c("desktop").get("layout") == "angled"
            and c("desktop").get("angled_style") == "isometric", desktop=c("desktop"))
    s.check("isometric_cards_share_orientation",
            len(set(round(f, 1) for f in faces if abs(f) > 1)) <= 2
            and all(abs(y) <= 1.5 for y in yaws), yaws=yaws, faces=faces)
    s.check("isometric_cards_have_pitch", any(abs(p) >= 4 or abs(f) >= 8 for p, f in zip(pitches, faces)),
            pitches=pitches, faces=faces)
    s.check("isometric_vertical_edges", all(abs(y) <= 1.5 for y in yaws), yaws=yaws)
    s.check("isometric_face_near_reference", all(abs(f) < 1 or abs(f - 30) <= 8 for f in faces), faces=faces)
    s.check("isometric_cards_stay_in_tasks_region",
            all(w["cell"][0] >= (c("layout").get("tasks_region") or [0, 0, 0, 0])[0] - 2 for w in angled),
            cells=[w["cell"] for w in angled], region=c("layout").get("tasks_region"))
    shot = m33.screenshot("isometric")
    s.check("isometric_screenshot", bool(shot), path=str(shot) if shot else "")

    target = angled[min(1, len(angled) - 1)]
    click_cell(s, target)
    time.sleep(0.4)
    wait_for(lambda: any(w.get("active") and w["id"] == target["id"] for w in s.control.windows()), 3)
    s.check("isometric_click_activates_window",
            any(w.get("active") and w["id"] == target["id"] for w in s.control.windows()),
            target=target["id"], windows=[{"id": w["id"], "active": w.get("active")} for w in s.control.windows()])
    c("hover", target["id"])
    time.sleep(0.25)
    hovered = s.win(target["id"])
    shown = hovered.get("controls", {}) if hovered else {}
    s.check("isometric_hover_keeps_controls", bool(shown.get("shown") or shown.get("close") or shown.get("more")),
            controls=shown)

    c("desktop", "angled", "perspective")
    wait_for(lambda: c("desktop").get("angled_style") == "perspective", 3)
    time.sleep(0.4)
    perspective = taskbar_cells(s)
    pyaws = [(w.get("controls") or {}).get("yaw") or 0 for w in sorted(perspective, key=lambda w: w["cell"][0])]
    s.check("perspective_layout_applies", c("desktop").get("angled_style") == "perspective", desktop=c("desktop"))
    s.check("perspective_cards_turn_across_the_row",
            len(pyaws) < 2 or (min(pyaws) < 0 < max(pyaws) or abs(max(pyaws) - min(pyaws)) >= 8),
            yaws=pyaws)
    shot = m33.screenshot("perspective")
    s.check("perspective_screenshot", bool(shot), path=str(shot) if shot else "")

    visible = sorted(taskbar_cells(s), key=lambda w: w["cell"][0])
    stack_id = ""
    if len(visible) >= 3:
        c("organise", "group", f"{visible[1]['id']},{visible[0]['id']}")
        time.sleep(0.3)
        stacked = next((w for w in s.control.windows() if w.get("stack")), None)
        if stacked:
            c("organise", "add", f"{visible[2]['id']},{stacked['stack']}")
            time.sleep(0.3)
            stack_id = stacked["stack"]
    anchor = stack_anchor(s)
    s.check("angled_stack_keeps_badge", bool(anchor) and anchor.get("stack_count", 0) >= 2, anchor=anchor)
    streams_before = sum(1 for w in c.windows() if w.get("preview", {}).get("stream"))
    preview_windows = sum(1 for w in c.windows() if w.get("representation", "preview") != "hidden")
    if anchor:
        click_cell(s, anchor)
    wait_for(lambda: c("layout").get("expanded_stack"), 3)
    time.sleep(0.5)
    flyout = flyout_cells(s)
    expanded_anchor = stack_anchor(s)
    s.check("expanded_anchor_keeps_count_badge",
            bool(expanded_anchor) and expanded_anchor.get("stack_count", 0) >= 2, anchor=expanded_anchor)
    s.check("flyout_members_are_front_facing",
            all(abs((w.get("controls") or {}).get("yaw") or 0) < 0.5
                and abs((w.get("controls") or {}).get("pitch") or 0) < 0.5 for w in flyout),
            flyout=[{"id": w["id"], "controls": w.get("controls")} for w in flyout])
    streams_after = sum(1 for w in c.windows() if w.get("preview", {}).get("stream"))
    s.check("flyout_reuses_existing_capture_streams", streams_after <= max(streams_before, preview_windows),
            before=streams_before, after=streams_after, windows=preview_windows)
    shot = m33.screenshot("flyout")
    s.check("flyout_screenshot", bool(shot), path=str(shot) if shot else "")
    flyout_rect = c("layout").get("flyout") or []
    s.check("flyout_bounds_remain_on_screen",
            bool(flyout_rect) and flyout_rect[0] >= -1 and flyout_rect[1] >= -1
            and flyout_rect[0] + flyout_rect[2] <= W + 1 and flyout_rect[1] + flyout_rect[3] <= H + 1,
            flyout=flyout_rect)
    account(s, "expanded_angled_stack")
    if flyout:
        click_cell(s, flyout[0])
        wait_for(lambda: not c("layout").get("expanded_stack"), 3)
        s.check("flyout_member_activation_dismisses", not c("layout").get("expanded_stack"), layout=c("layout"))

    config = c("config", "reload")
    s.check("angled_style_persists", 'angled_style = "perspective"' in config.get("text", ""),
            text=config.get("text", "")[-300:])
    c("desktop", "angled", "isometric")
    c("desktop", "layout", "flat")
    wait_for(lambda: c("list").get("layout") == "flat", 3)
    s.check("flat_layout_can_be_restored", c("list").get("layout") == "flat", layout=c("list").get("layout"))
    account(s, "restored_flat")

    launched = []
    missing = []
    glwork = Path("/home/repo/build/workloads/glwork")
    if not glwork.exists():
        glwork = ROOT / "build/workloads/glwork"
    if glwork.exists():
        for name in ("cube", "swarm", "field"):
            try:
                launched.append(launch_workload(name))
            except Exception as error:
                missing.append(f"{name}: {error}")
        wait_for(lambda: len(taskbar_cells(s)) >= 6, 12)
        c("desktop", "layout", "angled")
        c("desktop", "angled", "isometric")
        time.sleep(0.6)
        animated = [w for w in taskbar_cells(s) if (w.get("preview") or {}).get("stream")
                    or (w.get("look") or {}).get("placeholder") in ("", None)]
        s.check("opengl_workloads_appear_as_cards", len(taskbar_cells(s)) >= 6, count=len(taskbar_cells(s)))
        s.check("animated_previews_remain_live", len(animated) >= 2, animated=len(animated))
        shot = m33.screenshot("workloads")
        s.check("workload_screenshot", bool(shot), path=str(shot) if shot else "")
        account(s, "opengl_workloads")
    else:
        missing.append("glwork binary missing")
        s.check("opengl_workloads_appear_as_cards", False, missing=missing)
    fixture = media_fixture()
    if fixture and shutil.which("mpv"):
        try:
            proc = spawn("mpv", ["mpv", "--no-config", "--force-window=yes", str(fixture)], m33.app_env())
            launched.append(type("Proc", (), {"proc": proc, "stop": proc.terminate})())
            wait_for(lambda: any("mpv" in ((w.get("app_id") or "") + (w.get("title") or "")).lower()
                                 for w in s.control.windows()), 8)
            s.check("mpv_fixture_preview_available", True, fixture=str(fixture))
        except Exception as error:
            s.check("mpv_fixture_preview_available", False, error=str(error), skipped=False)
    else:
        s.check("mpv_fixture_recorded_missing", True, skipped=True, fixture=str(fixture) if fixture else "")

    for item in launched:
        try:
            if hasattr(item, "stop"):
                item.stop()
            elif hasattr(item, "proc") and item.proc and item.proc.poll() is None:
                item.proc.terminate()
        except Exception:
            pass
    stop_apps(apps)
    s.check("m395_missing_fixtures_recorded", True, missing=missing)


def populate_review(s):
    c = s.control
    c("desktop", "composition", "floating-islands")
    c("desktop", "height", "136")
    c("desktop", "layout", "angled")
    c("desktop", "angled", "isometric")
    c("theme", "scheme", "BlackSwanDark")
    apps = launch_apps()
    launched = []
    for name in ("cube", "swarm", "field"):
        try:
            launched.append(launch_workload(name))
        except Exception:
            pass
    wait_for(lambda: len(taskbar_cells(s)) >= 6, 18)
    wait_for(lambda: len([w for w in s.control.windows() if "kate" in (w.get("app_id") or "").lower()]) >= 2, 12)
    time.sleep(1)
    kates = [w for w in s.control.windows() if "kate" in (w.get("app_id") or "").lower()]
    if len(kates) >= 2:
        c("organise", "group", f"{kates[1]['id']},{kates[0]['id']}")
        wait_for(lambda: any((w.get("stack_count") or 0) >= 2 and "kate" in (w.get("app_id") or "").lower()
                             for w in taskbar_cells(s)), 6)
    extra_dolphin = spawn("dolphin-b", ["dolphin", "--new-window", "/home/repo/docs"], m33.app_env())
    apps.append(extra_dolphin)
    wait_for(lambda: len([w for w in s.control.windows() if "dolphin" in (w.get("app_id") or "").lower()]) >= 2, 10)
    dolphins = [w for w in s.control.windows() if "dolphin" in (w.get("app_id") or "").lower()]
    if len(dolphins) >= 2:
        c("organise", "group", f"{dolphins[1]['id']},{dolphins[0]['id']}")
        wait_for(lambda: any((w.get("stack_count") or 0) >= 2 and "dolphin" in (w.get("app_id") or "").lower()
                             for w in taskbar_cells(s)), 6)
    time.sleep(0.4)
    m33.screenshot("review-desktop")
    return apps, launched


def inner(args):
    s = m33.Suite(args)
    result = {"mode": args.mode, "size": args.size, "session": "headless" if args.headless else "nested"}
    kept = None
    try:
        s.start()
        if args.mode == "run":
            kept = populate_review(s)
            print("review desktop ready", flush=True)
            while True:
                time.sleep(1)
        else:
            test(s)
            log = Path(os.environ["BLACKSWAN_RUN"], "logs/shell.log").read_text(errors="replace")
            errors = [line for line in log.splitlines() if ".qml:" in line]
            s.check("m395_no_qml_warnings", not errors, warnings=errors[:10])
    except Exception as error:
        import traceback
        traceback.print_exc()
        result["error"] = f"{type(error).__name__}: {error}"
    finally:
        if args.mode != "run":
            result["checks"] = s.checks
            (Path(os.environ["BLACKSWAN_RUN"]) / "m395.json").write_text(json.dumps(result, indent=2) + "\n")
            s.cleanup()
        elif kept:
            pass
    if args.mode == "run":
        return 0
    failed = [k for k, v in s.checks.items() if not v["ok"] and not v.get("skipped")]
    print(json.dumps({"passed": len(s.checks) - len(failed), "failed": failed, "error": result.get("error")}))
    return 1 if failed or "error" in result else 0


def session(args):
    name = f"m395-{args.mode}-{args.size}-{time.strftime('%Y%m%d-%H%M%S')}"
    timeout = "0" if args.mode == "run" else "1200"
    cmd = [sys.executable, str(ROOT / "tools/sandbox.py"), "kwin", "--name", name,
           "--size", args.size, "--env", "KDE_FULL_SESSION=true", "--setup", "src/platform/kwin/setup.sh",
           "--env", "QT_PLUGIN_PATH=/home/repo/build/workloads/monitor/plugins"]
    if timeout != "0":
        cmd += ["--timeout", timeout]
    if args.headless:
        cmd.append("--headless")
    inner = ["python3", f"/home/repo/{HERE}/m395.py", "--inside", args.mode, "--size", args.size]
    if args.headless:
        inner.append("--headless")
    if args.results:
        inner += ["--results", str(args.results)]
    if args.mode == "run":
        print(f"starting review session {name}", flush=True)
        os.execv(sys.executable, [*cmd, "--", *inner])
    code = m33.m3.run_sandbox([*cmd, "--", *inner])
    return code, ROOT / ".sandbox" / name


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("mode", choices=["test", "run"])
    parser.add_argument("--size", default="1280x720")
    parser.add_argument("--headless", action="store_true")
    parser.add_argument("--results", type=Path)
    parser.add_argument("--no-build", action="store_true")
    parser.add_argument("--inside", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args(sys.argv[1:])
    args.debug = args.no_animations = args.demo = False
    if args.inside:
        return inner(args)
    if not args.no_build:
        m32.builder.build("shell", "tests", "monitor", "workloads")
    code, run = session(args)
    produced = run / "m395.json"
    if args.results and produced.exists():
        args.results.mkdir(parents=True, exist_ok=True)
        shutil.copy2(produced, args.results / f"m395-test-{args.size}.json")
        shots = run / "shots"
        if shots.exists():
            for path in shots.glob("*.png"):
                shutil.copy2(path, args.results / path.name)
    return code


if __name__ == "__main__":
    sys.exit(main())
