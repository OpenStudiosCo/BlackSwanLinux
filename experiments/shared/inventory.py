#!/usr/bin/env python3
"""Record the Wayland globals and portal backends a nested session offers."""

import argparse
import configparser
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
PORTALS = Path("/usr/share/xdg-desktop-portal")


VERSIONS = {
    "kwin": ["kwin_wayland", "--version"],
    "enlightenment": ["busctl", "--user", "call", "org.enlightenment.wm.service", "/org/enlightenment/wm/RemoteObject", "org.enlightenment.wm.Core", "Version"],
    "enlightenment-x11": ["busctl", "--user", "call", "org.enlightenment.wm.service", "/org/enlightenment/wm/RemoteObject", "org.enlightenment.wm.Core", "Version"],
    "hyprland": ["Hyprland", "--version"],
    "niri": ["niri", "--version"],
}


def collect():
    time.sleep(3)
    backend = os.environ["BLACKSWAN_BACKEND"]
    desktop = os.environ.get("XDG_CURRENT_DESKTOP", "")
    version = subprocess.run(VERSIONS[backend], capture_output=True, text=True, timeout=10)
    lines = (version.stdout + version.stderr).splitlines()
    name = backend.split("-")[0]
    found = next((l.strip() for l in lines if re.search(name + r"\W.*?\d+\.\d+", l, re.I)), None)
    if found is None:
        match = re.search(r"\d+\.\d+(\.\d+)?", " ".join(lines))
        found = f"{name} {match.group(0)}" if match else "unknown"
    data = {"backend": backend, "version": found, "desktop": desktop, "display": os.environ.get("WAYLAND_DISPLAY"),
            "x11": os.environ.get("DISPLAY"), "globals": {}, "portals": []}
    if os.environ.get("WAYLAND_DISPLAY"):
        output = subprocess.run(["wayland-info"], capture_output=True, text=True, timeout=15).stdout
        for name, version in re.findall(r"interface: '([^']+)',\s+version:\s*(\d+)", output):
            data["globals"][name] = int(version)
        data["globals"] = dict(sorted(data["globals"].items()))
    for path in sorted((PORTALS / "portals").glob("*.portal")):
        parser = configparser.ConfigParser(interpolation=None)
        parser.read(path)
        section = parser["portal"]
        use_in = [d.lower() for d in section.get("UseIn", "").split(";") if d]
        if desktop.lower() in use_in:
            data["portals"].append({"file": str(path), "interfaces": section.get("Interfaces", "").strip(";").split(";")})
    config = PORTALS / f"{desktop.lower()}-portals.conf"
    data["portal_config"] = config.read_text() if config.exists() else None
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("backend")
    parser.add_argument("--headless", action="store_true")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--env", action="append", default=[], metavar="KEY=VALUE")
    parser.add_argument("--inside", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.inside:
        json.dump(collect(), sys.stdout, indent=2)
        return 0

    cmd = [sys.executable, str(HERE / "sandbox.py"), args.backend, "--timeout", "40"]
    if args.headless:
        cmd.append("--headless")
    for item in args.env:
        cmd += ["--env", item]
    if args.backend == "kwin":
        # KWin up to 6.7 hides privileged globals from ordinary clients. This only affects the throwaway session.
        cmd += ["--env", "KWIN_WAYLAND_NO_PERMISSION_CHECKS=1"]
    inner = "/home/repo/experiments/shared/inventory.py"
    result = subprocess.run([*cmd, "--", "python3", inner, "--inside", args.backend], stdout=subprocess.PIPE, text=True)
    if result.returncode:
        return result.returncode
    data = json.loads(result.stdout)
    data["session"] = "headless" if args.headless else "nested"
    data["env"] = args.env
    text = json.dumps(data, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text)
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
