"""Unit tests for benchmark validation, accounting and result handling.

Run with: python3 -m unittest discover benchmarks/tests
"""

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "benchmarks/scripts"), str(ROOT / "experiments/shared")]

import measure  # noqa: E402
import report  # noqa: E402
import results  # noqa: E402


def window(wid, pid, damage, title="w", offscreen=True):
    return {"id": wid, "pid": pid, "title": title, "geometry": [0, 0, 10, 10], "minimized": False,
            "fullscreen": False, "workspace": 0, "offscreen": offscreen, "damage": damage}


def listing(wid, pid, updates, ready=True):
    return {"id": wid, "pid": pid, "preview": {"ready": ready, "updates": updates, "shown": updates}}


def sample_for(mon0, mon1, pv0, pv1, sources, candidate="shell", seconds=2.0):
    t0, t1 = measure.preview_table(pv0, candidate), measure.preview_table(pv1, candidate)
    windows = measure.window_records(mon0, mon1, t0, t1, dict(sources), sources, seconds, True)
    group = {"cpu_pct": 1.0, "pss_mib": 1.0}
    return {
        "sources": {n: {"pid": p, **group, "windows": sorted(i for i, w in windows.items() if w["source"] == n)}
                    for p, n in sources.items()},
        "windows": windows,
        "infrastructure": {k: dict(group) for k in measure.INFRA},
        "background": dict(group),
        "session": dict(group),
        "seconds": seconds,
    }


class Readiness(unittest.TestCase):
    def clock(self):
        now = [0.0]
        return (lambda: now[0]), (lambda s: now.__setitem__(0, now[0] + s))

    def test_timeout_raises(self):
        clock, sleep = self.clock()
        table = {"a": {"ready": True}, "b": {"ready": False}}
        with self.assertRaises(report.PreviewTimeout) as caught:
            report.wait_for_previews(["a", "b", "c"], lambda: table, timeout=1, clock=clock, sleep=sleep)
        self.assertEqual(caught.exception.missing, ["b", "c"])

    def test_ready_returns(self):
        clock, sleep = self.clock()
        table = {"a": {"ready": True}}
        self.assertIs(report.wait_for_previews(["a"], lambda: table, clock=clock, sleep=sleep), table)


class Identity(unittest.TestCase):
    def setUp(self):
        self.sources = {50: "pair"}
        mon0 = {"clock": 0.0, "windows": [window("a", 50, 0, "one"), window("b", 50, 0, "two")]}
        mon1 = {"clock": 2.0, "windows": [window("a", 50, 120, "one"), window("b", 50, 20, "two")]}
        pv0 = [listing("a", 50, 0), listing("b", 50, 0)]
        pv1 = [listing("a", 50, 120), listing("b", 50, 20)]
        self.sample = sample_for(mon0, mon1, pv0, pv1, self.sources)

    def test_windows_sharing_a_pid_are_separate(self):
        w = self.sample["windows"]
        self.assertEqual(w["a"]["damage_per_s"], 60.0)
        self.assertEqual(w["b"]["damage_per_s"], 10.0)
        self.assertEqual(w["a"]["captured_frames_per_s"], 60.0)
        self.assertEqual(w["b"]["captured_frames_per_s"], 10.0)
        self.assertEqual(self.sample["sources"]["pair"]["windows"], ["a", "b"])
        flat = report.flatten(self.sample)
        self.assertEqual(flat["source.pair.window1.damage_per_s"], 10.0)

    def test_resources_counted_once(self):
        p0 = {50: ("app", 10, 0.0, 0.0), 51: ("child", 50, 0.0, 0.0), 60: ("kwin_wayland", 1, 0.0, 0.0)}
        p1 = {50: ("app", 10, 1.0, 0.0), 51: ("child", 50, 0.5, 0.0), 60: ("kwin_wayland", 1, 0.2, 0.0)}
        groups, owners, _ = measure.account(p0, p1, 2.0, self.sources, set(), 10, memory=lambda pid: 5.0)
        self.assertEqual(groups["pair"], {"cpu_pct": 75.0, "pss_mib": 10.0})
        self.assertEqual(owners[51], "pair")
        self.assertEqual(sum(g["cpu_pct"] for g in groups.values()), 85.0)

    def test_valid_live_sample(self):
        expected = {i: {"source": "pair", "animated": True} for i in ("a", "b")}
        self.assertEqual(report.validate(self.sample, "live", expected)["status"], report.OK)

    def test_stalled_preview_fails(self):
        self.sample["windows"]["b"]["captured_frames_per_s"] = 0.0
        expected = {i: {"source": "pair", "animated": True} for i in ("a", "b")}
        self.assertEqual(report.validate(self.sample, "live", expected)["status"], report.FAILED)

    def test_static_preview_needs_no_activity(self):
        self.sample["windows"]["b"]["captured_frames_per_s"] = 0.0
        expected = {"a": {"source": "pair", "animated": True}, "b": {"source": "pair", "animated": False}}
        self.assertEqual(report.validate(self.sample, "live", expected)["status"], report.OK)

    def test_missing_preview_fails(self):
        self.sample["windows"]["a"]["preview_listed"] = False
        expected = {"a": {"source": "pair", "animated": True}}
        self.assertEqual(report.validate(self.sample, "live", expected)["status"], report.FAILED)

    def test_missing_reports_are_incomplete(self):
        self.sample["sources"]["pair"].update(kind="gl", app_fps=None)
        self.assertEqual(report.validate(self.sample, "none", {})["status"], report.INCOMPLETE)

    def test_invalid_samples_are_excluded(self):
        good = dict(self.sample, status=report.OK)
        bad = {"status": report.FAILED, "problems": ["previews not ready"]}

        class NoGpu:
            def attach(self, s):
                pass

        out = report.finalise({"cases": [
            {"workload": "x", "visibility": "visible", "runs": {"live": [good, bad]}},
            {"workload": "y", "visibility": "visible", "runs": {"live": [good]}},
            {"workload": "z", "visibility": "visible", "unsupported": "no mpv"},
        ]}, NoGpu())
        self.assertEqual([c["workload"] for c in out["cases"]], ["y"])
        self.assertEqual(out["invalid"][0]["status"], report.FAILED)
        self.assertEqual(out["invalid"][0]["valid_samples"]["live"], "1/2")
        self.assertEqual(out["unsupported"][0]["status"], report.UNSUPPORTED)
        self.assertEqual(out["status"], report.FAILED)


class Compatibility(unittest.TestCase):
    def test_schema_1_is_mapped(self):
        path = ROOT / "experiments/m3.1-results/workloads/followup-heavy-swarm.json"
        before = path.read_bytes()
        data = report.load(path)
        self.assertEqual(data["upgraded_from"], 1)
        summary = data["candidates"]["shell"]["cases"][0]["summary"]["live"]
        self.assertIn("source.swarm-20000-c4000.app_fps", summary)
        self.assertIn("source.swarm-20000-c4000.window0.damage_per_s", summary)
        self.assertIn("source.swarm-20000-c4000.window0.captured_frames_per_s", summary)
        self.assertEqual(path.read_bytes(), before)

    def test_validity_manifest_matches_results(self):
        manifest = json.loads(report.VALIDITY.read_text())
        for entry in manifest["files"]:
            self.assertEqual(report.known_invalid((ROOT / entry["file"]).read_bytes()), entry["invalid"])

    def test_invalid_metrics_are_excluded_selectively(self):
        path = ROOT / "experiments/m3.2-results/capture-modes.json"
        before = path.read_bytes()
        raw = report.load(path, exclude=False)["candidates"]["scheduled"]["cases"][0]["summary"]
        clean = report.load(path)
        summary = clean["candidates"]["scheduled"]["cases"][0]["summary"]
        key = "source.probe.window0.wakeup_ms"
        self.assertIn(key, raw["live"])
        self.assertNotIn(key, summary["live"])
        self.assertEqual(summary["intermittent-1"][key], raw["intermittent-1"][key])
        self.assertEqual(summary["live"]["session.cpu_pct"], raw["live"]["session.cpu_pct"])
        self.assertEqual(clean["excluded_metrics"][0]["metric"], "wakeup_ms")
        self.assertEqual(path.read_bytes(), before)

        path = ROOT / "experiments/m3.2-results/methodology-check.json"
        case = report.load(path)["candidates"]["shell"]["cases"][0]
        age = f"source.{case['workload']}.window0.preview_age_ms"
        self.assertNotIn(age, case["summary"]["suspended"])
        self.assertIn(age, case["summary"]["live"])

    def test_dump_round_trips(self):
        value = {"a": [1, {"b": "c" * 200}], "d": None}
        self.assertEqual(json.loads(report.dump(value)), value)


class Protection(unittest.TestCase):
    def test_baselines_and_nested_directories(self):
        for d in ("experiments/m3-results", "experiments/m3.1-results/workloads",
                  "experiments/m3.1-results/workloads/new"):
            with self.assertRaises(results.ResultConflict):
                results.reserve(ROOT / d, "x.json")

    def test_existing_run_is_not_replaced(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = results.reserve(tmp, "run.json")
            results.write_new(out, "{}")
            with self.assertRaises(results.ResultConflict):
                results.reserve(tmp, "run.json")
            with self.assertRaises(FileExistsError):
                results.write_new(out, "[]")
            results.shots_for(Path(tmp) / "other.json").mkdir(parents=True)
            with self.assertRaises(results.ResultConflict):
                results.reserve(tmp, "other.json")


class BuildComponents(unittest.TestCase):
    def test_runs_build_only_what_they_use(self):
        import bench
        self.assertEqual(bench.components(["none"], "run"), ["workloads", "monitor"])
        self.assertNotIn("native", bench.components(["none", "shell", "scheduled"], "run"))
        self.assertIn("harness", bench.components(["shell"], "run"))
        self.assertNotIn("harness", bench.components(["scheduled"], "run"))
        self.assertIn("native", bench.components(["native-draw"], "run"))
        self.assertIn("native", bench.components(["shell"], "glfinish"))
        self.assertIn("native", bench.components())


if __name__ == "__main__":
    unittest.main()
