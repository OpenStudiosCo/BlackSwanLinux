#!/usr/bin/env python3
"""Collect Ubuntu package versions and recent commit activity for candidates.

Output is JSON. Activity is a sample of the latest commits on each default
branch, fetched without trees.
"""

import argparse
import collections
import concurrent.futures
import json
import subprocess
import sys
import tempfile

SAMPLE = 300

SERIES = ("resolute", "stonking", "tenacious")
PACKAGES = ("e17", "efl", "kwin", "plasma-workspace", "plasma-desktop", "kpipewire", "layer-shell-qt",
            "qt6-base", "libplasma", "quickshell", "labwc", "wlroots", "wayfire", "wf-shell", "sway",
            "hyprland", "niri", "cosmic-comp", "mir", "mutter", "weston", "lxqt-panel", "lxqt-wayland-session",
            "xdg-desktop-portal-wlr", "xdg-desktop-portal-kde", "xdg-desktop-portal-hyprland", "gamescope",
            "pipewire", "mesa", "obs-studio", "blender", "libksysguard", "plasma-systemmonitor")
REPOS = ("Enlightenment/enlightenment", "Enlightenment/efl", "KDE/kwin", "KDE/plasma-workspace",
         "quickshell-mirror/quickshell", "labwc/labwc", "WayfireWM/wayfire", "hyprwm/Hyprland",
         "niri-wm/niri", "pop-os/cosmic-comp", "Smithay/smithay", "swaywm/sway", "lxqt/lxqt-panel",
         "duxlabs-dev/dux-shell", "noctalia-dev/noctalia",
         "https://gitlab.freedesktop.org/wlroots/wlroots.git")


def get(url):
    out = subprocess.run(["curl", "-fsSL", "--max-time", "30", url], capture_output=True, text=True)
    if out.returncode:
        raise RuntimeError(f"{url}: {out.stderr.strip()}")
    return json.loads(out.stdout)


def ubuntu(package):
    versions = {}
    for series in SERIES:
        url = ("https://api.launchpad.net/devel/ubuntu/+archive/primary?ws.op=getPublishedSources"
               f"&source_name={package}&exact_match=true&status=Published"
               f"&distro_series=https://api.launchpad.net/devel/ubuntu/{series}")
        entries = get(url)["entries"]
        versions[series] = sorted({f"{e['source_package_version']} ({e['component_name']}, {e['pocket']})" for e in entries})
    return package, versions


def repo(name):
    url = name if name.startswith("http") else f"https://github.com/{name}.git"
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["git", "init", "-q", "--bare", tmp], check=True)
        fetched = subprocess.run(["git", "-C", tmp, "fetch", "-q", f"--depth={SAMPLE}", "--filter=tree:0", "--no-tags",
                                  url, "HEAD"], capture_output=True, text=True, stdin=subprocess.DEVNULL)
        if fetched.returncode:
            return name, {"error": fetched.stderr.strip()}
        log = subprocess.run(["git", "-C", tmp, "log", "--no-merges", f"-{SAMPLE}", "--format=%cI%x09%an", "FETCH_HEAD"],
                             capture_output=True, text=True, check=True).stdout.splitlines()
    rows = [line.split("\t", 1) for line in log]
    counts = collections.Counter(author.lower() for _, author in rows)
    return name, {
        "latest_commit": rows[0][0],
        "sample": len(rows),
        "oldest_sampled": rows[-1][0],
        "authors_in_sample": len(counts),
        "top_authors": counts.most_common(4),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output")
    parser.add_argument("--only", choices=("ubuntu", "github"))
    args = parser.parse_args()
    data = {}
    with concurrent.futures.ThreadPoolExecutor(8) as pool:
        if args.only != "github":
            data["ubuntu"] = dict(pool.map(ubuntu, PACKAGES))
        if args.only != "ubuntu":
            data["github"] = dict(pool.map(repo, REPOS))
    text = json.dumps(data, indent=2) + "\n"
    if args.output:
        with open(args.output, "w") as f:
            f.write(text)
    else:
        sys.stdout.write(text)


if __name__ == "__main__":
    main()
