#!/usr/bin/env python3
"""Controlled Services CPU diagnosis for M3.6.1 Increment 4."""

import json
import os
import sys
import time
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "tests/desktop"), str(ROOT / "benchmarks/scripts")]
import m33  # noqa: E402
import measure  # noqa: E402
from m33 import wait_for  # noqa: E402


def named_pid(comm):
    for pid in os.listdir("/proc"):
        if not pid.isdigit():
            continue
        try:
            if Path(f"/proc/{pid}/comm").read_text().strip() == comm:
                return int(pid)
        except OSError:
            continue
    return None


def cpu_of(pid, seconds=2.0):
    if not pid:
        return None
    t0 = measure.processes()
    time.sleep(seconds)
    t1 = measure.processes()
    if pid not in t0 or pid not in t1:
        return None
    return round((t1[pid][2] - t0[pid][2]) / seconds * 100, 2)


def sample(s, label):
    listing = s.control("list")
    windows = []
    for window in listing.get("windows", []):
        preview = window.get("preview") or {}
        windows.append({
            "id": window.get("id"),
            "title": window.get("title"),
            "application_id": window.get("application_id"),
            "active": window.get("active"),
            "minimized": window.get("minimized"),
            "representation": window.get("representation"),
            "preview_mode": (window.get("presentation") or {}).get("mode") or preview.get("mode"),
            "preview": {k: preview.get(k) for k in ("content", "mode", "fps", "shown", "updates") if k in preview or True},
        })
    manager = s.control("manager")
    frames_before = manager.get("frames")
    shell = named_pid("blackswan-shell")
    kwin = named_pid("kwin_wayland")
    # Measure shell and kwin over the same 2 s window.
    t0 = measure.processes()
    time.sleep(2.0)
    t1 = measure.processes()

    def pct(pid):
        if not pid or pid not in t0 or pid not in t1:
            return None
        return round((t1[pid][2] - t0[pid][2]) / 2.0 * 100, 2)

    return {
        "label": label,
        "shell_cpu_percent": pct(shell),
        "kwin_cpu_percent": pct(kwin),
        "shell_pss_mib": round(measure.pss(shell), 2) if shell else None,
        "manager": {k: manager.get(k) for k in ("open", "view", "sampling", "programs", "processes", "frames")},
        "frames_during_sample": (s.control("manager").get("frames") or 0) - (frames_before or 0),
        "windows": windows,
        "cpu_note": "100% is one logical CPU; host has 20 threads",
    }


def services_window(s):
    for window in s.control("list").get("windows", []):
        title = window.get("title") or ""
        if title == "Services" or window.get("application_id") == "com.openstudiosco.blackswan.shell":
            return window
    return None


def inner():
    args = SimpleNamespace(size="1280x720", debug=False, no_animations=False, demo=False, headless=True)
    s = m33.Suite(args)
    result = {"samples": []}
    try:
        s.start()
        wait_for(lambda: s.control("layout").get("ok"), 8)
        time.sleep(4.0)
        result["samples"].append(sample(s, "closed"))

        s.control("manager", "open", "Programs")
        wait_for(lambda: s.control("manager").get("open"), 4)
        time.sleep(2.5)
        result["samples"].append(sample(s, "programs"))

        win = services_window(s)
        result["services_window"] = win
        if win:
            s.control("exclude", win["id"])
            time.sleep(1.5)
            result["samples"].append(sample(s, "programs_capture_excluded"))
            s.control("exclude", win["id"])
            time.sleep(1.0)

        s.control("manager", "view", "Settings")
        time.sleep(2.0)
        result["samples"].append(sample(s, "settings"))

        s.control("manager", "view", "Overview")
        wait_for(lambda: s.control("manager").get("sampling"), 4)
        time.sleep(2.0)
        result["samples"].append(sample(s, "overview"))

        s.control("manager", "view", "Performance")
        time.sleep(2.0)
        result["samples"].append(sample(s, "performance"))

        win = services_window(s)
        if win:
            s.control("minimize", win["id"])
            time.sleep(1.5)
            result["samples"].append(sample(s, "performance_minimized"))
            s.control("restore", win["id"])
            s.control("activate", win["id"])
            time.sleep(1.0)

        s.control("manager", "close")
        wait_for(lambda: not s.control("manager").get("open"), 3)
        time.sleep(1.0)
        result["samples"].append(sample(s, "closed_again"))

        cycles = []
        for i in range(4):
            s.control("manager", "open", "Programs")
            wait_for(lambda: s.control("manager").get("open"), 4)
            time.sleep(0.6)
            s.control("manager", "close")
            wait_for(lambda: not s.control("manager").get("open"), 3)
            time.sleep(0.8)
            shell = named_pid("blackswan-shell")
            cycles.append({"cycle": i + 1, "shell_pss_mib": round(measure.pss(shell), 2) if shell else None})
        result["open_close_cycles"] = cycles
    except Exception as error:
        import traceback
        traceback.print_exc()
        result["error"] = f"{type(error).__name__}: {error}"
    finally:
        Path(os.environ["BLACKSWAN_RUN"], "diagnose.json").write_text(json.dumps(result, indent=2) + "\n")
        s.cleanup()
    print(json.dumps({s["label"]: {"shell": s["shell_cpu_percent"], "kwin": s["kwin_cpu_percent"]}
                      for s in result.get("samples", [])}))
    return 1 if result.get("error") else 0


if __name__ == "__main__":
    sys.exit(inner())
