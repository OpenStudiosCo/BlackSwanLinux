#!/usr/bin/env python3
"""Inspect overflow capture streams, labels and PipeWire health."""

import json
import os
import subprocess
import sys
import time
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "tests/desktop"), str(ROOT / "experiments/kwin-native")]
import m33  # noqa: E402
import m31  # noqa: E402
from m33 import wait_for  # noqa: E402


def summarize(s, label):
    listing = s.control("list")
    windows = []
    streams = cached = live = failed = 0
    for window in listing.get("windows", []):
        preview = window.get("preview") or {}
        look = window.get("look") or {}
        windows.append({
            "title": window.get("title"),
            "on_screen": None,
            "cell": window.get("cell"),
            "mode": preview.get("mode"),
            "content": preview.get("content"),
            "state": preview.get("state"),
            "stream": preview.get("stream"),
            "label": look.get("label") or look.get("placeholder"),
            "reason": preview.get("reason"),
        })
        streams += int(bool(preview.get("stream")))
        cached += int(preview.get("content") == "cached")
        live += int(preview.get("content") == "live")
        failed += int(preview.get("state") == "failed")
    try:
        nodes = m31.capture_streams()
        pw_error = None
    except Exception as error:
        nodes = None
        pw_error = f"{type(error).__name__}: {error}"
    log = Path(os.environ["BLACKSWAN_RUN"], "logs/shell.log").read_text(errors="replace")
    return {
        "label": label,
        "overflow": listing.get("overflow"),
        "windows": len(windows),
        "streams": streams,
        "cached": cached,
        "live": live,
        "failed": failed,
        "pipewire_nodes": None if nodes is None else len(nodes),
        "pipewire_error": pw_error,
        "egl_bad_alloc": log.count("EGL_BAD_ALLOC"),
        "missing_window": log.count("Could not find window id"),
        "null_window": log.count("00000000-0000-0000-0000-000000000000"),
        "cells": windows,
    }


def inner():
    args = SimpleNamespace(size=os.environ.get("BLACKSWAN_PROBE_SIZE", "1280x720"),
                           debug=False, no_animations=False, demo=False, headless=True)
    s = m33.Suite(args)
    result = {"samples": []}
    try:
        s.start()
        wait_for(lambda: s.control("layout").get("ok"), 8)
        extra = []
        first, wid = s.probe(0, "--static")
        extra.append(first)
        s.until(wid, m33.m32.live)
        while len(extra) < 24:
            overflow = s.control("list").get("overflow", {})
            if overflow.get("active") and overflow.get("max", 0) > 40:
                break
            probe, _ = s.probe(40 + len(extra), "--static")
            extra.append(probe)
            time.sleep(0.05)
        time.sleep(2.0)
        result["samples"].append(summarize(s, "overflow_start"))
        s.control("scroll", 5000)
        time.sleep(1.5)
        result["samples"].append(summarize(s, "scrolled_end"))
        s.control("scroll", 0)
        time.sleep(1.5)
        result["samples"].append(summarize(s, "scrolled_start"))
        s.control("retain", 0)
        time.sleep(2.0)
        result["samples"].append(summarize(s, "retain_off"))
        s.control("scroll", 5000)
        time.sleep(1.5)
        result["samples"].append(summarize(s, "retain_off_scrolled"))
        for probe in extra:
            s.drop(probe)
    except Exception as error:
        import traceback
        traceback.print_exc()
        result["error"] = f"{type(error).__name__}: {error}"
    finally:
        Path(os.environ["BLACKSWAN_RUN"], "overflow.json").write_text(json.dumps(result, indent=2) + "\n")
        s.cleanup()
    print(json.dumps([{k: sample.get(k) for k in (
        "label", "windows", "streams", "cached", "live", "failed",
        "pipewire_nodes", "egl_bad_alloc", "null_window")}
        for sample in result.get("samples", [])]))
    return 1 if result.get("error") else 0


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--inside":
        sys.exit(inner())
    size = sys.argv[1] if len(sys.argv) > 1 else "1280x720"
    name = f"m361-overflow-{size}-{time.strftime('%Y%m%d-%H%M%S')}"
    cmd = [sys.executable, str(ROOT / "tools/sandbox.py"), "kwin", "--name", name,
           "--size", size, "--env", "KDE_FULL_SESSION=true", "--setup", "src/platform/kwin/setup.sh",
           "--env", "QT_PLUGIN_PATH=/home/repo/build/workloads/monitor/plugins",
           "--env", f"BLACKSWAN_PROBE_SIZE={size}", "--timeout", "180", "--headless",
           "--", "python3", "/home/repo/experiments/m3.6.1-results/increment5/overflow_probe.py", "--inside"]
    code = m33.m3.run_sandbox(cmd)
    produced = ROOT / ".sandbox" / name / "overflow.json"
    dest = ROOT / "experiments/m3.6.1-results/increment5" / f"overflow-{size}.json"
    if produced.exists():
        dest.write_text(produced.read_text())
    sys.exit(code)
