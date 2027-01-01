#!/usr/bin/env python3
"""Measure inventory reliability resources and a live OpenGL workload."""

import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tests/desktop"), str(ROOT / "tools"), str(ROOT / "benchmarks/scripts")]
import compositor  # noqa: E402
import m33  # noqa: E402
from m33 import wait_for  # noqa: E402
from m3_hosts import spawn  # noqa: E402

try:
    import measure
except ImportError:
    measure = None


def rss_kb(pid):
    try:
        for line in Path(f"/proc/{pid}/status").read_text().splitlines():
            if line.startswith("VmRSS:"):
                return int(line.split()[1])
    except OSError:
        return None
    return None


def cpu_ticks(pid):
    try:
        parts = Path(f"/proc/{pid}/stat").read_text().split()
        return int(parts[13]) + int(parts[14])
    except (OSError, IndexError, ValueError):
        return None


def find_pid(name):
    for pid in os.listdir("/proc"):
        if not pid.isdigit():
            continue
        try:
            if Path(f"/proc/{pid}/comm").read_text().strip() == name:
                return int(pid)
        except OSError:
            continue
    return None


def snapshot_resources():
    shell = find_pid("blackswan-shell")
    kwin = find_pid("kwin_wayland")
    return {
        "shell_pid": shell,
        "kwin_pid": kwin,
        "shell_rss_kb": rss_kb(shell) if shell else None,
        "kwin_rss_kb": rss_kb(kwin) if kwin else None,
        "shell_cpu_ticks": cpu_ticks(shell) if shell else None,
        "kwin_cpu_ticks": cpu_ticks(kwin) if kwin else None,
    }


def inner(args):
    s = m33.Suite(args)
    apps = []
    result = {"ok": False}
    try:
        s.start()
        before = snapshot_resources()
        apps.append(spawn("kate-a", ["kate", "--startanon", str(ROOT / "README.md")], m33.app_env()))
        apps.append(spawn("kate-b", ["kate", "--startanon", str(ROOT / "AGENTS.md")], m33.app_env()))
        apps.append(spawn("dolphin", ["dolphin", "--new-window", "/home/repo"], m33.app_env()))
        wait_for(lambda: len(s.control.windows()) >= 3, 20)
        kates = [w["id"] for w in s.control.windows() if "kate" in (w.get("app_id") or "").lower()]
        if len(kates) >= 2:
            s.control("organise", "group", f"{kates[1]},{kates[0]}")
            time.sleep(0.3)
        glwork = ROOT / "build/workloads/glwork"
        gl = None
        if glwork.exists():
            gl = spawn("glwork", [str(glwork), "cube", "--size", "480x320", "--fps", "30"], m33.app_env())
            apps.append(gl)
            wait_for(lambda: any("glwork" in (w.get("title") or "").lower()
                                 or "cube" in (w.get("title") or "").lower()
                                 or (w.get("app_id") or "").endswith("glwork")
                                 for w in s.control.windows()) or len(s.control.windows()) >= 4, 12)
        members = kates[:2]
        inventory = s.control("inventory")
        gl_ids = [w["id"] for w in s.control.windows() if w["id"] not in members
                  and "dolphin" not in (w.get("app_id") or "").lower()]
        if gl_ids:
            s.control("organise", "group", f"{gl_ids[0]},{members[0]}")
            time.sleep(0.3)
        dolphin = next((w for w in s.control.windows() if "dolphin" in (w.get("app_id") or "").lower()), None)
        if dolphin:
            compositor.activate(dolphin["id"])
            time.sleep(0.25)
        after_focus = s.control("inventory")
        stacks = after_focus.get("stacks") or []
        visible = set(after_focus.get("visibleTasks") or [])
        stack_ok = all(set(stack.get("windows") or []) & visible or
                       any(wid in (after_focus.get("hiddenStackMembers") or []) for wid in (stack.get("windows") or []))
                       for stack in stacks)
        populated = snapshot_resources()
        listed = s.control.windows()
        streams = 0
        for window in listed:
            preview = window.get("preview") or {}
            if preview.get("stream"):
                streams += 1
        for proc in list(apps):
            if proc.poll() is None:
                proc.terminate()
        wait_for(lambda: len(s.control.windows()) == 0, 10)
        time.sleep(1.0)
        after_close = snapshot_resources()
        result = {
            "ok": bool(stacks) and stack_ok and not after_focus.get("invariants"),
            "before": before,
            "populated": populated,
            "after_close": after_close,
            "inventory": {
                "stacks": stacks,
                "visibleTasks": after_focus.get("visibleTasks"),
                "logicalTaskCount": after_focus.get("logicalTaskCount"),
                "invariants": after_focus.get("invariants"),
                "layoutGeneration": after_focus.get("layoutGeneration"),
            },
            "capture_streams": streams,
            "glwork": bool(gl),
            "grouped_inventory": inventory.get("stacks"),
        }
        print(json.dumps(result), flush=True)
    finally:
        for proc in apps:
            if proc.poll() is None:
                proc.kill()
        Path(os.environ["BLACKSWAN_RUN"], "m394-measure.json").write_text(json.dumps(result, indent=2) + "\n")
        s.cleanup()
    return 0 if result.get("ok") else 1


def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inside", action="store_true")
    parser.add_argument("--size", default="1280x720")
    parser.add_argument("--headless", action="store_true")
    args = parser.parse_args()
    args.debug = args.no_animations = args.demo = False
    if args.inside:
        return inner(args)
    name = f"m394-measure-{args.size}-{time.strftime('%Y%m%d-%H%M%S')}"
    cmd = [sys.executable, str(ROOT / "tools/sandbox.py"), "kwin", "--name", name,
           "--size", args.size, "--env", "KDE_FULL_SESSION=true", "--setup", "src/platform/kwin/setup.sh",
           "--env", "QT_PLUGIN_PATH=/home/repo/build/workloads/monitor/plugins", "--timeout", "180"]
    if args.headless:
        cmd.append("--headless")
    code = m33.m3.run_sandbox([*cmd, "--", "python3", "/home/repo/experiments/m3.9.4-results/measure_reliability.py",
                               "--inside", *sys.argv[1:]])
    produced = ROOT / ".sandbox" / name / "m394-measure.json"
    if produced.exists():
        dest = ROOT / "experiments/m3.9.4-results/measure_reliability.json"
        dest.write_text(produced.read_text())
        print(produced.read_text())
    return code


if __name__ == "__main__":
    sys.exit(main())
