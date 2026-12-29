#!/usr/bin/env python3
"""Acceptance check for the sandbox: isolation, cleanup and probe behaviour."""

import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
SANDBOX = HERE.parent.parent / ".sandbox"

HOME = Path.home()
WATCHED = [HOME / p for p in (".e", ".elementary", ".e-log.log", ".config/kwinrc", ".config/kwinoutputconfig.json",
                              ".config/kglobalshortcutsrc", ".config/plasma-org.kde.plasma.desktop-appletsrc",
                              ".config/kdeglobals", ".config/pipewire", ".config/wireplumber", ".config/hypr",
                              ".config/niri", ".config/vlc", ".local/state/wireplumber")]


def snapshot():
    state = {}
    for entry in WATCHED:
        files = [entry] if entry.is_file() else sorted(entry.rglob("*")) if entry.is_dir() else []
        if not entry.exists():
            state[str(entry)] = None
        for f in files:
            if f.is_file() and f.stat().st_size < 20_000_000:
                state[str(f)] = hashlib.sha256(f.read_bytes()).hexdigest()
    return state


def leftovers():
    found = []
    for proc in Path("/proc").glob("[0-9]*"):
        try:
            cmdline = (proc / "cmdline").read_bytes()
            if b"BLACKSWAN_BACKEND=" in cmdline or b"/home/repo/experiments" in cmdline:
                found.append(proc.name)
                continue
            if b"BLACKSWAN_BACKEND=" in (proc / "environ").read_bytes():
                found.append(proc.name)
        except OSError:
            pass
    return found


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("backends", nargs="*", default=["kwin", "enlightenment"])
    args = parser.parse_args()
    before = snapshot()
    stamp = time.strftime("%H%M%S")
    failures = []
    for backend in args.backends:
        name = f"selftest-{backend}-{stamp}"
        cmd = [sys.executable, str(HERE / "scenario.py"), backend, "minimize", "--name", name]
        code = subprocess.call(cmd, stdout=subprocess.DEVNULL)
        report = SANDBOX / name / "scenario.json"
        data = json.loads(report.read_text()) if report.exists() else {}
        ok = code == 0 and data.get("frame_rate_changed", False)
        print(f"{backend}: rc={code} visible={data.get('fps_visible')} minimized={data.get('fps_minimized')} "
              f"{'PASS' if ok else 'FAIL'}")
        if not ok:
            failures.append(backend)
        time.sleep(1)
        remaining = leftovers()
        if remaining:
            failures.append(f"leftover processes {remaining}")
    after = snapshot()
    changed = [path for path in before.keys() | after.keys() if before.get(path) != after.get(path)]
    print(f"host configuration: {'unchanged' if not changed else ', '.join(sorted(changed))}")
    failures += changed
    if os.environ.get("BLACKSWAN_BACKEND"):
        failures.append("selftest must run on the host")
    print("selftest passed" if not failures else f"selftest failed: {failures}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
