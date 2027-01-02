#!/usr/bin/env python3
"""Run a Black Swan experiment inside an isolated nested desktop session.

The outer process re-executes this script inside bubblewrap. Inside, the real
home directory, the host runtime directory, the system bus and /tmp are hidden,
setuid binaries cannot gain privileges and every child lives in a private PID
namespace that dies with the runner.
"""

import argparse
import json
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

BACKENDS = {
    "kwin": "KWin on Wayland",
    "enlightenment": "Enlightenment on Wayland, nested",
    "enlightenment-x11": "Enlightenment on X11 inside rootful Xwayland",
    "hyprland": "Hyprland, nested",
    "niri": "niri, nested",
}

BUS_CONFIG = """<!DOCTYPE busconfig PUBLIC "-//freedesktop//DTD D-Bus Bus Configuration 1.0//EN"
 "http://www.freedesktop.org/standards/dbus/1.0/busconfig.dtd">
<busconfig>
  <type>session</type>
  <listen>unix:path={socket}</listen>
  <auth>EXTERNAL</auth>
  {services}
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


def parse_args(argv):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("backend", choices=sorted(BACKENDS))
    parser.add_argument("--headless", action="store_true", help="render without a visible window where supported")
    parser.add_argument("--size", default="1280x720", help="WxH of the nested output")
    parser.add_argument("--outputs", type=int, default=1, help="number of outputs (kwin only)")
    parser.add_argument("--name", help="run directory name under .sandbox")
    parser.add_argument("--timeout", type=float, default=0, help="stop the session after this many seconds")
    parser.add_argument("--review", action="store_true", help="human-operated review desktop; exempt from the testing budget")
    parser.add_argument("--network", action="store_true", help="share the host network namespace")
    parser.add_argument("--dbus-activation", action="store_true", help="allow system D-Bus services to be activated")
    parser.add_argument("--env", action="append", default=[], metavar="KEY=VALUE", help="extra environment variable")
    parser.add_argument("--setup", help="repository-relative script run inside the sandbox before the compositor starts")
    parser.add_argument("--config", help="directory copied into the session's XDG_CONFIG_HOME before it starts")
    parser.add_argument("--inner", help=argparse.SUPPRESS)
    parser.epilog = "Append '-- COMMAND ...' to run a command inside the session; omit it to keep running."
    command = []
    if "--" in argv:
        split = argv.index("--")
        argv, command = argv[:split], argv[split + 1:]
    args = parser.parse_args(argv)
    args.command = command
    try:
        args.width, args.height = (int(v) for v in args.size.lower().split("x"))
    except ValueError:
        parser.error("--size must be WxH")
    return args


def host_wayland():
    display = os.environ.get("WAYLAND_DISPLAY")
    if not display:
        return None
    path = Path(display)
    if not path.is_absolute():
        path = Path(os.environ.get("XDG_RUNTIME_DIR", f"/run/user/{os.getuid()}")) / display
    return path if path.exists() else None


def outer(argv, args):
    if not shutil.which("bwrap"):
        sys.exit("bubblewrap (bwrap) is required")
    host = host_wayland()
    if host is None and not args.headless:
        sys.exit("no host Wayland display found; use --headless")
    if args.headless and args.backend not in ("kwin", "enlightenment"):
        sys.exit(f"{args.backend} has no headless mode")

    review = bool(args.review) or test_budget.interactive_review_command(args.command)
    remaining = None
    if not review:
        try:
            test_budget.ensure_can_start()
        except test_budget.BudgetExhausted as error:
            print(f"testing-budget: {error}", file=sys.stderr, flush=True)
            return test_budget.BUDGET_EXIT
        remaining = test_budget.remaining_budget()
        if args.timeout:
            argv = test_budget.cap_timeout_argv(argv, remaining)
            args.timeout = min(args.timeout, remaining)

    name = args.name or f"{args.backend}-{time.strftime('%Y%m%d-%H%M%S')}-{os.getpid()}"
    run_dir = SANDBOX_ROOT / name
    if run_dir.exists():
        sys.exit(f"{run_dir} already exists")
    for sub in ("home/.config/wireplumber/wireplumber.conf.d", "home/.local/share", "home/.local/state", "home/.cache", "logs"):
        (run_dir / sub).mkdir(parents=True)
    if args.config:
        shutil.copytree(args.config, run_dir / "home/.config", symlinks=True, dirs_exist_ok=True)
    (run_dir / "home/.config/wireplumber/wireplumber.conf.d/blackswan.conf").write_text(WIREPLUMBER)

    uid = os.getuid()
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
        "--unshare-pid", "--unshare-ipc", "--unshare-uts",
        "--hostname", "blackswan",
        "--die-with-parent",
        "--new-session",
        "--chdir", str(INNER_REPO),
    ]
    if not args.network:
        # Keeps host abstract sockets, including X11, out of reach.
        cmd += ["--unshare-net"]
    # Expose graphics devices only; input, sound and cameras stay with the host.
    devices = [Path("/dev/dri"), *Path("/dev").glob("nvidia*")]
    # A virtual GPU cannot back KWin's virtual backend, so use vgem alone when it is loaded.
    vgem = [Path("/dev/dri", n.name) for n in Path("/sys/class/drm").glob("*")
            if (n / "device").resolve().name == "vgem"]
    if args.headless and vgem:
        cmd += ["--tmpfs", "/dev/dri"]
        devices = vgem
    for device in devices:
        if device.exists():
            cmd += ["--dev-bind", str(device), str(device)]
    # D-Bus clients on AppArmor systems query policy through this file.
    access = "/sys/kernel/security/apparmor/.access"
    if os.path.exists(access):
        cmd += ["--bind", access, access]
    # Restore the read-only system data under /run that graphics stacks may consult.
    for path in ("/run/udev", "/run/opengl-driver"):
        if os.path.exists(path):
            cmd += ["--ro-bind", path, path]
    if host is not None and not args.headless:
        cmd += ["--ro-bind", str(host), f"{RUNTIME}/host-wayland"]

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
        "XDG_DATA_DIRS": "/usr/local/share:/usr/share",
        "XDG_CONFIG_DIRS": "/etc/xdg",
        "XDG_RUNTIME_DIR": str(RUNTIME),
        "DBUS_SESSION_BUS_ADDRESS": f"unix:path={RUNTIME}/bus",
        "DBUS_SYSTEM_BUS_ADDRESS": f"unix:path={RUNTIME}/system-bus",
        "LANG": os.environ.get("LANG", "C.UTF-8"),
        "NO_AT_BRIDGE": "1",
        "GTK_A11Y": "none",
        "QT_ACCESSIBILITY": "0",
        "QT_FORCE_STDERR_LOGGING": "1",
        "QT_MESSAGE_PATTERN": "%{message}",
        "BLACKSWAN_REPO": str(INNER_REPO),
        "BLACKSWAN_RUN": str(INNER_RUN),
        "BLACKSWAN_BACKEND": args.backend,
    }
    if remaining is not None:
        env["BLACKSWAN_TEST_BUDGET_REMAINING"] = f"{remaining:.3f}"
    # Lets a software-rendered machine force KWin's compositing mode.
    if os.environ.get("KWIN_COMPOSE"):
        env["KWIN_COMPOSE"] = os.environ["KWIN_COMPOSE"]
    # Lets tests on software rendering exercise KWin's animations.
    if os.environ.get("KWIN_EFFECTS_FORCE_ANIMATIONS"):
        env["KWIN_EFFECTS_FORCE_ANIMATIONS"] = os.environ["KWIN_EFFECTS_FORCE_ANIMATIONS"]
    for item in args.env:
        key, sep, value = item.partition("=")
        if not sep:
            sys.exit(f"--env expects KEY=VALUE: {item}")
        env[key] = value

    cmd += [sys.executable, str(INNER_REPO / "tools/sandbox.py"), "--inner", name, *argv]
    if shutil.which("systemd-run") and Path(f"/run/user/{uid}/systemd/private").exists():
        cmd = ["systemd-run", "--user", "--scope", "--quiet", "--collect", f"--unit=blackswan-{name}",
               "env", "-i", *(f"{k}={v}" for k, v in env.items()), *cmd]
        process_env = os.environ.copy()
    else:
        process_env = env

    print(f"sandbox: {run_dir}", file=sys.stderr, flush=True)
    child = subprocess.Popen(cmd, env=process_env, start_new_session=True)

    def request_stop(*_):
        (run_dir / "stop").touch()

    for sig in (signal.SIGINT, signal.SIGTERM):
        signal.signal(sig, request_stop)

    def stop_if_requested():
        stop = run_dir / "stop"
        if stop.exists() and time.time() - stop.stat().st_mtime > 10:
            child.kill()
            return child.wait()
        return None

    if review:
        while True:
            try:
                return child.wait(timeout=0.5)
            except subprocess.TimeoutExpired:
                code = stop_if_requested()
                if code is not None:
                    return code
    return test_budget.wait_owned(child, args.command, timeout=args.timeout, on_tick=stop_if_requested)


class Session:
    def __init__(self, args):
        self.args = args
        self.env = dict(os.environ)
        self.processes = []

    def spawn(self, name, cmd, env=None):
        log = open(INNER_RUN / "logs" / f"{name}.log", "wb")
        proc = subprocess.Popen(cmd, env=env or self.env, stdin=subprocess.DEVNULL, stdout=log,
                                stderr=subprocess.STDOUT, start_new_session=True)
        log.close()
        self.processes.append((name, proc))
        return proc

    def pipewire_ready(self):
        dumped = subprocess.run(["pw-dump"], env=self.env, capture_output=True, text=True, timeout=2)
        return dumped.returncode == 0 and dumped.stdout.strip() not in ("", "[]")

    def wait_for(self, predicate, what, owner=None, timeout=20.0):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            result = predicate()
            if result:
                return result
            if owner is not None and owner.poll() is not None:
                raise RuntimeError(f"exited with {owner.returncode} while waiting for {what}")
            time.sleep(0.1)
        raise RuntimeError(f"timed out waiting for {what}")

    def start_services(self):
        services = "<standard_session_servicedirs/>" if self.args.dbus_activation else ""
        config = RUNTIME / "bus.conf"
        config.write_text(BUS_CONFIG.format(socket=RUNTIME / "bus", services=services))
        bus = self.spawn("dbus", ["dbus-daemon", "--nofork", "--nopidfile", f"--config-file={config}"])
        self.wait_for((RUNTIME / "bus").exists, "D-Bus", bus)
        system = RUNTIME / "system-bus.conf"
        system.write_text(BUS_CONFIG.format(socket=RUNTIME / "system-bus", services=""))
        system_bus = self.spawn("system-dbus", ["dbus-daemon", "--nofork", "--nopidfile", f"--config-file={system}"])
        self.wait_for((RUNTIME / "system-bus").exists, "dummy system bus", system_bus)
        pipewire = self.spawn("pipewire", ["pipewire"])
        self.wait_for((RUNTIME / "pipewire-0").exists, "PipeWire", pipewire)
        self.spawn("pipewire-pulse", ["pipewire-pulse"])
        wireplumber = self.spawn("wireplumber", ["wireplumber", "--profile", "blackswan"])
        self.wait_for(self.pipewire_ready, "PipeWire clients", wireplumber)

    def wayland_sockets(self):
        return [p.name for p in sorted(RUNTIME.glob("wayland-*")) if p.is_socket()]

    def start_compositor(self):
        a = self.args
        host = f"{RUNTIME}/host-wayland"
        backend = a.backend
        comp_env = dict(self.env)
        client = self.env
        if backend == "kwin":
            cmd = ["kwin_wayland", "--xwayland", "--socket", "wayland-0", "--width", str(a.width),
                   "--height", str(a.height), "--output-count", str(a.outputs), "--no-lockscreen",
                   "--no-kactivities", "--no-global-shortcuts"]
            cmd += ["--virtual"] if a.headless else ["--wayland-display", host]
            info = RUNTIME / "session.env"
            cmd += [str(HERE / "lib/report-session.sh")]
            self.env["XDG_CURRENT_DESKTOP"] = comp_env["XDG_CURRENT_DESKTOP"] = "BlackSwan:KDE"
            # KWin 6.6 looks up desktop entries through the application menu.
            self.env["XDG_MENU_PREFIX"] = comp_env["XDG_MENU_PREFIX"] = "plasma-"
            proc = self.spawn("compositor", cmd, comp_env)
            self.wait_for(info.exists, "KWin", proc)
            for line in info.read_text().splitlines():
                key, _, value = line.partition("=")
                if value:
                    client[key] = value
            client["XDG_SESSION_TYPE"] = "wayland"
            return proc

        if backend == "enlightenment":
            comp_env.update(E_WL_FORCE="buffer" if a.headless else "wl", E_COMP_SIZE=f"{a.width}x{a.height}",
                            E_CONF_PROFILE=comp_env.get("E_CONF_PROFILE", "standard"), E_NO_WATCHDOG="1")
            if not a.headless:
                comp_env["WAYLAND_DISPLAY"] = host
            proc = self.spawn("compositor", ["enlightenment_start", "-profile", comp_env["E_CONF_PROFILE"]], comp_env)
            socket = self.wait_for(lambda: (self.wayland_sockets() or [None])[0], "Enlightenment", proc)
            client["WAYLAND_DISPLAY"] = socket
            client["XDG_SESSION_TYPE"] = "wayland"
            client["XDG_CURRENT_DESKTOP"] = "Enlightenment"
            self.find_x11()
            client.pop("E_COMP_ENGINE", None)
            return proc

        if backend == "enlightenment-x11":
            server_env = dict(self.env, WAYLAND_DISPLAY=host)
            x = self.spawn("xwayland", ["Xwayland", ":99", "-decorate", "-geometry", f"{a.width}x{a.height}",
                                        "-nolisten", "tcp"], server_env)
            self.wait_for(Path("/tmp/.X11-unix/X99").exists, "Xwayland", x)
            client.update(DISPLAY=":99", XDG_SESSION_TYPE="x11", XDG_CURRENT_DESKTOP="Enlightenment",
                          QT_QPA_PLATFORM="xcb", GDK_BACKEND="x11")
            comp_env = dict(client, E_CONF_PROFILE=self.env.get("E_CONF_PROFILE", "standard"), E_NO_WATCHDOG="1")
            proc = self.spawn("compositor", ["enlightenment_start", "-profile", comp_env["E_CONF_PROFILE"]], comp_env)
            self.wait_for(lambda: b"0x" in subprocess.run(["xprop", "-root", "_NET_SUPPORTING_WM_CHECK"],
                          env=client, capture_output=True).stdout, "Enlightenment X11", proc)
            return proc

        comp_env["WAYLAND_DISPLAY"] = host
        if backend == "hyprland":
            cmd = ["Hyprland"]
            client["XDG_CURRENT_DESKTOP"] = "Hyprland"
        else:
            cmd = ["niri"]
            client["XDG_CURRENT_DESKTOP"] = "niri"
        proc = self.spawn("compositor", cmd, comp_env)
        socket = self.wait_for(lambda: (self.wayland_sockets() or [None])[0], backend, proc)
        client["WAYLAND_DISPLAY"] = socket
        client["XDG_SESSION_TYPE"] = "wayland"
        self.find_x11()
        return proc

    def find_x11(self):
        deadline = time.monotonic() + 3
        while time.monotonic() < deadline:
            sockets = sorted(Path("/tmp/.X11-unix").glob("X*"))
            if sockets:
                self.env["DISPLAY"] = ":" + sockets[0].name[1:]
                return
            time.sleep(0.1)

    def stop(self):
        for _, proc in reversed(self.processes):
            try:
                os.killpg(proc.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
        deadline = time.monotonic() + 5
        for _, proc in self.processes:
            try:
                proc.wait(max(0.0, deadline - time.monotonic()))
            except subprocess.TimeoutExpired:
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                proc.wait()


def inner(args):
    session = Session(args)
    stop = {"flag": False}
    for sig in (signal.SIGINT, signal.SIGTERM):
        signal.signal(sig, lambda *_: stop.update(flag=True))
    try:
        session.start_services()
        if args.setup:
            setup = subprocess.run(["sh", str(INNER_REPO / args.setup)], env=session.env)
            if setup.returncode:
                raise RuntimeError(f"setup {args.setup} exited with {setup.returncode}")
        compositor = session.start_compositor()
        started = time.monotonic()
        (INNER_RUN / "environment.json").write_text(json.dumps(session.env, indent=2))
        command = None
        if args.command:
            command = subprocess.Popen(args.command, env=session.env, start_new_session=True)
            session.processes.append(("command", command))
        while not stop["flag"] and not (INNER_RUN / "stop").exists():
            if command is not None and command.poll() is not None:
                return command.returncode
            if compositor.poll() is not None:
                print(f"compositor exited with {compositor.returncode}", file=sys.stderr)
                return 1 if command is not None else compositor.returncode
            if args.timeout and time.monotonic() - started > args.timeout:
                print("session timeout", file=sys.stderr)
                return 124
            time.sleep(0.1)
        return 0
    except (RuntimeError, OSError) as error:
        print(f"sandbox failed: {error}", file=sys.stderr)
        for log in sorted((INNER_RUN / "logs").glob("*.log")):
            tail = log.read_text(errors="replace").splitlines()[-15:]
            print(f"--- {log.name}", *tail, sep="\n", file=sys.stderr)
        return 1
    finally:
        session.stop()


def main():
    argv = sys.argv[1:]
    args = parse_args(argv)
    return inner(args) if args.inner else outer(argv, args)


if __name__ == "__main__":
    sys.exit(main())
