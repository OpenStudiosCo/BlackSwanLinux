"""Validation, aggregation and serialisation of benchmark results.

Schema 2 separates process-group resources (sources) from per-window
measurements (windows) and gives every sample and case a status. Schema 1
files from M3.1 can be read through load().
"""

import copy
import hashlib
import json
import statistics
import time
from pathlib import Path

SCHEMA = 2
OK, FAILED, INCOMPLETE, UNSUPPORTED = "ok", "failed", "incomplete", "unsupported"

METRICS = {
    "app_fps": {"unit": "frames/s", "kind": "measured",
                "source": "frames submitted by the workload itself (glwork swaps or probe frameSwapped); "
                          "unavailable for mpv and terminals"},
    "damage_per_s": {"unit": "notifications/s", "kind": "measured",
                     "source": "KWin EffectWindow::windowDamaged notifications for one window"},
    "captured_frames_per_s": {"unit": "frames/s", "kind": "measured",
                              "source": "PipeWire frames received by the shell for one window; "
                                        "unavailable for compositor-native previews"},
    "preview_updates_per_s": {"unit": "updates/s", "kind": "estimated",
                              "source": "shell: captured frames followed by a swap of the shell window; "
                                        "native-qml: thumbnail texture updates; native-draw: redraws after damage"},
    "display_presentation": {"unit": "frames/s", "kind": "unavailable",
                             "source": "the sandbox has no access to physical display scanout"},
    "estimated_decoder_fps": {"unit": "frames/s", "kind": "estimated",
                              "source": "mpv playback timeline advance multiplied by the stream frame rate, "
                                        "minus decoder drops"},
    "estimated_output_fps": {"unit": "frames/s", "kind": "estimated",
                             "source": "estimated_decoder_fps minus video output drops"},
    "preview_age_ms": {"unit": "ms", "kind": "measured",
                       "source": "time since the last frame shown by the preview was received, at the end of the sample; "
                                 "estimated for snapshots, where capture.age_kind is estimated"},
    "negotiation_ms": {"unit": "ms", "kind": "measured",
                       "source": "time from requesting a capture stream to its first frame"},
    "wakeup_ms": {"unit": "ms", "kind": "measured",
                  "source": "time from resuming capture to the frame accepted as new"},
    "idle_return_ms": {"unit": "ms", "kind": "measured",
                       "source": "time from suspending capture until hidden windows stop damaging for 0.5 s"},
    "cpu_pct": {"unit": "percent of one logical CPU core", "kind": "measured", "source": "/proc/<pid>/stat"},
    "pss_mib": {"unit": "MiB", "kind": "measured", "source": "/proc/<pid>/smaps_rollup"},
    "gpu": {"unit": "percent and MiB", "kind": "estimated",
            "source": "nvidia-smi pmon averages for the processes of this session"},
    "low_1pct_fps": {"unit": "frames/s", "kind": "measured",
                     "source": "reciprocal of the mean of the slowest 1% of frame times"},
    "avsync_ms": {"unit": "ms", "kind": "measured",
                  "source": "mpv avsync against the null audio output; the sandbox has no audio device"},
}


class PreviewTimeout(Exception):
    def __init__(self, missing, observed):
        super().__init__(f"previews not ready: {', '.join(missing)}")
        self.missing, self.observed = list(missing), observed


def wait_for_previews(required, listing, ready=lambda p: p["ready"], timeout=10.0, clock=time.monotonic,
                      sleep=time.sleep):
    """Wait until every required window has a usable preview, or raise PreviewTimeout."""
    deadline = clock() + timeout
    while True:
        table = listing()
        missing = [w for w in required if w not in table or not ready(table[w])]
        if not missing:
            return table
        if clock() >= deadline:
            raise PreviewTimeout(missing, {w: table.get(w) for w in missing})
        sleep(0.2)


def expectation(mode):
    """What a preview mode must show for a sample to be valid."""
    if mode == "none":
        return "none"
    if mode == "suspended":
        return "off"
    if mode == "cached":
        return "cached"
    if mode.startswith("intermittent"):
        return "intermittent"
    if mode == "scheduled":
        return "scheduled"
    return "live"


def validate(sample, mode, expected):
    """Mark a sample ok, failed or incomplete.

    expected maps each required window ID to {"source": name, "animated": bool}.
    """
    problems, status = [], OK

    def fail(text, level=FAILED):
        nonlocal status
        problems.append(text)
        if status == OK or level == FAILED:
            status = level

    windows = sample.get("windows", {})
    for name, src in sample["sources"].items():
        if src.get("exited"):
            fail(f"{name}: workload exited")
        if src.get("kind") in ("gl", "probe") and src.get("app_fps") is None:
            fail(f"{name}: no application frame reports", INCOMPLETE)
    want = expectation(mode)
    for wid, spec in expected.items():
        w = windows.get(wid)
        label = f"{spec['source']} {wid}"
        if w is None:
            fail(f"{label}: window disappeared")
            continue
        if want == "none":
            continue
        if not w.get("preview_listed"):
            fail(f"{label}: preview not listed")
            continue
        cap = w.get("capture") or {}
        if cap.get("state") == "failed" or cap.get("failures"):
            fail(f"{label}: capture failed")
            continue
        activity = w.get("captured_frames_per_s")
        if activity is None:
            activity = w.get("preview_updates_per_s") or 0
        if "mode_at_start" in cap:
            fail(f"{label}: capture mode changed during the sample", INCOMPLETE)
            continue
        kind = want
        if want == "scheduled":
            kind = {"live": "live", "limited": "live", "intermittent": "intermittent", "cached": "cached",
                    "suspended": "off"}.get(cap.get("mode"), "unknown")
            if kind == "unknown":
                fail(f"{label}: no scheduling decision")
                continue
        if kind == "off":
            if w["preview_ready"] or w["offscreen"]:
                fail(f"{label}: capture still active while suspended")
            continue
        if kind == "live":
            if not (w["preview_ready"] and w["preview_ready_at_start"]):
                fail(f"{label}: preview not ready")
            elif spec["animated"] and activity <= 0:
                fail(f"{label}: animated preview did not update")
            continue
        if cap.get("content") in (None, "none"):
            fail(f"{label}: no preview content")
            continue
        if kind == "cached":
            if w["offscreen"] or activity > 0:
                fail(f"{label}: capture active while cached")
        elif kind == "intermittent":
            period = cap.get("period_ms", 1000) / 1000
            if sample["seconds"] < 2 * period:
                fail(f"{label}: sample shorter than two refresh periods", INCOMPLETE)
            elif spec["animated"] and not cap.get("refreshes"):
                fail(f"{label}: no intermittent refresh produced a new frame")
    sample["status"] = status
    if problems:
        sample["problems"] = problems
    return sample


def valid(samples):
    return [s for s in samples if s.get("status", OK) == OK]


def spread(values):
    values = [v for v in values if v is not None]
    if not values:
        return None
    return {"median": round(statistics.median(values), 2), "min": round(min(values), 2), "max": round(max(values), 2),
            "stdev": round(statistics.stdev(values), 2) if len(values) > 1 else 0.0, "n": len(values)}


SOURCE_KEYS = ("app_fps", "gpu_render_ms", "cpu_submit_ms", "estimated_decoder_fps", "estimated_output_fps",
               "dropped_frames")
WINDOW_KEYS = ("damage_per_s", "captured_frames_per_s", "preview_updates_per_s", "preview_age_ms")
CAPTURE_KEYS = ("negotiation_ms", "wakeup_ms", "refreshes", "stale_refreshes", "streams", "fps")


def flatten(s):
    flat = {"session.cpu_pct": s["session"]["cpu_pct"], "session.pss_mib": s["session"]["pss_mib"]}

    def res(prefix, r):
        flat[f"{prefix}.cpu_pct"] = r["cpu_pct"]
        flat[f"{prefix}.pss_mib"] = r["pss_mib"]
        for k, v in (r.get("gpu") or {}).items():
            flat[f"{prefix}.gpu.{k}"] = v

    for k, v in (s["session"].get("gpu") or {}).items():
        flat[f"session.gpu.{k}"] = v
    for k, r in s["infrastructure"].items():
        res(k, r)
    flat["infrastructure.cpu_pct"] = round(sum(r["cpu_pct"] for r in s["infrastructure"].values()), 1)
    res("background", s["background"])
    if "glFinish_ms_per_s" in s:
        flat["glFinish_ms_per_s"] = s["glFinish_ms_per_s"]
        flat["glFinish_calls_per_s"] = s["glFinish_calls_per_s"]
    for k in ("captured_frames_per_s", "preview_updates_per_s"):
        if s.get("previews", {}).get(k) is not None:
            flat[f"previews.{k}"] = s["previews"][k]
    for name, r in s["sources"].items():
        p = f"source.{name}"
        res(p, r)
        for k in SOURCE_KEYS:
            if r.get(k) is not None:
                flat[f"{p}.{k}"] = r[k]
        ft = r.get("frame_time") or {}
        for k in ("p50_ms", "p99_ms", "low_1pct_fps"):
            if k in ft:
                flat[f"{p}.{k}"] = ft[k]
        if r.get("avsync_ms"):
            flat[f"{p}.avsync_ms"] = r["avsync_ms"]["mean"]
        # Window IDs differ between sessions, so summaries use a stable ordinal per source.
        wins = [s.get("windows", {})[i] for i in r.get("windows", [])]
        for n, w in enumerate(wins):
            q = f"{p}.window{n}"
            for k in WINDOW_KEYS:
                if w.get(k) is not None:
                    flat[f"{q}.{k}"] = w[k]
            if w.get("app_fps") is not None:
                flat[f"{q}.app_fps"] = w["app_fps"]
            for k in CAPTURE_KEYS:
                v = (w.get("capture") or {}).get(k)
                if isinstance(v, (int, float)) and v >= 0:
                    flat[f"{q}.{k}"] = v
    return flat


def summarise(samples):
    samples = valid(samples)
    flats = [flatten(s) for s in samples]
    keys = sorted({k for f in flats for k in f})
    out = {k: spread([f.get(k) for f in flats]) for k in keys}
    bounds = {}
    for s in samples:
        for name, r in s["sources"].items():
            if "bound" in r:
                bounds.setdefault(name, []).append(r["bound"])
    for name, b in bounds.items():
        out[f"source.{name}.bound"] = statistics.mode(b)
    return out


def delta(a, b):
    """Paired differences between repetitions that are valid in both modes."""
    pairs = [(flatten(x), flatten(y)) for x, y in zip(a, b)
             if x.get("status", OK) == OK and y.get("status", OK) == OK]
    if not pairs:
        return {}
    keys = [k for k in pairs[0][0] if k in pairs[0][1] and "preview" not in k and "captured" not in k]
    return {k: spread([x[k] - y[k] for x, y in pairs if x.get(k) is not None and y.get(k) is not None]) for k in keys}


def case_status(c):
    if "unsupported" in c:
        return UNSUPPORTED
    if "error" in c:
        return FAILED
    statuses = [s.get("status", OK) for runs in c.get("runs", {}).values() for s in runs]
    if not statuses:
        return INCOMPLETE
    if FAILED in statuses:
        return FAILED
    if INCOMPLETE in statuses:
        return INCOMPLETE
    return OK


def finalise(result, gpu):
    cases, software, unsupported, invalid = [], [], [], []
    for c in result.get("cases", []):
        if "runs" in c:
            for samples in c["runs"].values():
                for s in samples:
                    gpu.attach(s)
            c["summary"] = {m: summarise(v) for m, v in c["runs"].items()}
            c["valid_samples"] = {m: f"{len(valid(v))}/{len(v)}" for m, v in c["runs"].items()}
            if "suspended" in c["runs"]:
                for m in c["runs"]:
                    if m != "suspended":
                        c[f"{m}_minus_suspended"] = delta(c["runs"][m], c["runs"]["suspended"])
            if c.get("latency"):
                c["latency_summary"] = spread([x.get("median_ms") for x in c["latency"]])
        c["status"] = case_status(c)
        soft = any(a.get("acceleration") == "software" or
                   (a.get("hardware_decoding") is False) for a in c.get("apps", {}).values())
        if c["status"] == UNSUPPORTED:
            unsupported.append(c)
        elif c["status"] != OK:
            invalid.append(c)
        else:
            (software if soft else cases).append(c)
    if "cases" in result:
        result["cases"] = cases
        result["invalid"] = invalid
        result["unsupported"] = unsupported
        result["software_rendering"] = software
    result["status"] = FAILED if "error" in result or invalid else OK
    return result


def case_key(c):
    return (c["workload"], c["visibility"], c.get("count", 1))


def compare(results):
    """Deltas of each preview mode on each candidate against the unpreviewed session."""
    base = {case_key(c): c for c in results.get("none", {}).get("cases", [])}
    out = []
    for cand, r in results.items():
        if cand == "none":
            continue
        for c in r.get("cases", []):
            b = base.get(case_key(c))
            if not b or c.get("status", OK) != OK:
                continue
            row = {"candidate": cand, "workload": c["workload"], "visibility": c["visibility"]}
            if "count" in c:
                row["count"] = c["count"]
            for m in c["runs"]:
                d = {}
                for k, v in c["summary"][m].items():
                    ref = b["summary"]["none"].get(k)
                    if isinstance(v, dict) and isinstance(ref, dict):
                        d[k] = round(v["median"] - ref["median"], 2)
                row[f"{m}_minus_none"] = d
            out.append(row)
    return out


LEGACY = {"fps": "app_fps", "decoder_fps": "estimated_decoder_fps", "filter_fps": "estimated_filter_fps",
          "output_fps": "estimated_output_fps"}


def upgrade_sample(s, candidate):
    """Express a schema 1 sample in schema 2 terms."""
    s = copy.deepcopy(s)
    windows = {}
    for name, r in s["sources"].items():
        for old, new in LEGACY.items():
            if old in r:
                r[new] = r.pop(old)
        wid = f"legacy:{name}"
        w = {"source": name, **r.pop("window", {})}
        w["damage_per_s"] = r.pop("presented_fps", None)
        updates = r.pop("preview_updates_per_s", None)
        if "preview_ready" in r:
            w["preview_ready"] = r.pop("preview_ready")
            # Schema 1 stored captured PipeWire frames under the preview update name.
            w["captured_frames_per_s"] = updates if candidate == "shell" else None
            w["preview_updates_per_s"] = None if candidate == "shell" else updates
        windows[wid] = w
        r["windows"] = [wid]
    s["windows"] = windows
    if "previews" in s:
        total = s["previews"].pop("updates_per_s", None)
        s["previews"]["captured_frames_per_s" if candidate == "shell" else "preview_updates_per_s"] = total
    s["status"] = OK
    return s


VALIDITY = Path(__file__).resolve().parents[1] / "validity.json"


def known_invalid(raw, manifest=VALIDITY):
    """Validity rules recorded for a result file, matched by its SHA-256."""
    if not Path(manifest).exists():
        return []
    digest = hashlib.sha256(raw).hexdigest()
    for entry in json.loads(Path(manifest).read_text())["files"]:
        if entry["sha256"] == digest:
            return entry["invalid"]
    return []


def exclude_invalid(data, rules):
    """Remove annotated invalid metrics from a loaded result and recompute its summaries.

    A rule names a metric and may be limited to a candidate, to preview modes
    (modes) or to windows whose capture mode is outside except_capture_modes.
    """
    for rule in rules:
        metric = rule["metric"]
        for cand, r in data.get("candidates", {}).items():
            if rule.get("candidate", cand) != cand:
                continue
            for c in r.get("cases", []) + r.get("software_rendering", []) + r.get("invalid", []):
                if "runs" not in c:
                    continue
                for mode, samples in c["runs"].items():
                    if mode not in rule.get("modes", [mode]):
                        continue
                    for s in samples:
                        for w in s.get("windows", {}).values():
                            cap = w.get("capture") or {}
                            if cap.get("mode") in rule.get("except_capture_modes", ()):
                                continue
                            if metric in w:
                                w[metric] = None
                            cap.pop(metric, None)
                c["summary"] = {m: summarise(v) for m, v in c["runs"].items()}
                for m in c["runs"]:
                    if f"{m}_minus_suspended" in c:
                        c[f"{m}_minus_suspended"] = delta(c["runs"][m], c["runs"]["suspended"])
    if rules:
        data["excluded_metrics"] = rules
    return data


def load(path, exclude=True):
    """Read a combined benchmark result of either schema in schema 2 form.

    Metrics listed as invalid in benchmarks/validity.json are removed unless
    exclude is false. The file itself is never changed.
    """
    raw = Path(path).read_bytes()
    data = json.loads(raw)
    if data.get("schema", 1) >= SCHEMA:
        return exclude_invalid(data, known_invalid(raw)) if exclude else data
    for cand, r in data.get("candidates", {}).items():
        for c in r.get("cases", []) + r.get("software_rendering", []):
            if "runs" not in c:
                continue
            c["runs"] = {m: [upgrade_sample(s, cand) for s in v] for m, v in c["runs"].items()}
            c["summary"] = {m: summarise(v) for m, v in c["runs"].items()}
            for m in c["runs"]:
                if f"{m}_minus_suspended" in c:
                    c[f"{m}_minus_suspended"] = delta(c["runs"][m], c["runs"]["suspended"])
            c["status"] = OK
    data["schema"] = SCHEMA
    data["upgraded_from"] = 1
    data["against_none"] = compare(data.get("candidates", {}))
    return exclude_invalid(data, known_invalid(raw)) if exclude else data


def dump(value, depth=0):
    """JSON with one line per leaf object, keeping large result files readable and compact."""
    flat = json.dumps(value, separators=(",", ":"))
    if len(flat) <= 160 or not isinstance(value, (dict, list)) or not value:
        return flat + ("\n" if depth == 0 else "")
    pad = " " * (depth + 1)
    if isinstance(value, dict):
        items = [f"{pad}{json.dumps(k)}:{dump(v, depth + 1)}" for k, v in value.items()]
        body = "{\n" + ",\n".join(items) + "\n" + " " * depth + "}"
    else:
        items = [pad + dump(v, depth + 1) for v in value]
        body = "[\n" + ",\n".join(items) + "\n" + " " * depth + "]"
    return body + ("\n" if depth == 0 else "")
