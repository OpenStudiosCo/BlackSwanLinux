import json, time, sys
from types import SimpleNamespace
sys.path[:0] = ["/home/repo/tests/desktop", "/home/repo/tools"]
import m33, m3961, m3963
from nested_eis import NestedEis

def dump(s, label):
    st = m3961.layout(s)
    print(label, json.dumps({k: st.get(k) for k in
        ("taskbar_visibility","edge","housing_state","housing_progress","housing_holds",
         "housing_pointer_hold","housing_hover_cell","housing_focus_cell","chrome",
         "exclusive_zone")}))

args = SimpleNamespace(size="1920x1080", headless=False, debug=False, no_animations=False,
                       demo=False, pin_housing=False, mode="test", clicks=20, smoke=False)
s = m33.Suite(args)
s.start()
c = s.control
m3963.apply_desktop(c, composition="floating-islands", height="136", layout="angled",
                    angled="isometric", appearance="neon", effects="cinematic",
                    visibility="screen_edge", blade_titles="interaction")
apps = m3963.populate(s)
m3963.wait_for(lambda: len(m3961.taskbar_cells(s)) >= 4, 12)
eis = NestedEis()
m3963.leave_housing(s, eis)
m3963.apply_desktop(c, visibility="always")
time.sleep(0.4)
dump(s, "ALWAYS")
m3963.apply_desktop(c, visibility="screen_edge", edge="top")
dump(s, "TOP_IMMEDIATE")
time.sleep(0.9)
dump(s, "TOP_WAIT")
m3963.leave_housing(s, eis)
dump(s, "TOP_LEAVE")
m3961.stop_apps(apps)
s.cleanup()
