#!/usr/bin/env python3
"""Run and verify the M3.4.1 desktop.

  m341.py run [--demo] [--debug]   interactive session, as m33.py run
  m341.py test                     interaction, menu layout and System Settings checks
  m341.py persist                  appearance settings across a session restart
  m341.py capture                  the M3.2 capture checks on the presentation shell
  m341.py regression               every regression suite at 1280x720 and 1920x1080
"""

import argparse
import fnmatch
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tests/desktop"))
sys.path.insert(0, str(ROOT / "tools"))
import isolated  # noqa: E402
import test_budget  # noqa: E402
import m33  # noqa: E402
import m340  # noqa: E402
from m33 import geometry, wait_for  # noqa: E402
from m340 import scheme, theme  # noqa: E402
from m3_hosts import REPO, RUN, qml_env  # noqa: E402

m32, m31 = m33.m32, m33.m31
HERE = "tests/desktop"
PROTOTYPE = "prototypes/desktop/Cygnet v0.1.html"
PROTOTYPE_SHA256 = "5b92ef9cff97f870ec4cfb6ec53dae289440915798ea9130f86b625d1d7d3d6d"
SIZES = ("1280x720", "1920x1080")
SUITES = (("m32", "test"), ("m33", "test"), ("m331", "test"), ("m340", "test"),
          ("m341", "capture"), ("m341", "test"), ("m341", "persist"),
          ("m342", "scripts"), ("m342", "animations"), ("m342", "display"),
          ("m35", "test"), ("m36", "test"), ("m36", "providers"),
          ("m37", "test"), ("m371", "test"), ("m38", "test"), ("m39", "test"),
          ("m391", "test"), ("m392", "test"), ("m394", "test"), ("m395", "test"),
          ("m396", "test"))
FONT_SIZES = (6, 8, 10, 14, 20, 26, 32)
ACCENT = (60, 140, 230)


def kcm(*args):
    """Apply a setting through the KDE System Settings module."""
    env = dict(qml_env(False), KDE_FULL_SESSION="true")
    env.pop("QT_PLUGIN_PATH", None)
    r = subprocess.run([str(REPO / "build/custom-shell/kcm_apply"), *map(str, args)], env=env,
                       capture_output=True, text=True, timeout=60)
    if r.returncode:
        print(r.stderr[-1500:], flush=True)
    return r.returncode == 0


def until_theme(s, predicate, timeout=8):
    return wait_for(lambda: (lambda t: t if predicate(t) else None)(theme(s)), timeout, 0.1)


def click(s, rect, button="left"):
    x, y, w, h = rect
    s.control("click", f"{x + w / 2},{y + h / 2}", button)
    time.sleep(0.3)


def menu(s, wid):
    return s.control("menu", wid)["layout"]


def open_menu(s, wid):
    click(s, s.win(wid)["cell"], "right")
    wait_for(lambda: menu(s, wid)["open"], 3)
    time.sleep(0.5)
    return menu(s, wid)


def close_menu(s, wid):
    s.control("menu", wid, "close")
    wait_for(lambda: not menu(s, wid)["open"], 3)
    time.sleep(0.3)


def family_other_than(current, choices):
    for f in choices:
        if f != current and subprocess.run(["fc-list", f, "family"], capture_output=True, text=True).stdout.strip():
            return f
    return current


def other_icons(current):
    found = m340.icon_dirs()
    return next(i for i in ("oxygen", "breeze-dark", "breeze") if i != current and i in found)


def interaction(s):
    c = s.control
    W, H = s.size
    digest = hashlib.sha256((REPO / PROTOTYPE).read_bytes()).hexdigest()
    s.check("prototype_preserved", digest == PROTOTYPE_SHA256)

    colors = theme(s)["colors"]
    layout = c("layout")
    s.check("desktop_fills_output", layout["desktop"] == [W, H]
            and (layout["desktop_color"] == colors["desktop"] or bool(layout.get("wallpaper"))),
            desktop=layout["desktop"], wallpaper=layout.get("wallpaper"))
    cx, cy, cw, ch = layout["chrome"]
    s.check("taskbar_centred_at_bottom", layout["taskbar"] == [W - 24, 136] and abs(cx + cw / 2 - (W - 24) / 2) <= 1
            and cy + ch == 130 and layout["chrome_color"] == colors["surface"] and not layout["controls"],
            chrome=layout["chrome"])

    # Services with pointer and keyboard.
    state = c("services", "list")
    s.check("taskbar_closed_height", state["height"] == 136, height=state["height"])
    click(s, state["button"])
    state = wait_for(lambda: c("services", "list") if c("services", "list").get("open") else None, 4) or c("services", "list")
    manager = wait_for(lambda: (lambda m: m if m.get("open") and m.get("searchFocused") else None)(c("manager")), 3) or c("manager")
    s.check("services_click_opens", state["open"] and manager.get("open") and manager.get("view") == "Overview"
            and manager.get("searchFocused") and state["rows"], manager=manager)
    c("key", "escape")
    s.check("services_escape_closes", wait_for(lambda: not c("services", "list")["open"], 3))
    time.sleep(0.3)
    click(s, c("services", "list")["button"])
    wait_for(lambda: c("services", "list").get("open"), 4)
    click(s, [24, 24, 8, 8])
    s.check("services_window_stays_open", c("services", "list").get("open") is True)
    time.sleep(0.3)
    click(s, c("services", "list")["button"])
    s.check("services_click_toggles_closed", wait_for(lambda: not c("services", "list")["open"], 3))
    time.sleep(0.3)
    click(s, c("services", "list")["button"])
    wait_for(lambda: c("manager").get("open"), 4)
    c("manager", "view", "Programs")
    rows = c("services", "list")["rows"]
    row = next((r for r in rows if r["id"] == "konsole"), rows[0])
    launched_cmd = c("services", "launch", row["id"])
    launched = wait_for(lambda: c.windows(), 10)
    s.check("services_row_click_launches", launched_cmd.get("ok") and launched and not c("services", "list")["open"],
            app=row["id"])
    for w in launched or []:
        c("close", w["id"])
    wait_for(lambda: not c.windows(), 8)

    # Taskbar cells with pointer input.
    rect = (80, 40, min(900, W - 160), min(480, H - 200))
    a, wa = s.window_probe(0, rect, "--static")
    b, wb = s.window_probe(1, (rect[0] + 40, rect[1] + 20, rect[2], rect[3]), "--static")
    c("activate", wa)
    wait_for(lambda: s.win(wa)["active"], 3)
    look_a, look_b = s.win(wa)["look"], s.win(wb)["look"]
    s.check("active_cell_highlighted", look_a.get("active") and look_a.get("accent")
            and look_a["border"] == colors["accent"] and look_a["color"] != colors["accent"]
            and look_b["color"] == colors["raised"] and not look_b.get("accent")
            and look_a["icon"] and not look_a["label"] and not look_a["placeholder"] and not look_a["badge"],
            active=look_a, inactive=look_b)
    grown = c("layout")["chrome"]
    cells = [s.win(w)["cell"] for w in (wa, wb)]
    s.check("taskbar_grows_with_cells", grown[2] > cw and all(grown[0] <= x and x + w <= grown[0] + grown[2]
                                                              for x, _, w, _ in cells)
            and all(abs((w - 8) / (h - 8) - rect[2] / rect[3]) < 0.1 for _, _, w, h in cells), chrome=grown,
            cells=cells)
    click(s, s.win(wb)["cell"])
    s.check("cell_click_activates", wait_for(lambda: s.win(wb)["active"], 3))
    click(s, s.win(wb)["cell"])
    s.check("active_cell_click_minimizes", wait_for(lambda: s.win(wb)["minimized"], 3))
    s.settle(wb)
    s.check("minimized_cell_marked", wait_for(lambda: s.win(wb)["look"]["color"] == colors["sunken"], 3))
    s.check("periodic_preview_labelled", wait_for(lambda: s.win(wb)["look"]["label"] == "periodic", 8),
            look=s.win(wb)["look"])
    click(s, s.win(wb)["cell"])
    s.check("minimized_cell_click_restores", wait_for(lambda: not s.win(wb)["minimized"] and s.win(wb)["active"], 4))
    s.settle(wb)

    m = open_menu(s, wa)
    s.check("cell_right_click_opens_menu", m["open"])
    reflow = next(rect for item, rect in zip(c("menu", wa)["items"], m["items"]) if item["text"] == "Reflow")
    click(s, reflow)
    items = c("menu", wa)["items"]
    s.check("menu_click_selects_choice", [i["checked"] for i in items if i["text"] in ("Default", "Scale", "Reflow")]
            == [False, False, True] and wait_for(lambda: not menu(s, wa)["open"], 3), items=items)
    c("choice", wa, "default")
    time.sleep(0.3)
    m = open_menu(s, wa)
    click(s, [m["rect"][0] - 60, m["rect"][1] + 10, 8, 8])
    s.check("menu_outside_click_closes", wait_for(lambda: not menu(s, wa)["open"], 3))
    time.sleep(0.3)
    open_menu(s, wa)
    c("key", "escape")
    s.check("menu_escape_closes", wait_for(lambda: not menu(s, wa)["open"], 3))
    s.check("taskbar_returns_after_menu", wait_for(lambda: c("services", "list")["height"] == 136, 3))

    # Workspaces.
    s.check("current_workspace_unmarked", not s.win(wa)["elsewhere"])
    m31.kwin_script("workspace.createDesktop(1, 'Second');")
    time.sleep(0.8)
    m32.on_window(wa, "w.desktops = [workspace.desktops[1]]; workspace.currentDesktop = workspace.desktops[0];")
    s.check("other_workspace_marked", wait_for(lambda: s.win(wa)["elsewhere"], 4),
            workspace=s.win(wa)["workspace"])
    policy = c("policy", "scheduled")["policy"]
    c("configure", "holdFor", 0)
    c("configure", "recentFor", 0)
    s.expect("other_workspace_is_intermittent", wa, lambda p: p["mode"] == "intermittent"
             and p["reason"] == "other workspace", 6)
    click(s, s.win(wa)["cell"])
    s.check("other_workspace_click_switches", wait_for(lambda: c("list")["workspace"] == 1 and s.win(wa)["active"], 4),
            workspace=c("list")["workspace"])
    s.check("workspace_mark_cleared", wait_for(lambda: not s.win(wa)["elsewhere"], 4))
    m32.on_window(wa, "w.desktops = [workspace.desktops[0]]; workspace.currentDesktop = workspace.desktops[0];")
    wait_for(lambda: c("list")["workspace"] == 0, 4)
    c("configure", "holdFor", policy["hold_for_ms"])
    c("configure", "recentFor", policy["recent_for_ms"])
    s.until(wa, m32.live, 5)

    # Maximized windows stop at the taskbar.
    m32.on_window(wa, "w.setMaximize(true, true);")
    wait_for(lambda: s.win(wa)["maximized"], 3)
    time.sleep(0.8)
    g = geometry(wa)
    s.check("maximized_respects_taskbar", g[1] + g[3] <= H - 136 and g[2] == W, geometry=g)
    m32.on_window(wa, "w.setMaximize(false, false);")
    time.sleep(0.5)

    c("exclude", wb)
    s.check("excluded_cell_placeholder", wait_for(lambda: s.win(wb)["look"]["placeholder"] == "hidden", 4))
    c("exclude", wb)
    s.until(wb, m32.live, 5)
    s.policy("cached")
    s.check("cached_preview_dimmed", wait_for(lambda: s.win(wb)["look"]["label"] == "cached"
                                              and s.win(wb)["look"]["opacity"] < 1, 5), look=s.win(wb)["look"])
    s.policy("suspended")
    s.check("suspended_cell_placeholder", wait_for(lambda: s.win(wb)["look"]["placeholder"] == "off", 4))
    s.policy("scheduled")
    s.until(wa, m32.live, 5)
    s.until(wb, m32.live, 5)

    click(s, s.win(wb)["cell"], "middle")
    s.check("cell_middle_click_closes", wait_for(lambda: s.win(wb) is None, 5))
    s.drop(b)
    return a, wa


def menu_layout(s, wid):
    c = s.control
    W, H = s.size
    family = theme(s)["font"]
    results = {}
    for points in FONT_SIZES:
        c("theme", "font", f"{family}:{points}")
        applied = until_theme(s, lambda t: t["font_points"] == points)
        m = open_menu(s, wid)
        x, y, w, h = m["rect"]
        ww, wh = m["window"]
        inside = x >= 0 and y >= 0 and x + w <= ww + 0.5 and y + h <= wh + 0.5 and wh <= H
        screen = m.get("screen") or []
        output = m.get("output") or [W, H]
        on_output = bool(screen) and screen[0] >= -0.5 and screen[1] >= -0.5 \
            and screen[0] + screen[2] <= output[0] + 0.5 and screen[1] + screen[3] <= output[1] + 0.5
        cell_top = s.win(wid)["cell"][1]
        above = y + h <= cell_top + 0.5
        reachable = all(i[1] >= y - 0.5 and i[1] + i[3] <= y + h + 0.5 for i in m["items"]) or (
            m["scrollable"] and m["interactive"] and m["clipped"])
        results[points] = {"height": round(h), "window": wh, "scrollable": m["scrollable"], "screen": screen}
        s.check(f"menu_fits_at_{points}pt", applied and m["open"] and inside and above and reachable and on_output,
                rect=m["rect"], window=m["window"], screen=screen, scrollable=m["scrollable"])
        close_menu(s, wid)
        state = c("services", "open")
        time.sleep(0.2)
        state = c("services", "list")
        d = state["drawer"]
        s.check(f"services_fit_at_{points}pt", state["height"] <= H and d and d[1] >= 0
                and d[0] >= 0 and d[0] + d[2] <= W + 0.5 and d[1] + d[3] <= H + 0.5,
                drawer=d, height=state["height"])
        c("services", "close")
        time.sleep(0.2)
    s.checks["menu_sizes"] = {"ok": True, "sizes": results}

    # Keyboard navigation reaches the last entry at the largest size.
    m = open_menu(s, wid)
    last_index = len(menu(s, wid)["items"]) - 1
    for _ in range(last_index + 8):
        m = menu(s, wid)
        last = m["items"][last_index]
        if m["current"] == last_index and last[1] + last[3] <= m["rect"][1] + m["rect"][3] + 1:
            break
        c("key", "down")
        time.sleep(0.2)
    m = menu(s, wid)
    last = m["items"][last_index]
    s.check("menu_keyboard_reaches_last_entry", m["current"] == last_index and last[1] + last[3] <= m["rect"][1] + m["rect"][3] + 1,
            current=m["current"], offset=m["offset"])
    c("key", "return")
    s.check("menu_keyboard_selects", wait_for(lambda: c("menu", wid)["items"][-1]["checked"], 3))
    c("choice", wid, "default")
    close_menu(s, wid)

    # On a short output the menu scrolls inside the space it is given.
    c("menu", wid, "limit:120")
    m = open_menu(s, wid)
    s.check("menu_scrolls_when_constrained", m["scrollable"] and m["interactive"] and m["clipped"]
            and m["rect"][3] == 120 and m["content"] > 120, layout={k: m[k] for k in ("rect", "content", "interactive")})
    last_index = len(menu(s, wid)["items"]) - 1
    for _ in range(last_index + 12):
        m = menu(s, wid)
        last = m["items"][last_index]
        if m["current"] == last_index and last[1] + last[3] <= m["rect"][1] + m["rect"][3] + 1:
            break
        c("key", "down")
        time.sleep(0.2)
    time.sleep(0.3)
    m = menu(s, wid)
    last = m["items"][last_index]
    s.check("menu_scrolls_to_last_entry", m["offset"] > 0 and last[1] + last[3] <= m["rect"][1] + m["rect"][3] + 1,
            offset=m["offset"])
    close_menu(s, wid)
    c("menu", wid, f"limit:{H - 144}")

    # A menu opened from the rightmost cell of a full taskbar stays inside the window.
    extra = []
    window_w = W - 24
    while len(extra) < 24:
        extra.append(s.probe(20 + len(extra), "--static"))
        overflow = c("list").get("overflow") or {}
        shown = [w for w in c.windows() if w["cell"][2] > 0 and 0 <= w["cell"][0] < window_w]
        if overflow.get("active") or (shown and max(w["cell"][0] + w["cell"][2] for w in shown) > window_w - 120):
            break
    overflow = c("list").get("overflow") or {}
    if overflow.get("active"):
        c("scroll", overflow.get("max") or 0)
        time.sleep(0.3)
    tray_x = c("layout")["tray"][0]
    shown = [w for w in c.windows()
             if w["cell"][2] > 0 and w["cell"][0] >= 0 and w["cell"][0] + w["cell"][2] <= tray_x + 1]
    last = max(shown, key=lambda w: w["cell"][0])
    time.sleep(0.5)
    x, y, w, h = s.win(last["id"])["cell"]
    opened = False
    for _ in range(3):
        click(s, [x + w - 6, y + h / 2, 2, 2], "right")
        opened = bool(wait_for(lambda: menu(s, last["id"])["open"], 3))
        if opened:
            break
        time.sleep(0.3)
    time.sleep(0.5)
    m = menu(s, last["id"])
    mx, my, mw, mh = m["rect"]
    screen = m.get("screen") or []
    output = m.get("output") or [W, H]
    on_output = bool(screen) and screen[0] >= -0.5 and screen[1] >= -0.5 \
        and screen[0] + screen[2] <= output[0] + 0.5 and screen[1] + screen[3] <= output[1] + 0.5
    s.check("menu_fits_at_right_edge", m["open"] and x + w >= tray_x - 80 and mx >= 0
            and mx + mw <= m["window"][0] + 0.5 and my >= 0 and on_output, rect=m["rect"], screen=screen,
            cell=[x, y, w, h], tray=tray_x, overflow=overflow)
    close_menu(s, last["id"])
    for p, _ in extra:
        s.drop(p)
    wait_for(lambda: len(c.windows()) == 1, 8)
    c("theme", "font", f"{family}:10")
    until_theme(s, lambda t: t["font_points"] == 10)


def settings(s):
    c = s.control
    s.check("settings_without_review_window", not any(w["title"] == "Theme review" for w in c.windows()))
    light = scheme(REPO / m340.SCHEMES / "BlackSwanLight.colors")
    dark = scheme(REPO / m340.SCHEMES / "BlackSwanDark.colors")

    ok = kcm("colors", "BlackSwanLight")
    t = until_theme(s, lambda t: t["scheme"] == "BlackSwanLight" and m340.matches(t, light))
    s.check("settings_colour_scheme", ok and t, theme=t or theme(s))

    ok = kcm("colors", "BlackSwanDark", "#%02x%02x%02x" % ACCENT)
    t = until_theme(s, lambda t: t["scheme"] == "BlackSwanDark" and t["colors"]["focus"] == list(ACCENT))
    s.check("settings_accent_colour", ok and t
            and t["colors"]["secondary"] == m340.rgb(dark, "Colors:Window", "ForegroundPositive"),
            colors=(t or theme(s))["colors"])

    before = theme(s)
    icons = other_icons(before["icons"])
    ok = kcm("icons", icons)
    t = until_theme(s, lambda t: t["icons"] == icons and t["icon_revision"] > before["icon_revision"])
    s.check("settings_icon_theme", ok and t, icons=(t or theme(s))["icons"])

    family = family_other_than(before["font"], ("DejaVu Sans", "Liberation Sans", "Noto Sans"))
    fixed = family_other_than(before["fixed_font"], ("DejaVu Sans Mono", "Liberation Mono", "Hack"))
    ok = kcm("fonts", family, 12, fixed)
    t = until_theme(s, lambda t: t["font"] == family and t["font_points"] == 12 and t["small_points"] == 10
                    and t["fixed_font"] == fixed)
    s.check("settings_fonts", ok and t, theme={k: (t or theme(s))[k] for k in ("font", "font_points", "small_points",
                                                                                "fixed_font")})
    return theme(s)


def test(s):
    a, wa = interaction(s)
    menu_layout(s, wa)
    settings(s)
    s.check("capture_after_settings", m32.live(s.until(wa, m32.live, 5)))
    log = (RUN / "logs/shell.log").read_text(errors="replace")
    errors = [line for line in log.splitlines() if re.search(r"\.qml:\d+", line)]
    s.check("no_qml_warnings", not errors, warnings=errors[:10])
    debug_controls(s, wa)


def debug_controls(s, wid):
    c = s.control
    s.host.stop()
    s.args.debug = True
    s.host.start()
    c.wait_ready(20)
    c("pointer", 0)
    wait_for(lambda: s.win(wid), 8)
    previous = None
    controls = c("layout")["controls"]
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline:
        current = c("layout")["controls"]
        if current and current == previous:
            controls = current
            break
        previous = current
        time.sleep(0.1)
    else:
        controls = c("layout")["controls"]
    s.check("debug_badges_and_controls", s.settings()["debug"] and controls and s.win(wid)["look"]["badge"],
            controls=controls)
    if controls:
        x, y, w, _ = controls
        click(s, [x, y, w, 32])
        settings = s.settings()
        s.check("debug_default_mode_toggle", settings["default"] == "reflow",
                controls=controls, settings=settings)
        click(s, [x, y + 36, w, 32])
        settings = s.settings()
        s.check("debug_animations_toggle", not settings["animations"],
                controls=controls, settings=settings)
        click(s, [x, y + 72, w, 32])
        settings = s.settings()
        s.check("debug_slow_motion_toggle", settings["duration"] >= 2000,
                controls=controls, settings=settings)
    log = (RUN / "logs/shell.log").read_text(errors="replace")
    errors = [line for line in log.splitlines() if re.search(r"\.qml:\d+", line)]
    s.check("no_debug_qml_warnings", not errors, warnings=errors[:10])


def appearance(t):
    return {k: t[k] for k in ("scheme", "icons", "font", "font_points", "small_points", "fixed_font", "colors")}


def persist(s, args):
    if args.stage == "write":
        settings(s)
        ok = kcm("colors", "BlackSwanLight", "#%02x%02x%02x" % ACCENT)
        t = until_theme(s, lambda t: t["scheme"] == "BlackSwanLight" and t["colors"]["focus"] == list(ACCENT))
        s.check("settings_written", ok and t)
        time.sleep(0.5)
        return appearance(theme(s))
    want = json.loads(args.expect)
    got = appearance(theme(s))
    for key in want:
        s.check(f"persisted_{key}", got[key] == want[key], **({} if got[key] == want[key] else
                                                               {"want": want[key], "got": got[key]}))
    s.host.stop()
    s.host.start()
    s.control.wait_ready(20)
    s.check("persisted_after_shell_restart", appearance(theme(s)) == want)
    return got


def capture(s):
    m32.integration(s)


def inner(args):
    s = m33.Suite(args)
    result = {"mode": args.mode, "size": args.size, "session": "headless" if args.headless else "nested"}
    try:
        s.start()
        if args.mode == "test":
            test(s)
        elif args.mode == "capture":
            capture(s)
        else:
            result["appearance"] = persist(s, args)
    except Exception as error:  # reported as a failed run
        import traceback
        traceback.print_exc()
        result["error"] = f"{type(error).__name__}: {error}"
    finally:
        result["checks"] = s.checks
        (RUN / "m341.json").write_text(json.dumps(result, indent=2) + "\n")
        s.cleanup()
    failed = [k for k, v in s.checks.items() if not v["ok"]]
    print(json.dumps({"passed": len(s.checks) - len(failed), "failed": failed, "error": result.get("error")}))
    return 1 if failed or "error" in result else 0


def sandbox(args, argv, stage="", extra=()):
    name = f"m341-{args.mode}{stage}-{args.size}-{time.strftime('%Y%m%d-%H%M%S')}"
    cmd = [sys.executable, str(ROOT / "tools/sandbox.py"), "kwin", "--name", name,
           "--size", args.size, "--env", "KDE_FULL_SESSION=true", "--setup", "src/platform/kwin/setup.sh",
           "--env", "QT_PLUGIN_PATH=/home/repo/build/workloads/monitor/plugins", "--timeout", "900", *extra]
    if args.headless:
        cmd.append("--headless")
    code = m33.m3.run_sandbox([*cmd, "--", "python3", f"/home/repo/{HERE}/m341.py", "--inside", *argv])
    return code, ROOT / ".sandbox" / name


SPEC = "docs/specification.md"
SPEC_SUITES = {"capture": "m341-capture-{}.json", "presentation": "presentation-test-{}.json",
               "lifecycle": "m331-test-{}.json", "theme": "m340-test-{}.json", "desktop": "m341-test-{}.json",
               "persist": "m341-persist-{}.json", "scripts": "m342-scripts-{}.json",
               "animations": "m342-animations-{}.json", "display": "m342-display-{}.json",
               "controls": "m35-test-{}.json",
               "tray": "m36-test-{}.json", "providers": "m36-providers-{}.json",
               "experience": "m37-test-{}.json",
               "launch": "m371-test-{}.json",
               "layout": "m38-test-{}.json",
               "organise": "m39-test-{}.json",
               "stack": "m391-test-{}.json",
               "compose": "m392-test-{}.json",
               "inventory": "m394-test-{}.json",
               "angled": "m395-test-{}.json",
               "place": "m396-test-{}.json",
               "boundaries": "m342-boundaries.json"}
PLATFORM_SECTION = "## Platform implementation checks"


def references(text):
    prefixes = "|".join([*SPEC_SUITES, "unit", "vm", "flight", "monitor"])
    return re.findall(rf"`({prefixes}):([\w*]+)`", text)


def spec_references():
    """Return the suite:check references named in the desktop specification."""
    return references((ROOT / SPEC).read_text().split(PLATFORM_SECTION)[0])


def spec_classes():
    """Split the references into portable behaviour and platform implementation checks."""
    text = (ROOT / SPEC).read_text()
    refs = spec_references()
    platform = references(text.split(PLATFORM_SECTION, 1)[1]) if PLATFORM_SECTION in text else []
    unknown = [f"{p}:{n}" for p, n in platform if (p, n) not in refs]
    return {"portable": [r for r in refs if r not in platform], "platform": platform, "unknown": unknown}


def check_spec(out, size, units):
    missing = []
    suites = {}
    for prefix, pattern in SPEC_SUITES.items():
        path = Path(out) / pattern.format(size)
        suites[prefix] = json.loads(path.read_text()).get("checks", {}) if path.exists() else {}
    suites["unit"] = units
    refs = [(p, n) for p, n in spec_references() if p in suites]
    for prefix, name in refs:
        found = [v for k, v in suites[prefix].items() if fnmatch.fnmatchcase(k, name)]
        if not found or not all(v["ok"] and "skipped" not in v for v in found):
            missing.append(f"{prefix}:{name}")
    classes = spec_classes()
    missing += [f"unclassified:{r}" for r in classes["unknown"]]
    return {"ok": bool(refs) and bool(classes["platform"]) and not missing, "passed": len(refs) - len(missing),
            "failed": missing, "portable": len(classes["portable"]), "platform": len(classes["platform"])}


def regression(args):
    print("m341 regression is an Extended suite; invoke it only when explicitly requested", flush=True)
    if not args.no_build:
        m32.builder.build("shell", "tests", "monitor", "workloads")
    out = args.results or ROOT / "build/regression" / time.strftime("%Y%m%d-%H%M%S")
    m32.result_files.reserve_or_exit(out, "regression.json")
    summary = {}
    incomplete = []
    units = {}
    for name in ("capture", "lock", "kpipewire", "services", "presentation", "layout", "popup", "organisation", "relations", "config", "metrics", "tray", "capabilities"):
        r = isolated.run([str(ROOT / f"build/custom-shell/test_{name}")], capture_output=True, text=True,
                         env=dict(os.environ, QT_QPA_PLATFORM="offscreen"))
        units[name] = {"ok": r.returncode == 0}
    r = isolated.run([str(ROOT / "build/custom-shell/test_qml")], capture_output=True, text=True,
                     env=dict(os.environ, QT_QPA_PLATFORM="offscreen"))
    units["qml"] = {"ok": r.returncode == 0}
    r = isolated.run([sys.executable, "-m", "unittest", "discover", "benchmarks/tests"], cwd=ROOT,
                     capture_output=True, text=True)
    units["benchmarks"] = {"ok": r.returncode == 0}
    failed = [k for k, v in units.items() if not v["ok"]]
    summary["unit"] = {"ok": not failed, "passed": len(units) - len(failed), "failed": failed}
    print(json.dumps({"unit": summary["unit"]}), flush=True)
    r = subprocess.run([sys.executable, str(ROOT / HERE / "m342.py"), "boundaries", "--results", str(out)],
                       capture_output=True, text=True)
    lines = [line for line in r.stdout.splitlines() if line.startswith('{"passed"')]
    summary["m342-boundaries"] = {"ok": r.returncode == 0, **(json.loads(lines[-1]) if lines else
                                                             {"output": (r.stdout + r.stderr)[-1500:]})}
    print(json.dumps({"m342-boundaries": summary["m342-boundaries"]}), flush=True)
    for size in SIZES:
        for script, mode in SUITES:
            key = f"{script}-{mode}-{size}"
            blocked = test_budget.job_blocked(expensive=True)
            if blocked:
                summary[key] = {"ok": False, "incomplete": True, "reason": blocked}
                incomplete.append(key)
                print(json.dumps({key: summary[key]}), flush=True)
                continue
            print(f"== {key}", flush=True)
            r = subprocess.run([sys.executable, str(ROOT / HERE / f"{script}.py"), mode, "--headless", "--no-build",
                                "--size", size, "--results", str(out)], capture_output=True, text=True)
            lines = [line for line in r.stdout.splitlines() if line.startswith('{"passed"')]
            summary[key] = {"ok": r.returncode == 0, **(json.loads(lines[-1]) if lines else
                                                       {"output": (r.stdout + r.stderr)[-1500:]})}
            if r.returncode == test_budget.BUDGET_EXIT:
                summary[key]["incomplete"] = True
                summary[key]["reason"] = "budget"
                incomplete.append(key)
            print(json.dumps(summary[key]), flush=True)
        if incomplete:
            summary[f"specification-{size}"] = {"ok": False, "incomplete": True, "reason": "budget"}
            incomplete.append(f"specification-{size}")
        else:
            summary[f"specification-{size}"] = check_spec(out, size, units)
        print(json.dumps({f"specification-{size}": summary[f"specification-{size}"]}), flush=True)
    if incomplete:
        summary["incomplete"] = incomplete
    m32.result_files.write_new(Path(out) / "regression.json", json.dumps(summary, indent=2) + "\n")
    print(f"results in {out}")
    if incomplete:
        return test_budget.BUDGET_EXIT
    return 0 if all(v["ok"] for v in summary.values()) else 1


def main():
    argv = sys.argv[1:]
    if argv[:1] == ["run"]:
        os.execv(sys.executable, [sys.executable, str(ROOT / HERE / "m33.py"), *argv])
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("mode", choices=["test", "persist", "capture", "regression"])
    parser.add_argument("--size", default="1280x720")
    parser.add_argument("--headless", action="store_true")
    parser.add_argument("--results", type=Path)
    parser.add_argument("--no-build", action="store_true")
    parser.add_argument("--inside", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--stage", default="write", help=argparse.SUPPRESS)
    parser.add_argument("--expect", default="{}", help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    args.debug = args.no_animations = args.demo = False
    if not re.fullmatch(r"\d+x\d+", args.size):
        parser.error("--size must be WIDTHxHEIGHT")
    if args.inside:
        return inner(args)
    if args.mode == "regression":
        return regression(args)
    out = m32.result_files.reserve_or_exit(args.results, f"m341-{args.mode}-{args.size}.json") if args.results else None
    if not args.no_build:
        m33.build(args)
    if args.mode != "capture" and not (ROOT / "build/custom-shell/kcm_apply").exists():
        sys.exit("kcm_apply is not built; it needs the KCMUtils development files")
    code, run = sandbox(args, argv)
    produced = run / "m341.json"
    if args.mode == "persist" and produced.exists():
        first = json.loads(produced.read_text())
        if "appearance" in first:
            second_code, second = sandbox(args, [*argv, "--stage", "read", "--expect", json.dumps(first["appearance"])],
                                          "-restart", ["--config", str(run / "home/.config")])
            data = json.loads((second / "m341.json").read_text())
            data["checks"] = {**first["checks"], **data["checks"]}
            data["written"] = first["appearance"]
            if "error" in first:
                data["error"] = first["error"]
            produced = second / "m341.json"
            produced.write_text(json.dumps(data, indent=2) + "\n")
            code = code or second_code
            failed = [k for k, v in data["checks"].items() if not v["ok"]]
            print(json.dumps({"passed": len(data["checks"]) - len(failed), "failed": failed,
                              "error": data.get("error")}))
    if out and produced.exists():
        m32.result_files.copy_new(produced, out)
    return code


if __name__ == "__main__":
    sys.exit(main())
