"""Named compositor actions for desktop tests.

Tests describe what should happen to a window here. Only this module knows
how the running compositor does it.
"""

import json
import os
import subprocess

from m3_hosts import kwin_script
from scenario import kwin, kwin_property


def _on(wid, body):
    kwin_script(f'for (const w of workspace.windowList()) if (String(w.internalId) === "{wid}") {{ {body} }}')


def place(wid, x, y, width, height):
    _on(wid, f"w.setMaximize(false, false); w.frameGeometry = {{x: {x}, y: {y}, width: {width}, height: {height}}};")


def maximize(wid, on=True):
    v = "true" if on else "false"
    _on(wid, f"w.setMaximize({v}, {v});")


def fullscreen(wid, on=True):
    _on(wid, "w.fullScreen = true; workspace.activeWindow = w;" if on else "w.fullScreen = false;")


def show(wid):
    _on(wid, "w.minimized = false;")


def activate(wid):
    _on(wid, "w.minimized = false; workspace.activeWindow = w;")


def minimize(wid):
    _on(wid, "w.minimized = true;")


def add_workspace(name="Second"):
    kwin_script(f"workspace.createDesktop(workspace.desktops.length, {json.dumps(name)});")


def move_to_workspace(wid, number):
    _on(wid, f"w.desktops = [workspace.desktops[{number}]];")


def switch_workspace(number):
    kwin_script(f"workspace.currentDesktop = workspace.desktops[{number}];")


def window(wid):
    """The compositor's own view of a window."""
    listing = json.loads(kwin("/BlackSwanMonitor", "org.blackswan.Monitor", "windows")[0])
    return next((w for w in listing["windows"] if w["id"] == wid), None)


def geometry(wid):
    w = window(wid)
    return w["geometry"] if w else None


def effects(active=False):
    return kwin_property("/Effects", "org.kde.kwin.Effects", "activeEffects" if active else "loadedEffects")


def effect(method, name):
    reply = kwin("/Effects", "org.kde.kwin.Effects", method, "s", name)
    return reply[0] if reply else None


def set_scale(scale):
    """Change the scale of the first output."""
    env = dict(os.environ, QT_QPA_PLATFORM="wayland")
    env.pop("QT_PLUGIN_PATH", None)
    listing = json.loads(subprocess.run(["kscreen-doctor", "-j"], env=env, capture_output=True, text=True,
                                        timeout=20, check=True).stdout)
    output = listing["outputs"][0]["name"]
    subprocess.run(["kscreen-doctor", f"output.{output}.scale.{scale}"], env=env, capture_output=True, text=True,
                   timeout=20, check=True)


def set_animation_factor(value):
    subprocess.check_call(["kwriteconfig6", "--notify", "--file", "kdeglobals", "--group", "KDE",
                           "--key", "AnimationDurationFactor", str(value)])
