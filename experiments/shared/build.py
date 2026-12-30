#!/usr/bin/env python3
"""Build Black Swan components independently into build/.

  build.py shell tests     build the shell and run its unit tests
  build.py --list          describe the components
"""

import argparse
import hashlib
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "build"
SHELL = "experiments/custom-shell"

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


def cmake(source, output, options=(), target=None):
    subprocess.check_call(["cmake", "-S", str(ROOT / source), "-B", str(OUT / output),
                           "-DCMAKE_BUILD_TYPE=Release", *options], stdout=subprocess.DEVNULL)
    subprocess.check_call(["cmake", "--build", str(OUT / output), "--parallel",
                           *(["--target", target] if target else [])], stdout=subprocess.DEVNULL)


def build(*names):
    names = list(dict.fromkeys(names))
    for name in names:
        if name not in COMPONENTS:
            raise ValueError(f"unknown component {name}")
    # The tests share the shell's build directory and build the shell as well.
    if "shell" in names and "tests" in names:
        names.remove("shell")
    for name in names:
        if name in SCRIPTS:
            subprocess.check_call([str(ROOT / SCRIPTS[name][1])])
            continue
        _, source, output, options, target = CMAKE[name]
        cmake(source, output, options, target)
        if name == "tests":
            subprocess.check_call(["ctest", "--test-dir", str(OUT / output), "--output-on-failure"])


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
        if args.if_changed:
            if any(n not in CMAKE for n in args.components):
                parser.error("--if-changed needs CMake components")
            print("built" if build_if_changed(args.components) else "unchanged")
            return 0
        build(*args.components)
    except subprocess.CalledProcessError as error:
        return error.returncode
    return 0


if __name__ == "__main__":
    sys.exit(main())
