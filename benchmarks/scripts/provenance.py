"""Environment metadata recorded with benchmark results.

Only software versions and hardware models are collected. Host names, user
names, serial numbers and filesystem paths are left out.
"""

import platform
import re
import shutil
import subprocess
from pathlib import Path


def output(*cmd, cwd=None):
    if not shutil.which(cmd[0]):
        return None
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=10, cwd=cwd)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return r.stdout.strip() if r.returncode == 0 else None


def version(text):
    m = re.search(r"\d+\.\d+(\.\d+)?", text or "")
    return m[0] if m else None


def repository(root):
    revision = output("git", "rev-parse", "HEAD", cwd=root)
    status = output("git", "status", "--porcelain", cwd=root)
    return {"revision": revision, "dirty": None if status is None else bool(status)}


def operating_system():
    try:
        info = platform.freedesktop_os_release()
    except OSError:
        return platform.system()
    return info.get("PRETTY_NAME") or info.get("NAME")


def gpus():
    found = []
    smi = output("nvidia-smi", "--query-gpu=name,driver_version", "--format=csv,noheader")
    for line in (smi or "").splitlines():
        name, _, driver = line.partition(",")
        found.append({"model": name.strip(), "driver": f"nvidia {driver.strip()}"})
    if found:
        return found
    for card in sorted(Path("/sys/class/drm").glob("card[0-9]")):
        device = card / "device"
        driver = (device / "driver").resolve().name if (device / "driver").exists() else None
        ids = [(device / f).read_text().strip() for f in ("vendor", "device") if (device / f).exists()]
        found.append({"model": ":".join(ids) or None, "driver": driver})
    return found


def kpipewire():
    for header in (Path("/usr/include/KPipeWire/kpipewire_version.h"),
                   *Path("/usr/include").glob("*/KPipeWire/kpipewire_version.h")):
        if header.exists():
            m = re.search(r'KPIPEWIRE_VERSION_STRING "([^"]+)"', header.read_text())
            if m:
                return m[1]
    return None


def qt():
    return version(output("qmake6", "-query", "QT_VERSION") or output("qtpaths6", "--qt-version")
                   or output("pkg-config", "--modversion", "Qt6Core"))


def environment(root):
    return {
        "repository": repository(root),
        "os": operating_system(),
        "kernel": platform.release(),
        "architecture": platform.machine(),
        "gpu": gpus(),
        "versions": {"kwin": version(output("kwin_wayland", "--version")), "qt": qt(), "kpipewire": kpipewire()},
    }
