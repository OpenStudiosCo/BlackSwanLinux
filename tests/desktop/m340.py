#!/usr/bin/env python3
"""Review and test the M3.4.0 KDE theme integration.

  m340.py run           interactive review with the theme panel and applications
  m340.py test          theme regression checks
  m340.py shots         screenshots of both schemes and the icon candidates
  m340.py candidates    download extra icon themes and fonts into build/theme-candidates

--scheme selects the starting colour scheme, --icons the starting icon theme.
"""

import argparse
import configparser
import json
import lzma
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tests/desktop"))
import m33  # noqa: E402
from m33 import place, screenshot, wait_for  # noqa: E402
from m3_hosts import REPO, RUN  # noqa: E402

m32, m31 = m33.m32, m33.m31
SCHEMES = "src/platform/kde/theme/color-schemes"
CANDIDATES = "build/theme-candidates"
ARCHIVE = "https://archive.ubuntu.com/ubuntu/"
PACKAGES = ("papirus-icon-theme", "numix-icon-theme", "suru-icon-theme", "yaru-theme-icon",
            "fonts-inter", "fonts-adobe-sourcesans3", "fonts-atkinson-hyperlegible", "fonts-jetbrains-mono")
ICONS = ("breeze", "breeze-dark", "Papirus", "Papirus-Dark", "oxygen", "Numix", "elementary", "suru", "Yaru", "Pop")
FONTS = ("Noto Sans", "Inter", "Adwaita Sans", "Source Sans 3", "Fira Sans", "Atkinson Hyperlegible")
APPS = ("konsole", "dolphin", "kate", "firefox")


class ReviewHost(m33.PresentationHost):
    extra = ("--theme-review",)


def scheme(path):
    config = configparser.ConfigParser(interpolation=None, strict=False)
    config.optionxform = str
    config.read(path)
    return config


def rgb(config, group, key):
    return [int(v) for v in config[group][key].split(",")]


def contrast(a, b):
    def lum(c):
        v = [x / 255 for x in c]
        v = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in v]
        return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]
    hi, lo = sorted((lum(a), lum(b)), reverse=True)
    return round((hi + 0.05) / (lo + 0.05), 2)


def theme(s, verb="list", arg=""):
    return s.control("theme", verb, *([arg] if arg else []))["theme"]


def switch(s, ident):
    wait_for(lambda: not theme(s)["applying"], 8)
    reply = s.control("theme", "scheme", ident)
    done = wait_for(lambda: (lambda t: t if t["scheme"] == ident and not t["applying"] else None)(theme(s)), 8)
    time.sleep(0.3)
    return reply["ok"] and bool(done), theme(s)


def matches(t, config):
    c = t["colors"]
    return (c["surface"] == rgb(config, "Colors:Window", "BackgroundNormal")
            and c["raised"] == rgb(config, "Colors:Window", "BackgroundAlternate")
            and c["sunken"] == rgb(config, "Colors:View", "BackgroundNormal")
            and c["control"] == rgb(config, "Colors:Button", "BackgroundNormal")
            and c["text"] == rgb(config, "Colors:Window", "ForegroundNormal")
            and c["muted"] == rgb(config, "Colors:Window", "ForegroundInactive")
            and c["accent"] == rgb(config, "Colors:Selection", "BackgroundNormal")
            and c["secondary"] == rgb(config, "Colors:Window", "ForegroundPositive"))


def write_global(group, key, value):
    subprocess.check_call(["kwriteconfig6", "--file", "kdeglobals", "--group", group, "--key", key, value])


def signal(path, interface, member, *args):
    subprocess.check_call(["dbus-send", "--session", "--type=signal", path, f"{interface}.{member}", *args])


def icon_dirs():
    roots = [os.environ["XDG_DATA_HOME"], *os.environ["XDG_DATA_DIRS"].split(":")]
    found = {}
    for root in roots:
        for index in Path(root, "icons").glob("*/index.theme"):
            found.setdefault(index.parent.name, index.parent)
    return found


def test(s):
    c = s.control
    dark, light = (scheme(REPO / SCHEMES / f"BlackSwan{n}.colors") for n in ("Dark", "Light"))
    breeze = scheme("/usr/share/color-schemes/BreezeDark.colors")
    for ident, name, config in (("BlackSwanDark", "Dark", dark), ("BlackSwanLight", "Light", light)):
        s.check(f"{name.lower()}_identity", config["General"]["Name"] == name
                and config["General"]["ColorScheme"] == ident)
        missing = [f"{g}/{k}" for g in breeze.sections() for k in breeze[g]
                   if not config.has_option(g, k) and not k.startswith("Name[")]
        s.check(f"{name.lower()}_has_breeze_roles", not missing, missing=missing)
        ratios = {}
        for g in ("Window", "View", "Button", "Tooltip", "Header", "Selection", "Complementary"):
            bg = rgb(config, f"Colors:{g}", "BackgroundNormal")
            for k in ("ForegroundNormal", "ForegroundInactive", "ForegroundActive", "ForegroundLink",
                      "ForegroundPositive", "ForegroundNeutral", "ForegroundNegative"):
                ratios[f"{g}.{k}"] = contrast(rgb(config, f"Colors:{g}", k), bg)
        low = {k: v for k, v in ratios.items() if v < 4.5}
        s.check(f"{name.lower()}_contrast", not low, lowest=min(ratios.values()), low=low)

    t = theme(s)
    s.check("dark_is_default", t["scheme"] == "BlackSwanDark" and matches(t, dark), theme=t)
    s.check("default_fonts", t.get("font") == "DM Sans" and t.get("fixed_font") == "DM Mono"
            and t.get("display_font") == "Bodoni Moda" and t.get("swan_fonts") is True, theme=t)
    discovered = subprocess.run(["fc-list", ":family"], capture_output=True, text=True).stdout
    s.check("session_fonts_discoverable", "DM Sans" in discovered and "DM Mono" in discovered
            and "Bodoni Moda" in discovered,
            fonts=[name for name in ("DM Sans", "Bodoni Moda", "DM Mono") if name in discovered])
    s.check("review_panel_absent", not any(w["title"] == "Theme review" for w in c.windows()))

    p, w = s.window_probe(0, (80, 40, 900, 520), "--static")
    c("menu", w, "open")
    time.sleep(0.4)
    menu = c("menu", w)
    c("menu", w, "close")
    s.check("menu_fits_above_taskbar", 60 < menu["height"] <= s.size[1] - 136 - 8, height=menu["height"])

    ok, t = switch(s, "BlackSwanLight")
    s.check("runtime_switch_to_light", ok and matches(t, light), colors=t["colors"])
    s.check("capture_survives_switch", m32.live(s.until(w, m32.live, 3)))
    state = c("services", "open")
    s.check("services_open_in_light", state["open"] and state["rows"])
    c("services", "close")

    # A third-party scheme, applied from outside the shell.
    third = Path(os.environ["XDG_DATA_HOME"]) / "color-schemes/ThirdParty.colors"
    text = (REPO / SCHEMES / "BlackSwanDark.colors").read_text()
    text = text.replace("BlackSwanDark", "ThirdParty").replace("Name=Dark", "Name=Third Party")
    text = text.replace("BackgroundNormal=" + dark["Colors:Window"]["BackgroundNormal"], "BackgroundNormal=40,20,60")
    third.write_text(text)
    subprocess.check_call(["plasma-apply-colorscheme", "ThirdParty"], stdout=subprocess.DEVNULL)
    config = scheme(third)
    t = wait_for(lambda: (lambda v: v if v["scheme"] == "ThirdParty" and matches(v, config) else None)(theme(s)), 6)
    s.check("third_party_scheme", t, theme=t or theme(s))

    # A user accent colour replaces the accent and keeps the secondary highlight.
    write_global("General", "AccentColor", "60,140,230")
    ok, t = switch(s, "BlackSwanDark")
    col = t["colors"]
    s.check("user_accent_colour", ok and col["focus"] == [60, 140, 230]
            and col["accent"] != rgb(dark, "Colors:Selection", "BackgroundNormal")
            and col["secondary"] == rgb(dark, "Colors:Window", "ForegroundPositive"), colors=col)
    subprocess.check_call(["kwriteconfig6", "--file", "kdeglobals", "--group", "General", "--key", "AccentColor",
                           "--delete"])
    ok, t = switch(s, "BlackSwanLight")
    s.check("accent_restored", ok and matches(t, light))

    breeze_light = scheme("/usr/share/color-schemes/BreezeLight.colors")
    ok, t = switch(s, "BreezeLight")
    s.check("breeze_light_scheme", ok and matches(t, breeze_light),
            scheme=(t or {}).get("scheme"), applying=(t or {}).get("applying"),
            colors=(t or {}).get("colors"))
    ok, t = switch(s, "BlackSwanDark")
    s.check("blackswan_restored_after_breeze", ok and matches(t, dark), colors=(t or {}).get("colors"))

    # Fonts.
    before = theme(s)
    family = next((f for f in ("DejaVu Sans", "Liberation Sans", "Cantarell")
                   if f != before["font"] and subprocess.run(["fc-list", f, "family"], capture_output=True,
                                                             text=True).stdout.strip()), before["font"])
    reply = c("theme", "font", f"{family}:12")
    t = wait_for(lambda: (lambda v: v if v["font"] == family and v["font_points"] == 12 else None)(theme(s)), 6)
    s.check("runtime_font_change", reply["ok"] and t, font=(t or theme(s))["font"],
            points=(t or theme(s))["font_points"])
    state = c("services", "open")
    s.check("services_follow_font_scale", state.get("open") and c("manager").get("open"),
            row=state["rows"][0]["rect"] if state["rows"] else None)
    c("services", "close")
    write_global("General", "smallestReadableFont", f"{family},9,-1,5,400,0,0,0,0,0,0,0,0,0,0,1")
    signal("/KDEPlatformTheme", "org.kde.KDEPlatformTheme", "refreshFonts")
    s.check("small_font_preference", wait_for(lambda: theme(s)["small_points"] == 9, 6),
            points=theme(s)["small_points"])
    c("theme", "font", f"{before['font']}:10")
    wait_for(lambda: theme(s)["font_points"] == 10, 6)
    mono = next((f for f in ("DejaVu Sans Mono", "Liberation Mono", "Hack")
                 if f != before["fixed_font"] and subprocess.run(["fc-list", f, "family"], capture_output=True,
                                                                 text=True).stdout.strip()), before["fixed_font"])
    reply = c("theme", "fixed", f"{mono}:11")
    t = wait_for(lambda: (lambda v: v if v["fixed_font"] == mono else None)(theme(s)), 6)
    s.check("runtime_fixed_font_change", reply["ok"] and t, font=(t or theme(s)).get("fixed_font"))
    c("theme", "fixed", f"{before['fixed_font']}:10")
    wait_for(lambda: theme(s)["fixed_font"] == before["fixed_font"], 6)

    # Icons, changed from outside the shell the way the KDE module does.
    other = next((i for i in ("breeze-dark", "oxygen") if i in icon_dirs()), None)
    before = theme(s)
    if other:
        write_global("Icons", "Theme", other)
        for g in range(6):
            signal("/KIconLoader", "org.kde.KIconLoader", "iconChanged", f"int32:{g}")
        t = wait_for(lambda: (lambda v: v if v["icons"] == other and v["icon_revision"] > before["icon_revision"]
                              else None)(theme(s)), 6)
        s.check("runtime_icon_theme_change", t, icons=(t or theme(s))["icons"])
        reply = c("theme", "icons", before["icons"])
        s.check("icon_theme_restored", reply["ok"] and wait_for(lambda: theme(s)["icons"] == before["icons"], 6))
    s.check("unknown_choices_refused", not c("theme", "scheme", "Missing")["ok"]
            and not c("theme", "icons", "missing")["ok"])

    # The existing presentation still works in the light scheme.
    c("minimize", w)
    s.settle(w)
    s.check("minimize_in_light", s.win(w)["minimized"])
    c("restore", w)
    wait_for(lambda: not s.win(w)["minimized"], 4)
    s.settle(w)
    s.check("restore_in_light", not s.win(w)["minimized"])
    log = (RUN / "logs/shell.log").read_text(errors="replace")
    errors = [line for line in log.splitlines() if re.search(r"\.qml:\d+", line)]
    s.check("no_qml_warnings", not errors, warnings=errors[:10])


def arrange(W, H, ids):
    room = H - 136
    w, h = int(W * 0.46), int(room * 0.62)
    spots = [(0.03, 0.05), (0.97, 0.12), (0.2, 0.9), (0.75, 0.95)]
    for wid, (fx, fy) in zip(ids, spots):
        place(wid, int((W - w) * fx), int((room - h) * fy), w, h)


def shots(s):
    c = s.control
    W, H = s.size
    ids = []
    for name in APPS:
        try:
            ids.append(s.launch(name, compat=True, size=(int(W * 0.46), int(H * 0.5))))
        except m33.workloads.Unsupported as error:
            print(f"skipped {name}: {error}", flush=True)
    arrange(W, H, ids)
    time.sleep(2)
    c("minimize", ids[2])
    s.settle(ids[2])
    c("activate", ids[1])
    time.sleep(1.5)
    taken = []

    def snap(name):
        time.sleep(0.8)
        shot = screenshot(name)
        s.check(f"shot_{name}", shot)
        if shot:
            taken.append(shot.name)

    for ident, label in (("BlackSwanDark", "dark"), ("BlackSwanLight", "light")):
        if theme(s)["scheme"] != ident:
            switch(s, ident)
        c("activate", ids[1])
        time.sleep(1)
        snap(f"{label}-desktop")
        c("services", "open")
        snap(f"{label}-services")
        c("services", "close")
        c("activate", ids[1])
        time.sleep(0.4)
        c("menu", ids[0], "open")
        snap(f"{label}-menu")
        c("menu", ids[0], "close")
    other = next((i for i in ("Papirus", "oxygen") if i in icon_dirs()), None)
    if other:
        c("theme", "icons", other)
        wait_for(lambda: theme(s)["icons"] == other, 4)
        c("services", "open")
        snap(f"light-services-{other}")
        c("services", "close")
        c("theme", "icons", "breeze")
    s.apps.stop_all()
    wait_for(lambda: not c.windows(), 8)

    s.host.stop()
    s.host = ReviewHost(s.args)
    s.host.start()
    c.wait_ready(20)
    c("pointer", 0)
    panel = wait_for(lambda: next((w for w in c.windows() if w["title"] == "Theme review"), None), 8)
    s.check("review_panel_opens", panel)
    if panel:
        place(panel["id"], 40, 20, 500, min(H - 170, 640))
        found = icon_dirs()
        for ident, label in (("BlackSwanDark", "dark"), ("BlackSwanLight", "light")):
            switch(s, ident)
            for icons in ICONS:
                if icons in found:
                    c("theme", "icons", icons)
                    wait_for(lambda: theme(s)["icons"] == icons, 4)
                    snap(f"{label}-icons-{icons}")
        c("theme", "icons", "breeze")
        for font in FONTS:
            if c("theme", "font", f"{font}:10")["ok"]:
                wait_for(lambda: theme(s)["font"] == font, 4)
                snap(f"light-font-{font.replace(' ', '-')}")
    return taken


def interactive(args):
    host = ReviewHost(args, test=False)
    host.start()
    apps = m33.Apps()
    try:
        W, H = (int(v) for v in args.size.split("x"))
        for name in APPS:
            try:
                apps.launch(name, compat=True, size=(int(W * 0.45), int(H * 0.45)))
            except m33.workloads.Unsupported as error:
                print(f"skipped {name}: {error}", flush=True)
        room = H - 136
        w, h = int(W * 0.45), int(room * 0.7)
        spots = {proc.pid: [int(W * 0.02 + i * W * 0.06), int(room * 0.04 + i * room * 0.07)]
                 for i, proc in enumerate(apps.procs.values())}
        panel_h = min(room - 20, 640)
        script = (f"const spots = {json.dumps(spots)}; for (const w of workspace.windowList()) {{ "
                  f"if (!w.normalWindow) continue; "
                  f"if (w.caption.startsWith('Theme review')) {{ w.frameGeometry = "
                  f"{{x: {W - 520}, y: 10, width: 500, height: {panel_h}}}; workspace.activeWindow = w; }} "
                  f"else if (spots[w.pid]) {{ const p = spots[w.pid]; w.setMaximize(false, false); "
                  f"w.frameGeometry = {{x: p[0], y: p[1], width: {w}, height: {h}}}; }} }}")
        for _ in range(3):
            time.sleep(1)
            m31.kwin_script(script)
        print("Theme review running. Use the Theme review window to switch colour schemes, icon themes "
              "and fonts. Stop with Ctrl+C.", flush=True)
        while host.proc.poll() is None:
            time.sleep(0.5)
    finally:
        apps.stop_all()
        host.stop()
    return 0


def inner(args):
    if args.mode == "run":
        return interactive(args)
    s = m33.Suite(args)
    result = {"mode": args.mode, "size": args.size, "session": "headless" if args.headless else "nested"}
    try:
        s.start()
        if args.mode == "test":
            test(s)
        else:
            result["screenshots"] = shots(s)
    except Exception as error:  # reported as a failed run
        import traceback
        traceback.print_exc()
        result["error"] = f"{type(error).__name__}: {error}"
    finally:
        result["checks"] = s.checks
        (RUN / "m340.json").write_text(json.dumps(result, indent=2) + "\n")
        s.cleanup()
    failed = [k for k, v in s.checks.items() if not v["ok"]]
    print(json.dumps({"passed": len(s.checks) - len(failed), "failed": failed, "error": result.get("error")}))
    return 1 if failed or "error" in result else 0


def candidates():
    """Unpack Ubuntu packages for comparison. Nothing is installed on the host."""
    out = ROOT / CANDIDATES
    out.mkdir(parents=True, exist_ok=True)
    wanted = {}
    for component in ("main", "universe"):
        url = f"{ARCHIVE}dists/resolute/{component}/binary-amd64/Packages.xz"
        with urllib.request.urlopen(url, timeout=120) as r:
            index = lzma.decompress(r.read()).decode()
        for stanza in index.split("\n\n"):
            fields = dict(line.split(": ", 1) for line in stanza.splitlines() if ": " in line and line[0] != " ")
            if fields.get("Package") in PACKAGES:
                wanted[fields["Package"]] = fields["Filename"]
    for name in PACKAGES:
        if name not in wanted:
            print(f"missing {name}")
            continue
        print(f"fetching {name}", flush=True)
        with tempfile.TemporaryDirectory() as tmp:
            deb = Path(tmp) / "package.deb"
            urllib.request.urlretrieve(ARCHIVE + wanted[name], deb)
            subprocess.check_call(["bsdtar", "-xf", str(deb), "-C", tmp])
            data = next(Path(tmp).glob("data.tar.*"))
            subprocess.check_call(["bsdtar", "-xf", str(data), "-C", tmp])
            share = Path(tmp) / "usr/share"
            for kind in ("icons", "fonts"):
                if (share / kind).is_dir():
                    shutil.copytree(share / kind, out / "share" / kind, symlinks=True, dirs_exist_ok=True)
            copyright_file = share / "doc" / name / "copyright"
            if copyright_file.exists():
                (out / "licenses").mkdir(exist_ok=True)
                shutil.copy2(copyright_file, out / "licenses" / f"{name}.txt")
    (out / "fonts.conf").write_text(
        '<?xml version="1.0"?>\n<!DOCTYPE fontconfig SYSTEM "fonts.dtd">\n<fontconfig>\n'
        '  <include ignore_missing="yes">/etc/fonts/fonts.conf</include>\n'
        f'  <dir>/home/repo/{CANDIDATES}/share/fonts</dir>\n</fontconfig>\n')
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("mode", choices=["run", "test", "shots", "candidates"])
    parser.add_argument("--scheme", default="BlackSwanDark", help="starting colour scheme")
    parser.add_argument("--icons", help="starting icon theme")
    parser.add_argument("--size", default="1280x720")
    parser.add_argument("--headless", action="store_true")
    parser.add_argument("--results", type=Path)
    parser.add_argument("--no-build", action="store_true")
    parser.add_argument("--inside", action="store_true", help=argparse.SUPPRESS)
    argv = sys.argv[1:]
    args = parser.parse_args(argv)
    args.debug = args.no_animations = args.demo = False
    if not re.fullmatch(r"\d+x\d+", args.size):
        parser.error("--size must be WIDTHxHEIGHT")
    if args.inside:
        return inner(args)
    if args.mode == "candidates":
        return candidates()
    out = m32.result_files.reserve_or_exit(args.results, f"m340-{args.mode}-{args.size}.json") if args.results else None
    if not args.no_build:
        m33.build(args)
    name = f"m340-{args.mode}-{args.size}-{time.strftime('%Y%m%d-%H%M%S')}"
    cmd = [sys.executable, str(ROOT / "tools/sandbox.py"), "kwin", "--name", name,
           "--size", args.size, "--env", "KDE_FULL_SESSION=true", "--setup", "src/platform/kwin/setup.sh",
           "--env", f"BLACKSWAN_COLOR_SCHEME={args.scheme}"]
    if args.icons:
        cmd += ["--env", f"BLACKSWAN_ICON_THEME={args.icons}"]
    if args.headless:
        cmd.append("--headless")
    if args.mode != "test" and (ROOT / CANDIDATES / "fonts.conf").exists():
        cmd += ["--env", f"XDG_DATA_DIRS=/home/repo/{CANDIDATES}/share:/usr/local/share:/usr/share",
                "--env", f"FONTCONFIG_FILE=/home/repo/{CANDIDATES}/fonts.conf"]
    if args.mode != "run":
        cmd += ["--env", "QT_PLUGIN_PATH=/home/repo/build/workloads/monitor/plugins", "--timeout", "900"]
    cmd += ["--", "python3", "/home/repo/tests/desktop/m340.py", "--inside", *argv]
    code = m33.m3.run_sandbox(cmd)
    run = ROOT / ".sandbox" / name
    produced = run / "m340.json"
    if out and produced.exists():
        m32.result_files.copy_new(produced, out)
        if (run / "shots").exists():
            dest = m32.result_files.shots_for(out)
            dest.mkdir(parents=True)
            for f in sorted((run / "shots").iterdir()):
                shutil.copy2(f, dest / f.name)
    return code


if __name__ == "__main__":
    sys.exit(main())
