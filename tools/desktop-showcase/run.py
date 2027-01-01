#!/usr/bin/env python3
"""Repeatable nested desktop matrix, gallery and showcase captures.

Examples:
  python3 tools/desktop-showcase/run.py --matrix
  python3 tools/desktop-showcase/run.py --resolution 1280x720
  python3 tools/desktop-showcase/run.py --gallery
  python3 tools/desktop-showcase/run.py --showcase
  python3 tools/desktop-showcase/run.py --resume
  python3 tools/desktop-showcase/run.py --failed
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tests/desktop"), str(ROOT / "tools")]
import m33  # noqa: E402

RESOLUTIONS = ("1280x720", "1920x1080", "1920x1200", "3840x2160")
COMPOSITIONS = ("compact", "full-width", "floating-islands")
HEIGHTS = (("small", 80), ("medium", 104), ("large", 136), ("spacious", 168))
PRESENTATIONS = ("flat", "stacked", "angled-isometric", "angled-perspective")
DEFAULT_OUT = ROOT / "experiments/m3.9.5.1-results/desktop-showcase"
SCALED = (
    ("1920x1080", 1.25),
    ("1920x1200", 1.25),
    ("3840x2160", 1.5),
    ("3840x2160", 2.0),
)
SHOWCASES = (
    {"id": "A-entry-laptop", "size": "1280x720", "composition": "compact", "height": "80", "presentation": "flat",
     "scenario": "comparison"},
    {"id": "B-everyday-desktop", "size": "1920x1080", "composition": "full-width", "height": "104", "presentation": "flat",
     "scenario": "comparison"},
    {"id": "C-productivity-laptop", "size": "1920x1200", "composition": "floating-islands", "height": "104",
     "presentation": "angled-isometric", "scenario": "comparison"},
    {"id": "D-creative-workstation", "size": "3840x2160", "composition": "floating-islands", "height": "168",
     "presentation": "stacked", "scenario": "comparison"},
    {"id": "E-signature", "size": "1920x1080", "composition": "floating-islands", "height": "136",
     "presentation": "angled-isometric", "scenario": "comparison"},
    {"id": "F-high-dpi", "size": "3840x2160", "composition": "floating-islands", "height": "104", "presentation": "flat",
     "scenario": "comparison", "scale": 2.0},
    {"id": "G-power-user", "size": "1920x1080", "composition": "full-width", "height": "136", "presentation": "stacked",
     "scenario": "power"},
    {"id": "H-minimal-1280x720", "size": "1280x720", "composition": "floating-islands", "height": "104",
     "presentation": "flat", "scenario": "minimal"},
    {"id": "H-minimal-1920x1080", "size": "1920x1080", "composition": "floating-islands", "height": "104",
     "presentation": "flat", "scenario": "minimal"},
    {"id": "H-minimal-1920x1200", "size": "1920x1200", "composition": "floating-islands", "height": "104",
     "presentation": "flat", "scenario": "minimal"},
    {"id": "H-minimal-3840x2160", "size": "3840x2160", "composition": "floating-islands", "height": "104",
     "presentation": "flat", "scenario": "minimal"},
    {"id": "I-interactions", "size": "1280x720", "composition": "floating-islands", "height": "104",
     "presentation": "flat", "scenario": "interactions"},
)


def disk_ok(path, need_gb=8):
    usage = shutil.disk_usage(path)
    free = usage.free / (1024 ** 3)
    if free < need_gb:
        raise SystemExit(f"need at least {need_gb} GiB free, have {free:.1f} GiB")
    return free


def sandbox_cmd(name, size, timeout, extra_env=(), headless=False):
    cmd = [sys.executable, str(ROOT / "tools/sandbox.py"), "kwin", "--name", name,
           "--size", size, "--env", "KDE_FULL_SESSION=true", "--setup", "src/platform/kwin/setup.sh",
           "--env", "QT_PLUGIN_PATH=/home/repo/build/workloads/monitor/plugins", "--timeout", str(timeout)]
    if headless:
        cmd.append("--headless")
    for item in extra_env:
        cmd.extend(["--env", item])
    return cmd


def copy_tree(src, dest):
    dest.mkdir(parents=True, exist_ok=True)
    if not src.exists():
        return
    for path in src.rglob("*"):
        if path.is_file():
            target = dest / path.relative_to(src)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, target)


def thumbnail(src, dest, width=480):
    dest.parent.mkdir(parents=True, exist_ok=True)
    try:
        from PIL import Image
        with Image.open(src) as image:
            image.thumbnail((width, width * 2))
            image.save(dest, "PNG")
        return True
    except Exception:
        return False


def load_records(root):
    records = []
    for path in sorted(root.rglob("*.json")):
        if path.name in {"manifest.json", "results.json", "index.json"}:
            continue
        try:
            data = json.loads(path.read_text())
        except json.JSONDecodeError:
            continue
        if isinstance(data, dict) and data.get("id") and data.get("screenshot"):
            data["_json"] = str(path.relative_to(root))
            records.append(data)
        elif isinstance(data, dict) and data.get("records"):
            for item in data["records"]:
                if item.get("id"):
                    records.append(item)
    # Prefer per-configuration json files over aggregated copies.
    unique = {}
    for item in records:
        unique[item["id"] + ":" + item.get("scenario", "comparison")] = item
    return list(unique.values())


def collect_baseline(out):
    src = ROOT / "experiments/m3.9.2-results/baseline"
    dest = out / "baseline"
    if not src.exists():
        return
    dest.mkdir(parents=True, exist_ok=True)
    for path in src.rglob("*.png"):
        target = dest / path.name
        if not target.exists():
            shutil.copy2(path, target)
        record = {
            "id": path.stem,
            "resolution": path.parent.name,
            "screenshot": path.name,
            "path": str(target.relative_to(out)),
            "scenario": "baseline",
            "status": "passed",
            "composition": "compact",
            "height_preset": "large",
            "height": 136,
            "presentation": "flat",
            "scale": 1,
            "aspect": "16:10" if path.parent.name.endswith("1200") else "16:9",
        }
        (dest / f"{path.stem}.json").write_text(json.dumps(record, indent=2) + "\n")


def write_gallery(out):
    collect_baseline(out)
    records = load_records(out)
    thumbs = out / "thumbnails"
    for record in records:
        shot = None
        screenshot_name = Path(record.get("screenshot", "")).name
        json_rel = record.get("_json")
        if json_rel and screenshot_name:
            sibling = (out / json_rel).with_name(screenshot_name)
            if sibling.exists():
                shot = sibling
                record["path"] = str(sibling.relative_to(out))
        if shot is None:
            for folder in (out / "screenshots" / record.get("resolution", ""),
                           out / "scaled", out / "scenarios", out / "baseline",
                           *(sorted((out / "scenarios").glob("*")) if (out / "scenarios").exists() else [])):
                candidate = folder / screenshot_name
                if candidate.exists():
                    shot = candidate
                    record["path"] = str(candidate.relative_to(out))
                    break
        if shot:
            thumb = thumbs / (str(shot.relative_to(out)).replace("/", "-"))
            thumbnail(shot, thumb)
            record["thumbnail"] = str(thumb.relative_to(out))
        layout = record.get("layout") or {}
        chrome = layout.get("chrome") or layout.get("services_region") or []
        record["taskbar_crop"] = chrome
    summary = {
        "generated": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "total": len(records),
        "passed": sum(1 for r in records if r.get("status") == "passed"),
        "failed": sum(1 for r in records if r.get("status") == "failed"),
        "blocked": sum(1 for r in records if r.get("status") == "blocked"),
        "resolutions": sorted({r.get("resolution") for r in records if r.get("resolution")}),
        "aspects": sorted({r.get("aspect") for r in records if r.get("aspect")}),
        "arrangements": sorted({r.get("composition") for r in records if r.get("composition")}),
        "presentations": sorted({r.get("presentation") for r in records if r.get("presentation")}),
        "records": records,
        "note": "Nested compositor measurements on the development host. Not physical hardware results.",
    }
    (out / "manifest.json").write_text(json.dumps(summary, indent=2) + "\n")
    (out / "results.json").write_text(json.dumps(summary, indent=2) + "\n")
    (out / "gallery-data.js").write_text("window.GALLERY = " + json.dumps(summary) + ";\n")
    (out / "index.html").write_text(GALLERY_HTML)
    return summary


GALLERY_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Black Swan desktop showcase</title>
<style>
:root { color-scheme: dark; --bg:#14181b; --panel:#202427; --text:#f7f3ea; --muted:#b7bdbd; --accent:#ff7967; --line:#3a4044; }
* { box-sizing:border-box; }
body { margin:0; font:15px/1.45 "DM Sans", sans-serif; background:var(--bg); color:var(--text); }
header, main { padding:20px 24px; }
h1 { font-weight:500; margin:0 0 8px; }
.muted { color:var(--muted); }
.stats, .filters, .compare-bar { display:flex; flex-wrap:wrap; gap:10px; margin:12px 0; }
.card, select, button, input { background:var(--panel); color:var(--text); border:1px solid var(--line); border-radius:6px; padding:8px 10px; }
.grid { display:grid; grid-template-columns:repeat(auto-fill,minmax(240px,1fr)); gap:14px; }
.tile { background:var(--panel); border:1px solid var(--line); border-radius:8px; overflow:hidden; cursor:pointer; }
.tile.failed { outline:2px solid var(--accent); }
.tile img { width:100%; display:block; background:#000; }
.tile .meta { padding:8px 10px; font-size:12px; color:var(--muted); }
dialog { width:min(96vw,1400px); background:var(--panel); color:var(--text); border:1px solid var(--line); }
dialog img { max-width:100%; }
.compare { display:grid; gap:10px; }
.compare.cols2 { grid-template-columns:1fr 1fr; }
.compare.cols4 { grid-template-columns:1fr 1fr; }
.compare figure { margin:0; background:#000; }
.compare img { width:100%; }
.compare.actual img { width:auto; max-width:none; }
.scale-note { font-size:12px; color:var(--muted); }
</style>
</head>
<body>
<header>
  <h1>Black Swan desktop showcase</h1>
  <p class="muted">Local comparison gallery for nested desktop captures. Measurements are from the isolated compositor, not physical hardware.</p>
  <div class="stats" id="stats"></div>
  <p class="muted" id="curated"></p>
  <div class="filters" id="filters"></div>
  <div class="compare-bar">
    <button id="prevBtn">Previous</button>
    <button id="nextBtn">Next</button>
    <button id="compareBtn">Compare selected</button>
    <button id="fitBtn">Fit to container</button>
    <button id="actualBtn">Actual pixels</button>
    <button id="cropBtn">Taskbar detail</button>
    <span class="scale-note" id="scaleNote">Viewing: fit-to-container. Differently sized screenshots are not shown at a shared physical scale.</span>
  </div>
</header>
<main>
  <div class="grid" id="grid"></div>
  <h2>Comparison</h2>
  <div class="compare cols2" id="compare"></div>
</main>
<dialog id="viewer">
  <form method="dialog"><button>Close</button></form>
  <p id="caption"></p>
  <p class="muted" id="details"></p>
  <img id="full" alt="">
  <p><a id="original" href="">Open original screenshot</a></p>
</dialog>
<script src="gallery-data.js"></script>
<script>
const data = window.GALLERY || {records:[]};
const selected = new Set();
let viewMode = "fit";
let crop = false;
const filters = ["resolution","aspect","scale","composition","height_preset","presentation","status","scenario"];
function unique(key){ return [...new Set(data.records.map(r => String(r[key] ?? "")).filter(Boolean))].sort(); }
function currentFilter(){
  const state = {};
  filters.forEach(key => { const el = document.getElementById("f-"+key); if (el && el.value) state[key]=el.value; });
  return data.records.filter(r => filters.every(key => !state[key] || String(r[key] ?? "") === state[key]));
}
function renderStats(){
  document.getElementById("stats").innerHTML = [
    ["Configurations", data.total], ["Passed", data.passed], ["Failed", data.failed], ["Blocked", data.blocked],
    ["Resolutions", (data.resolutions||[]).join(", ")],
    ["Aspect ratios", (data.aspects||[]).join(", ")],
    ["Arrangements", (data.arrangements||[]).join(", ")],
    ["Presentations", (data.presentations||[]).join(", ")]
  ].map(([k,v]) => `<div class="card"><strong>${k}</strong><div>${v ?? ""}</div></div>`).join("");
  const curated = [...new Set(data.records.map(r => r.scenario).filter(s => s && s !== "comparison" && s !== "baseline"))].sort();
  document.getElementById("curated").innerHTML = curated.length
    ? "Curated scenarios: " + curated.map(name => `<a href="#" data-scenario="${name}">${name}</a>`).join(" · ")
    : "Curated scenarios appear after showcase capture.";
  document.querySelectorAll("#curated a").forEach(link => link.onclick = ev => {
    ev.preventDefault();
    filters.forEach(key => { const filter = document.getElementById("f-"+key); if (filter) filter.value = ""; });
    const el = document.getElementById("f-scenario");
    if (el) { el.value = link.dataset.scenario; renderGrid(); }
  });
}
function renderFilters(){
  document.getElementById("filters").innerHTML = filters.map(key =>
    `<label>${key}<select id="f-${key}"><option value="">All</option>${unique(key).map(v=>`<option>${v}</option>`).join("")}</select></label>`
  ).join("");
  filters.forEach(key => document.getElementById("f-"+key).onchange = renderGrid);
}
function renderGrid(){
  const records = currentFilter();
  document.getElementById("grid").innerHTML = records.map(r => `
    <article class="tile ${r.status==="failed"?"failed":""}" data-id="${r.id}">
      <img loading="lazy" src="${r.thumbnail || r.path || ""}" alt="${r.id}">
      <div class="meta">
        <div>${r.id}</div>
        <div>${r.resolution || ""} · ${r.composition || ""} · ${r.height_preset || ""} · ${r.presentation || ""} · ${r.status || ""}</div>
        <label><input type="checkbox" data-select="${r.id}"> compare</label>
      </div>
    </article>`).join("");
  document.querySelectorAll(".tile").forEach(tile => tile.onclick = ev => {
    if (ev.target.matches("input")) return;
    openViewer(tile.dataset.id);
  });
  document.querySelectorAll("input[data-select]").forEach(box => box.onchange = () => {
    if (box.checked) { if (selected.size>=4) { box.checked=false; return; } selected.add(box.dataset.select); }
    else selected.delete(box.dataset.select);
  });
}
function recordById(id){ return data.records.find(r => r.id===id); }
let currentId = "";
function openViewer(id){
  const r = recordById(id); if (!r) return;
  currentId = id;
  document.getElementById("caption").textContent = `${r.id} · ${r.resolution} · logical ${r.logical || ""} · scale ${r.scale} · ${r.status}`;
  document.getElementById("details").textContent = [
    r.composition, r.height ? `${r.height}px` : "", r.presentation,
    r.work_area ? `work area ${r.work_area}` : "",
    r.reserved_percent != null ? `reserved ${r.reserved_percent}%` : "",
    r.applications != null ? `${r.applications} apps` : "",
    r.previews != null ? `${r.previews} previews` : "",
    r.shell_rss_kb ? `shell RSS ${Math.round(r.shell_rss_kb/1024)} MB` : "",
    "Nested measurements, not physical hardware."
  ].filter(Boolean).join(" · ");
  document.getElementById("full").src = r.path;
  document.getElementById("original").href = r.path;
  document.getElementById("viewer").showModal();
}
function stepViewer(delta){
  const ids = currentFilter().map(r => r.id);
  if (!ids.length) return;
  const current = Math.max(0, ids.indexOf(currentId));
  openViewer(ids[Math.max(0, Math.min(ids.length-1, current+delta))]);
}
function renderCompare(){
  const box = document.getElementById("compare");
  const items = [...selected].map(recordById).filter(Boolean);
  box.className = "compare " + (items.length>2 ? "cols4" : "cols2") + (viewMode==="actual" ? " actual" : "");
  box.innerHTML = items.map(r => {
    const cropStyle = crop && r.taskbar_crop && r.taskbar_crop.length===4
      ? `object-fit:none; object-position:-${r.taskbar_crop[0]}px -${(r.layout && r.layout.origin ? r.layout.origin[1] + r.taskbar_crop[1] : r.taskbar_crop[1])}px; height:180px;`
      : "";
    return `<figure><img loading="lazy" src="${r.path}" alt="${r.id}" style="${cropStyle}"><figcaption class="meta">${r.id}<br>${r.resolution} · logical ${r.logical || ""} · scale ${r.scale}<br>taskbar ${r.height}px · reserved ${r.reserved_percent}% · apps ${r.applications} · previews ${r.previews}</figcaption></figure>`;
  }).join("");
  document.getElementById("scaleNote").textContent = viewMode==="actual"
    ? "Viewing: actual pixels. Screenshots keep their native dimensions."
    : "Viewing: fit-to-container. Differently sized screenshots are not shown at a shared physical scale.";
}
document.getElementById("compareBtn").onclick = renderCompare;
document.getElementById("fitBtn").onclick = () => { viewMode="fit"; renderCompare(); };
document.getElementById("actualBtn").onclick = () => { viewMode="actual"; renderCompare(); };
document.getElementById("cropBtn").onclick = () => { crop=!crop; renderCompare(); };
document.getElementById("prevBtn").onclick = () => stepViewer(-1);
document.getElementById("nextBtn").onclick = () => stepViewer(1);
document.addEventListener("keydown", ev => {
  if (ev.key==="ArrowRight") stepViewer(1);
  if (ev.key==="ArrowLeft") stepViewer(-1);
  if (ev.key==="Escape") document.getElementById("viewer").close();
});
renderStats(); renderFilters(); renderGrid();
</script>
</body>
</html>
"""


def run_session(size, out, mode, args, extra):
    stamp = time.strftime("%Y%m%d-%H%M%S")
    name = f"m392-{mode}-{size.replace('x', '-')}-{stamp}"
    timeout = 0 if args.leave_running else (2400 if mode == "matrix" else 900)
    scale = 1.0
    if "--scale" in extra:
        scale = float(extra[extra.index("--scale") + 1])
    cmd = sandbox_cmd(name, size, timeout, headless=abs(scale - 1.0) > 0.01)
    inner = ["python3", "/home/repo/tools/desktop-showcase/session.py", "--inside", "--mode", mode, "--size", size]
    inner += extra
    if args.leave_running:
        inner.append("--leave-running")
    print(" ".join(cmd + ["--"] + inner), flush=True)
    if args.leave_running:
        log = out / "leave-running.log"
        out.mkdir(parents=True, exist_ok=True)
        proc = subprocess.Popen(cmd + ["--"] + inner, stdout=log.open("w"), stderr=subprocess.STDOUT)
        (out / "leave-running.pid").write_text(str(proc.pid) + "\n")
        (out / "leave-running.session").write_text(name + "\n")
        return 0, ROOT / ".sandbox" / name
    code = m33.m3.run_sandbox([*cmd, "--", *inner])
    return code, ROOT / ".sandbox" / name


def collect_matrix(run, dest, size):
    matrix = run / "matrix"
    shots_dir = dest / "screenshots" / size
    shots_dir.mkdir(parents=True, exist_ok=True)
    records = []
    if matrix.exists():
        for path in sorted(matrix.glob("*.json")):
            record = json.loads(path.read_text())
            png = matrix / record.get("screenshot", "")
            if png.exists():
                shutil.copy2(png, shots_dir / png.name)
                record["screenshot"] = png.name
            (shots_dir / path.name).write_text(json.dumps(record, indent=2) + "\n")
            records.append(record)
    produced = run / "matrix.json"
    if produced.exists():
        shutil.copy2(produced, shots_dir / "matrix.json")
    return records


def matrix(args):
    disk_ok(ROOT)
    out = Path(args.output)
    out.mkdir(parents=True, exist_ok=True)
    sizes = [args.resolution] if args.resolution else list(RESOLUTIONS)
    all_records = []
    failed = 0
    for size in sizes:
        extra = []
        if args.composition:
            extra += ["--composition", args.composition]
        if args.height:
            extra += ["--height", str(args.height)]
        if args.presentation:
            extra += ["--presentation", args.presentation]
        if args.scale:
            extra += ["--scale", str(args.scale)]
        if args.scenario:
            extra += ["--scenario", args.scenario]
        dest = out / "screenshots" / size
        if (args.resume or args.failed) and dest.exists():
            wanted = []
            expected = []
            compositions = [args.composition] if args.composition else list(COMPOSITIONS)
            heights = [int(args.height)] if args.height else [h for _, h in HEIGHTS]
            presentations = [args.presentation] if args.presentation else list(PRESENTATIONS)
            names = {80: "small", 104: "medium", 136: "large", 168: "spacious"}
            for composition in compositions:
                for height in heights:
                    for presentation in presentations:
                        expected.append(f"{size}-{composition}-{names[height]}-{presentation}")
            existing = {}
            for path in dest.glob("*.json"):
                if path.name == "matrix.json":
                    continue
                record = json.loads(path.read_text())
                existing[record.get("id")] = record
            for ident in expected:
                record = existing.get(ident)
                if args.failed:
                    if not record or record.get("status") != "passed":
                        wanted.append(ident)
                elif args.resume:
                    if not record or record.get("status") != "passed":
                        wanted.append(ident)
            if not wanted:
                print(f"== matrix {size} already complete", flush=True)
                continue
            extra += ["--only", ",".join(wanted)]
        print(f"== matrix {size}", flush=True)
        code, run = run_session(size, out, "matrix", args, extra)
        records = collect_matrix(run, out, size)
        all_records.extend(records)
        if code:
            failed += 1
        print(json.dumps({"size": size, "code": code, "passed": sum(1 for r in records if r.get("status") == "passed"),
                          "failed": sum(1 for r in records if r.get("status") != "passed")}), flush=True)
    write_gallery(out)
    return 1 if failed else 0


def scaled(args):
    disk_ok(ROOT)
    out = Path(args.output)
    dest = out / "scaled"
    dest.mkdir(parents=True, exist_ok=True)
    failed = 0
    cases = SCALED
    if args.resolution:
        cases = tuple(item for item in SCALED if item[0] == args.resolution) or ((args.resolution, args.scale or 1.25),)
    for size, scale in cases:
        extra = ["--composition", args.composition or "floating-islands",
                 "--height", str(args.height or 104),
                 "--presentation", args.presentation or "flat",
                 "--scale", str(scale)]
        print(f"== scaled {size} @{scale}", flush=True)
        code, run = run_session(size, out, "matrix", args, extra)
        matrix_dir = run / "matrix"
        if matrix_dir.exists():
            for path in matrix_dir.glob("*"):
                shutil.copy2(path, dest / path.name)
        if code:
            failed += 1
    write_gallery(out)
    return 1 if failed else 0


def showcase(args):
    disk_ok(ROOT)
    out = Path(args.output)
    dest = out / "scenarios"
    dest.mkdir(parents=True, exist_ok=True)
    failed = 0
    for item in SHOWCASES:
        extra = ["--composition", item["composition"], "--height", item["height"],
                 "--presentation", item["presentation"], "--scenario", item["scenario"]]
        if item.get("scale"):
            extra += ["--scale", str(item["scale"])]
        print(f"== showcase {item['id']}", flush=True)
        local = argparse.Namespace(**{**vars(args), "leave_running": False})
        code, run = run_session(item["size"], out, "showcase", local, extra)
        produced = run / "scenarios"
        if produced.exists():
            target = dest / item["id"]
            if target.exists():
                shutil.rmtree(target)
            copy_tree(produced, target)
            for path in target.glob("*.json"):
                data = json.loads(path.read_text())
                data["showcase"] = item["id"]
                data["id"] = f"{item['id']}-{data.get('id', path.stem)}"
                data["scenario"] = item["id"]
                path.write_text(json.dumps(data, indent=2) + "\n")
        shots = run / "shots"
        if shots.exists():
            copy_tree(shots, dest / item["id"] / "shots")
        if code:
            failed += 1
    write_gallery(out)
    return 1 if failed else 0


def leave_running(args):
    out = Path(args.output)
    extra = ["--composition", args.composition or "floating-islands",
             "--height", str(args.height or 104),
             "--presentation", args.presentation or "flat",
             "--scenario", args.scenario or "comparison"]
    size = args.resolution or "1280x720"
    args.leave_running = True
    run_session(size, out, "showcase", args, extra)
    print(f"review desktop starting at {size}; session files under {out}", flush=True)
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--matrix", action="store_true")
    parser.add_argument("--resolution", default="")
    parser.add_argument("--composition", default="")
    parser.add_argument("--height", default="")
    parser.add_argument("--presentation", default="")
    parser.add_argument("--scale", type=float, default=0)
    parser.add_argument("--scenario", default="")
    parser.add_argument("--output", default=str(DEFAULT_OUT))
    parser.add_argument("--gallery", action="store_true")
    parser.add_argument("--showcase", action="store_true")
    parser.add_argument("--scaled", action="store_true")
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--failed", action="store_true")
    parser.add_argument("--leave-running", action="store_true")
    parser.add_argument("--no-build", action="store_true")
    args = parser.parse_args()
    if not args.no_build and not args.gallery:
        m33.m32.builder.build("shell", "tests", "monitor", "workloads")
    if args.gallery and not (args.matrix or args.showcase or args.scaled or args.leave_running or args.resolution):
        summary = write_gallery(Path(args.output))
        print(json.dumps({k: summary[k] for k in ("total", "passed", "failed", "blocked")}))
        print(f"gallery {Path(args.output) / 'index.html'}")
        return 0
    if args.leave_running:
        return leave_running(args)
    if args.showcase:
        return showcase(args)
    if args.scaled:
        return scaled(args)
    if args.matrix or args.resolution or args.resume or args.failed:
        return matrix(args)
    parser.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
