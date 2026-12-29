"""Resource accounting and per-window measurement for the benchmarks.

Resources belong to process groups. A process group is a workload process and
its children. Windows are measured separately by compositor window ID and refer
to the group that owns them, so several windows of one process never multiply
that process's consumption.
"""

import os
import shutil
import subprocess
import threading
import time
from pathlib import Path

INFRA = ("compositor", "shell", "capture")


def processes():
    tick = os.sysconf("SC_CLK_TCK")
    out = {}
    for pid in os.listdir("/proc"):
        if not pid.isdigit():
            continue
        try:
            stat = Path(f"/proc/{pid}/stat").read_text()
        except OSError:
            continue
        f = stat[stat.rindex(")") + 2:].split()
        out[int(pid)] = (stat[stat.index("(") + 1:stat.rindex(")")], int(f[1]),
                         (int(f[11]) + int(f[12])) / tick, (int(f[13]) + int(f[14])) / tick)
    return out


def pss(pid):
    try:
        for line in Path(f"/proc/{pid}/smaps_rollup").read_text().splitlines():
            if line.startswith("Pss:"):
                return int(line.split()[1]) / 1024
    except OSError:
        pass
    return 0.0


def group_of(comm):
    if comm == "kwin_wayland":
        return "compositor"
    if comm == "blackswan-shell":
        return "shell"
    if comm in ("pipewire", "wireplumber", "pipewire-pulse"):
        return "capture"
    return "other"


def owner_of(pid, procs, sources, aux, driver):
    """Name of the process group that a process belongs to."""
    seen = pid
    while seen in procs and seen != driver and seen > 1:
        if seen in sources:
            return sources[seen]
        if seen in aux:
            return "background"
        seen = procs[seen][1]
    return group_of(procs[pid][0])


def account(p0, p1, dt, sources, aux, driver, memory=pss):
    """Sum CPU and memory per process group. Each process is counted once."""
    groups, owners, others = {}, {}, {}
    for pid, (comm, _, cpu, reaped) in p1.items():
        if pid == driver or pid not in p0:
            continue
        g = owner_of(pid, p1, sources, aux, driver)
        owners[pid] = g
        used = (cpu - p0[pid][2]) + max(0.0, reaped - p0[pid][3])
        acc = groups.setdefault(g, {"cpu_pct": 0.0, "pss_mib": 0.0})
        acc["cpu_pct"] += used / dt * 100
        mem = memory(pid)
        acc["pss_mib"] += mem
        if g == "other" and mem > 20:
            others[comm] = round(mem, 1)
    for g in groups.values():
        for k in g:
            g[k] = round(g[k], 1)
    return groups, owners, others


def preview_table(windows, candidate):
    """Preview counters of one listing, keyed by compositor window ID."""
    table = {}
    for w in windows:
        p = w["preview"]
        frames = p.get("updates", 0)
        if candidate == "shell":
            captured, shown = frames, p.get("shown")
        elif candidate == "scheduled":
            captured, shown = p.get("captured", 0), p.get("shown", 0)
        else:
            # Compositor-native previews have no capture stage.
            captured, shown = None, frames
        entry = {"ready": bool(p.get("ready")), "captured": captured, "shown": shown, "age_ms": p.get("age_ms")}
        for key in ("state", "mode", "reason", "content", "fps", "period_ms", "streams", "negotiation_ms", "wakeup_ms",
                    "refreshes", "stale_refreshes", "failures", "age_kind"):
            if key in p:
                entry[key] = p[key]
        table[w["id"]] = entry
    return table


def rate(after, before, key, dt):
    if after is None or after.get(key) is None:
        return None
    start = (before or {}).get(key) or 0
    return round(max(0, after[key] - start) / dt, 2)


WINDOW_KEYS = ("title", "geometry", "minimized", "fullscreen", "workspace", "offscreen")


def window_records(mon0, mon1, pv0, pv1, owners, sources, dt, previewed):
    """Per-window measurements for every window owned by a source process group."""
    damage0 = {w["id"]: w["damage"] for w in mon0["windows"]}
    mdt = mon1["clock"] - mon0["clock"]
    names = set(sources.values())
    out = {}
    for w in mon1["windows"]:
        source = sources.get(w["pid"]) or owners.get(w["pid"])
        if source not in names:
            continue
        rec = {"source": source, "pid": w["pid"], **{k: w[k] for k in WINDOW_KEYS}}
        rec["damage_per_s"] = round((w["damage"] - damage0.get(w["id"], w["damage"])) / mdt, 1)
        if previewed:
            before, after = pv0.get(w["id"]), pv1.get(w["id"])
            rec["preview_listed"] = after is not None
            rec["preview_ready"] = bool(after and after["ready"])
            rec["preview_ready_at_start"] = bool(before and before["ready"])
            rec["captured_frames_per_s"] = rate(after, before, "captured", dt)
            rec["preview_updates_per_s"] = rate(after, before, "shown", dt)
            shown = after and (after["ready"] or after.get("content", "none") != "none")
            rec["preview_age_ms"] = after.get("age_ms") if shown else None
            if after and "mode" in after:
                rec["capture"] = {k: v for k, v in after.items()
                                  if k not in ("ready", "captured", "shown", "age_ms")}
                if before and before.get("mode") != after["mode"]:
                    rec["capture"]["mode_at_start"] = before.get("mode")
                for key in ("refreshes", "stale_refreshes", "streams", "failures"):
                    if key in after:
                        rec["capture"][key] = after[key] - (before or {}).get(key, 0)
        out[w["id"]] = rec
    return out


def preview_totals(pv0, pv1, dt):
    def total(key):
        values = [rate(v, pv0.get(i), key, dt) for i, v in pv1.items() if i in pv0]
        values = [v for v in values if v is not None]
        return round(sum(values), 1) if values else None
    return {"ready": sum(1 for v in pv1.values() if v["ready"]), "listed": len(pv1),
            "captured_frames_per_s": total("captured"), "preview_updates_per_s": total("shown")}


class Gpu:
    """Per-process NVIDIA utilisation for one sandbox, keyed by the sandbox's PIDs."""

    def __init__(self, name):
        self.scope = f"blackswan-{name}.scope"
        self.samples = []
        self.done = threading.Event()
        self.thread = threading.Thread(target=self.run, daemon=True) if shutil.which("nvidia-smi") else None

    def inner_pid(self, pid):
        try:
            if not Path(f"/proc/{pid}/cgroup").read_text().strip().endswith(self.scope):
                return None
            for line in Path(f"/proc/{pid}/status").read_text().splitlines():
                if line.startswith("NSpid:"):
                    return int(line.split()[-1])
        except OSError:
            return None

    def run(self):
        ids = {}
        while not self.done.is_set():
            out = subprocess.run(["nvidia-smi", "pmon", "-c", "1", "-s", "um"], capture_output=True, text=True).stdout
            header, rows = None, {}
            for line in out.splitlines():
                cols = line.lstrip("#").split()
                if line.startswith("#"):
                    header = header or cols
                    continue
                if not header or len(cols) < len(header):
                    continue
                row = dict(zip(header, cols))
                pid = row.get("pid", "")
                if not pid.isdigit():
                    continue
                if (pid, row["command"]) not in ids:
                    ids[(pid, row["command"])] = self.inner_pid(pid)
                inner_id = ids[(pid, row["command"])]
                if inner_id is None:
                    continue
                rows[inner_id] = {k: float(row[k]) if row.get(k, "").isdigit() else 0.0 for k in ("sm", "dec", "fb")}
            if rows:
                self.samples.append((time.time(), rows))
            self.done.wait(0.2)

    def __enter__(self):
        if self.thread:
            self.thread.start()
        return self

    def __exit__(self, *exc):
        self.done.set()
        if self.thread:
            self.thread.join(5)

    def attach(self, s):
        if "_span" not in s:
            return
        start, end = s.pop("_span")
        owners = {int(k): v for k, v in s.pop("_owners").items()}
        rows = [r for t, r in self.samples if start <= t <= end + 0.5]
        if not rows:
            s["session"]["gpu"] = None
            return
        totals = {}
        for r in rows:
            for pid, v in r.items():
                g = owners.get(pid, "other")
                for key in (g, "session"):
                    acc = totals.setdefault(key, {"sm_pct": 0.0, "dec_pct": 0.0, "mem_mib": 0.0})
                    acc["sm_pct"] += v["sm"] / len(rows)
                    acc["dec_pct"] += v["dec"] / len(rows)
                    acc["mem_mib"] += v["fb"] / len(rows)
        totals = {g: {k: round(x, 1) for k, x in v.items()} for g, v in totals.items()}
        s["session"]["gpu"] = totals.get("session")
        for table in (s["sources"], s["infrastructure"]):
            for k, v in table.items():
                v["gpu"] = totals.get(k)
