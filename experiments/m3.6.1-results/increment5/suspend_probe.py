#!/usr/bin/env python3
"""Reproduce repeated suspend/resume after overflow."""

import json
import os
import sys
import time
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "tests/desktop")]
import m33  # noqa: E402
from m33 import wait_for  # noqa: E402

m32 = m33.m32


def inner():
    size = os.environ.get("BLACKSWAN_PROBE_SIZE", "1920x1080")
    args = SimpleNamespace(size=size, debug=False, no_animations=False, demo=False, headless=True)
    s = m33.Suite(args)
    result = {"size": size, "cycles": []}
    try:
        s.start()
        wait_for(lambda: s.control("layout").get("ok"), 8)
        a, wa = s.probe(0, "--second-animated")
        wb = s.control.wait("BlackSwanProbe 0b")["id"]
        s.until(wa, m32.live)
        extra = []
        while len(extra) < 48:
            overflow = s.control("list").get("overflow", {})
            cell = next((w["cell"] for w in s.control.windows() if w["id"] == wa), [0, 0, 40, 0])
            if overflow.get("active") and overflow.get("max", 0) > cell[2] + 8:
                break
            probe, _ = s.probe(40 + len(extra), "--static")
            extra.append(probe)
            time.sleep(0.05)
        s.control("scroll", 5000)
        s.until(wa, lambda p: p["mode"] == "cached")
        s.control("scroll", 0)
        s.until(wa, m32.live)
        for probe in extra:
            s.drop(probe)
        time.sleep(0.5)
        s.control("configure", "budget", 4)
        time.sleep(0.5)
        s.policy("live")
        s.until(wa, m32.live)
        for i in range(10):
            s.policy("suspended")
            gone = s.until(wa, m32.gone)
            s.policy("live")
            back = s.until(wa, m32.live)
            result["cycles"].append({
                "i": i,
                "gone": {k: gone.get(k) for k in ("content", "state", "stream", "mode", "reason", "error", "failures")} if gone else None,
                "live": {k: back.get(k) for k in ("content", "state", "stream", "mode", "reason", "error", "failures", "generation")} if back else None,
                "gone_ok": bool(gone) and m32.gone(gone),
                "live_ok": bool(back) and m32.live(back),
            })
            if not result["cycles"][-1]["gone_ok"] or not result["cycles"][-1]["live_ok"]:
                break
        log = Path(os.environ["BLACKSWAN_RUN"], "logs/shell.log").read_text(errors="replace")
        result["egl_bad_alloc"] = log.count("EGL_BAD_ALLOC")
        result["stream_not_found"] = log.count("PipeWireSourceStream not found")
        result["missing_window"] = log.count("Could not find window id")
    except Exception as error:
        import traceback
        traceback.print_exc()
        result["error"] = f"{type(error).__name__}: {error}"
    finally:
        Path(os.environ["BLACKSWAN_RUN"], "suspend.json").write_text(json.dumps(result, indent=2) + "\n")
        s.cleanup()
    print(json.dumps({k: result.get(k) for k in ("error", "egl_bad_alloc", "stream_not_found", "missing_window")}))
    print(json.dumps(result.get("cycles")))
    return 1 if result.get("error") else 0


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--inside":
        sys.exit(inner())
    size = sys.argv[1] if len(sys.argv) > 1 else "1920x1080"
    name = f"m361-suspend-{size}-{time.strftime('%Y%m%d-%H%M%S')}"
    cmd = [sys.executable, str(ROOT / "tools/sandbox.py"), "kwin", "--name", name,
           "--size", size, "--env", "KDE_FULL_SESSION=true", "--setup", "src/platform/kwin/setup.sh",
           "--env", "QT_PLUGIN_PATH=/home/repo/build/workloads/monitor/plugins",
           "--env", f"BLACKSWAN_PROBE_SIZE={size}", "--timeout", "180", "--headless",
           "--", "python3", "/home/repo/experiments/m3.6.1-results/increment5/suspend_probe.py", "--inside"]
    code = m33.m3.run_sandbox(cmd)
    produced = ROOT / ".sandbox" / name / "suspend.json"
    dest = ROOT / "experiments/m3.6.1-results/increment5" / f"suspend-{size}.json"
    if produced.exists():
        dest.write_text(produced.read_text())
    sys.exit(code)
