#!/usr/bin/env python3
"""Run a command inside an isolated environment without a nested compositor.

The outer process re-executes this script inside bubblewrap. Inside, the real
home directory, the host runtime directory, the system bus and /tmp are hidden.
If bubblewrap is missing, the runner exits. It does not fall back to the host.

Examples:
  tools/isolated.py -- build/custom-shell/test_layout
  tools/isolated.py --env QT_QPA_PLATFORM=offscreen -- build/custom-shell/test_qml
  tools/isolated.py -- python3 -m unittest discover benchmarks/tests
"""

from __future__ import annotations

import argparse
import os
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(HERE))
import test_budget  # noqa: E402

SANDBOX_ROOT = REPO / ".sandbox"

INNER_HOME = Path("/home/blackswan")
INNER_REPO = Path("/home/repo")
INNER_RUN = Path("/run/blackswan")
RUNTIME = Path("/run/user/blackswan")

BUS_CONFIG = """<!DOCTYPE busconfig PUBLIC "-//freedesktop//DTD D-Bus Bus Configuration 1.0//EN"
 "http://www.freedesktop.org/standards/dbus/1.0/busconfig.dtd">
<busconfig>
  <type>session</type>
  <listen>unix:path={socket}</listen>
  <auth>EXTERNAL</auth>
  <policy context="default">
    <allow send_destination="*" eavesdrop="true"/>
    <allow eavesdrop="true"/>
    <allow own="*"/>
  </policy>
</busconfig>
"""

WIREPLUMBER = """wireplumber.profiles = {
  blackswan = {
    inherits = [ policy, mixin.systemwide-session, mixin.stateless ]
    support.system-dbus = disabled
  }
}
"""


def rewrite_arg(value: str, host_repo: Path = REPO) -> str:
    text = str(value)
    prefix = str(host_repo)
    if text == prefix or text.startswith(prefix + os.sep):
        return str(INNER_REPO) + text[len(prefix):]
    return text


def isolated_env(extra=None):
    env = {
        "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
        "USER": os.environ.get("USER", "blackswan"),
        "LOGNAME": os.environ.get("USER", "blackswan"),
        "SHELL": "/bin/sh",
        "HOME": str(INNER_HOME),
        "XDG_CONFIG_HOME": str(INNER_HOME / ".config"),
        "XDG_DATA_HOME": str(INNER_HOME / ".local/share"),
        "XDG_STATE_HOME": str(INNER_HOME / ".local/state"),
        "XDG_CACHE_HOME": str(INNER_HOME / ".cache"),
        "XDG_DATA_DIRS": "/usr/share/plasma:/usr/local/share:/usr/share",
        "XDG_CONFIG_DIRS": "/etc/xdg/xdg-plasma:/etc/xdg",
        "XDG_MENU_PREFIX": "plasma-",
        "XDG_CURRENT_DESKTOP": "BlackSwan:KDE",
        "XDG_RUNTIME_DIR": str(RUNTIME),
        "DBUS_SESSION_BUS_ADDRESS": f"unix:path={RUNTIME}/bus",
        "DBUS_SYSTEM_BUS_ADDRESS": f"unix:path={RUNTIME}/system-bus",
        "LANG": os.environ.get("LANG", "C.UTF-8"),
        "NO_AT_BRIDGE": "1",
        "GTK_A11Y": "none",
        "QT_ACCESSIBILITY": "0",
        "QT_FORCE_STDERR_LOGGING": "1",
        "QT_MESSAGE_PATTERN": "%{message}",
        "QT_QPA_PLATFORM": "offscreen",
        "BLACKSWAN_REPO": str(INNER_REPO),
        "BLACKSWAN_RUN": str(INNER_RUN),
        "BLACKSWAN_ISOLATED": "1",
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONPYCACHEPREFIX": "/tmp/pycache",
    }
    if extra:
        env.update(extra)
    return env


def already_isolated():
    return os.environ.get("BLACKSWAN_ISOLATED") == "1" and Path(os.environ.get("HOME", "")).as_posix() == str(INNER_HOME)


def parse_args(argv):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--name", help="run directory name under .sandbox")
    parser.add_argument("--timeout", type=float, default=0, help="stop after this many seconds")
    parser.add_argument("--env", action="append", default=[], metavar="KEY=VALUE")
    parser.add_argument("--inner", action="store_true", help=argparse.SUPPRESS)
    command = []
    if "--" in argv:
        split = argv.index("--")
        argv, command = argv[:split], argv[split + 1:]
    args = parser.parse_args(argv)
    if not command:
        parser.error("append '-- COMMAND ...'")
    args.command = command
    args.extra_env = {}
    for item in args.env:
        key, sep, value = item.partition("=")
        if not sep:
            parser.error(f"--env expects KEY=VALUE: {item}")
        args.extra_env[key] = value
    return args


def start_logged(name, command):
    log = open(INNER_RUN / "logs" / f"{name}.log", "wb")
    proc = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
                            start_new_session=True)
    log.close()
    return proc


def wait_for(predicate, what, proc=None, seconds=5):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if predicate():
            return
        if proc is not None and proc.poll() is not None:
            sys.exit(f"{what} exited with {proc.returncode}")
        time.sleep(0.05)
    sys.exit(f"timed out waiting for {what}")


def start_bus(name, socket):
    config = RUNTIME / f"{name}.conf"
    config.write_text(BUS_CONFIG.format(socket=socket))
    proc = start_logged(name, ["dbus-daemon", "--nofork", "--nopidfile", f"--config-file={config}"])
    wait_for(lambda: Path(socket).exists(), name, proc)
    return proc


def start_pipewire():
    if not shutil.which("pipewire"):
        return
    pipewire = start_logged("pipewire", ["pipewire"])
    wait_for(lambda: (RUNTIME / "pipewire-0").exists(), "PipeWire", pipewire)
    if shutil.which("pipewire-pulse"):
        start_logged("pipewire-pulse", ["pipewire-pulse"])
    if shutil.which("wireplumber"):
        wireplumber = start_logged("wireplumber", ["wireplumber", "--profile", "blackswan"])
        wait_for(lambda: (RUNTIME / "pipewire-0").exists(), "WirePlumber", wireplumber)


def rewrite_command(command):
    rewritten = []
    for arg in command:
        host = Path(arg)
        if host.is_absolute() and str(host).startswith(str(REPO)):
            rewritten.append(str(host))
        else:
            rewritten.append(rewrite_arg(arg) if not host.is_absolute() else arg)
    return rewritten


def inner(args):
    (INNER_RUN / "logs").mkdir(parents=True, exist_ok=True)
    RUNTIME.mkdir(parents=True, exist_ok=True)
    for path in (INNER_HOME / ".config/wireplumber/wireplumber.conf.d", INNER_HOME / ".local/share",
                 INNER_HOME / ".local/state", INNER_HOME / ".cache", Path("/tmp/pycache")):
        path.mkdir(parents=True, exist_ok=True)
    (INNER_HOME / ".config/wireplumber/wireplumber.conf.d/blackswan.conf").write_text(WIREPLUMBER)
    start_bus("dbus", RUNTIME / "bus")
    start_bus("system-dbus", RUNTIME / "system-bus")
    start_pipewire()
    command = rewrite_command(args.command)
    env = isolated_env(args.extra_env)
    os.chdir(str(REPO) if REPO.exists() else INNER_REPO)
    try:
        completed = subprocess.run(command, env=env, timeout=args.timeout or None)
    except subprocess.TimeoutExpired:
        return 124
    return completed.returncode


def bwrap_command(run_dir, argv):
    cmd = [
        "bwrap",
        "--ro-bind", "/", "/",
        "--dev", "/dev",
        "--proc", "/proc",
        "--tmpfs", "/tmp",
        "--dir", "/tmp/.X11-unix",
        "--chmod", "1777", "/tmp/.X11-unix",
        "--tmpfs", "/var/tmp",
        "--tmpfs", "/home",
        "--tmpfs", "/run",
        "--dir", f"{RUNTIME}",
        "--chmod", "0700", f"{RUNTIME}",
        "--ro-bind", str(REPO), str(INNER_REPO),
        "--bind", str(run_dir), str(INNER_RUN),
        "--bind", str(run_dir / "home"), str(INNER_HOME),
        "--tmpfs", str(INNER_HOME / ".cache"),
    ]
    # Keep compiled-in host source paths valid while /home remains hidden.
    parents = []
    current = REPO
    while current != current.parent and str(current) not in ("/", "/home"):
        parents.append(current)
        current = current.parent
    for directory in reversed(parents):
        cmd += ["--dir", str(directory)]
    cmd += ["--ro-bind", str(REPO), str(REPO)]
    build = REPO / "build"
    if build.exists():
        cmd += ["--bind", str(build), str(INNER_REPO / "build"),
                "--bind", str(build), str(REPO / "build")]
    cmd += [
        "--unshare-pid", "--unshare-ipc", "--unshare-uts", "--unshare-net",
        "--hostname", "blackswan",
        "--die-with-parent",
        "--new-session",
        "--chdir", str(REPO),
    ]
    devices = [Path("/dev/dri"), *Path("/dev").glob("nvidia*")]
    for device in devices:
        if device.exists():
            cmd += ["--dev-bind", str(device), str(device)]
    access = "/sys/kernel/security/apparmor/.access"
    if os.path.exists(access):
        cmd += ["--bind", access, access]
    for path in ("/run/udev", "/run/opengl-driver"):
        if os.path.exists(path):
            cmd += ["--ro-bind", path, path]
    cmd += [sys.executable, str(REPO / "tools/isolated.py"), "--inner", *argv]
    return cmd


def outer(argv, args):
    if not shutil.which("bwrap"):
        sys.exit("bubblewrap (bwrap) is required; isolation cannot start")
    try:
        test_budget.ensure_can_start()
    except test_budget.BudgetExhausted as error:
        print(f"testing-budget: {error}", file=sys.stderr, flush=True)
        return test_budget.BUDGET_EXIT
    remaining = test_budget.remaining_budget()
    if args.timeout:
        argv = test_budget.cap_timeout_argv(argv, remaining)
        args.timeout = min(args.timeout, remaining)
    name = args.name or f"isolated-{time.strftime('%Y%m%d-%H%M%S')}-{os.getpid()}"
    run_dir = SANDBOX_ROOT / name
    if run_dir.exists():
        sys.exit(f"{run_dir} already exists")
    for sub in ("home/.config", "home/.local/share", "home/.local/state", "home/.cache", "logs"):
        (run_dir / sub).mkdir(parents=True)
    extra = dict(args.extra_env)
    extra["BLACKSWAN_TEST_BUDGET_REMAINING"] = f"{remaining:.3f}"
    env = isolated_env(extra)
    cmd = bwrap_command(run_dir, argv)
    print(f"isolated: {run_dir}", file=sys.stderr, flush=True)
    child = subprocess.Popen(["env", "-i", *(f"{k}={v}" for k, v in env.items()), *cmd],
                             start_new_session=True)

    def request_stop(*_):
        child.send_signal(signal.SIGTERM)

    for sig in (signal.SIGINT, signal.SIGTERM):
        signal.signal(sig, request_stop)
    return test_budget.wait_owned(child, args.command, timeout=args.timeout)


def run(command, capture_output=False, text=False, env=None, timeout=None, cwd=None, name=None):
    """Run command in isolation, or directly if this process is already isolated."""
    extra = []
    if env:
        for key in ("QT_QPA_PLATFORM", "BLACKSWAN_TEST_HARNESS"):
            if env.get(key):
                extra += ["--env", f"{key}={env[key]}"]
    argv = [sys.executable, str(REPO / "tools/isolated.py"), *extra]
    if name:
        argv += ["--name", name]
    argv += ["--", *[str(part) for part in command]]
    if already_isolated():
        rewritten = [rewrite_arg(part) if Path(part).is_absolute() else part for part in command]
        return subprocess.run(rewritten, capture_output=capture_output, text=text, env=env, timeout=timeout,
                              cwd=cwd or REPO)
    return subprocess.run(argv, capture_output=capture_output, text=text, timeout=timeout, cwd=cwd or REPO)


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    args = parse_args(argv)
    if args.inner or already_isolated():
        return inner(args)
    return outer(argv, args)


if __name__ == "__main__":
    sys.exit(main())
