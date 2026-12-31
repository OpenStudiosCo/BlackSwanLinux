#!/usr/bin/env python3
"""Inspect nested Kate, Dolphin and Konsole D-Bus interfaces for tab transfer."""

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tests/desktop"), str(ROOT / "tools")]
import m33  # noqa: E402
from m33 import wait_for  # noqa: E402
from m3_hosts import spawn  # noqa: E402


def cells(s):
    return [w for w in s.control.windows() if w.get("cell") and w["cell"][2] > 0]


def bus_names():
    listing = subprocess.run(["busctl", "--user", "list", "--no-pager"], capture_output=True, text=True)
    names = []
    for line in listing.stdout.splitlines():
        name = line.split()[0] if line.split() else ""
        if name.startswith("org.kde.") or name.startswith("org.freedesktop.FileManager1"):
            names.append(name)
    return names, listing.stdout


def introspect(service, path):
    reply = subprocess.run(["gdbus", "introspect", "--session", "--dest", service, "--object-path", path],
                           capture_output=True, text=True, timeout=8)
    if reply.returncode:
        reply = subprocess.run(["busctl", "--user", "introspect", service, path],
                               capture_output=True, text=True, timeout=8)
    return {"ok": reply.returncode == 0, "text": (reply.stdout or reply.stderr)[:6000]}


def walk(service, path="/", depth=0, seen=None):
    seen = seen if seen is not None else set()
    if path in seen or depth > 3:
        return {}
    seen.add(path)
    node = introspect(service, path)
    children = {}
    text = node.get("text") or ""
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("node ") and stripped.endswith("{"):
            child = stripped[5:-1].strip()
            if child and child not in (".",):
                child_path = path.rstrip("/") + "/" + child
                children[child_path] = walk(service, child_path, depth + 1, seen)
        elif stripped.startswith("/") and "interface" not in stripped:
            child_path = stripped.split()[0]
            if child_path.startswith("/") and child_path not in seen:
                children[child_path] = walk(service, child_path, depth + 1, seen)
    return {"path": path, "introspect": node, "children": children}


def inner(args):
    host_args = argparse.Namespace(size=args.size, debug=False, no_animations=False, demo=False, headless=True)
    s = m33.Suite(host_args)
    s.start()
    procs = [
        spawn("kate", ["kate", "--startanon", str(ROOT / "README.md")], m33.app_env()),
        spawn("konsole", ["konsole", "--separate", "--hide-menubar", "-e", "bash", "-lc", "exec bash"], m33.app_env()),
        spawn("dolphin", ["dolphin", "--new-window", "/home/repo"], m33.app_env()),
    ]
    wait_for(lambda: len(cells(s)) >= 3, 16)
    time.sleep(1.0)
    names, listing = bus_names()
    report = {"size": args.size, "bus": listing, "services": {}}
    for name in names:
        if any(token in name for token in ("kate", "konsole", "dolphin", "FileManager1")):
            report["services"][name] = walk(name)
    Path(os.environ["BLACKSWAN_RUN"], "tab-introspect.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"services": list(report["services"])}), flush=True)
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
    dest = ROOT / "experiments/m3.9-results/tab-transfer"
    dest.mkdir(parents=True, exist_ok=True)
    name = f"m39-tabs-{time.strftime('%Y%m%d-%H%M%S')}"
    cmd = [sys.executable, str(ROOT / "tools/sandbox.py"), "kwin", "--name", name,
           "--size", args.size, "--headless", "--env", "KDE_FULL_SESSION=true",
           "--setup", "src/platform/kwin/setup.sh",
           "--env", "QT_PLUGIN_PATH=/home/repo/build/workloads/monitor/plugins", "--timeout", "180"]
    code = m33.m3.run_sandbox([*cmd, "--", "python3", "/home/repo/experiments/m3.9-results/introspect_tabs.py",
                               "--inside", "--size", args.size])
    produced = next((ROOT / ".sandbox" / name).rglob("tab-introspect.json"), None)
    if produced:
        (dest / "tab-introspect.json").write_text(produced.read_text())
    return code


if __name__ == "__main__":
    sys.exit(main())
