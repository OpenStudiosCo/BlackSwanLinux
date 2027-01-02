#!/usr/bin/env python3
"""Focused tests for the shared testing campaign budget and tier selection."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import test_budget  # noqa: E402
import test_tiers  # noqa: E402


def write_partial(path):
    Path(path).write_text("partial-result\n", encoding="utf-8")


class BudgetLibraryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "campaign.json"
        self.clock = test_budget.SimulatedClock()
        self.env = {
            "BLACKSWAN_TEST_BUDGET_STATE": str(self.path),
            "BLACKSWAN_TEST_BUDGET_LIMIT": "60",
            "BLACKSWAN_TEST_BUDGET_WARN": "45",
            "BLACKSWAN_TEST_BUDGET_EXPENSIVE": "55",
        }
        self._old = {key: os.environ.get(key) for key in self.env}
        os.environ.update(self.env)

    def tearDown(self):
        for key, value in self._old.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        self.tmp.cleanup()

    def test_warning_and_expensive_thresholds(self):
        job, _ = test_budget.begin(["unit"], os.getpid(), clock=self.clock, path=self.path)
        self.clock.advance(45)
        action, _ = test_budget.poll(job, clock=self.clock, path=self.path)
        self.assertEqual(action, "warn")
        snap = test_budget.snapshot(clock=self.clock, path=self.path)
        self.assertTrue(snap["warn_emitted"])
        self.assertFalse(snap["expensive_stopped"])
        self.clock.advance(10)
        action, _ = test_budget.poll(job, clock=self.clock, path=self.path)
        self.assertEqual(action, "stop-expensive")
        self.assertFalse(test_budget.allow_expensive(clock=self.clock, path=self.path))
        self.assertEqual(test_budget.job_blocked(expensive=True, clock=self.clock, path=self.path),
                         "stop-expensive")
        self.assertIsNone(test_budget.job_blocked(expensive=False, clock=self.clock, path=self.path))
        test_budget.finish(job, 0, clock=self.clock, path=self.path)

    def test_shared_sequential_accounting(self):
        first, _ = test_budget.begin(["one"], os.getpid(), clock=self.clock, path=self.path)
        self.clock.advance(12)
        test_budget.finish(first, 0, clock=self.clock, path=self.path)
        idle = test_budget.snapshot(clock=self.clock, path=self.path)
        self.clock.advance(30)
        paused = test_budget.snapshot(clock=self.clock, path=self.path)
        self.assertAlmostEqual(paused["elapsed"], idle["elapsed"], places=3)
        mid = test_budget.snapshot(clock=self.clock, path=self.path)
        self.assertGreaterEqual(mid["elapsed"], 11.9)
        second, remaining = test_budget.begin(["two"], os.getpid(), clock=self.clock, path=self.path)
        self.assertLess(remaining, 49)
        self.clock.advance(8)
        test_budget.finish(second, 0, clock=self.clock, path=self.path)
        snap = test_budget.snapshot(clock=self.clock, path=self.path)
        self.assertGreaterEqual(snap["elapsed"], 19.9)
        self.assertEqual(len(snap["completed"]), 2)

    def test_parallel_jobs_share_wall_clock(self):
        first, _ = test_budget.begin(["a"], os.getpid(), clock=self.clock, path=self.path)
        second, _ = test_budget.begin(["b"], os.getpid(), clock=self.clock, path=self.path)
        self.clock.advance(10)
        snap = test_budget.snapshot(clock=self.clock, path=self.path)
        self.assertGreaterEqual(snap["elapsed"], 9.9)
        self.assertLess(snap["elapsed"], 15)
        test_budget.finish(first, 0, clock=self.clock, path=self.path)
        test_budget.finish(second, 0, clock=self.clock, path=self.path)

    def test_exhaustion_requires_explicit_continuation(self):
        job, _ = test_budget.begin(["long"], os.getpid(), clock=self.clock, path=self.path)
        self.clock.advance(60)
        action, _ = test_budget.poll(job, clock=self.clock, path=self.path)
        self.assertEqual(action, "exhausted")
        test_budget.finish(job, test_budget.BUDGET_EXIT, clock=self.clock, path=self.path, incomplete=True)
        with self.assertRaises(test_budget.BudgetExhausted):
            test_budget.begin(["again"], os.getpid(), clock=self.clock, path=self.path)
        with self.assertRaises(SystemExit):
            test_budget.continue_campaign(False, clock=self.clock, path=self.path)
        snap = test_budget.continue_campaign(True, seconds=60, clock=self.clock, path=self.path)
        self.assertEqual(snap["status"], "active")
        self.assertEqual(snap["extension"], 1)
        job, remaining = test_budget.begin(["continued"], os.getpid(), clock=self.clock, path=self.path)
        self.assertGreater(remaining, 50)
        test_budget.finish(job, 0, clock=self.clock, path=self.path)

    def test_no_automatic_renewal_after_idle(self):
        job, _ = test_budget.begin(["long"], os.getpid(), clock=self.clock, path=self.path)
        self.clock.advance(60)
        test_budget.poll(job, clock=self.clock, path=self.path)
        test_budget.finish(job, test_budget.BUDGET_EXIT, clock=self.clock, path=self.path, incomplete=True)
        self.clock.advance(120)
        with self.assertRaises(test_budget.BudgetExhausted):
            test_budget.ensure_can_start(clock=self.clock, path=self.path)
        with self.assertRaises(SystemExit):
            test_budget.end_campaign(False, clock=self.clock, path=self.path)

    def test_stale_jobs_pause_without_reset(self):
        job, _ = test_budget.begin(["stale"], 999999, clock=self.clock, path=self.path)
        state = json.loads(self.path.read_text(encoding="utf-8"))
        state["jobs"][job]["pid"] = 999999
        state["heartbeat_wall"] = self.clock.wall() + 7
        self.path.write_text(json.dumps(state), encoding="utf-8")
        snap = test_budget.snapshot(clock=self.clock, path=self.path)
        self.assertEqual(snap["jobs"], [])
        self.assertGreaterEqual(snap["elapsed"], 6.9)
        self.assertTrue(snap["incomplete"])
        later, remaining = test_budget.begin(["next"], os.getpid(), clock=self.clock, path=self.path)
        self.assertLess(remaining, 54)
        test_budget.finish(later, 0, clock=self.clock, path=self.path)

    def test_partial_results_are_recorded_separately(self):
        job, _ = test_budget.begin(["partial"], os.getpid(), clock=self.clock, path=self.path)
        test_budget.finish(job, test_budget.BUDGET_EXIT, clock=self.clock, path=self.path,
                           incomplete=True, reason="budget")
        snap = test_budget.snapshot(clock=self.clock, path=self.path)
        self.assertEqual(snap["completed"], [])
        self.assertEqual(snap["incomplete"][0]["reason"], "budget")


class TierSelectionTests(unittest.TestCase):
    def test_default_click_counts(self):
        self.assertEqual(test_tiers.click_count("quick"), 20)
        self.assertEqual(test_tiers.click_count("standard"), 100)
        self.assertEqual(test_tiers.click_count("extended"), 500)
        self.assertEqual(test_tiers.click_count("quick", override=7), 7)
        self.assertEqual(test_tiers.click_count("standard", smoke=True), 0)

    def test_extended_requires_explicit_request(self):
        self.assertEqual(test_tiers.select_tier("quick"), "quick")
        self.assertEqual(test_tiers.select_tier("standard"), "standard")
        with self.assertRaises(ValueError):
            test_tiers.select_tier("extended")
        self.assertEqual(test_tiers.select_tier("extended", owner_extended=True), "extended")

    def test_replay_window_is_bounded(self):
        self.assertEqual(test_tiers.replay_window(444), (436, 444))
        self.assertEqual(test_tiers.replay_window(3), (0, 3))

    def test_review_commands_are_exempt(self):
        self.assertTrue(test_budget.interactive_review_command([]))
        self.assertTrue(test_budget.interactive_review_command(
            ["python3", "/home/repo/tests/desktop/m3962.py", "--inside", "run", "--size", "1920x1080"]))
        self.assertFalse(test_budget.interactive_review_command(
            ["python3", "/home/repo/tests/desktop/m3962.py", "--inside", "test"]))


@unittest.skipIf(os.environ.get("BLACKSWAN_ISOLATED") == "1",
                 "outer isolated enforcement is launched from the host harness")
class BudgetEnforcementTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "campaign.json"
        self.env = os.environ.copy()
        self.env.update({
            "BLACKSWAN_TEST_BUDGET_STATE": str(self.path),
            "BLACKSWAN_TEST_BUDGET_LIMIT": "6",
            "BLACKSWAN_TEST_BUDGET_WARN": "1.0",
            "BLACKSWAN_TEST_BUDGET_EXPENSIVE": "4.5",
        })

    def tearDown(self):
        self.tmp.cleanup()

    def isolated(self, command, timeout=15):
        return subprocess.run(
            [sys.executable, str(ROOT / "tools/isolated.py"), "--", *command],
            env=self.env, capture_output=True, text=True, timeout=timeout,
        )

    def test_warning_and_shared_sequential_campaign(self):
        first = self.isolated([sys.executable, "-c", "import time; time.sleep(1.2)"])
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertIn("testing-budget: warning", first.stderr)
        second = self.isolated([sys.executable, "-c", "print('second')"])
        self.assertEqual(second.returncode, 0, second.stderr)
        snap = json.loads(self.path.read_text(encoding="utf-8"))
        self.assertGreaterEqual(snap["accumulated"], 1.1)
        self.assertGreaterEqual(len(snap["completed"]), 2)

    def test_parallel_accounting_and_unrelated_process(self):
        unrelated = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(20)"])
        try:
            procs = [
                subprocess.Popen(
                    [sys.executable, str(ROOT / "tools/isolated.py"), "--",
                     sys.executable, "-c", "import time; time.sleep(1.2)"],
                    env=self.env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                )
                for _ in range(2)
            ]
            codes = []
            for proc in procs:
                proc.communicate(timeout=20)
                codes.append(proc.returncode)
            self.assertTrue(all(code in (0, test_budget.BUDGET_EXIT) for code in codes), codes)
            self.assertIsNone(unrelated.poll())
            snap = json.loads(self.path.read_text(encoding="utf-8"))
            self.assertLess(snap.get("accumulated", 0) + 0.01, 4.0)
        finally:
            unrelated.terminate()
            unrelated.wait(timeout=5)

    def test_child_cancellation_partial_results_and_exhaustion(self):
        self.env["BLACKSWAN_TEST_BUDGET_LIMIT"] = "2.5"
        command = [
            sys.executable, "-c",
            "import os, time; from pathlib import Path; "
            "Path(os.environ['BLACKSWAN_RUN'], 'partial.txt').write_text('kept\\n'); "
            "time.sleep(20)",
        ]
        result = self.isolated(command, timeout=20)
        self.assertEqual(result.returncode, test_budget.BUDGET_EXIT, result.stderr)
        run_dir = None
        for line in result.stderr.splitlines():
            if line.startswith("isolated: "):
                run_dir = Path(line.split(" ", 1)[1].strip())
        self.assertIsNotNone(run_dir)
        self.assertTrue((run_dir / "partial.txt").exists())
        self.assertEqual((run_dir / "partial.txt").read_text(encoding="utf-8"), "kept\n")
        blocked = self.isolated([sys.executable, "-c", "print('nope')"])
        self.assertEqual(blocked.returncode, test_budget.BUDGET_EXIT)
        denied = subprocess.run(
            [sys.executable, str(ROOT / "tools/test_budget.py"), "continue"],
            env=self.env, capture_output=True, text=True,
        )
        self.assertNotEqual(denied.returncode, 0)
        approved = subprocess.run(
            [sys.executable, str(ROOT / "tools/test_budget.py"), "continue", "--approve",
             "--seconds", "5"],
            env=self.env, capture_output=True, text=True,
        )
        self.assertEqual(approved.returncode, 0, approved.stderr)
        resumed = self.isolated([sys.executable, "-c", "print('continued')"])
        self.assertEqual(resumed.returncode, 0, resumed.stderr)

    def test_review_session_detection_does_not_require_desktop(self):
        self.assertTrue(test_budget.interactive_review_command(
            ["python3", "session.py", "--leave-running"]))


if __name__ == "__main__":
    unittest.main()
