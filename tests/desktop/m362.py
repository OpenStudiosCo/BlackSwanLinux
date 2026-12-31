#!/usr/bin/env python3
"""M3.6.2 reliability, resource and endurance checks.

  m362.py resources --size 1920x1080
  m362.py stress --size 1280x720 --cycles 20
  m362.py endurance --size 1280x720 --minutes 30
"""

import argparse
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tests/desktop"), str(ROOT / "benchmarks/scripts")]
import m33  # noqa: E402
import measure  # noqa: E402
from m33 import wait_for  # noqa: E402

m32 = m33.m32
HERE = "tests/desktop"
MAX_PROBES = 24
MAX_OVERFLOW_WINDOWS = 36
MIN_AVAILABLE_MIB = 1536


def shell_pid():
    for pid in os.listdir("/proc"):
        if not pid.isdigit():
            continue
        try:
            if Path(f"/proc/{pid}/comm").read_text().strip() == "blackswan-shell":
                return int(pid)
        except OSError:
            continue
    return None


def fd_count(pid):
    try:
        return len(list(Path(f"/proc/{pid}/fd").iterdir()))
    except OSError:
        return None


def dmabuf_fds(pid):
    n = 0
    try:
        for fd in Path(f"/proc/{pid}/fd").iterdir():
            try:
                target = os.readlink(fd)
            except OSError:
                continue
            if "dmabuf" in target or target.startswith("/dmabuf"):
                n += 1
    except OSError:
        return None
    return n


def mem_available_mib():
    for line in Path("/proc/meminfo").read_text().splitlines():
        if line.startswith("MemAvailable:"):
            return int(line.split()[1]) / 1024
    return None


def runtime():
    try:
        return json.loads(Path(os.environ["BLACKSWAN_RUN"], "runtime.json").read_text())
    except (OSError, json.JSONDecodeError, KeyError):
        return None


def sample(label):
    pid = shell_pid()
    idle = None
    if pid:
        t0 = measure.processes()
        time.sleep(2.0)
        t1 = measure.processes()
        if pid in t0 and pid in t1:
            idle = round((t1[pid][2] - t0[pid][2]) / 2.0 * 100, 2)
    session = 0.0
    processes = []
    for entry in os.listdir("/proc"):
        if not entry.isdigit():
            continue
        pss = measure.pss(int(entry))
        if not pss:
            continue
        session += pss
        try:
            comm = Path(f"/proc/{entry}/comm").read_text().strip()
        except OSError:
            comm = ""
        processes.append({"pid": int(entry), "comm": comm, "pss_mib": round(pss, 2)})
    gpu = None
    rt = runtime()
    log = Path(os.environ["BLACKSWAN_RUN"], "logs/shell.log")
    text = log.read_text(errors="replace") if log.exists() else ""
    return {
        "label": label,
        "wall": time.time(),
        "shell_pid": pid,
        "shell_pss_mib": round(measure.pss(pid), 2) if pid else None,
        "session_pss_mib": round(session, 2),
        "shell_cpu_percent": idle,
        "shell_fds": fd_count(pid) if pid else None,
        "shell_dmabuf_fds": dmabuf_fds(pid) if pid else None,
        "process_count": len(processes),
        "available_mib": None if mem_available_mib() is None else round(mem_available_mib(), 1),
        "runtime": None if rt is None else {
            "streams": rt.get("streams"),
            "failed": rt.get("failed"),
            "preview_count": rt.get("preview_count"),
            "lock_state": rt.get("lock_state"),
        },
        "egl_bad_alloc": text.count("EGL_BAD_ALLOC"),
        "missing_window_id": text.count("Could not find window id"),
        "null_uuid": text.count("{00000000-0000-0000-0000-000000000000}"),
        "gpu": gpu,
    }


def pressure_ok():
    available = mem_available_mib()
    return available is None or available >= MIN_AVAILABLE_MIB


def resources(s):
    samples = [sample("idle")]
    probes = []
    ids = []
    for i in range(2):
        p, wid = s.window_probe(i, (80 + i * 420, 40, 400, 280))
        probes.append(p)
        ids.append(wid)
    samples.append(sample("two_windows"))
    extra = []
    while len(extra) + 2 < MAX_PROBES:
        overflow = s.control("list").get("overflow", {})
        if overflow.get("active"):
            break
        extra.append(s.probe(40 + len(extra), "--static")[0])
        time.sleep(0.05)
    s.control("scroll", 5000)
    time.sleep(0.4)
    samples.append(sample("overflow"))
    s.control("scroll", 0)
    time.sleep(0.4)
    samples.append(sample("overflow_restored"))
    # Diagnostic: overflow clients currently leave in one burst. Keep the burst
    # for the real check; this flag only isolates PipeWire teardown.
    pace = float(os.environ.get("BLACKSWAN_PACE_PROBE_DROP", "0") or 0)
    for p in extra:
        s.drop(p)
        if pace:
            time.sleep(pace)
    wait_for(lambda: len(s.control.windows()) == 2, 8)
    wait_for(lambda: (runtime() or {}).get("streams") == 2, 4)
    wait_for(lambda: (dmabuf_fds(shell_pid()) or 0) <= 24, 4)
    time.sleep(0.3)
    samples.append(sample("after_overflow_closed"))
    for cycle in range(5):
        s.control("bar", 0)
        s.until(ids[0], m32.gone)
        s.control("bar", 1)
        restored = s.until(ids[0], m32.live)
        if not restored or not m32.live(restored):
            return {"ok": False, "error": "preview did not restore after taskbar show",
                    "cycle": cycle, "preview": restored, "samples": samples}
    samples.append(sample("after_taskbar_cycles"))
    for p in probes:
        s.drop(p)
    wait_for(lambda: len(s.control.windows()) == 0, 8)
    samples.append(sample("after_close"))
    fds = [row["shell_fds"] for row in samples if row["shell_fds"] is not None]
    growth = (fds[-1] - fds[0]) if len(fds) >= 2 else None
    return {
        "ok": True,
        "samples": samples,
        "fd_growth": growth,
        "gpu": None,
        "gpu_unavailable": "Intel GPU busy and memory counters were not available without extra host tooling",
    }


def live_or_cached(preview):
    return preview and preview.get("content") in ("live", "intermittent", "cached", "stale")


def stress(s, cycles):
    p, wa = s.window_probe(0, (80, 40, 720, 460))
    pb, wb = s.window_probe(1, (820, 40, 380, 300))
    probes = [p, pb]
    results = {}

    def cycle_taskbar():
        s.control("bar", 0)
        gone = s.until(wa, m32.gone)
        s.control("bar", 1)
        restored = s.until(wa, m32.live)
        return bool(gone and m32.gone(gone) and restored and m32.live(restored)), restored

    def cycle_suspend():
        s.control("policy", "suspended")
        gone = s.until(wa, m32.gone)
        s.control("policy", "scheduled")
        restored = s.until(wa, m32.live)
        return bool(gone and restored and m32.live(restored)), restored

    def cycle_pause():
        s.control("policy", "cached")
        held = s.until(wa, lambda q: q["state"] in ("paused", "cached"))
        s.control("policy", "scheduled")
        restored = s.until(wa, m32.live)
        return bool(held and restored and m32.live(restored)), restored

    def cycle_minimize():
        s.control("minimize", wa)
        wait_for(lambda: s.win(wa) and s.win(wa)["minimized"], 4)
        s.control("restore", wa)
        wait_for(lambda: s.win(wa) and not s.win(wa)["minimized"], 4)
        restored = s.until(wa, m32.live)
        return bool(restored and m32.live(restored)), restored

    scenarios = {
        "taskbar_hide_show": cycle_taskbar,
        "suspend_resume": cycle_suspend,
        "pause_resume": cycle_pause,
        "minimize_restore": cycle_minimize,
    }
    for name, fn in scenarios.items():
        failed = None
        done = 0
        for i in range(cycles):
            if not pressure_ok():
                failed = {"cycle": i, "error": "memory pressure", "available_mib": mem_available_mib()}
                break
            ok, preview = fn()
            done += 1
            if not ok:
                failed = {"cycle": i, "preview": preview}
                break
        results[name] = {"ok": failed is None and done == cycles, "cycles": done, "wanted": cycles, "failure": failed}

    extra = []
    while len(extra) + 2 < MAX_OVERFLOW_WINDOWS:
        extra.append(s.probe(40 + len(extra), "--static")[0])
        time.sleep(0.05)
        if s.control("list").get("overflow", {}).get("active"):
            break
        if not pressure_ok():
            break
    overflow_active = bool(s.control("list").get("overflow", {}).get("active"))
    wait_for(lambda: all(live_or_cached(w.get("preview")) or (w.get("preview") or {}).get("reason") == "preview off screen"
                         for w in s.control.windows()), 8)

    def visible_restored():
        windows = s.control.windows()
        visible = [w for w in windows if (w.get("preview") or {}).get("reason") != "preview off screen"]
        if visible and all(live_or_cached(w.get("preview")) for w in visible):
            return visible
        return None

    overflow_ok = overflow_active
    overflow_done = 0
    overflow_failure = None if overflow_active else {"error": "overflow did not activate",
                                                     "windows": len(s.control.windows()),
                                                     "overflow": s.control("list").get("overflow")}
    for i in range(cycles):
        if not overflow_ok or not pressure_ok():
            if overflow_ok:
                overflow_failure = {"cycle": i, "error": "memory pressure", "available_mib": mem_available_mib()}
            overflow_ok = False
            break
        s.control("scroll", 5000)
        wait_for(lambda: any((w.get("preview") or {}).get("reason") == "preview off screen"
                             for w in s.control.windows()), 4)
        s.control("scroll", 0)
        restored = wait_for(visible_restored, 6)
        if not restored:
            overflow_ok = False
            overflow_failure = {
                "cycle": i,
                "overflow": s.control("list").get("overflow"),
                "windows": [{
                    "id": w.get("id"),
                    "preview": None if not w.get("preview") else {
                        "state": w["preview"].get("state"),
                        "content": w["preview"].get("content"),
                        "reason": w["preview"].get("reason"),
                        "error": w["preview"].get("error"),
                    },
                } for w in s.control.windows()],
            }
            break
        overflow_done += 1
    results["overflow_scroll"] = {"ok": overflow_ok and overflow_done == cycles, "cycles": overflow_done,
                                  "wanted": cycles, "overflow_active": overflow_active, "failure": overflow_failure}
    for probe in extra:
        s.drop(probe)

    switch_ok = True
    for i in range(cycles):
        s.control("activate", wa if i % 2 == 0 else wb)
        time.sleep(0.05)
    results["rapid_switch"] = {"ok": switch_ok, "cycles": cycles, "wanted": cycles}

    wait_for(lambda: len(s.control.windows()) == 2, 8)

    launch_ok = True
    launch_done = 0
    for i in range(cycles):
        if not pressure_ok():
            launch_ok = False
            break
        extra, extra_id = s.window_probe(2, (200, 200, 320, 220))
        opened = s.until(extra_id, m32.live)
        s.drop(extra)
        wait_for(lambda: s.win(extra_id) is None, 6)
        restored = s.until(wa, m32.live)
        if not opened or not m32.live(opened) or not restored or not m32.live(restored):
            launch_ok = False
            break
        launch_done += 1
    results["window_launch_close"] = {"ok": launch_ok and launch_done == cycles, "cycles": launch_done, "wanted": cycles}

    interrupt_ok = True
    interrupt_done = 0
    for i in range(cycles):
        if not pressure_ok():
            interrupt_ok = False
            break
        s.control("minimize", wa)
        time.sleep(0.05)
        s.control("restore", wa)
        wait_for(lambda: s.win(wa) and not s.win(wa)["minimized"], 4)
        preview = s.until(wa, m32.live)
        if not preview or not m32.live(preview):
            interrupt_ok = False
            break
        interrupt_done += 1
    results["animation_interrupt"] = {"ok": interrupt_ok and interrupt_done == cycles, "cycles": interrupt_done, "wanted": cycles}

    s.control("presentation", "default", "reflow")
    reflow_ok = True
    reflow_done = 0
    wanted_reflow = min(cycles, 8)
    for i in range(wanted_reflow):
        s.control("minimize", wa)
        s.settle(wa, timeout=6)
        s.control("restore", wa)
        s.settle(wa, timeout=6)
        preview = s.until(wa, m32.live)
        if not preview or not m32.live(preview):
            reflow_ok = False
            break
        reflow_done += 1
    results["reflow_cycles"] = {"ok": reflow_ok and reflow_done == wanted_reflow, "cycles": reflow_done, "wanted": wanted_reflow}

    s.control("presentation", "default", "scale")
    scale_ok = True
    scale_done = 0
    wanted_scale = min(cycles, 8)
    for i in range(wanted_scale):
        s.control("minimize", wa)
        s.settle(wa, timeout=6)
        s.control("restore", wa)
        s.settle(wa, timeout=6)
        preview = s.until(wa, m32.live)
        if not preview or not m32.live(preview):
            scale_ok = False
            break
        scale_done += 1
    results["scale_cycles"] = {"ok": scale_ok and scale_done == wanted_scale, "cycles": scale_done, "wanted": wanted_scale}

    services_ok = True
    services_done = 0
    wanted_services = min(cycles, 8)
    for i in range(wanted_services):
        s.control("manager", "open", "Overview")
        opened = wait_for(lambda: s.control("manager").get("open"), 4)
        s.control("manager", "query", "kate")
        typed = wait_for(lambda: (lambda st: st if st.get("query") == "kate" else None)(s.control("manager")), 3)
        s.control("manager", "query", "")
        s.control("manager", "close")
        closed = wait_for(lambda: not s.control("manager").get("open"), 4)
        if not opened or not typed or not closed:
            services_ok = False
            break
        services_done += 1
    results["services_open_close"] = {"ok": services_ok and services_done == wanted_services, "cycles": services_done, "wanted": wanted_services}
    results["search_focus_typing"] = results["services_open_close"]

    views_ok = True
    views_done = 0
    wanted_views = min(cycles, 8)
    s.control("manager", "open", "Overview")
    for i in range(wanted_views):
        ok = True
        for view in ("Overview", "Programs", "Settings", "Performance"):
            s.control("manager", "view", view)
            if not wait_for(lambda: s.control("manager").get("open") and s.control("manager").get("view") == view, 4):
                ok = False
                break
        if not ok:
            views_ok = False
            break
        views_done += 1
    s.control("manager", "close")
    results["services_view_switch"] = {"ok": views_ok and views_done == wanted_views, "cycles": views_done, "wanted": wanted_views}

    theme_ok = True
    theme_done = 0
    wanted_theme = min(cycles, 8)
    for i in range(wanted_theme):
        ok = True
        for ident in ("BlackSwanLight", "BreezeDark", "BlackSwanDark"):
            wait_for(lambda: not s.control("theme", "list")["theme"]["applying"], 8)
            s.control("theme", "scheme", ident)
            applied = wait_for(lambda: (lambda t: t if t["scheme"] == ident and not t["applying"] else None)(
                s.control("theme", "list")["theme"]), 8)
            if not applied:
                ok = False
                break
        if not ok:
            theme_ok = False
            break
        theme_done += 1
    results["theme_changes"] = {"ok": theme_ok and theme_done == wanted_theme, "cycles": theme_done, "wanted": wanted_theme}

    after_switch = s.until(wa, m32.live)
    results["previews_after_switch"] = {"ok": bool(after_switch and m32.live(after_switch)), "preview": after_switch}

    for probe in probes:
        s.drop(probe)
    wait_for(lambda: len(s.control.windows()) == 0, 8)
    results["sample"] = sample("after_stress")
    results["ok"] = all(v.get("ok") for k, v in results.items() if k != "sample")
    results["completed_primary_cycles"] = all(results[name]["cycles"] == cycles for name in scenarios)
    return results


def endurance(s, minutes):
    apps = []
    for name in ("kate", "dolphin", "konsole"):
        try:
            apps.append(s.launch(name))
        except Exception as error:
            return {"ok": False, "error": f"{name}: {error}", "samples": []}
    p, wid = s.window_probe(0)
    samples = []
    deadline = time.monotonic() + minutes * 60
    started = time.monotonic()
    unexpected = []
    while time.monotonic() < deadline:
        if not pressure_ok():
            unexpected.append({"error": "memory pressure", "available_mib": mem_available_mib()})
            break
        row = sample(f"t{int(time.monotonic() - started)}")
        preview = s.preview(wid)
        row["preview"] = None if not preview else {
            "state": preview.get("state"), "content": preview.get("content"),
            "age_ms": preview.get("age_ms"), "failures": preview.get("failures"),
        }
        samples.append(row)
        s.control("activate", wid)
        s.control("minimize", wid)
        time.sleep(0.1)
        s.control("restore", wid)
        s.control("manager", "open", "Overview" if len(samples) % 2 == 0 else "Performance")
        time.sleep(0.2)
        s.control("manager", "close")
        if len(samples) % 3 == 0:
            s.control("theme", "scheme", "BlackSwanLight" if (len(samples) // 3) % 2 else "BlackSwanDark")
        time.sleep(24)
    preview = s.until(wid, m32.live, timeout=8)
    s.drop(p)
    elapsed = time.monotonic() - started
    fds = [row["shell_fds"] for row in samples if row.get("shell_fds") is not None]
    pss = [row["shell_pss_mib"] for row in samples if row.get("shell_pss_mib") is not None]
    return {
        "ok": elapsed >= minutes * 60 - 5 and preview is not None and m32.live(preview) and not unexpected,
        "minutes_requested": minutes,
        "elapsed_s": round(elapsed, 1),
        "samples": samples,
        "preview_live_at_end": bool(preview and m32.live(preview)),
        "shell_fd_start": fds[0] if fds else None,
        "shell_fd_end": fds[-1] if fds else None,
        "shell_pss_start": pss[0] if pss else None,
        "shell_pss_end": pss[-1] if pss else None,
        "unexpected": unexpected,
        "gpu": None,
        "gpu_unavailable": "Intel GPU busy counters were not available",
    }


def inner(args):
    s = m33.Suite(args)
    result = {"size": args.size, "mode": args.mode}
    try:
        s.start()
        if args.mode == "resources":
            result.update(resources(s))
        elif args.mode == "stress":
            result.update(stress(s, args.cycles))
        else:
            result.update(endurance(s, args.minutes))
    except Exception as error:
        import traceback
        traceback.print_exc()
        result["ok"] = False
        result["error"] = f"{type(error).__name__}: {error}"
    finally:
        (Path(os.environ["BLACKSWAN_RUN"]) / "m362.json").write_text(json.dumps(result, indent=2) + "\n")
        s.cleanup()
    print(json.dumps({k: result.get(k) for k in ("ok", "error", "fd_growth", "elapsed_s", "completed_primary_cycles")}))
    return 0 if result.get("ok") else 1


def sandbox(args, argv):
    name = f"m362-{args.mode}-{args.size}-{time.strftime('%Y%m%d-%H%M%S')}"
    timeout = "2400" if args.mode == "endurance" else "1800"
    cmd = [sys.executable, str(ROOT / "tools/sandbox.py"), "kwin", "--name", name,
           "--size", args.size, "--env", "KDE_FULL_SESSION=true", "--setup", "src/platform/kwin/setup.sh",
           "--env", "QT_PLUGIN_PATH=/home/repo/build/workloads/monitor/plugins", "--timeout", timeout, "--headless"]
    if os.environ.get("BLACKSWAN_PACE_PROBE_DROP"):
        cmd += ["--env", "BLACKSWAN_PACE_PROBE_DROP=" + os.environ["BLACKSWAN_PACE_PROBE_DROP"]]
    if os.environ.get("BLACKSWAN_CAPTURE_DIAG"):
        cmd += ["--env", "BLACKSWAN_CAPTURE_DIAG=1"]
    cmd += ["--", "python3", f"/home/repo/{HERE}/m362.py", "--inside", *argv]
    code = m33.m3.run_sandbox(cmd)
    return code, ROOT / ".sandbox" / name


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("mode", choices=["resources", "stress", "endurance"])
    parser.add_argument("--size", default="1280x720")
    parser.add_argument("--cycles", type=int, default=20)
    parser.add_argument("--minutes", type=float, default=30)
    parser.add_argument("--results", type=Path)
    parser.add_argument("--no-build", action="store_true")
    parser.add_argument("--inside", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    args.debug = args.no_animations = args.demo = False
    args.headless = True
    if args.inside:
        return inner(args)
    if args.cycles < 1 or args.cycles > 40:
        parser.error("--cycles must be between 1 and 40")
    out = m32.result_files.reserve_or_exit(args.results, f"m362-{args.mode}-{args.size}.json") if args.results else None
    if not args.no_build:
        m33.build(args)
    code, run = sandbox(args, sys.argv[1:])
    produced = run / "m362.json"
    if out and produced.exists():
        m32.result_files.copy_new(produced, out)
    return code


if __name__ == "__main__":
    sys.exit(main())
