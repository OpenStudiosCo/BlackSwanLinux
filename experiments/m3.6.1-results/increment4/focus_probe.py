#!/usr/bin/env python3
import sys, time
from pathlib import Path
from types import SimpleNamespace
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tests/desktop"))
import m33
from m33 import wait_for

args = SimpleNamespace(size="1280x720", debug=False, no_animations=False, demo=False, headless=True)
s = m33.Suite(args)
s.start()
wait_for(lambda: s.control("layout").get("ok"), 8)
state = s.control("services", "list")
x, y, w, h = state["button"]
s.control("click", f"{x + w / 2},{y + h / 2}", "left")
for i in range(20):
    time.sleep(0.1)
    manager = s.control("manager")
    print(i, manager.get("open"), manager.get("searchFocused"), manager.get("frames"), flush=True)
    if manager.get("searchFocused"):
        break
s.cleanup()
