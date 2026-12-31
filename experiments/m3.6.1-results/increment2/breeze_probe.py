#!/usr/bin/env python3
import os
import subprocess
import sys
import time
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tests/desktop"))
import m33

args = SimpleNamespace(size="1280x720", debug=False, no_animations=False, demo=False, headless=True)
s = m33.Suite(args)
s.start()
print("start", s.control("theme", "list")["theme"]["scheme"], flush=True)
print("kread start", subprocess.check_output(["kreadconfig6", "--file", "kdeglobals", "--group", "General", "--key", "ColorScheme"], text=True).strip(), flush=True)
reply = s.control("theme", "scheme", "BreezeLight")
print("reply", reply["ok"], reply["theme"]["scheme"], flush=True)
for i in range(20):
    time.sleep(0.25)
    theme = s.control("theme", "list")["theme"]
    stored = subprocess.check_output(["kreadconfig6", "--file", "kdeglobals", "--group", "General", "--key", "ColorScheme"], text=True).strip()
    print(i, "theme", repr(theme["scheme"]), "applying", theme["applying"], "kread", repr(stored), "surface", theme["colors"]["surface"], flush=True)
    if theme["scheme"] == "BreezeLight" and not theme["applying"]:
        break
print("--- General ---", flush=True)
text = Path(os.environ["XDG_CONFIG_HOME"], "kdeglobals").read_text()
print("\n".join(line for line in text.splitlines() if line.startswith("[") or line.startswith("Color") or line.startswith("Name=") or line.startswith("Accent")), flush=True)
s.cleanup()
