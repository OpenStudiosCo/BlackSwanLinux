import json, sys
from types import SimpleNamespace
sys.path[:0] = ["/home/repo/tests/desktop", "/home/repo/tools"]
import m33, m3961, m3963
from nested_eis import NestedEis

args = SimpleNamespace(size="1920x1080", headless=False, debug=False, no_animations=False,
                       demo=False, pin_housing=False, mode="shots", clicks=20, smoke=False)
s = m33.Suite(args)
s.start()
c = s.control
c("wallpaper", "image", "DSC_0080.JPG")
m3963.apply_desktop(c, composition="floating-islands", height="136", layout="angled",
                    angled="isometric", appearance="neon", effects="cinematic",
                    visibility="taskbar_boundary", blade_titles="interaction", exposure="32")
apps = m3963.populate(s)
m3963.wait_for(lambda: len(m3961.taskbar_cells(s)) >= 4, 12)
eis = NestedEis()
m3963.leave_housing(s, eis)
st = m3961.layout(s)
print(json.dumps({k: st.get(k) for k in
    ("housing_state","housing_progress","chrome","tasks_region","exposed_rects")}))
cells = m3961.taskbar_cells(s)
if cells:
    print("face0", cells[0].get("face_polygon"), "cell", cells[0].get("cell"))
m3963.capture_named("probe-boundary-retracted")
m3963.deploy(s, eis)
m3963.capture_named("probe-boundary-deployed")
m3961.stop_apps(apps)
s.cleanup()
