"""Host definitions and in-session launchers for the M3 preview experiments."""

import os
import shutil
import subprocess
import time
from pathlib import Path

REPO = Path(os.environ.get("BLACKSWAN_REPO", "/home/repo"))
RUN = Path(os.environ.get("BLACKSWAN_RUN", "/run/blackswan"))
HARNESS = "file:///home/repo/experiments/kwin/harness/TestHarness.qml"
APPLET_ID = "com.openstudiosco.blackswan.previews"

CANDIDATES = {
    "enlightenment": {"backend": "enlightenment", "setup": "experiments/enlightenment/setup.sh",
                      "label": "A. Enlightenment (Wayland)"},
    "enlightenment-x11": {"backend": "enlightenment-x11", "setup": "experiments/enlightenment/setup.sh",
                          "label": "A. Enlightenment (X11)"},
    "plasma": {"backend": "kwin", "setup": None, "label": "B. Plasma applet"},
    "shell": {"backend": "kwin", "setup": "experiments/custom-shell/setup.sh", "label": "C. Standalone Qt 6 shell"},
}


def qml_env(test):
    env = dict(os.environ)
    paths = [str(REPO / "experiments/kwin/qml")]
    if test:
        paths.append(str(REPO / "build/kwin-harness/qml"))
        env["BLACKSWAN_TEST_HARNESS"] = HARNESS
    env["QML_IMPORT_PATH"] = ":".join(paths)
    env["QML2_IMPORT_PATH"] = env["QML_IMPORT_PATH"]
    env.setdefault("QT_QPA_PLATFORM", "wayland")
    return env


def spawn(name, cmd, env):
    log = open(RUN / "logs" / f"{name}.log", "ab")
    proc = subprocess.Popen(cmd, env=env, stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
    log.close()
    return proc


def has_name(name):
    out = subprocess.run(["busctl", "--user", "call", "org.freedesktop.DBus", "/org/freedesktop/DBus",
                          "org.freedesktop.DBus", "NameHasOwner", "s", name], capture_output=True, text=True)
    return out.stdout.strip() == "b true"


def start_service(name, timeout=10):
    """Start a session D-Bus service from its installed service file."""
    if has_name(name):
        return None
    for root in ("/usr/share", "/usr/local/share"):
        for service in Path(root, "dbus-1/services").glob("*.service"):
            fields = dict(line.split("=", 1) for line in service.read_text(errors="replace").splitlines() if "=" in line)
            if fields.get("Name") == name:
                proc = spawn(name, fields["Exec"].split(), dict(os.environ))
                deadline = time.monotonic() + timeout
                while time.monotonic() < deadline and proc.poll() is None:
                    if has_name(name):
                        return proc
                    time.sleep(0.1)
                return proc
    raise RuntimeError(f"no D-Bus service file for {name}")


def kwin_script(source):
    path = RUN / f"kwin-test-{time.monotonic_ns()}.js"
    path.write_text(source)
    name = path.stem

    def call(*args):
        return subprocess.run(["busctl", "--user", "--json=short", "call", "org.kde.KWin", *args],
                              capture_output=True, text=True, timeout=10, check=True)

    import json
    sid = json.loads(call("/Scripting", "org.kde.kwin.Scripting", "loadScript", "ss", str(path), name).stdout)["data"][0]
    if sid < 0:
        raise RuntimeError(f"KWin did not load {name}")
    # KWin numbers scripts by how many are loaded, so an id can repeat one still in
    # use. start runs every loaded script that is not yet running.
    call("/Scripting", "org.kde.kwin.Scripting", "start")
    time.sleep(0.2)
    call("/Scripting", "org.kde.kwin.Scripting", "unloadScript", "s", name)
    path.unlink()


def plasma_script(path):
    script = Path(path).read_text()
    return subprocess.run(["busctl", "--user", "--timeout=20", "call", "org.kde.plasmashell", "/PlasmaShell",
                           "org.kde.PlasmaShell", "evaluateScript", "s", script], capture_output=True, text=True)


class Host:
    def __init__(self, candidate, test=False):
        self.candidate = candidate
        self.test = test
        self.proc = None

    def start(self):
        if self.candidate == "plasma":
            target = Path(os.environ["XDG_DATA_HOME"]) / "plasma/plasmoids" / APPLET_ID
            if not target.exists():
                shutil.copytree(REPO / "experiments/kwin/applet", target)
                if self.test:
                    (target / "contents/ui/Options.qml").write_text(
                        f'import QtQml\nQtObject {{ property url testHarness: "{HARNESS}" }}\n')
            start_service("org.kde.ActivityManager")
            self.proc = spawn("plasmashell", ["plasmashell", "--no-respawn"], qml_env(self.test))
            layout = REPO / "experiments/kwin/layout.js"
            deadline = time.monotonic() + 40
            while time.monotonic() < deadline:
                if self.proc.poll() is not None:
                    raise RuntimeError(f"plasmashell exited with {self.proc.returncode}; see logs/plasmashell.log")
                ready = subprocess.run(["busctl", "--user", "call", "org.kde.plasmashell", "/PlasmaShell",
                                        "org.kde.PlasmaShell", "evaluateScript", "s", "print(desktops().length)"],
                                       capture_output=True, text=True)
                if ready.returncode == 0 and any(ch in "123456789" for ch in ready.stdout):
                    time.sleep(2)
                    result = plasma_script(layout)
                    if result.returncode:
                        raise RuntimeError(result.stderr)
                    return
                time.sleep(0.5)
            raise RuntimeError("plasmashell did not become ready")
        if self.candidate == "shell":
            self.proc = spawn("shell", [str(REPO / "build/custom-shell/blackswan-shell"),
                                        str(REPO / "experiments/custom-shell/Shell.qml")], qml_env(self.test))

    def stop(self):
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(8)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait()
