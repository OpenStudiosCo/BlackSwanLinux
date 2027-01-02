#!/usr/bin/env python3
"""Verify the M3.4.2 desktop.

  m342.py run [--demo] [--debug]   interactive session, as m33.py run
  m342.py scripts                  KWin geometry script lifecycle
  m342.py animations               behaviour with and without animations
  m342.py display                  layout at this size, several scales and large fonts
  m342.py survey                   display checks across representative resolutions
  m342.py boundaries               platform boundary and provisioning checks
  m342.py regression               Extended: every regression suite, as m341.py regression
"""

import argparse
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tests/desktop"))
import m341  # noqa: E402
import compositor  # noqa: E402
from m33 import same, wait_for  # noqa: E402
from m3_hosts import REPO, RUN, load_kwin_script, scripting  # noqa: E402

m33, m32 = m341.m33, m341.m32
HERE = "tests/desktop"
GEOMETRY = "blackswan-geometry"
EFFECT = m33.EFFECT
SURVEY = ("800x600", "1024x600", "1024x768", "1280x720", "1366x768", "1920x1080", "2560x1440", "720x1280")
SCALES = (1.25, 1.5, 2)
LARGE_FONTS = (40, 48, 64, 72)
# Smallest logical output on which the desktop is expected to work fully.
MINIMUM = (1024, 600)


def restart(s):
    s.host.stop()
    start(s)


def start(s, timeout=10):
    s.host.start()
    s.control.wait_ready(20)
    s.control("pointer", 0)
    return bool(wait_for(lambda: s.settings()["connected"], timeout))


def loaded(name=GEOMETRY):
    return scripting("isScriptLoaded", "s", name)


def unload(name=GEOMETRY):
    scripting("unloadScript", "s", name)
    wait_for(lambda: not loaded(name), 3, 0.02)


def other_script(name):
    path = RUN / f"{name}.js"
    path.write_text("var idle = true;\n")
    return path


def probe(s, i=0):
    W, H = s.size
    rect = (40, 30, min(900, W - 80), min(520, H - 136 - 50))
    p, wid = s.probe(i, "--static")
    s.until(wid, m32.live, 10)
    compositor.place(wid, *rect)
    wait_for(lambda: same(compositor.geometry(wid), rect), 3)
    wait_for(lambda: s.pres(wid).get("known"), 5)
    time.sleep(0.3)
    return p, wid, rect


def reflow_cycle(s, wid, rect):
    """Reflow a window and restore it. Returns (reflowed, restored, report)."""
    c = s.control
    c("choice", wid, "default")
    c("choice", wid, "reflow")
    c("minimize", wid)
    p = s.settle(wid, lambda q: q["reflowed"] or q["fallback"], 8)
    g = compositor.geometry(wid)
    reflowed = bool(p.get("reflowed") and g and g[2] < rect[2])
    c("restore", wid)
    wait_for(lambda: not s.win(wid)["minimized"], 6)
    s.settle(wid)
    restored = bool(wait_for(lambda: same(compositor.geometry(wid), rect), 3))
    c("choice", wid, "default")
    return reflowed, restored, p


def scripts(s, args):
    s.check("geometry_script_loaded", loaded() and s.settings()["connected"])
    _, wid, rect = probe(s)
    if args.stage:
        ok, back, p = reflow_cycle(s, wid, rect)
        s.check(f"session_{args.stage}_connects", s.settings()["connected"] and ok and back, reason=p.get("reason"))
        return

    # Leave a gap in KWin's script numbering before the shell starts.
    s.host.stop()
    unload()
    for name in ("m342-a", "m342-b"):
        load_kwin_script(other_script(name), name)
    time.sleep(0.3)
    unload("m342-a")
    connected = start(s)
    s.check("starts_after_other_script_unloaded", connected and loaded() and loaded("m342-b"))
    wait_for(lambda: s.pres(wid).get("known"), 5)
    ok, back, p = reflow_cycle(s, wid, rect)
    s.check("reflow_after_other_script_unloaded", ok and back, reason=p.get("reason"))

    # A script that is loaded but was never started.
    s.host.stop()
    unload()
    scripting("loadScript", "ss", str(REPO / "src/platform/kwin/geometry.js"), GEOMETRY)
    s.check("starts_unstarted_script", start(s))

    # Unloaded while the shell runs.
    wait_for(lambda: s.pres(wid).get("known"), 5)
    unload()
    lost = wait_for(lambda: not s.settings()["connected"] or loaded(), 8, 0.05)
    back_again = wait_for(lambda: loaded() and s.settings()["connected"] and s.pres(wid).get("known"), 12)
    s.check("reloads_unloaded_script", lost and back_again)
    ok, back, p = reflow_cycle(s, wid, rect)
    s.check("reflow_after_reload", ok and back, reason=p.get("reason"))

    # Unloaded while a window is reflowed.
    s.control("choice", wid, "reflow")
    s.control("minimize", wid)
    s.settle(wid, lambda q: q["reflowed"], 8)
    unload()
    wait_for(lambda: loaded() and s.settings()["connected"], 12)
    time.sleep(1)
    s.control("choice", wid, "scale")
    s.control("restore", wid)
    shown = wait_for(lambda: not s.win(wid)["minimized"], 8)
    p = s.settle(wid)
    s.check("usable_after_reload_while_reflowed", shown and not p["busy"], reason=p.get("reason"))
    s.control("choice", wid, "default")
    compositor.place(wid, *rect)
    wait_for(lambda: same(compositor.geometry(wid), rect), 3)

    # Repeated shell restarts keep one script.
    results = []
    for i in range(4):
        if i % 2:
            s.host.crash()
        else:
            s.host.stop()
        kept = loaded()
        results.append(kept and start(s))
    s.check("repeated_restarts_reconnect", all(results), results=results)
    wait_for(lambda: s.pres(wid).get("known"), 5)
    ok, back, p = reflow_cycle(s, wid, rect)
    s.check("reflow_after_repeated_restarts", ok and back, reason=p.get("reason"))

    # Test scripts finish and leave nothing behind.
    for _ in range(5):
        compositor.maximize(wid)
        compositor.maximize(wid, False)
    compositor.place(wid, *rect)
    s.check("test_scripts_complete", wait_for(lambda: same(compositor.geometry(wid), rect), 3)
            and not list(RUN.glob("kwin-test-*.js")))

    # A declarative script after the same numbering gap.
    qml = RUN / "m342-declarative.qml"
    qml.write_text("import QtQml\nQtObject {}\n")
    load_kwin_script(other_script("m342-c"), "m342-c")
    load_kwin_script(other_script("m342-d"), "m342-d")
    unload("m342-c")
    load_kwin_script(qml, "m342-declarative", declarative=True)
    time.sleep(0.5)
    s.check("declarative_script_loads", loaded("m342-declarative"))
    for name in ("m342-b", "m342-d", "m342-declarative"):
        unload(name)
    s.check("geometry_survives_other_unloads", loaded() and s.settings()["connected"])

    s.host.stop()
    s.check("script_outlives_shell", loaded())


def transitions(s, wid, rect, label, animated):
    c = s.control
    st = s.settings()
    s.check(f"{label}_effect_state", st["effect"] == animated and (st["flight"] > 0) == animated
            and (EFFECT in compositor.effects()) == animated, flight=st["flight"])
    if animated:
        # Long enough to observe on software rendering.
        s.settings("duration", 1000)
        wait_for(lambda: s.pres(wid).get("publishes"), 5)
        time.sleep(0.3)
    c("minimize", wid)
    flying = s.pres(wid)["in_flight"]
    p = s.settle(wid)
    w = s.win(wid)
    s.check(f"{label}_minimizes", w["minimized"] and not p["in_flight"] and flying == animated
            and compositor.window(wid)["minimized"], flying=flying)
    if animated:
        s.settings("duration", 280)
    c("restore", wid)
    p = s.settle(wid)
    s.check(f"{label}_restores", wait_for(lambda: not s.win(wid)["minimized"], 4) and not p["in_flight"]
            and same(compositor.geometry(wid), rect))
    ok, back, p = reflow_cycle(s, wid, rect)
    s.check(f"{label}_reflows", ok and back, reason=p.get("reason"))
    for choice in ("scale", "reflow"):
        c("choice", wid, choice)
        for _ in range(4):
            c("minimize", wid)
            time.sleep(0.05)
            c("restore", wid)
            time.sleep(0.05)
        wait_for(lambda: not s.win(wid)["minimized"], 6)
        p = s.settle(wid)
        s.check(f"{label}_rapid_{choice}", not s.win(wid)["minimized"] and not p["busy"] and not p["in_flight"]
                and wait_for(lambda: same(compositor.geometry(wid), rect), 3))
    c("choice", wid, "default")
    m = m341.open_menu(s, wid)
    m341.close_menu(s, wid)
    s.check(f"{label}_menu", m["open"] and wait_for(lambda: c("layout")["taskbar"][1] == 136, 3))
    c("activate", wid)
    wait_for(lambda: s.win(wid)["active"], 3)
    time.sleep(0.3)
    look = s.win(wid)["look"]
    accent = m341.theme(s)["colors"]["accent"]
    s.check(f"{label}_taskbar_state", look.get("accent") and look.get("border") == accent and look["color"] != accent)


def animations(s, args):
    supported = compositor.effect("isEffectSupported", EFFECT)
    _, wid, rect = probe(s)
    if args.stage == "disabled":
        s.check("compositor_animations_disabled", not supported)
        transitions(s, wid, rect, "compositor_off", False)
        return
    if supported:
        wait_for(lambda: s.settings()["effect"], 5)
        transitions(s, wid, rect, "enabled", True)

        # The effect is unloaded from outside.
        wait_for(lambda: s.pres(wid).get("publishes"), 5)
        compositor.effect("unloadEffect", EFFECT)
        s.control("minimize", wid)
        noticed = wait_for(lambda: not s.settings()["effect"], 3)
        p = s.settle(wid)
        s.check("unloaded_effect_noticed", noticed and not p["in_flight"] and s.win(wid)["minimized"])
        s.control("restore", wid)
        s.settle(wid)
        s.check("immediate_after_effect_unloaded", not s.win(wid)["minimized"] and s.settings()["flight"] == 0)
        s.settings("animations", 0)
        s.settings("animations", 1)
        s.check("effect_reloaded", wait_for(lambda: s.settings()["effect"], 4))
    else:
        transitions(s, wid, rect, "unsupported", False)

    ok = m341.kcm("animations", 0)
    reached = wait_for(lambda: s.settings()["factor"] == 0, 5)
    wait_for(lambda: not s.settings()["effect"], 3)
    s.check("settings_disable_animations", ok and reached and not s.settings()["effect"])
    transitions(s, wid, rect, "system_off", False)
    ok = m341.kcm("animations", 1)
    reached = wait_for(lambda: s.settings()["factor"] == 1, 5)
    if supported:
        wait_for(lambda: s.settings()["effect"], 4)
    s.check("settings_restore_animations", ok and reached and s.settings()["effect"] == supported)

    s.host.stop()
    s.args.no_animations = True
    start(s)
    wait_for(lambda: s.pres(wid).get("known"), 5)
    transitions(s, wid, rect, "shell_off", False)
    s.args.no_animations = False


def logical(s):
    return tuple(s.control("layout")["desktop"])


def inside(inner, outer):
    x, y, w, h = inner
    return x >= -0.5 and y >= -0.5 and x + w <= outer[0] + 0.5 and y + h <= outer[1] + 0.5


def measure_layout(s, wid):
    """Open the menu and the drawer and report whether they fit."""
    c = s.control
    W, H = logical(s)
    m = m341.open_menu(s, wid)
    screen = m.get("screen") or []
    output = m.get("output") or [W, H]
    menu_fits = bool(m["open"] and inside(m["rect"], m["window"]) and m["window"][1] <= H + 0.5
                     and screen and inside(screen, output))
    reachable = all(i[1] >= m["rect"][1] - 0.5 and i[1] + i[3] <= m["rect"][1] + m["rect"][3] + 0.5
                    for i in m["items"]) or (m["scrollable"] and m["interactive"])
    m341.close_menu(s, wid)
    c("services", "open")
    time.sleep(0.3)
    st = c("services", "list")
    d = st["drawer"]
    drawer_fits = bool(d and st["height"] <= H + 0.5 and inside(d, (W, H)))
    c("services", "close")
    time.sleep(0.3)
    return {"menu": [round(v) for v in m["rect"][2:]], "menu_fits": menu_fits, "menu_reachable": bool(reachable),
            "menu_scrolls": m["scrollable"], "drawer": [round(v) for v in d[2:]], "drawer_fits": drawer_fits}


def labels(s, wid):
    """Report whether the cell's label and placeholder stay inside the cell."""
    c = s.control
    c("minimize", wid)
    s.until(wid, lambda p: p["content"] == "intermittent", 8)
    s.settle(wid)
    w = s.win(wid)
    cell = w["cell"][2:]
    label = w["look"]["label_rect"]
    c("restore", wid)
    s.settle(wid)
    c("exclude", wid)
    s.until(wid, lambda p: p["content"] == "none", 5)
    w = s.win(wid)
    placeholder = w["look"]["placeholder_rect"]
    c("exclude", wid)
    s.until(wid, m32.live, 8)
    return {"cell": cell, "label": label, "placeholder": placeholder,
            "label_inside": bool(label) and inside(label, cell),
            "placeholder_inside": bool(placeholder) and inside(placeholder, w["cell"][2:])}


def display(s, args):
    c = s.control
    W, H = s.size
    report = {"size": args.size}
    s.report = report
    layout = c("layout")
    s.check("display_layout", layout["desktop"] == [W, H] and layout["taskbar"] == [W - 24, 136])
    _, wid, rect = probe(s)
    compositor.maximize(wid)
    time.sleep(0.5)
    g = compositor.geometry(wid)
    s.check("display_maximized_above_taskbar", g[1] + g[3] <= H - 136 + 1, geometry=g)
    compositor.maximize(wid, False)
    compositor.place(wid, *rect)
    wait_for(lambda: same(compositor.geometry(wid), rect), 3)

    base = measure_layout(s, wid)
    report["default"] = base
    s.check("display_menu_and_drawer_fit", base["menu_fits"] and base["menu_reachable"] and base["drawer_fits"], **base)
    lab = labels(s, wid)
    report["labels"] = lab
    s.check("display_labels_inside_cell", lab["label_inside"] and lab["placeholder_inside"], **lab)
    if W >= MINIMUM[0] and H >= MINIMUM[1]:
        ok, back, p = reflow_cycle(s, wid, rect)
        s.check("display_reflow", ok and back, reason=p.get("reason"))

    other, wo, _ = probe(s, 1)
    compositor.fullscreen(wo)
    s.expect("display_fullscreen_suspends", wid, lambda p: p["mode"] == "suspended")
    compositor.fullscreen(wo, False)
    s.drop(other)
    s.until(wid, m32.live, 8)
    compositor.add_workspace()
    compositor.move_to_workspace(wid, 1)
    s.check("display_other_workspace_marked", wait_for(lambda: s.win(wid)["elsewhere"], 4))
    compositor.move_to_workspace(wid, 0)
    wait_for(lambda: not s.win(wid)["elsewhere"], 4)
    compositor.place(wid, *rect)
    wait_for(lambda: same(compositor.geometry(wid), rect), 3)

    # Cells that fit before the taskbar overflows.
    room = W - 24 - 72
    report["cells_before_overflow"] = int((room - 8) // 52)

    family = m341.theme(s)["font"]
    report["fonts"] = {}
    for points in LARGE_FONTS:
        applied = m341.kcm("fonts", family, points) and m341.until_theme(s, lambda t: t["font_points"] == points)
        time.sleep(0.3)
        r = measure_layout(s, wid)
        lab = labels(s, wid)
        r["label_inside"] = lab["label_inside"]
        r["placeholder_inside"] = lab["placeholder_inside"]
        report["fonts"][points] = r
        s.check(f"large_font_{points}pt_contained", applied and r["menu_fits"] and r["menu_reachable"]
                and r["drawer_fits"] and r["label_inside"] and r["placeholder_inside"], **r)
    m341.kcm("fonts", family, 10)
    m341.until_theme(s, lambda t: t["font_points"] == 10)

    report["scales"] = {}
    for scale in SCALES:
        compositor.set_scale(scale)
        want = (round(W / scale), round(H / scale))
        changed = wait_for(lambda: abs(logical(s)[0] - want[0]) <= 2 and abs(logical(s)[1] - want[1]) <= 2, 8, 0.1)
        time.sleep(1)
        lw, lh = logical(s)
        s.size = (lw, lh)
        r = {"logical": [lw, lh], "applied": bool(changed)}
        r["taskbar_fits"] = bool(wait_for(lambda: abs(c("layout")["taskbar"][0] - (lw - 24)) <= 1, 5, 0.1))
        r["taskbar"] = c("layout")["taskbar"]
        target = (20, 20, int(lw - 40), int(lh - 136 - 40))
        compositor.place(wid, *target)
        wait_for(lambda: same(compositor.geometry(wid), target), 3)
        time.sleep(0.5)
        r.update(measure_layout(s, wid))
        ok, back, p = reflow_cycle(s, wid, target)
        r.update(reflowed=ok, restored=back, reason=p.get("reason"), refresh=p.get("refresh"),
                 reported_scale=p.get("scale"))
        report["scales"][scale] = r
        s.check(f"scale_{scale}_layout", changed and r["taskbar_fits"] and r["menu_fits"] and r["drawer_fits"],
                logical=r["logical"])
        s.check(f"scale_{scale}_reported", abs((p.get("scale") or 0) - scale) < 0.01, scale=p.get("scale"))
        if lw >= 640 and lh >= 360:
            s.check(f"scale_{scale}_reflow", ok and back and p.get("refresh") == "frame", reason=p.get("reason"),
                    refresh=p.get("refresh"))
        else:
            s.check(f"scale_{scale}_restores", back and not s.win(wid)["minimized"], reason=p.get("reason"))
    compositor.set_scale(1)
    s.check("scale_restored", wait_for(lambda: tuple(logical(s)) == (W, H), 8, 0.1))
    s.size = (W, H)


def boundaries():
    """Static checks of the platform boundaries and provisioning."""
    checks = {}

    def check(name, ok, **info):
        checks[name] = {"ok": bool(ok), **info}
        print(f"{'PASS' if ok else 'FAIL'} {name} {json.dumps(info) if info else ''}", flush=True)

    shell = ROOT / "src/shell"
    leaks = []
    for path in [*sorted((shell / "qml").glob("*.qml")), shell / "PresentationShell.qml"]:
        for n, line in enumerate(path.read_text().splitlines(), 1):
            if re.search(r"adapter\.tasks|handle\.model|\bh\.model\b", line):
                leaks.append(f"{path.name}:{n}")
    check("window_handle_boundary", not leaks, leaks=leaks)
    cell = (shell / "qml/PresentationCell.qml").read_text()
    check("cell_theme_boundary", "org.kde" not in cell)
    controller = (ROOT / "src/lib/presentation/controller.cpp").read_text()
    check("controller_boundary", not re.search(r"org\.kde|kwinrc|kdeglobals|QDBus", controller))
    view = (shell / "qml/CaptureView.qml").read_text()
    check("capture_boundary", not re.search(r"usingDmaBuf|source\.streamSize|source\.ready", view))
    presentation_leaks = []
    for path in [*sorted((shell / "qml").glob("*.qml")), shell / "PresentationShell.qml"]:
        text = path.read_text()
        if re.search(r"org\.kde\.taskmanager|org\.kde\.pipewire|KService|KSycoca|systemd1|launchFile\(", text):
            presentation_leaks.append(path.name)
        if path.name == "ServicesWindow.qml" and "org.kde.kirigami" in text:
            presentation_leaks.append(path.name + ":kirigami")
        if path.name == "CaptureView.qml" and "CaptureStream" in text:
            presentation_leaks.append("CaptureView.qml:CaptureStream")
    check("presentation_capability_boundary", not presentation_leaks, leaks=presentation_leaks)
    services = (shell / "qml/ServicesWindow.qml").read_text()
    check("services_launch_by_id", "launchApplication" in services and "launchFile" not in services)
    presentation = (shell / "PresentationShell.qml").read_text()
    check("preferred_terminal_launch", "launchTerminal" in presentation and 'launchApplication("konsole")' not in presentation)
    check("preferred_file_manager_launch", 'launchPreferred("filemanager")' in presentation
          and 'launchApplication("dolphin")' not in presentation)
    check("presentation_adapter_injection", "property var adapter" in presentation and "windowAdapter" in presentation)
    catalogue_header = (ROOT / "src/lib/capabilities/applicationcatalogue.h").read_text()
    check("catalogue_hides_exec", "Exec" in catalogue_header and "launchRecord" in catalogue_header)
    launcher_source = (ROOT / "src/services/launcher.cpp").read_text()
    catalog_source = (ROOT / "src/services/catalog.cpp").read_text()
    check("launcher_hides_kde_backend", "kiolaunchbackend" not in launcher_source and "KIO/" not in launcher_source)
    check("catalog_hides_kservice", "kservicecatalogue" not in catalog_source and "KService" not in catalog_source)
    desktopfile = (ROOT / "src/services/desktopfile.cpp").read_text()
    check("desktopfile_no_launch", "startCommand" not in desktopfile and "startDetached" not in desktopfile)
    tray_leaks = []
    for path in (shell / "qml/SystemTray.qml", shell / "qml/QuickSettings.qml", shell / "qml/TaskbarConfig.qml"):
        text = path.read_text()
        if re.search(r"PipeWire|NetworkManager|UPower|kded|org\.freedesktop|StatusNotifier", text):
            tray_leaks.append(path.name)
    check("tray_presentation_boundary", not tray_leaks, leaks=tray_leaks)

    sys.path.insert(0, str(ROOT / "provisioning"))
    import requirements
    groups, manifest = requirements.load()
    wanted = [r for g in groups.values() for r in g["requires"]]
    missing = [r for r in wanted if r not in manifest["packages"]]
    unused = sorted(set(manifest["packages"]) - set(wanted))
    check("requirements_mapped", not missing and not unused and len(wanted) == len(set(wanted)),
          missing=missing, unused=unused)
    installers = sorted(str(p.relative_to(ROOT)) for p in (ROOT / "provisioning").rglob("*.yml")
                        if "ansible.builtin.apt" in p.read_text())
    check("single_package_installer", installers == ["provisioning/roles/packages/tasks/main.yml"],
          installers=installers)
    forced = [str(p.relative_to(ROOT)) for p in (ROOT / "provisioning").rglob("*")
              if p.is_file() and "KWIN_EFFECTS_FORCE_ANIMATIONS" in p.read_text(errors="ignore")]
    check("animations_not_forced", not forced, files=forced)
    site = (ROOT / "provisioning/ubuntu-26.04/site.yml").read_text()
    check("vm_settings_opt_in", re.search(r"^\s+vm_host: false$", site, re.M) is not None)
    unbounded = []
    for path in [ROOT / "tools/build.py", ROOT / "tests/desktop/m33.py", ROOT / "tests/desktop/m331.py",
                 ROOT / "tests/vm/run_tests.py"]:
        for n, line in enumerate(path.read_text().splitlines(), 1):
            if "cmake" in line and "--build" in line and re.search(r"--parallel(?:\"|,|\s|$)", line) \
                    and not re.search(r"--parallel(?:\"|,)?\s*(?:str\()?[^\n]*jobs|\"--parallel\",\s*str\(|--parallel\s+[0-9]+", line):
                unbounded.append(f"{path.relative_to(ROOT)}:{n}")
    check("build_parallelism_bounded", not unbounded, unbounded=unbounded)
    return checks


def inner(args):
    s = m33.Suite(args)
    s.report = None
    result = {"mode": args.mode, "size": args.size, "session": "headless" if args.headless else "nested"}
    try:
        s.start()
        {"scripts": scripts, "animations": animations, "display": display}[args.mode](s, args)
        log = (RUN / "logs/shell.log").read_text(errors="replace")
        errors = [line for line in log.splitlines() if re.search(r"\.qml:\d+", line)]
        s.check(f"{args.mode}{'_' + args.stage if args.stage else ''}_no_qml_warnings", not errors,
                warnings=errors[:10])
    except Exception as error:  # reported as a failed run
        import traceback
        traceback.print_exc()
        result["error"] = f"{type(error).__name__}: {error}"
    finally:
        result["checks"] = s.checks
        if s.report:
            result["report"] = s.report
        (RUN / "m342.json").write_text(json.dumps(result, indent=2) + "\n")
        s.cleanup()
    failed = [k for k, v in s.checks.items() if not v["ok"]]
    return 1 if failed or "error" in result else 0


def session(args, stage="", env=(), config=None):
    name = f"m342-{args.mode}{'-' + stage if stage else ''}-{args.size}-{time.strftime('%Y%m%d-%H%M%S')}"
    cmd = [sys.executable, str(ROOT / "tools/sandbox.py"), "kwin", "--name", name,
           "--size", args.size, "--env", "KDE_FULL_SESSION=true", "--setup", "src/platform/kwin/setup.sh",
           "--env", "QT_PLUGIN_PATH=/home/repo/build/workloads/monitor/plugins", "--timeout", "1200"]
    for item in env:
        cmd += ["--env", item]
    if config:
        cmd += ["--config", str(config)]
    if args.headless:
        cmd.append("--headless")
    inner_args = [args.mode, "--size", args.size, "--inside", "--stage", stage]
    if args.headless:
        inner_args.append("--headless")
    code = m33.m3.run_sandbox([*cmd, "--", "python3", f"/home/repo/{HERE}/m342.py", *inner_args])
    run = ROOT / ".sandbox" / name
    produced = run / "m342.json"
    data = json.loads(produced.read_text()) if produced.exists() else {"checks": {}, "error": f"exit {code}"}
    return code, data, run


def merge(first, second, keep=None):
    checks = second["checks"]
    if keep:
        checks = {k: v for k, v in checks.items() if keep(k)}
    first["checks"].update(checks)
    if "error" in second:
        first.setdefault("error", second["error"])


def run_mode(args):
    code, data, run = session(args)
    if args.mode == "scripts":
        for stage in ("second", "third"):
            more, extra, run = session(args, stage, config=run / "home/.config")
            code = code or more
            merge(data, extra, lambda k: k.startswith("session_") or k.endswith("no_qml_warnings"))
    elif args.mode == "animations":
        more, extra, _ = session(args, "disabled", env=["KWIN_EFFECTS_FORCE_ANIMATIONS=0"])
        code = code or more
        merge(data, extra)
    return code, data


def summary(data):
    failed = [k for k, v in data["checks"].items() if not v["ok"]]
    print(json.dumps({"passed": len(data["checks"]) - len(failed), "failed": failed, "error": data.get("error")}),
          flush=True)
    return 1 if failed or data.get("error") else 0


def main():
    argv = sys.argv[1:]
    if argv[:1] == ["run"]:
        os.execv(sys.executable, [sys.executable, str(ROOT / HERE / "m33.py"), *argv])
    if argv[:1] == ["regression"]:
        os.execv(sys.executable, [sys.executable, str(ROOT / HERE / "m341.py"), *argv])
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("mode", choices=["scripts", "animations", "display", "survey", "boundaries"])
    parser.add_argument("--size", default="1280x720")
    parser.add_argument("--headless", action="store_true")
    parser.add_argument("--results", type=Path)
    parser.add_argument("--no-build", action="store_true")
    parser.add_argument("--inside", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--stage", default="", help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    args.debug = args.no_animations = args.demo = False
    if not re.fullmatch(r"\d+x\d+", args.size):
        parser.error("--size must be WIDTHxHEIGHT")
    if args.inside:
        return inner(args)
    if args.mode == "boundaries":
        data = {"mode": "boundaries", "checks": boundaries()}
        if args.results:
            out = m32.result_files.reserve_or_exit(args.results, "m342-boundaries.json")
            m32.result_files.write_new(out, json.dumps(data, indent=2) + "\n")
        return summary(data)
    if not args.no_build:
        m33.build(args)
    if args.mode != "scripts" and not (ROOT / "build/custom-shell/kcm_apply").exists():
        sys.exit("kcm_apply is not built; it needs the KCMUtils development files")
    if args.mode == "survey":
        out = m32.result_files.reserve_or_exit(args.results, "m342-survey.json") if args.results else None
        args.mode, args.headless = "display", True
        survey = {"mode": "survey", "checks": {}, "reports": {}}
        for size in SURVEY:
            args.size = size
            print(f"== {size}", flush=True)
            _, data = run_mode(args)
            survey["reports"][size] = data.get("report")
            for k, v in data["checks"].items():
                survey["checks"][f"{size}:{k}"] = v
            if "error" in data:
                survey["checks"][f"{size}:run"] = {"ok": False, "error": data["error"]}
        if out:
            m32.result_files.write_new(out, json.dumps(survey, indent=2) + "\n")
        return summary(survey)
    out = m32.result_files.reserve_or_exit(args.results, f"m342-{args.mode}-{args.size}.json") if args.results else None
    code, data = run_mode(args)
    if out:
        m32.result_files.write_new(out, json.dumps(data, indent=2) + "\n")
    return summary(data) or code


if __name__ == "__main__":
    sys.exit(main())
