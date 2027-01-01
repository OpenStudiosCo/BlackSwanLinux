#!/usr/bin/env python3
"""Capture M3.9.5.1 isometric comparison images and a short performance sample."""

import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tests/desktop"), str(ROOT / "tools")]
import m33  # noqa: E402
import workloads  # noqa: E402
from m33 import wait_for  # noqa: E402
from m3_hosts import REPO, RUN, spawn  # noqa: E402

HERE = Path(__file__).resolve().parent


def cells(s):
    return [w for w in s.control.windows() if w.get("cell") and w["cell"][2] > 0 and not w.get("flyout")]


def rss_kb(name):
    total = 0
    for entry in Path("/proc").iterdir():
        if not entry.name.isdigit():
            continue
        try:
            comm = (entry / "comm").read_text().strip()
            if name not in comm:
                continue
            for line in (entry / "status").read_text().splitlines():
                if line.startswith("VmRSS:"):
                    total += int(line.split()[1])
        except (OSError, ValueError):
            continue
    return total


def cpu_ticks(name):
    total = 0
    for entry in Path("/proc").iterdir():
        if not entry.name.isdigit():
            continue
        try:
            if name not in (entry / "comm").read_text().strip():
                continue
            parts = (entry / "stat").read_text().split()
            total += int(parts[13]) + int(parts[14])
        except (OSError, ValueError, IndexError):
            continue
    return total


def sample(label, seconds=2.0):
    hz = os.sysconf("SC_CLK_TCK")
    shell0, kwin0, t0 = cpu_ticks("blackswan-shell"), cpu_ticks("kwin_wayland"), time.monotonic()
    time.sleep(seconds)
    shell1, kwin1, t1 = cpu_ticks("blackswan-shell"), cpu_ticks("kwin_wayland"), time.monotonic()
    span = max(0.001, t1 - t0)
    return {
        "label": label,
        "seconds": round(span, 3),
        "shell_cpu_pct": round(100.0 * (shell1 - shell0) / hz / span, 2),
        "kwin_cpu_pct": round(100.0 * (kwin1 - kwin0) / hz / span, 2),
        "shell_rss_kb": rss_kb("blackswan-shell"),
        "kwin_rss_kb": rss_kb("kwin_wayland"),
    }


def shot(name):
    path = m33.screenshot(name)
    return str(path) if path else ""


def inner():
    args = type("Args", (), {"size": "1920x1080", "headless": False, "debug": False,
                             "no_animations": False, "demo": False})()
    s = m33.Suite(args)
    s.start()
    c = s.control
    out = {"shots": {}, "performance": [], "notes": []}
    apps = []
    launched = []
    try:
        c("desktop", "composition", "floating-islands")
        c("desktop", "height", "136")
        c("theme", "scheme", "BlackSwanDark")
        c("desktop", "layout", "angled")
        c("desktop", "angled", "isometric")
        c("desktop", "isometric_preset", "taskbar")
        c("desktop", "isometric_material", "restrained")

        apps.append(spawn("kate-a", ["kate", "--startanon", str(ROOT / "README.md")], m33.app_env()))
        apps.append(spawn("konsole-a", ["konsole", "--separate", "--hide-menubar", "-e", "bash", "-lc",
                                        "cd /home/repo && printf 'Black Swan Linux\\n'; exec bash"], m33.app_env()))
        wait_for(lambda: len(cells(s)) >= 2, 16)
        time.sleep(0.6)
        out["shots"]["two-taskbar"] = shot("two-taskbar")
        c("desktop", "isometric_preset", "reference")
        time.sleep(0.5)
        out["shots"]["two-reference"] = shot("two-reference")

        apps.append(spawn("dolphin", ["dolphin", "--new-window", "/home/repo"], m33.app_env()))
        wait_for(lambda: len(cells(s)) >= 3, 12)
        time.sleep(0.5)
        out["shots"]["three-reference"] = shot("three-reference")
        c("desktop", "isometric_preset", "taskbar")
        time.sleep(0.5)
        out["shots"]["three-taskbar"] = shot("three-taskbar")

        apps.append(spawn("settings", ["systemsettings"], m33.app_env()))
        apps.append(spawn("kate-b", ["kate", "--startanon", str(ROOT / "src/shell/PresentationShell.qml")], m33.app_env()))
        wait_for(lambda: len(cells(s)) >= 5, 14)
        time.sleep(0.6)
        out["shots"]["five-taskbar"] = shot("five-taskbar")
        out["shots"]["resting"] = shot("resting")

        visible = sorted(cells(s), key=lambda w: w["cell"][0])
        if visible:
            c("hover", visible[min(1, len(visible) - 1)]["id"])
            time.sleep(0.35)
            out["shots"]["hovered"] = shot("hovered")
            c("hover", "-")
            time.sleep(0.25)
        active = next((w for w in cells(s) if w.get("active")), visible[-1] if visible else None)
        if active:
            out["shots"]["active"] = shot("active")

        c("desktop", "isometric_material", "illuminated")
        time.sleep(0.4)
        out["shots"]["illuminated"] = shot("illuminated")
        c("desktop", "isometric_material", "restrained")
        time.sleep(0.3)
        out["shots"]["restrained"] = shot("restrained")

        if len(visible) >= 3:
            c("organise", "group", f"{visible[1]['id']},{visible[0]['id']}")
            wait_for(lambda: any((w.get("stack_count") or 0) >= 2 for w in cells(s)), 6)
            time.sleep(0.4)
            out["shots"]["manual-stack"] = shot("manual-stack")
            stacked = next((w for w in cells(s) if w.get("stack")), None)
            if stacked:
                c("organise", "expand", stacked["stack"])
                time.sleep(0.5)
                out["shots"]["expanded-stack"] = shot("expanded-stack")
                c("key", "escape")
                time.sleep(0.3)

        for name in ("cube", "swarm", "field"):
            spec = {"cube": "cube", "swarm": "swarm-500", "field": "field-light"}[name]
            app = workloads.GlApp(REPO, RUN, name, (640, 360), workloads.parse(spec))
            app.start()
            launched.append(app)
        wait_for(lambda: len(cells(s)) >= 6, 16)
        time.sleep(1.0)
        out["shots"]["opengl"] = shot("opengl")

        extra = []
        for i in range(8):
            extra.append(spawn(f"kate-extra-{i}", ["kate", "--startanon", str(ROOT / "CONVENTIONS.md")], m33.app_env()))
        apps.extend(extra)
        wait_for(lambda: len(cells(s)) >= 12, 18)
        time.sleep(0.8)
        out["shots"]["crowded"] = shot("crowded")

        def streams():
            return sum(1 for w in s.control.windows() if (w.get("preview") or {}).get("stream"))

        for layout, style, preset, label in (
            ("flat", "isometric", "taskbar", "flat"),
            ("angled", "isometric", "taskbar", "taskbar-isometric"),
            ("angled", "isometric", "reference", "reference-isometric"),
            ("angled", "perspective", "taskbar", "perspective"),
        ):
            c("desktop", "layout", layout)
            if layout == "angled":
                c("desktop", "angled", style)
                if style == "isometric":
                    c("desktop", "isometric_preset", preset)
            time.sleep(0.8)
            record = sample(label)
            record["streams"] = streams()
            record["cells"] = len(cells(s))
            out["performance"].append(record)
            out["shots"][f"perf-{label}"] = shot(f"perf-{label}")

        c("desktop", "layout", "angled")
        c("desktop", "angled", "isometric")
        c("desktop", "isometric_preset", "taskbar")
        time.sleep(0.5)
        idle = sample("idle-isometric", 2.5)
        idle["streams"] = streams()
        out["performance"].append(idle)
        if cells(s):
            c("hover", cells(s)[0]["id"])
            time.sleep(0.3)
            hover = sample("hover-isometric", 1.5)
            hover["streams"] = streams()
            out["performance"].append(hover)
            c("hover", "-")
    finally:
        for app in launched:
            try:
                app.stop()
            except Exception:
                pass
        for proc in apps:
            if proc and proc.poll() is None:
                proc.terminate()
        dest = Path(os.environ["BLACKSWAN_RUN"]) / "comparisons.json"
        dest.write_text(json.dumps(out, indent=2) + "\n")
        s.cleanup()
    print(json.dumps({"shots": len(out["shots"]), "performance": out["performance"]}))
    return 0


def main():
    if "--inside" in sys.argv:
        return inner()
    import subprocess
    name = f"m3951-compare-{time.strftime('%Y%m%d-%H%M%S')}"
    cmd = [sys.executable, str(ROOT / "tools/sandbox.py"), "kwin", "--name", name,
           "--size", "1920x1080", "--env", "KDE_FULL_SESSION=true", "--setup", "src/platform/kwin/setup.sh",
           "--env", "QT_PLUGIN_PATH=/home/repo/build/workloads/monitor/plugins", "--timeout", "900",
           "--", "python3", "/home/repo/experiments/m3.9.5.1-results/capture_comparisons.py", "--inside"]
    code = subprocess.call(cmd)
    run = ROOT / ".sandbox" / name
    dest = HERE / "comparisons"
    dest.mkdir(parents=True, exist_ok=True)
    produced = run / "comparisons.json"
    if produced.exists():
        dest.joinpath("comparisons.json").write_text(produced.read_text())
    shots = run / "shots"
    if shots.exists():
        for path in shots.glob("*.png"):
            dest.joinpath(path.name).write_bytes(path.read_bytes())
    return code


if __name__ == "__main__":
    sys.exit(main())
