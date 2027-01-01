#!/usr/bin/env python3
"""Verify the system tray and quick settings.

  m36.py test         tray layout, quick settings, fake providers and overflow
  m36.py providers    nested production providers without the host system bus
"""

import argparse
import json
import os
import re
import select
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tests/desktop"))
sys.path.insert(0, str(ROOT / "tools"))
import compositor  # noqa: E402
import m33  # noqa: E402
from m33 import wait_for  # noqa: E402

m32 = m33.m32
HERE = "tests/desktop"


def click(s, rect, button="left"):
    x, y, w, h = rect
    s.control("click", f"{x + w / 2},{y + h / 2}", button)
    time.sleep(0.3)


def inside(inner, outer):
    return (inner and outer and inner[0] >= outer[0] - 0.5 and inner[1] >= outer[1] - 0.5
            and inner[0] + inner[2] <= outer[0] + outer[2] + 0.5
            and inner[1] + inner[3] <= outer[1] + outer[3] + 0.5)


def shot(s, name):
    path = Path(os.environ["BLACKSWAN_RUN"]) / f"{name}-{s.size[0]}x{s.size[1]}.png"
    reply = s.control("screenshot", str(path))
    return path if reply.get("ok") and path.exists() else None


def image_detail(path):
    try:
        from PIL import Image
    except ImportError:
        return False, "Pillow is not available"
    image = Image.open(path).convert("RGB")
    extrema = image.getextrema()
    varied = any(high - low > 12 for low, high in extrema)
    colours = image.getcolors(maxcolors=4096)
    unique = 4096 if colours is None else len(colours)
    return varied and unique >= 8, {"size": list(image.size), "unique": unique, "varied": varied}


def record_shot(s, name, path):
    captured = bool(path)
    s.check(f"{name}_screenshot_captured", captured, path=str(path) if path else "")
    if not captured:
        s.check(f"{name}_screenshot_shows_content", False, path="")
        return
    ok, info = image_detail(path)
    s.check(f"{name}_screenshot_shows_content", ok, path=str(path), **(info if isinstance(info, dict) else {"reason": info}))


def tray(s):
    return s.control("tray")


def services_left(s):
    button = s.control("services", "list")["button"]
    return button[0] + button[2]


def test(s):
    c = s.control
    W, H = s.size
    c("pointer", 1)

    state = tray(s)
    layout = c("layout")
    chrome = layout["chrome"]
    s.check("tray_closed_height", state["height"] == 136, height=state["height"])
    shown = layout.get("show_desktop") or [0, 0, 0, 0]
    s.check("tray_on_the_right", state["rect"][0] > services_left(s)
            and shown[2] >= 20
            and state["rect"][0] + state["rect"][2] <= shown[0] + 1
            and shown[0] + shown[2] >= chrome[0] + chrome[2] - 16
            and inside(state["rect"], chrome) and inside(shown, chrome),
            tray=state["rect"], chrome=chrome, show_desktop=shown)
    s.check("clock_and_date_rendered", bool(state["time"]) and bool(state["date"]) and bool(state["tooltip"]),
            time=state["time"], date=state["date"])
    s.check("clock_tooltip_includes_timezone", "\n" in state["tooltip"] and len(state["tooltip"].split("\n")[-1]) > 0,
            tooltip=state["tooltip"])
    s.check("fake_providers_isolated", state["fake"] and state["audio"]["available"] and state["network"]["available"]
            and state["battery"], snapshot=state["snapshot"])
    services = c("services", "list")
    s.check("services_remain_on_the_left", services["button"][0] < state["rect"][0],
            button=services["button"], tray=state["rect"])
    shot_path = shot(s, "system-tray")
    record_shot(s, "tray", shot_path)

    click(s, state["clock"])
    opened = wait_for(lambda: tray(s)["quick"].get("open") and tray(s), 3) or tray(s)
    s.check("clock_opens_quick_settings", opened["quick"].get("open") and opened["height"] > 136,
            state=opened["quick"], clock=state["clock"])
    s.check("quick_settings_stay_on_screen", inside(opened["quick"]["rect"], [0, 0, W - 24, opened["height"]]),
            rect=opened["quick"]["rect"], height=opened["height"])
    s.check("quick_settings_usable_at_this_size", opened["quick"]["rect"][2] >= 280 and opened["quick"]["rect"][3] >= 120,
            rect=opened["quick"]["rect"])
    shot_path = shot(s, "quick-settings")
    record_shot(s, "quick_settings", shot_path)
    c("key", "escape")
    s.check("quick_settings_escape_closes", wait_for(lambda: not tray(s)["quick"]["open"] and tray(s)["height"] == 136, 3))

    click(s, tray(s)["clock"])
    wait_for(lambda: tray(s)["quick"]["open"], 3)
    click(s, [20, 12, 8, 8])
    s.check("quick_settings_outside_click_closes", wait_for(lambda: not tray(s)["quick"]["open"], 3))

    click(s, tray(s)["settings"])
    config = wait_for(lambda: tray(s)["config"]["open"] and tray(s), 3) or tray(s)
    s.check("taskbar_configuration_opens", config["config"]["open"]
            and inside(config["config"]["rect"], [0, 0, W - 24, config["height"]]), config=config["config"])
    shot_path = shot(s, "taskbar-config")
    record_shot(s, "taskbar_config", shot_path)
    c("key", "escape")
    s.check("taskbar_configuration_escape_closes", wait_for(lambda: not tray(s)["config"]["open"], 3))

    c("tray", "audio", "0.25,1,fake-headphones")
    muted = wait_for(lambda: tray(s)["audio"]["muted"] and tray(s), 3) or tray(s)
    s.check("audio_state_transitions", muted["audio"]["muted"] and abs(muted["audio"]["volume"] - 0.25) < 0.01
            and muted["snapshot"]["audio"]["id"] == "fake-headphones", audio=muted["audio"])
    c("tray", "audio", "0.6,0,fake-output")
    wait_for(lambda: not tray(s)["audio"]["muted"], 3)

    c("tray", "network", "1,0,wifi,Offline,0")
    down = wait_for(lambda: not tray(s)["network"]["connected"] and tray(s), 3) or tray(s)
    s.check("network_state_transitions", not down["network"]["connected"] and down["network"]["name"] == "Offline",
            network=down["network"])
    c("tray", "network", "1,1,ethernet,Wired,-1")
    wired = wait_for(lambda: tray(s)["network"]["kind"] == "ethernet" and tray(s), 3) or tray(s)
    s.check("ethernet_status_reported", wired["network"]["connected"] and wired["network"]["kind"] == "ethernet",
            network=wired["network"])
    c("tray", "network", "1,1,wifi,Test Network,72")

    c("tray", "power", "1,0,0,-1,-1")
    hidden = wait_for(lambda: not tray(s)["battery"] and tray(s), 3) or tray(s)
    s.check("battery_omitted_without_battery", not hidden["battery"] and not hidden["power"]["present"],
            power=hidden["power"])
    c("tray", "power", "1,1,0,9,600")
    low = wait_for(lambda: tray(s)["power"]["low"] and tray(s), 3) or tray(s)
    s.check("low_battery_indicated", low["battery"] and low["power"]["low"] and low["power"]["percentage"] == 9,
            power=low["power"])
    c("tray", "power", "1,1,1,82,1800")
    charging = wait_for(lambda: tray(s)["power"]["charging"] and tray(s), 3) or tray(s)
    s.check("charging_state_reported", charging["power"]["charging"] and not charging["power"]["low"],
            power=charging["power"])

    c("tray", "add", "chat,Chat,Active")
    c("tray", "add", "sync,Sync,NeedsAttention")
    def settled_items():
        first = tray(s)
        if len(first["items"]) != 2:
            return None
        layout = c("layout")
        chrome = layout.get("chrome") or [0, 0, 0, 0]
        if abs(chrome[2] - layout.get("compact_width", chrome[2])) > 1:
            return None
        time.sleep(0.12)
        second = tray(s)
        if [item["rect"] for item in first["items"]] != [item["rect"] for item in second["items"]]:
            return None
        return second

    items = wait_for(settled_items, 4) or tray(s)
    s.check("tray_application_registered", [item["id"] for item in items["items"]] == ["chat", "sync"]
            and items["items"][1]["status"] == "NeedsAttention", items=items["items"])
    click(s, tray(s)["items"][0]["rect"])
    s.check("tray_application_activation", wait_for(lambda: tray(s)["action"] == "activate:chat", 3),
            action=tray(s)["action"])
    click(s, tray(s)["items"][0]["rect"], "middle")
    s.check("tray_application_secondary_activation", wait_for(lambda: tray(s)["action"] == "secondary:chat", 3),
            action=tray(s)["action"])
    click(s, tray(s)["items"][0]["rect"], "right")
    menu = wait_for(lambda: tray(s)["menu"] and tray(s), 3) or tray(s)
    s.check("tray_application_context_menu", bool(menu["menu"]) and menu["menu"][0]["text"].startswith("Open"),
            menu=menu["menu"])
    shot_path = shot(s, "tray-application")
    record_shot(s, "tray_application", shot_path)
    if menu["menu"]:
        # The first menu row sits near the top of the popup.
        click(s, [menu["rect"][0], 8, 40, 20])
    c("key", "escape")
    c("tray", "remove", "chat")
    s.check("tray_application_removed", wait_for(lambda: [item["id"] for item in tray(s)["items"]] == ["sync"], 3),
            items=tray(s)["items"])
    for i in range(5):
        c("tray", "add", f"extra-{i},Extra {i},Active")
    overflow = wait_for(lambda: tray(s)["overflow"] >= 1 and tray(s), 3) or tray(s)
    s.check("tray_overflow_caps_visible_items", overflow["overflow"] >= 1 and len(overflow["items"]) == 4,
            overflow=overflow["overflow"], items=overflow["items"])
    c("tray", "add", "passive,Hidden,Passive")
    s.check("passive_tray_items_omitted", all(item["id"] != "passive" for item in tray(s)["items"]))

    c("tray", "network", "0,0,,, -1")
    c("tray", "audio", "0,0,")
    # Audio fake stays available unless restart; missing providers use dedicated setters.
    c("tray", "network", "0,0,,,-1")
    missing_net = wait_for(lambda: not tray(s)["network"]["available"] and tray(s), 3) or tray(s)
    s.check("missing_network_provider", not missing_net["network"]["available"]
            and not missing_net["snapshot"]["network"]["connected"], network=missing_net["network"])
    c("tray", "power", "0,0,0,-1,-1")
    missing_power = wait_for(lambda: not tray(s)["power"]["available"] and tray(s), 3) or tray(s)
    s.check("missing_power_provider", not missing_power["power"]["available"] and not missing_power["battery"],
            power=missing_power["power"])
    click(s, tray(s)["clock"])
    unavailable = wait_for(lambda: tray(s)["quick"]["open"] and tray(s), 3) or tray(s)
    s.check("unavailable_controls_not_presented_as_working",
            unavailable["quick"]["open"] and not unavailable["quick"]["networkAvailable"]
            and not unavailable["quick"]["powerPresent"], quick=unavailable["quick"])
    c("key", "escape")

    c("tray", "restart")
    restored = wait_for(lambda: tray(s)["fake"] and tray(s)["network"]["available"] and tray(s), 3) or tray(s)
    s.check("provider_restart_restores_state", restored["network"]["connected"] and restored["battery"]
            and restored["audio"]["available"], snapshot=restored["snapshot"])

    _, wid = s.window_probe(0, (80, 40, 640, 400), "--static")
    c("activate", wid)
    wait_for(lambda: s.win(wid)["active"], 3)
    before = s.win(wid)
    click(s, tray(s)["clock"])
    wait_for(lambda: tray(s)["quick"]["open"], 3)
    s.check("tray_click_does_not_toggle_windows", s.win(wid) and s.win(wid)["active"] and not s.win(wid)["minimized"],
            before=before["active"] if before else None)
    c("key", "escape")
    wait_for(lambda: not tray(s)["quick"]["open"], 3)

    extras = []
    while len(extras) < 36:
        overflow_bar = c("list")["overflow"]
        if overflow_bar["active"] and overflow_bar["max"] >= 40:
            break
        extras.append(s.probe(40 + len(extras), "--static"))
        time.sleep(0.05)
    overflow_bar = c("list")["overflow"]
    tray_now = tray(s)
    layout = c("layout")
    s.check("overflow_keeps_tray_visible", overflow_bar["active"] and tray_now["rect"][2] > 0
            and tray_now["rect"][0] + tray_now["rect"][2] <= layout["chrome"][0] + layout["chrome"][2] + 1,
            overflow=overflow_bar, tray=tray_now["rect"], chrome=layout["chrome"])
    s.check("overflow_keeps_services_and_tray", c("services", "list")["button"][2] > 0 and tray_now["clock"][2] > 0)
    shot_path = shot(s, "tray-overflow")
    record_shot(s, "tray_overflow", shot_path)
    for probe, _ in extras:
        s.drop(probe)

    click(s, tray(s)["settings"])
    wait_for(lambda: tray(s)["config"]["open"], 3)
    c("config", "reload")
    path = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "blackswan/desktop.toml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("version = 1\n\n[presentation]\ndefault = \"icon\"\nfuture = \"keep\"\n")
    reloaded = c("config", "reload")
    s.check("configuration_round_trip_preserves_unknown_keys",
            reloaded["ok"] and 'default = "icon"' in reloaded["text"] and "future" in reloaded["text"],
            text=reloaded.get("text"))
    c("key", "escape")

    family = c("theme")["theme"]["font"]
    applied = c("theme", "font", f"{family}:20")
    time.sleep(0.4)
    large = tray(s)
    s.check("large_font_tray_fits", applied["ok"] and large["rect"][3] <= large["height"]
            and large["clock"][1] >= 0
            and large["clock"][1] + large["clock"][3] <= large["height"] + 0.5
            and large["rect"][0] >= 0
            and large["height"] == 136, tray=large["rect"], clock=large["clock"], height=large["height"])
    c("theme", "font", f"{family}:10")

    light = c("theme", "scheme", "BlackSwanLight")
    light_theme = wait_for(lambda: (lambda t: t if t["scheme"] == "BlackSwanLight" and not t["applying"] else None)(c("theme")["theme"]), 8)
    shot_path = shot(s, "tray-light")
    s.check("light_scheme_applied", light["ok"] and bool(light_theme), scheme=light_theme or c("theme")["theme"])
    record_shot(s, "tray_light", shot_path)
    dark = c("theme", "scheme", "BlackSwanDark")
    dark_theme = wait_for(lambda: (lambda t: t if t["scheme"] == "BlackSwanDark" and not t["applying"] else None)(c("theme")["theme"]), 8)
    shot_path = shot(s, "tray-dark")
    s.check("dark_scheme_applied", dark["ok"] and bool(dark_theme), scheme=dark_theme or c("theme")["theme"])
    record_shot(s, "tray_dark", shot_path)

    compositor.set_scale(1.25)
    scaled = wait_for(lambda: abs(c("layout")["desktop"][0] - round(W / 1.25)) <= 2 and tray(s), 8, 0.1) or tray(s)
    layout = c("layout")
    s.check("fractional_scale_tray_fits", bool(scaled) and layout["taskbar"][1] == 136
            and tray(s)["rect"][0] + tray(s)["rect"][2] <= layout["chrome"][0] + layout["chrome"][2] + 1,
            desktop=layout["desktop"], tray=tray(s)["rect"])
    compositor.set_scale(1)
    wait_for(lambda: c("layout")["desktop"] == [W, H], 8, 0.1)

    click(s, tray(s)["clock"])
    wait_for(lambda: tray(s)["quick"]["open"], 3)
    c("key", "tab")
    c("key", "escape")
    s.check("keyboard_navigation_and_escape", wait_for(lambda: not tray(s)["quick"]["open"], 3))


def providers(s):
    state = tray(s)
    s.check("production_clock_rendered", bool(state["time"]) and bool(state["date"]),
            time=state["time"], date=state["date"])
    s.check("production_session_is_not_fake", not state["fake"], fake=state["fake"])
    s.check("nested_network_provider_unavailable", not state["network"]["available"], network=state["network"])
    s.check("nested_power_provider_unavailable", not state["power"]["available"] and not state["battery"],
            power=state["power"])
    s.check("status_notifier_watcher_available", state["snapshot"]["tray"]["available"], tray=state["snapshot"]["tray"])
    click(s, state["clock"])
    opened = wait_for(lambda: tray(s)["quick"]["open"] and tray(s), 3) or tray(s)
    s.check("production_quick_settings_open", opened["quick"]["open"], quick=opened["quick"])
    s.control("key", "escape")
    s.check("production_quick_settings_escape", wait_for(lambda: tray(s)["height"] == 136, 3))

    hang = subprocess.Popen([sys.executable, str(ROOT / "tests/desktop/sni_hang.py")],
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    ready = False
    deadline = time.monotonic() + 6
    while time.monotonic() < deadline and hang.poll() is None:
        if hang.stdout and select.select([hang.stdout], [], [], 0.1)[0]:
            line = hang.stdout.readline()
            if "hung-status-notifier-ready" in line:
                ready = True
                break
    s.check("hung_tray_item_registers", ready, pid=hang.pid, output="" if ready else "no ready line")
    started = time.monotonic()
    click(s, tray(s)["clock"])
    opened = wait_for(lambda: tray(s)["quick"]["open"] and tray(s), 2) or tray(s)
    elapsed = time.monotonic() - started
    listed = s.control("list")
    s.check("unresponsive_tray_item_does_not_freeze_shell",
            ready and opened.get("quick", {}).get("open") and elapsed < 2.0 and listed.get("ok"),
            elapsed=elapsed, quick=opened.get("quick"), listed=listed.get("ok"))
    s.control("key", "escape")
    wait_for(lambda: tray(s)["height"] == 136, 3)
    if hang.poll() is None:
        hang.terminate()
        try:
            hang.wait(3)
        except subprocess.TimeoutExpired:
            hang.kill()


def inner(args):
    s = m33.Suite(args)
    result = {"mode": args.mode, "size": args.size, "session": "headless" if args.headless else "nested"}
    try:
        s.start()
        {"test": test, "providers": providers}[args.mode](s)
        log = Path(os.environ["BLACKSWAN_RUN"], "logs/shell.log").read_text(errors="replace")
        errors = [line for line in log.splitlines() if ".qml:" in line]
        s.check(f"{args.mode}_no_qml_warnings", not errors, warnings=errors[:10])
    except Exception as error:
        import traceback
        traceback.print_exc()
        result["error"] = f"{type(error).__name__}: {error}"
    finally:
        result["checks"] = s.checks
        (Path(os.environ["BLACKSWAN_RUN"]) / "m36.json").write_text(json.dumps(result, indent=2) + "\n")
        s.cleanup()
    failed = [k for k, v in s.checks.items() if not v["ok"]]
    print(json.dumps({"passed": len(s.checks) - len(failed), "failed": failed, "error": result.get("error")}))
    return 1 if failed or "error" in result else 0


def session(args, fake):
    name = f"m36-{args.mode}-{args.size}-{time.strftime('%Y%m%d-%H%M%S')}"
    cmd = [sys.executable, str(ROOT / "tools/sandbox.py"), "kwin", "--name", name,
           "--size", args.size, "--env", "KDE_FULL_SESSION=true", "--setup", "src/platform/kwin/setup.sh",
           "--env", "QT_PLUGIN_PATH=/home/repo/build/workloads/monitor/plugins", "--timeout", "900"]
    if fake:
        cmd += ["--env", "BLACKSWAN_TRAY_FAKE=1"]
    if args.headless:
        cmd.append("--headless")
    code = m33.m3.run_sandbox([*cmd, "--", "python3", f"/home/repo/{HERE}/m36.py", "--inside", *sys.argv[1:]])
    return code, ROOT / ".sandbox" / name


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("mode", choices=["test", "providers"])
    parser.add_argument("--size", default="1280x720")
    parser.add_argument("--headless", action="store_true")
    parser.add_argument("--results", type=Path)
    parser.add_argument("--no-build", action="store_true")
    parser.add_argument("--inside", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args(sys.argv[1:])
    args.debug = args.no_animations = args.demo = False
    if args.inside:
        return inner(args)
    out = m32.result_files.reserve_or_exit(args.results, f"m36-{args.mode}-{args.size}.json") if args.results else None
    if not args.no_build:
        m33.build(args)
    code, run = session(args, fake=args.mode == "test")
    produced = run / "m36.json"
    if out and produced.exists():
        m32.result_files.copy_new(produced, out)
        dest = Path(out).parent / "screenshots"
        dest.mkdir(exist_ok=True)
        for shot_path in run.glob("*-*.png"):
            if re.match(r"(system-tray|quick-settings|taskbar-config|tray-application|tray-overflow|tray-light|tray-dark)-",
                        shot_path.name):
                (dest / shot_path.name).write_bytes(shot_path.read_bytes())
    return code


if __name__ == "__main__":
    sys.exit(main())
