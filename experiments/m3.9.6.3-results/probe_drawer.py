#!/usr/bin/env python3
import json, os, sys, time
from pathlib import Path
from types import SimpleNamespace
sys.path[:0] = ["/home/repo/tests/desktop", "/home/repo/tools"]
import m33, m3961, m3963
from nested_eis import NestedEis

OUT = Path(os.environ.get("BLACKSWAN_RUN", ".")) / "probe-drawer.json"

def snap(s, name):
    m33.screenshot(name)
    st = m3961.layout(s)
    cells = []
    for item in m3961.taskbar_cells(s):
        face = item.get("face_polygon") or []
        ys = [pt[1] for pt in face] if face else []
        cells.append({
            "app": item.get("app_id"),
            "cell_y": item.get("cell_y"),
            "travel": item.get("retract_travel"),
            "boundY": item.get("boundary_retract_y"),
            "face_y": [min(ys), max(ys)] if ys else None,
            "cell": item.get("cell"),
        })
    return {"name": name, "progress": st.get("housing_progress"), "edge": st.get("edge"),
            "chrome": st.get("chrome"), "origin": st.get("origin"), "cells": cells}

args = SimpleNamespace(size="1920x1080", headless=False, debug=False, no_animations=False,
                       demo=False, pin_housing=False, mode="test", clicks=20, smoke=False)
s = m33.Suite(args)
s.start()
c = s.control
m3963.apply_desktop(c, appearance="neon", effects="cinematic", composition="floating-islands",
                    height="136", layout="angled", angled="isometric", edge="bottom",
                    sizing="manual", blade_titles="interaction", exposure="64")
apps = m3963.populate(s)
m3963.wait_for(lambda: len(m3961.taskbar_cells(s)) >= 4, 12)
dolphins = [w for w in s.control.windows()
            if "dolphin" in (w.get("app_id") or "").lower()
            and "failed to create" not in (w.get("title") or "").lower()]
if len(dolphins) >= 2:
    c("organise", "group", f"{dolphins[1]['id']},{dolphins[0]['id']}")
eis = NestedEis()
report = []
m3963.apply_desktop(c, visibility="taskbar_boundary", backplate="1")
m3963.leave_housing(s, eis)
time.sleep(0.3)
report.append(snap(s, "bottom-retracted"))
m3963.apply_desktop(c, edge="top")
time.sleep(0.45)
report.append(snap(s, "top-after-switch"))
m3963.leave_housing(s, eis)
time.sleep(0.4)
report.append(snap(s, "top-retracted"))
m3963.deploy(s, eis)
eis.move(960, 540)
time.sleep(0.9)
report.append(snap(s, "top-after-deploy-leave"))
OUT.write_text(json.dumps(report, indent=2) + "\n")
print("wrote", OUT, flush=True)
m3961.stop_apps(apps)
s.cleanup()
