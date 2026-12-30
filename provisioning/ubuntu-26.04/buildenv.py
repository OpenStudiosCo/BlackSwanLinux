#!/usr/bin/env python3
"""Disposable rootless Ubuntu 26.04 build environment.

  buildenv.py setup             download, verify and provision the environment
  buildenv.py build [component] build components with experiments/shared/build.py
  buildenv.py test              run the unit tests and component checks
  buildenv.py shell             open a shell inside the environment
  buildenv.py clean             remove the environment

Everything is kept in build/ubuntu-26.04. The environment runs in a user
namespace that maps root to the calling user and other IDs to that user's
subordinate range.
"""

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
STATE = ROOT / "build/ubuntu-26.04"
ROOTFS = STATE / "rootfs"
OUT = STATE / "out"
HOME = STATE / "home"
MANIFEST = json.loads((HERE / "packages.json").read_text())
COMPONENTS = ["capture", "shell", "tests", "monitor", "workloads"]
UID = 1000
PATH = "/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"

SETUP = r"""
set -eu
export DEBIAN_FRONTEND=noninteractive
printf '#!/bin/sh\nexit 101\n' > /usr/sbin/policy-rc.d
chmod 755 /usr/sbin/policy-rc.d
apt-get -q update
apt-get -q -y --no-install-recommends install "$@"
apt-get clean
rm -rf /var/lib/apt/lists/*
id builder >/dev/null 2>&1 || useradd --uid 1000 --user-group --home-dir /home/builder builder
"""

TEST = r"""
set -u
status=0
step() {
  name=$1; shift
  echo "== $name"
  "$@" || { echo "FAILED $name"; status=1; }
}
step unit-tests python3 experiments/shared/build.py tests
step benchmark-tests python3 -m unittest discover benchmarks/tests
pipewire > /tmp/pipewire.log 2>&1 &
pw=$!
for _ in $(seq 50); do [ -S "$XDG_RUNTIME_DIR/pipewire-0" ] && break; sleep 0.1; done
kpipewire() {
  BLACKSWAN_RUN=/tmp QT_QPA_PLATFORM=offscreen build/custom-shell/test_kpipewire > /tmp/kpipewire.log 2>&1
  code=$?
  cat /tmp/kpipewire.log
  [ $code -eq 0 ] && ! grep -q SKIP /tmp/kpipewire.log
}
step kpipewire-stream kpipewire
kill $pw
step qml-components env QT_QPA_PLATFORM=offscreen build/custom-shell/test_qml
exit $status
"""


def run(*cmd, **kw):
    subprocess.check_call([str(c) for c in cmd], **kw)


def fetch(url, dest):
    run("curl", "--fail", "--silent", "--show-error", "--location", "--proto", "=https", "-o", dest, url)


def sha256(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def image():
    spec = MANIFEST["image"]
    base, name = spec["url"].rsplit("/", 1)
    cache = STATE / "cache"
    cache.mkdir(parents=True, exist_ok=True)
    sums = cache / "SHA256SUMS"
    fetch(f"{base}/SHA256SUMS", sums)
    published = {n.lstrip("*"): d for d, n in (line.split() for line in sums.read_text().splitlines() if line)}
    if published.get(name) != spec["sha256"]:
        sys.exit(f"published checksum of {name} does not match packages.json")
    path = cache / name
    if not path.exists() or sha256(path) != spec["sha256"]:
        part = path.with_suffix(".part")
        fetch(spec["url"], part)
        if sha256(part) != spec["sha256"]:
            part.unlink()
            sys.exit(f"{name} failed checksum verification")
        part.rename(path)
    return path


def namespace(mode, *args, network=False):
    cmd = ["unshare", "--map-root-user", "--map-auto", "--mount", "--pid", "--ipc", "--uts", "--fork", "--kill-child"]
    if not network:
        cmd.append("--net")
    return subprocess.call([*cmd, sys.executable, str(Path(__file__).resolve()), "--inside", mode, *args])


def mount_system():
    run("mount", "-t", "proc", "proc", ROOTFS / "proc")
    dev = ROOTFS / "dev"
    run("mount", "-t", "tmpfs", "-o", "mode=755", "tmpfs", dev)
    for node in ("null", "zero", "full", "random", "urandom", "tty"):
        (dev / node).touch()
        run("mount", "--bind", f"/dev/{node}", dev / node)
    (dev / "shm").mkdir()
    run("mount", "-t", "tmpfs", "-o", "mode=1777", "tmpfs", dev / "shm")
    (dev / "pts").mkdir()
    run("mount", "-t", "devpts", "-o", "newinstance,ptmxmode=0666", "devpts", dev / "pts")
    for link, target in (("ptmx", "pts/ptmx"), ("fd", "/proc/self/fd"), ("stdin", "/proc/self/fd/0"),
                         ("stdout", "/proc/self/fd/1"), ("stderr", "/proc/self/fd/2")):
        (dev / link).symlink_to(target)
    run("mount", "-t", "tmpfs", "-o", "mode=1777", "tmpfs", ROOTFS / "tmp")
    run("mount", "-t", "tmpfs", "-o", "mode=755", "tmpfs", ROOTFS / "run")


def chroot(cmd, env, user=None, cwd="/"):
    def enter():
        os.chroot(ROOTFS)
        os.chdir(cwd)
        if user is not None:
            os.setgroups([user])
            os.setgid(user)
            os.setuid(user)
    return subprocess.call(cmd, env={"PATH": PATH, "LANG": "C.UTF-8", **env}, preexec_fn=enter)


def inside_setup(archive):
    ROOTFS.mkdir()
    run("tar", "-xzf", archive, "-C", ROOTFS, "--numeric-owner")
    resolv = ROOTFS / "etc/resolv.conf"
    resolv.unlink(missing_ok=True)
    shutil.copyfile("/etc/resolv.conf", resolv)
    mount_system()
    sys.path.insert(0, str(HERE.parent))
    import requirements
    packages = sorted(requirements.packages(HERE.name, MANIFEST["build_environment"]))
    code = chroot(["/bin/sh", "-c", SETUP, "setup", *packages], {"HOME": "/root"})
    if code:
        return code
    listing = subprocess.check_output(
        ["chroot", str(ROOTFS), "dpkg-query", "-W", "-f", "${db:Status-Abbrev}\t${Package}\t${Version}\n"],
        env={"PATH": PATH, "LANG": "C"}, text=True)
    installed = {}
    for line in listing.splitlines():
        status, name, version = line.split("\t")
        if status.startswith("ii"):
            installed[name] = version
    (STATE / "installed.json").write_text(json.dumps(installed, indent=2, sort_keys=True) + "\n")
    return 0


def inside_user(cmd):
    mount_system()
    repo = ROOTFS / "home/repo"
    home = ROOTFS / "home/builder"
    repo.mkdir(exist_ok=True)
    home.mkdir(exist_ok=True)
    run("mount", "--bind", "-o", "ro", ROOT, repo)
    run("mount", "--bind", OUT, repo / "build")
    run("mount", "--bind", HOME, home)
    os.chown(HOME, UID, UID)
    os.chown(OUT, UID, UID)
    runtime = ROOTFS / "run/user"
    runtime.mkdir(mode=0o700)
    os.chown(runtime, UID, UID)
    env = {"HOME": "/home/builder", "USER": "builder", "LOGNAME": "builder", "XDG_RUNTIME_DIR": "/run/user",
           "PYTHONDONTWRITEBYTECODE": "1", "TERM": os.environ.get("TERM", "dumb")}
    return chroot(cmd, env, user=UID, cwd="/home/repo")


def inside_clean():
    shutil.rmtree(STATE)
    return 0


def require():
    if not (STATE / "installed.json").exists():
        sys.exit("no environment; run buildenv.py setup")
    OUT.mkdir(exist_ok=True)
    HOME.mkdir(exist_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("mode", choices=["setup", "build", "test", "shell", "clean"])
    parser.add_argument("components", nargs="*")
    parser.add_argument("--inside", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    mode = args.mode

    if args.inside:
        if mode == "setup":
            return inside_setup(args.components[0])
        if mode == "clean":
            return inside_clean()
        if mode == "build":
            return inside_user(["python3", "experiments/shared/build.py", *(args.components or COMPONENTS)])
        if mode == "test":
            return inside_user(["/bin/sh", "-c", TEST])
        return inside_user(["/bin/bash"])

    if mode == "setup":
        if ROOTFS.exists():
            sys.exit(f"{ROOTFS} already exists; run buildenv.py clean first")
        return namespace("setup", str(image()), network=True)
    if mode == "clean":
        return namespace("clean") if STATE.exists() else 0
    require()
    return namespace(mode, *args.components)


if __name__ == "__main__":
    sys.exit(main())
