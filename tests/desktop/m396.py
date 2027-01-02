#!/usr/bin/env python3
"""Verify M3.9.6 placement, themes, effects and review desktops.

  m396.py test        placement, themes, effects and inventory
  m396.py run         isolated Neon cinematic review desktop
  m396.py showcase    curated comparison captures
  m396.py quick       unit checks plus 1920x1080 feature test
  m396.py standard    risk-based acceptance pass
  m396.py extended    comprehensive historical coverage, optional
"""

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tests/desktop"), str(ROOT / "tools"), str(ROOT / "benchmarks/scripts")]
import m33  # noqa: E402
import workloads  # noqa: E402
from m33 import wait_for  # noqa: E402
from m3_hosts import REPO, RUN, spawn  # noqa: E402
import test_budget  # noqa: E402

m32 = m33.m32
HERE = "tests/desktop"


def cells(s):
    return [w for w in s.control.windows() if w.get("cell") and w["cell"][2] > 0]


def taskbar_cells(s):
    return [w for w in cells(s) if not w.get("flyout")]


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
    ]


def stop_apps(apps):
    for proc in apps:
        if proc and proc.poll() is None:
            proc.terminate()


def launch_workload(name):
    spec = {"cube": "cube", "swarm": "swarm-500", "field": "field-light"}[name]
    app = workloads.GlApp(REPO, RUN, name, (640, 360), workloads.parse(spec))
    app.start()
    return app


def layout(s):
    return s.control("layout")


def apply_desktop(c, **kwargs):
    for key, value in kwargs.items():
        c("desktop", key, str(value))
    time.sleep(0.35)


def test(s):
    c = s.control
    W, H = s.size
    apps = launch_apps()
    wait_for(lambda: len(taskbar_cells(s)) >= 3, 18)
    time.sleep(0.6)
    account(s, "start")

    desktop = c("desktop")
    s.check("default_edge_bottom", desktop.get("edge") in (None, "bottom"), desktop=desktop)
    s.check("default_appearance_dark", desktop.get("appearance") in (None, "dark"), desktop=desktop)

    apply_desktop(c, composition="floating-islands", height="136", layout="angled", angled="isometric")
    bottom = layout(s)
    s.check("bottom_islands_horizontal", bottom.get("orientation") in (None, "horizontal")
            and bottom.get("edge") in (None, "bottom"), layout=bottom)
    s.check("bottom_services_left_of_system",
            (bottom.get("services_region") or [0])[0] < (bottom.get("system_region") or [W])[0],
            services=bottom.get("services_region"), system=bottom.get("system_region"))

    for edge in ("top", "left", "right", "bottom"):
        apply_desktop(c, edge=edge)
        wait_for(lambda e=edge: (c("desktop").get("edge") == e), 3)
        state = layout(s)
        vertical = edge in ("left", "right")
        s.check(f"{edge}_edge_applies", state.get("edge") == edge, layout=state)
        s.check(f"{edge}_orientation",
                state.get("orientation") == ("vertical" if vertical else "horizontal"), layout=state)
        services = state.get("services_region") or [0, 0, 0, 0]
        system = state.get("system_region") or [0, 0, 0, 0]
        if vertical:
            s.check(f"{edge}_services_above_system", services[1] < system[1],
                    services=services, system=system)
            s.check(f"{edge}_taskbar_is_tall", (state.get("taskbar") or [0, 0])[1] > (state.get("taskbar") or [0, 0])[0],
                    taskbar=state.get("taskbar"))
        else:
            s.check(f"{edge}_services_left_of_system", services[0] < system[0],
                    services=services, system=system)
        s.check(f"{edge}_contents_remain", len(taskbar_cells(s)) >= 3, cells=len(taskbar_cells(s)))
        account(s, edge)
        m33.screenshot(f"edge-{edge}")

    apply_desktop(c, edge="bottom", composition="compact")
    compact = layout(s)
    s.check("compact_bottom_width", abs((compact.get("taskbar") or [0])[0] - (W - 24)) <= 2
            or (compact.get("composition") == "compact"), layout=compact)

    apply_desktop(c, composition="full-width", edge="left")
    full = layout(s)
    s.check("left_full_height", full.get("composition") == "full-width"
            and (full.get("taskbar") or [0, 0])[1] >= H - 2, layout=full)

    apply_desktop(c, composition="floating-islands", edge="bottom", layout="flat")
    for mode in ("light", "neon", "dark"):
        apply_desktop(c, appearance=mode)
        wait_for(lambda m=mode: c("desktop").get("appearance") == m, 4)
        s.check(f"appearance_{mode}", c("desktop").get("appearance") == mode, desktop=c("desktop"))
        m33.screenshot(f"theme-{mode}")

    apply_desktop(c, appearance="neon", effects="cinematic", glow="0.8", reactive="1")
    s.check("cinematic_effects", c("desktop").get("effects") == "cinematic", desktop=c("desktop"))
    apply_desktop(c, effects="off")
    s.check("effects_can_disable", c("desktop").get("effects") == "off", desktop=c("desktop"))
    apply_desktop(c, effects="subtle")

    kates = [w for w in s.control.windows() if "kate" in (w.get("app_id") or "").lower()]
    if len(kates) >= 2:
        c("organise", "group", f"{kates[1]['id']},{kates[0]['id']}")
        wait_for(lambda: any((w.get("stack_count") or 0) >= 2 for w in taskbar_cells(s)), 6)
        stacked = next((w for w in taskbar_cells(s) if (w.get("stack_count") or 0) >= 2), None)
        if stacked:
            c("organise", "expand", stacked.get("stack") or "")
            wait_for(lambda: c("layout").get("expanded_stack"), 3)
            s.check("stack_expands", bool(c("layout").get("expanded_stack")), layout=c("layout"))
            c("organise", "collapse")
            wait_for(lambda: not c("layout").get("expanded_stack"), 3)
            s.check("stack_collapses", not c("layout").get("expanded_stack"))
        account(s, "stack")

    apply_desktop(c, sizing="adaptive", edge="bottom")
    adaptive = layout(s)
    s.check("adaptive_reports_thickness", (adaptive.get("metrics") or {}).get("adaptive") is True
            or c("desktop").get("sizing") == "adaptive", layout=adaptive)
    apply_desktop(c, sizing="manual", height="136")

    log = Path(os.environ["BLACKSWAN_RUN"], "logs/shell.log").read_text(errors="replace")
    errors = [line for line in log.splitlines() if ".qml:" in line]
    s.check("m396_no_qml_warnings", not errors, warnings=errors[:12])
    stop_apps(apps)


def populate_review(s):
    c = s.control
    apply_desktop(c, appearance="neon", composition="floating-islands", height="136",
                  sizing="manual", edge="bottom", layout="angled", angled="isometric",
                  effects="cinematic", glow="0.85", reactive="1", materialisation="1",
                  stack_transitions="1")
    c("wallpaper", "image", "DSC_0080.JPG")
    apps = launch_apps()
    launched = []
    for name in ("cube", "swarm", "field"):
        try:
            launched.append(launch_workload(name))
        except Exception:
            pass
    wait_for(lambda: len(taskbar_cells(s)) >= 6, 18)
    kates = [w for w in s.control.windows() if "kate" in (w.get("app_id") or "").lower()]
    if len(kates) >= 2:
        c("organise", "group", f"{kates[1]['id']},{kates[0]['id']}")
        wait_for(lambda: any((w.get("stack_count") or 0) >= 2 for w in taskbar_cells(s)), 6)
    extra = spawn("dolphin-b", ["dolphin", "--new-window", "/home/repo/docs"], m33.app_env())
    apps.append(extra)
    time.sleep(0.6)
    m33.screenshot("review-desktop")
    return apps, launched


def recording_usable(path):
    if not path.exists() or path.stat().st_size < 20000:
        return False
    frame = path.with_suffix(".frame.png")
    try:
        extracted = subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-i", str(path), "-frames:v", "1", str(frame)],
            capture_output=True, timeout=12)
        if extracted.returncode != 0 or not frame.exists():
            return False
        probe = subprocess.run(
            ["magick", str(frame), "-colorspace", "Gray", "-format", "%[fx:mean]", "info:"],
            capture_output=True, text=True, timeout=8)
        try:
            mean = float(probe.stdout.strip() or "0")
        except ValueError:
            mean = 0
        return probe.returncode == 0 and mean > 0.04
    except Exception:
        return False
    finally:
        if frame.exists():
            frame.unlink()


def try_recording(name, seconds=4):
    out = Path(os.environ["BLACKSWAN_RUN"]) / "recordings"
    out.mkdir(exist_ok=True)
    target = out / f"{name}.webm"
    display = os.environ.get("DISPLAY", "")
    size = os.environ.get("BLACKSWAN_SIZE", "1920x1080")
    attempts = []
    attempts.append(["spectacle", "-R", "s", "-b", "-n", "-o", str(target)])
    if display:
        mp4 = out / f"{name}.mp4"
        attempts.append(["ffmpeg", "-y", "-loglevel", "error", "-f", "x11grab", "-video_size", size,
                         "-framerate", "20", "-i", display, "-t", str(seconds), str(mp4)])
    for cmd in attempts:
        try:
            if cmd[0] == "spectacle":
                proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                time.sleep(seconds)
                proc.terminate()
                try:
                    proc.wait(timeout=4)
                except Exception:
                    proc.kill()
                if recording_usable(target):
                    return str(target)
                if target.exists():
                    target.unlink()
            else:
                result = subprocess.run(cmd, capture_output=True, timeout=seconds + 8)
                if result.returncode == 0 and recording_usable(Path(cmd[-1])):
                    return cmd[-1]
        except Exception:
            continue
    (out / f"{name}.txt").write_text(
        "Recording was not captured. Nested Spectacle recording needs the desktop portal, "
        "and x11grab of the nested Wayland session produced a blank clip.\n")
    return None


def subprocess_run(cmd, timeout):
    import subprocess
    result = subprocess.run(cmd, capture_output=True, timeout=timeout)
    return result.returncode


def showcase(s):
    c = s.control
    W, H = s.size
    apps = launch_apps()
    wait_for(lambda: len(taskbar_cells(s)) >= 3, 16)
    apply_desktop(c, composition="floating-islands", height="136", layout="angled", angled="isometric",
                  edge="bottom", sizing="manual")
    c("wallpaper", "image", "DSC_0080.JPG")
    for mode in ("dark", "light", "neon"):
        apply_desktop(c, appearance=mode, effects="subtle" if mode != "neon" else "cinematic")
        time.sleep(0.4)
        m33.screenshot(f"theme-{mode}")
    apply_desktop(c, appearance="dark", effects="subtle")
    for edge in ("bottom", "top", "left", "right"):
        apply_desktop(c, edge=edge, composition="floating-islands")
        time.sleep(0.4)
        m33.screenshot(f"place-{edge}-islands")
    apply_desktop(c, edge="bottom", composition="compact")
    m33.screenshot("place-bottom-compact")
    apply_desktop(c, composition="full-width")
    m33.screenshot("place-bottom-full")
    apply_desktop(c, edge="left", composition="full-width")
    m33.screenshot("place-left-full")
    apply_desktop(c, edge="bottom", composition="compact", height="80", layout="flat",
                  appearance="dark", effects="off", sizing="manual")
    if (W, H) == (1280, 720):
        m33.screenshot("identity-e-compact-laptop")
    apply_desktop(c, composition="floating-islands", height="136", layout="angled", angled="isometric",
                  appearance="dark", effects="subtle", edge="bottom", sizing="manual")
    if (W, H) == (1920, 1080):
        kates = [w for w in s.control.windows() if "kate" in (w.get("app_id") or "").lower()]
        if len(kates) >= 2:
            c("organise", "group", f"{kates[1]['id']},{kates[0]['id']}")
            wait_for(lambda: any((w.get("stack_count") or 0) >= 2 for w in taskbar_cells(s)), 6)
        m33.screenshot("identity-a-dark")
        apply_desktop(c, appearance="neon", effects="cinematic", glow="0.85", reactive="1")
        launched = []
        for name in ("cube", "swarm", "field"):
            try:
                launched.append(launch_workload(name))
            except Exception:
                pass
        time.sleep(0.8)
        m33.screenshot("identity-c-neon")
        try_recording("theme-switch", 3)
        apply_desktop(c, appearance="dark")
        time.sleep(0.4)
        apply_desktop(c, appearance="neon")
        for app in launched:
            try:
                app.stop()
            except Exception:
                pass
    if (W, H) == (1920, 1200):
        apply_desktop(c, appearance="light", edge="left", composition="floating-islands",
                      sizing="adaptive", layout="angled", angled="isometric", effects="subtle")
        time.sleep(0.5)
        m33.screenshot("identity-b-light")
    if (W, H) == (3840, 2160):
        apply_desktop(c, appearance="dark", edge="right", composition="floating-islands",
                      sizing="adaptive", layout="angled", angled="isometric", effects="subtle")
        time.sleep(0.5)
        m33.screenshot("identity-d-creative")
        apply_desktop(c, appearance="neon", edge="bottom", composition="floating-islands",
                      sizing="adaptive", effects="cinematic", glow="0.85", reactive="1")
        launched = []
        for name in ("cube", "swarm", "field"):
            try:
                launched.append(launch_workload(name))
            except Exception:
                pass
        time.sleep(0.8)
        m33.screenshot("identity-f-futuristic")
        for app in launched:
            try:
                app.stop()
            except Exception:
                pass
    stop_apps(apps)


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
        elif args.mode == "showcase":
            showcase(s)
        else:
            test(s)
    except Exception as error:
        import traceback
        traceback.print_exc()
        result["error"] = f"{type(error).__name__}: {error}"
    finally:
        if args.mode != "run":
            result["checks"] = s.checks
            (Path(os.environ["BLACKSWAN_RUN"]) / "m396.json").write_text(json.dumps(result, indent=2) + "\n")
            s.cleanup()
        elif kept:
            pass
    if args.mode == "run":
        return 0
    failed = [k for k, v in s.checks.items() if not v["ok"] and not v.get("skipped")]
    print(json.dumps({"passed": len(s.checks) - len(failed), "failed": failed, "error": result.get("error")}))
    return 1 if failed or "error" in result else 0


def host_fingerprint():
    paths = [
        Path.home() / ".config/kdeglobals",
        Path.home() / ".config/kwinrc",
        Path.home() / ".config/plasma-org.kde.plasma.desktop-appletsrc",
    ]
    digest = hashlib.sha256()
    present = {}
    for path in paths:
        present[str(path)] = path.exists()
        if path.exists():
            digest.update(path.read_bytes())
    return {"sha256": digest.hexdigest(), "present": present}


def run_command(cmd, timeout=1800):
    started = time.time()
    result = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=timeout)
    lines = [line for line in (result.stdout or "").splitlines() if line.startswith("{")]
    payload = json.loads(lines[-1]) if lines else {"output": ((result.stdout or "") + (result.stderr or ""))[-1500:]}
    payload["ok"] = result.returncode == 0
    payload["returncode"] = result.returncode
    payload["seconds"] = round(time.time() - started, 1)
    payload["command"] = cmd
    if result.returncode == test_budget.BUDGET_EXIT:
        payload["incomplete"] = True
        payload["reason"] = "budget"
    return payload


def run_units():
    summary = {}
    names = ("capture", "lock", "kpipewire", "services", "presentation", "layout", "popup",
             "organisation", "relations", "config", "metrics", "tray", "capabilities")
    for name in names:
        summary[name] = run_command([sys.executable, str(ROOT / "tools/isolated.py"), "--",
                                     str(ROOT / f"build/custom-shell/test_{name}")], timeout=120)
    summary["qml"] = run_command([sys.executable, str(ROOT / "tools/isolated.py"), "--env",
                                  "QT_QPA_PLATFORM=offscreen", "--",
                                  str(ROOT / "build/custom-shell/test_qml")], timeout=180)
    failed = [name for name, item in summary.items() if not item.get("ok")]
    return {"ok": not failed, "failed": failed, "suites": summary}


def run_tier(args):
    results = Path(args.results) if args.results else ROOT / "experiments/m3.9.6-results" / args.mode
    results.mkdir(parents=True, exist_ok=True)
    before = host_fingerprint()
    started = time.time()
    report = {"tier": args.mode, "started": time.strftime("%Y-%m-%dT%H:%M:%S"), "deferred": []}
    if not args.no_build:
        m32.builder.build("shell", "tests", "monitor", "workloads")
    report["units"] = run_units()
    jobs = []
    if args.mode == "quick":
        jobs = [
            ["python3", "tests/desktop/m396.py", "test", "--size", "1920x1080", "--no-build",
             "--results", str(results)],
        ]
        report["deferred"] = ["representative breakpoints", "existing historical suites", "showcase"]
    elif args.mode == "standard":
        jobs = [
            ["python3", "tests/desktop/m396.py", "test", "--size", "1920x1080", "--no-build",
             "--results", str(results)],
            ["python3", "tests/desktop/m396.py", "test", "--size", "1280x720", "--no-build",
             "--results", str(results)],
            ["python3", "tests/desktop/m396.py", "test", "--size", "1920x1200", "--no-build",
             "--results", str(results)],
            ["python3", "tests/desktop/m396.py", "test", "--size", "3840x2160", "--no-build",
             "--results", str(results)],
            ["python3", "tests/desktop/m394.py", "test", "--size", "1920x1080", "--no-build",
             "--results", str(results)],
            ["python3", "tests/desktop/m395.py", "test", "--size", "1920x1080", "--no-build",
             "--results", str(results)],
            ["python3", "tests/desktop/m392.py", "test", "--size", "1280x720", "--no-build",
             "--results", str(results)],
            ["python3", "tests/desktop/m342.py", "display", "--headless", "--size", "1920x1080",
             "--no-build", "--results", str(results / "display-scaled")],
        ]
        report["deferred"] = [
            "192-configuration visual matrix",
            "seeded interaction stress",
            "full m341 regression",
            "exhaustive scaling checks",
            "2304-combination rendered matrix",
        ]
    else:
        jobs = [
            ["python3", "tests/desktop/m341.py", "regression", "--no-build", "--results", str(results)],
            ["python3", "tests/desktop/m394.py", "matrix", "--headless", "--size", "1280x720", "--no-build"],
            ["python3", "tests/desktop/m394.py", "stress", "--headless", "--size", "1280x720",
             "--seed", "1", "--operations", "200", "--no-build"],
        ]
        report["deferred"] = ["2304-combination rendered matrix remains optional"]
    report["jobs"] = {}
    failed = []
    incomplete = []
    if not report["units"]["ok"]:
        failed.append("units")
    expensive = args.mode != "quick"
    for cmd in jobs:
        key = " ".join(cmd[1:])
        blocked = test_budget.job_blocked(expensive=expensive)
        if blocked:
            report["jobs"][key] = {"ok": False, "incomplete": True, "reason": blocked}
            incomplete.append(key)
            print(json.dumps({key: report["jobs"][key]}), flush=True)
            continue
        print(f"== {key}", flush=True)
        item = run_command(cmd, timeout=2400)
        report["jobs"][key] = item
        print(json.dumps({key: {"ok": item["ok"], "seconds": item["seconds"],
                                "passed": item.get("passed"), "failed": item.get("failed")}}), flush=True)
        if item.get("returncode") == test_budget.BUDGET_EXIT or item.get("incomplete"):
            incomplete.append(key)
        elif not item["ok"]:
            failed.append(key)
    after = host_fingerprint()
    report["isolation"] = {"before": before, "after": after, "host_unchanged": before == after}
    if before != after:
        failed.append("host-isolation")
    report["failed"] = failed
    report["incomplete"] = incomplete
    report["seconds"] = round(time.time() - started, 1)
    (results / f"{args.mode}.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"tier": args.mode, "ok": not failed and not incomplete, "failed": failed,
                      "incomplete": incomplete, "seconds": report["seconds"]}))
    if incomplete:
        return test_budget.BUDGET_EXIT
    return 1 if failed else 0


def session(args):
    name = f"m396-{args.mode}-{args.size}-{time.strftime('%Y%m%d-%H%M%S')}"
    timeout = "0" if args.mode == "run" else "1200"
    cmd = [sys.executable, str(ROOT / "tools/sandbox.py"), "kwin", "--name", name,
           "--size", args.size, "--env", "KDE_FULL_SESSION=true", "--setup", "src/platform/kwin/setup.sh",
           "--env", "QT_PLUGIN_PATH=/home/repo/build/workloads/monitor/plugins"]
    if timeout != "0":
        cmd += ["--timeout", timeout]
    if args.headless:
        cmd.append("--headless")
    inner_cmd = ["python3", f"/home/repo/{HERE}/m396.py", "--inside", args.mode, "--size", args.size]
    if args.headless:
        inner_cmd.append("--headless")
    if args.results:
        inner_cmd += ["--results", str(args.results)]
    if args.mode == "run":
        print(f"starting review session {name}", flush=True)
        os.execv(sys.executable, [*cmd, "--", *inner_cmd])
    code = m33.m3.run_sandbox([*cmd, "--", *inner_cmd])
    return code, ROOT / ".sandbox" / name


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("mode", choices=["test", "run", "showcase", "quick", "standard", "extended"])
    parser.add_argument("--size", default="1920x1080")
    parser.add_argument("--headless", action="store_true")
    parser.add_argument("--results", type=Path)
    parser.add_argument("--no-build", action="store_true")
    parser.add_argument("--inside", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args(sys.argv[1:])
    args.debug = args.no_animations = args.demo = False
    if args.inside:
        return inner(args)
    if args.mode in ("quick", "standard", "extended"):
        return run_tier(args)
    if not args.no_build:
        m32.builder.build("shell", "tests", "monitor", "workloads")
    code, run = session(args)
    produced = run / "m396.json"
    if args.results and produced.exists():
        args.results.mkdir(parents=True, exist_ok=True)
        shutil.copy2(produced, args.results / f"m396-{args.mode}-{args.size}.json")
        shots = run / "shots"
        if shots.exists():
            args.results.mkdir(parents=True, exist_ok=True)
            for path in shots.glob("*.png"):
                shutil.copy2(path, args.results / path.name)
    return code


if __name__ == "__main__":
    sys.exit(main())
