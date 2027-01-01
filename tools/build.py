#!/usr/bin/env python3
"""Build Black Swan components independently into build/.

  build.py shell tests     build the shell and run its unit tests
  build.py --list          describe the components

Compilation uses at most four jobs by default. Set CMAKE_BUILD_PARALLEL_LEVEL
to a positive integer to override that limit.
"""

import argparse
import fcntl
import hashlib
import os
import re
import subprocess
import sys
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "build"
SHELL = "src"
DEFAULT_JOBS = 4
LOCK = OUT / ".build.lock"
_LOCK_DEPTH = 0
_LOCK_HANDLE = None

# name: (description, source, output, CMake options, target)
CMAKE = {
    "capture": ("capture controller and scheduler, without Qt", SHELL, "capture",
                ["-DBLACKSWAN_SHELL=OFF"], "blackswan_capture"),
    "shell": ("Qt Quick shell", SHELL, "custom-shell",
              ["-DBLACKSWAN_SHELL=ON", "-DBLACKSWAN_TESTS=OFF"], "blackswan-shell"),
    "tests": ("shell unit tests, run after building", SHELL, "custom-shell",
              ["-DBLACKSWAN_SHELL=ON", "-DBLACKSWAN_TESTS=ON"], None),
    "monitor": ("KWin benchmark monitor", "benchmarks/workloads/monitor", "workloads/monitor", [], None),
    "workloads": ("OpenGL benchmark workloads", "benchmarks/workloads", "workloads", [], None),
    "harness": ("M3 KWin test harness", "experiments/kwin/harness", "kwin-harness", [], None),
    "native-harness": ("M3.1 native-qml harness", "experiments/kwin-native/harness", "kwin-native/harness", [], None),
    "native-draw": ("M3.1 native-draw effects", "experiments/kwin-native/draw", "kwin-native/draw", [], None),
}
SCRIPTS = {
    "native": ("M3.1 compositor-native probes", "experiments/kwin-native/build.sh"),
    "enlightenment": ("M3 Enlightenment module", "experiments/enlightenment/build.sh"),
}
COMPONENTS = {**{k: v[0] for k, v in CMAKE.items()}, **{k: v[0] for k, v in SCRIPTS.items()}}


def build_jobs(env=None):
    """Return the compilation job count. Invalid CMAKE_BUILD_PARALLEL_LEVEL values fail."""
    env = os.environ if env is None else env
    raw = env.get("CMAKE_BUILD_PARALLEL_LEVEL")
    if raw is None or raw.strip() == "":
        return DEFAULT_JOBS
    value = raw.strip()
    if not re.fullmatch(r"[1-9][0-9]*", value):
        raise ValueError("CMAKE_BUILD_PARALLEL_LEVEL must be a positive integer")
    return int(value)


@contextmanager
def exclusive_build():
    """Serialize independent builds so two compilations cannot share the machine."""
    global _LOCK_DEPTH, _LOCK_HANDLE
    if _LOCK_DEPTH:
        _LOCK_DEPTH += 1
        try:
            yield
        finally:
            _LOCK_DEPTH -= 1
        return
    OUT.mkdir(parents=True, exist_ok=True)
    handle = open(LOCK, "a+")
    try:
        fcntl.flock(handle, fcntl.LOCK_EX)
        handle.seek(0)
        handle.truncate()
        handle.write(f"pid {os.getpid()}\n")
        handle.flush()
        _LOCK_HANDLE = handle
        _LOCK_DEPTH = 1
        yield
    finally:
        _LOCK_DEPTH = 0
        _LOCK_HANDLE = None
        handle.close()


def cmake_build(build_dir, target=None, stdout=None):
    jobs = build_jobs()
    command = ["cmake", "--build", str(build_dir), "--parallel", str(jobs)]
    if target:
        command += ["--target", target]
    with exclusive_build():
        subprocess.check_call(command, stdout=stdout)


def cmake(source, output, options=(), target=None):
    with exclusive_build():
        subprocess.check_call(["cmake", "-S", str(ROOT / source), "-B", str(OUT / output),
                               "-DCMAKE_BUILD_TYPE=Release", *options], stdout=subprocess.DEVNULL)
        cmake_build(OUT / output, target, stdout=subprocess.DEVNULL)


def build(*names):
    names = list(dict.fromkeys(names))
    for name in names:
        if name not in COMPONENTS:
            raise ValueError(f"unknown component {name}")
    # The tests share the shell's build directory and build the shell as well.
    if "shell" in names and "tests" in names:
        names.remove("shell")
    build_jobs()
    for name in names:
        if name in SCRIPTS:
            with exclusive_build():
                subprocess.check_call([str(ROOT / SCRIPTS[name][1])])
            continue
        _, source, output, options, target = CMAKE[name]
        cmake(source, output, options, target)
        if name == "tests":
            sys.path.insert(0, str(ROOT / "tools"))
            import isolated  # noqa: E402
            result = isolated.run(["ctest", "--test-dir", str(OUT / output), "--output-on-failure"],
                                  env=dict(os.environ, QT_QPA_PLATFORM="offscreen"))
            if result.returncode:
                raise subprocess.CalledProcessError(result.returncode, "ctest")


def source_digest(names):
    digest = hashlib.sha256()
    for name in names:
        source = ROOT / CMAKE[name][1]
        for path in sorted(source.rglob("*")):
            if path.is_file() and (path.suffix in (".cpp", ".h", ".c", ".cmake", ".xml", ".in")
                                   or path.name == "CMakeLists.txt"):
                digest.update(str(path.relative_to(ROOT)).encode())
                digest.update(path.read_bytes())
    return digest.hexdigest()


def build_if_changed(names):
    """Build unless the same sources were already built. Returns whether it built."""
    stamp = OUT / f"{'-'.join(names)}.sources"
    digest = source_digest(names)
    if stamp.exists() and stamp.read_text() == digest and all((OUT / CMAKE[n][2]).exists() for n in names):
        return False
    stamp.unlink(missing_ok=True)
    build(*names)
    stamp.write_text(digest)
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("components", nargs="*", metavar="component")
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--if-changed", action="store_true",
                        help="skip the build when these sources were already built")
    args = parser.parse_args()
    if args.list or not args.components:
        for name, text in COMPONENTS.items():
            print(f"{name:14} {text}")
        return 0 if args.list else 2
    for name in args.components:
        if name not in COMPONENTS:
            parser.error(f"unknown component {name}")
    try:
        jobs = build_jobs()
        print(f"build jobs: {jobs}", flush=True)
        if args.if_changed:
            if any(n not in CMAKE for n in args.components):
                parser.error("--if-changed needs CMake components")
            print("built" if build_if_changed(args.components) else "unchanged")
            return 0
        build(*args.components)
    except ValueError as error:
        print(error, file=sys.stderr)
        return 2
    except subprocess.CalledProcessError as error:
        return error.returncode
    return 0


if __name__ == "__main__":
    sys.exit(main())
