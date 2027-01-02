#!/usr/bin/env python3
"""Shared automated-testing campaign budget.

Independent isolated and nested test invocations share one campaign. Starting
another command, changing suites or launching another subprocess does not reset
elapsed time. Parallel jobs consume the same wall-clock budget.

The clock accumulates while at least one budgeted job is running and pauses
when none are, so owner inspection, source editing and waiting for instructions
are exempt. Human-operated review desktops are not budgeted unless automated
tests or benchmarks are actively running against them.

Runtime state lives in `.sandbox/testing-campaign.json` and is not committed.
Exit status 75 means the campaign budget is exhausted. It is distinct from a
functional test failure and from the sandbox session timeout status 124.

Continuation after exhaustion requires:

    python3 tools/test_budget.py continue --approve

There is no automatic unlimited mode and no cooldown that renews the budget.
"""

from __future__ import annotations

import argparse
import fcntl
import json
import os
import signal
import sys
import time
import uuid
from contextlib import contextmanager
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
DEFAULT_STATE = REPO / ".sandbox" / "testing-campaign.json"
DEFAULT_LIMIT = 3600.0
DEFAULT_WARN = 2700.0
DEFAULT_EXPENSIVE = 3300.0
BUDGET_EXIT = 75
POLL_SECONDS = 0.25


class BudgetExhausted(Exception):
    """Raised when a budgeted job cannot start because the campaign is spent."""


class Clock:
    def wall(self):
        return time.time()

    def mono(self):
        return time.monotonic()


class SimulatedClock(Clock):
    def __init__(self, wall=1_000_000.0, mono=0.0):
        self._wall = float(wall)
        self._mono = float(mono)

    def wall(self):
        return self._wall

    def mono(self):
        return self._mono

    def advance(self, seconds):
        self._wall += float(seconds)
        self._mono += float(seconds)


def state_path():
    override = os.environ.get("BLACKSWAN_TEST_BUDGET_STATE")
    return Path(override) if override else DEFAULT_STATE


def injectable():
    path = state_path()
    try:
        return path.resolve() != DEFAULT_STATE.resolve()
    except OSError:
        return path != DEFAULT_STATE


def limits():
    if not injectable():
        return DEFAULT_LIMIT, DEFAULT_WARN, DEFAULT_EXPENSIVE
    limit = float(os.environ.get("BLACKSWAN_TEST_BUDGET_LIMIT", DEFAULT_LIMIT))
    warn = float(os.environ.get("BLACKSWAN_TEST_BUDGET_WARN", limit * 0.75))
    expensive = float(os.environ.get("BLACKSWAN_TEST_BUDGET_EXPENSIVE", limit * (55.0 / 60.0)))
    return limit, warn, expensive


def pid_alive(pid):
    try:
        os.kill(int(pid), 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except (TypeError, ValueError, OSError):
        return False
    return True


def lock_path(path):
    return path.with_suffix(path.suffix + ".lock")


class StateBox:
    def __init__(self, state):
        self.state = state


@contextmanager
def locked_state(path=None, create=True):
    path = Path(path or state_path())
    path.parent.mkdir(parents=True, exist_ok=True)
    lock_file = lock_path(path)
    with open(lock_file, "a+", encoding="utf-8") as handle:
        fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
        box = StateBox(read_state(path))
        try:
            yield path, box
        finally:
            if box.state is not None and (create or path.exists()):
                write_state(path, box.state)
            fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


def read_state(path):
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise BudgetExhausted(f"testing campaign state is unreadable: {error}") from error
    if not isinstance(data, dict) or "id" not in data:
        raise BudgetExhausted("testing campaign state is invalid")
    return data


def write_state(path, state):
    if state is None:
        return
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def new_campaign(clock, limit):
    now_wall = clock.wall()
    return {
        "id": uuid.uuid4().hex,
        "status": "active",
        "created_wall": now_wall,
        "accumulated": 0.0,
        "limit": float(limit),
        "active_started_wall": None,
        "active_started_mono": None,
        "heartbeat_wall": now_wall,
        "warn_emitted": False,
        "expensive_stopped": False,
        "exhausted_emitted": False,
        "extension": 0,
        "jobs": {},
        "completed": [],
        "incomplete": [],
        "owner_notices": [],
    }


def elapsed_of(state, clock):
    extra = 0.0
    if state.get("jobs") and state.get("active_started_wall") is not None:
        wall_extra = max(0.0, clock.wall() - float(state["active_started_wall"]))
        extra = wall_extra
        started_mono = state.get("active_started_mono")
        owner = state.get("mono_owner")
        if started_mono is not None and owner == os.getpid():
            extra = max(extra, max(0.0, clock.mono() - float(started_mono)))
    return float(state.get("accumulated") or 0.0) + extra


def pause_if_idle(state, clock):
    live = {}
    for job_id, job in list((state.get("jobs") or {}).items()):
        if pid_alive(job.get("pid")):
            live[job_id] = job
        else:
            state.setdefault("incomplete", []).append({
                "id": job_id,
                "command": job.get("command"),
                "reason": "interrupted",
                "wall": clock.wall(),
            })
    state["jobs"] = live
    if live:
        return
    if state.get("active_started_wall") is not None:
        heartbeat = float(state.get("heartbeat_wall") or state["active_started_wall"])
        state["accumulated"] = float(state.get("accumulated") or 0.0) + max(
            0.0, heartbeat - float(state["active_started_wall"]))
        state["active_started_wall"] = None
        state["active_started_mono"] = None
        state["mono_owner"] = None
    state["heartbeat_wall"] = clock.wall()


def snapshot(clock=None, path=None):
    clock = clock or Clock()
    path = Path(path or state_path())
    if not path.exists():
        limit, warn, expensive = limits()
        return {
            "present": False,
            "status": "idle",
            "elapsed": 0.0,
            "limit": limit,
            "remaining": limit,
            "warn_at": warn,
            "expensive_at": expensive,
            "expensive_stopped": False,
            "exhausted": False,
        }
    with locked_state(path) as (_, box):
        if box.state is None or box.state.get("status") == "ended":
            limit, warn, expensive = limits()
            return {
                "present": False,
                "status": "idle",
                "elapsed": 0.0,
                "limit": limit,
                "remaining": limit,
                "warn_at": warn,
                "expensive_at": expensive,
                "expensive_stopped": False,
                "exhausted": False,
            }
        pause_if_idle(box.state, clock)
        return describe(box.state, clock)


def describe(state, clock):
    limit, warn, expensive = limits()
    campaign_limit = float(state.get("limit") or limit)
    elapsed = elapsed_of(state, clock)
    remaining = max(0.0, campaign_limit - elapsed)
    exhausted = state.get("status") == "exhausted" or elapsed >= campaign_limit
    return {
        "present": True,
        "id": state.get("id"),
        "status": "exhausted" if exhausted else state.get("status", "active"),
        "elapsed": round(elapsed, 3),
        "limit": campaign_limit,
        "remaining": round(remaining, 3),
        "warn_at": warn,
        "expensive_at": expensive,
        "warn_emitted": bool(state.get("warn_emitted")),
        "expensive_stopped": bool(state.get("expensive_stopped") or elapsed >= expensive),
        "exhausted": exhausted,
        "jobs": sorted((state.get("jobs") or {}).keys()),
        "completed": list(state.get("completed") or []),
        "incomplete": list(state.get("incomplete") or []),
        "extension": int(state.get("extension") or 0),
        "owner_notices": list(state.get("owner_notices") or []),
    }


def emit(message, state=None):
    print(f"testing-budget: {message}", file=sys.stderr, flush=True)
    if state is not None:
        notices = state.setdefault("owner_notices", [])
        notices.append({"wall": time.time(), "message": message})
        state["owner_notices"] = notices[-20:]


def apply_thresholds(state, clock):
    limit, warn, expensive = limits()
    campaign_limit = float(state.get("limit") or limit)
    elapsed = elapsed_of(state, clock)
    remaining = max(0.0, campaign_limit - elapsed)
    if elapsed >= warn and not state.get("warn_emitted"):
        state["warn_emitted"] = True
        emit(
            f"warning at {elapsed:.1f}s of {campaign_limit:.0f}s; "
            f"remaining {remaining:.1f}s; completed {len(state.get('completed') or [])}; "
            f"running {len(state.get('jobs') or {})}; incomplete {len(state.get('incomplete') or [])}",
            state,
        )
    if elapsed >= expensive and not state.get("expensive_stopped"):
        state["expensive_stopped"] = True
        emit(
            f"stop scheduling expensive scenarios at {elapsed:.1f}s; "
            f"preserving evidence and finishing bounded in-flight work",
            state,
        )
    if elapsed >= campaign_limit:
        state["status"] = "exhausted"
        if not state.get("exhausted_emitted"):
            state["exhausted_emitted"] = True
            emit(
                f"budget exhausted after {elapsed:.1f}s. Automated testing stopped. "
                "Preserve results and request owner approval with "
                "`python3 tools/test_budget.py continue --approve` before continuing.",
                state,
            )
        return "exhausted"
    if state.get("expensive_stopped"):
        return "stop-expensive"
    if state.get("warn_emitted"):
        return "warn"
    return "ok"


def ensure_can_start(clock=None, path=None):
    clock = clock or Clock()
    path = Path(path or state_path())
    limit, _, _ = limits()
    with locked_state(path) as (_, box):
        state = box.state
        if state is None or state.get("status") == "ended":
            return
        pause_if_idle(state, clock)
        apply_thresholds(state, clock)
        if state.get("status") == "exhausted" or elapsed_of(state, clock) >= float(state.get("limit") or limit):
            state["status"] = "exhausted"
            raise BudgetExhausted(
                "testing campaign budget is exhausted; "
                "run `python3 tools/test_budget.py continue --approve` after owner approval"
            )


def begin(command, pid, clock=None, path=None):
    clock = clock or Clock()
    path = Path(path or state_path())
    limit, _, _ = limits()
    job_id = f"{pid}-{uuid.uuid4().hex[:8]}"
    with locked_state(path) as (_, box):
        if box.state is None or box.state.get("status") == "ended":
            box.state = new_campaign(clock, limit)
        state = box.state
        pause_if_idle(state, clock)
        apply_thresholds(state, clock)
        if state.get("status") == "exhausted" or elapsed_of(state, clock) >= float(state.get("limit") or limit):
            state["status"] = "exhausted"
            raise BudgetExhausted(
                "testing campaign budget is exhausted; "
                "run `python3 tools/test_budget.py continue --approve` after owner approval"
            )
        if not state.get("jobs"):
            state["active_started_wall"] = clock.wall()
            state["active_started_mono"] = clock.mono()
            state["mono_owner"] = os.getpid()
        state.setdefault("jobs", {})[job_id] = {
            "pid": int(pid),
            "owner": os.getpid(),
            "command": command if isinstance(command, str) else " ".join(str(part) for part in command),
            "started_wall": clock.wall(),
        }
        state["heartbeat_wall"] = clock.wall()
        remaining = max(0.0, float(state.get("limit") or limit) - elapsed_of(state, clock))
    return job_id, remaining


def poll(job_id, clock=None, path=None):
    clock = clock or Clock()
    path = Path(path or state_path())
    with locked_state(path) as (_, box):
        state = box.state
        if state is None:
            return "ok", DEFAULT_LIMIT
        pause_if_idle(state, clock)
        state["heartbeat_wall"] = clock.wall()
        action = apply_thresholds(state, clock)
        remaining = max(0.0, float(state.get("limit") or limits()[0]) - elapsed_of(state, clock))
        if job_id not in (state.get("jobs") or {}) and action != "exhausted":
            return action, remaining
        return action, remaining


def finish(job_id, returncode, clock=None, path=None, incomplete=False, reason=None):
    clock = clock or Clock()
    path = Path(path or state_path())
    with locked_state(path) as (_, box):
        state = box.state
        if state is None:
            return
        job = (state.get("jobs") or {}).pop(job_id, None)
        state["heartbeat_wall"] = clock.wall()
        record = {
            "id": job_id,
            "command": None if job is None else job.get("command"),
            "returncode": returncode,
            "wall": clock.wall(),
        }
        if incomplete or returncode == BUDGET_EXIT:
            record["reason"] = reason or "budget"
            state.setdefault("incomplete", []).append(record)
        else:
            state.setdefault("completed", []).append(record)
        pause_if_idle(state, clock)
        apply_thresholds(state, clock)


def remaining_budget(clock=None, path=None):
    info = snapshot(clock=clock, path=path)
    return float(info["remaining"])


def allow_expensive(clock=None, path=None):
    info = snapshot(clock=clock, path=path)
    return not info["exhausted"] and not info["expensive_stopped"]


def job_blocked(expensive=False, clock=None, path=None):
    info = snapshot(clock=clock, path=path)
    if info["exhausted"]:
        return "exhausted"
    if expensive and info["expensive_stopped"]:
        return "stop-expensive"
    return None


def terminate_owned(proc, grace=5.0):
    if proc.poll() is not None:
        return proc.returncode
    try:
        os.killpg(proc.pid, signal.SIGTERM)
    except ProcessLookupError:
        try:
            proc.terminate()
        except ProcessLookupError:
            return proc.poll()
    deadline = time.monotonic() + grace
    while proc.poll() is None and time.monotonic() < deadline:
        time.sleep(0.05)
    if proc.poll() is None:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            try:
                proc.kill()
            except ProcessLookupError:
                pass
        try:
            proc.wait(timeout=2)
        except Exception:
            pass
    return proc.poll()


def wait_owned(proc, command, timeout=0, clock=None, path=None, on_tick=None, review=False):
    """Wait for a campaign-owned process, enforcing the shared budget."""
    if review:
        return proc.wait()
    clock = clock or Clock()
    try:
        job_id, remaining = begin(command, proc.pid, clock=clock, path=path)
    except BudgetExhausted as error:
        terminate_owned(proc)
        emit(str(error))
        return BUDGET_EXIT
    started = clock.mono()
    session_timeout = float(timeout or 0)
    try:
        while True:
            try:
                code = proc.wait(timeout=POLL_SECONDS)
                finish(job_id, code, clock=clock, path=path)
                return code
            except Exception as error:
                if error.__class__.__name__ != "TimeoutExpired":
                    raise
            if on_tick is not None:
                tick = on_tick()
                if tick is not None:
                    finish(job_id, tick, clock=clock, path=path)
                    return tick
            action, remaining = poll(job_id, clock=clock, path=path)
            if action == "exhausted":
                terminate_owned(proc)
                finish(job_id, BUDGET_EXIT, clock=clock, path=path, incomplete=True, reason="budget")
                return BUDGET_EXIT
            if session_timeout and clock.mono() - started >= session_timeout:
                terminate_owned(proc)
                finish(job_id, 124, clock=clock, path=path, incomplete=True, reason="timeout")
                return 124
    except BaseException:
        terminate_owned(proc)
        finish(job_id, BUDGET_EXIT, clock=clock, path=path, incomplete=True, reason="cancelled")
        raise


def cap_timeout_argv(argv, remaining):
    if remaining is None:
        return list(argv)
    argv = list(argv)
    remaining = max(0.1, float(remaining))
    if "--timeout" in argv:
        index = argv.index("--timeout")
        if index + 1 < len(argv):
            try:
                current = float(argv[index + 1])
            except ValueError:
                current = 0.0
            if current <= 0 or remaining < current:
                argv[index + 1] = str(remaining)
            return argv
    argv.extend(["--timeout", str(remaining)])
    return argv


def continue_campaign(approve, seconds=None, clock=None, path=None):
    if not approve:
        raise SystemExit("continuation requires explicit owner approval: continue --approve")
    clock = clock or Clock()
    path = Path(path or state_path())
    extra = float(seconds if seconds is not None else DEFAULT_LIMIT)
    if extra <= 0:
        raise SystemExit("continuation budget must be positive")
    if not injectable() and extra > DEFAULT_LIMIT:
        extra = DEFAULT_LIMIT
    with locked_state(path) as (_, box):
        state = box.state
        if state is None or state.get("status") == "ended":
            raise SystemExit("no exhausted campaign is waiting for continuation")
        pause_if_idle(state, clock)
        elapsed = elapsed_of(state, clock)
        if state.get("status") != "exhausted" and elapsed < float(state.get("limit") or DEFAULT_LIMIT):
            raise SystemExit("campaign is not exhausted; continuation is unnecessary")
        state["status"] = "active"
        state["limit"] = elapsed + extra
        state["warn_emitted"] = False
        state["expensive_stopped"] = False
        state["exhausted_emitted"] = False
        state["extension"] = int(state.get("extension") or 0) + 1
        emit(f"owner-approved continuation {state['extension']}: further {extra:.0f}s", state)
        return describe(state, clock)


def end_campaign(approve, clock=None, path=None):
    if not approve:
        raise SystemExit("ending a campaign requires explicit owner approval: end --approve")
    clock = clock or Clock()
    path = Path(path or state_path())
    with locked_state(path) as (_, box):
        state = box.state
        if state is None:
            return {"status": "idle"}
        pause_if_idle(state, clock)
        if state.get("jobs"):
            raise SystemExit("cannot end a campaign while budgeted jobs are still running")
        state["status"] = "ended"
        emit("campaign ended by owner approval", state)
        return describe(state, clock)


def interactive_review_command(command):
    if not command:
        return True
    text = " ".join(str(part) for part in command)
    markers = (
        "--inside run",
        "review_session.py",
        "--leave-running",
        "--mode run",
    )
    return any(marker in text for marker in markers)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="mode", required=True)
    sub.add_parser("status", help="print the current campaign snapshot")
    cont = sub.add_parser("continue", help="grant a further bounded budget after exhaustion")
    cont.add_argument("--approve", action="store_true", help="explicit owner approval")
    cont.add_argument("--seconds", type=float, help="override the further budget; default 3600")
    end = sub.add_parser("end", help="close the current campaign so a later test starts a new one")
    end.add_argument("--approve", action="store_true", help="explicit owner approval")
    args = parser.parse_args(argv)
    if args.mode == "status":
        print(json.dumps(snapshot(), indent=2))
        return 0
    if args.mode == "continue":
        print(json.dumps(continue_campaign(args.approve, args.seconds), indent=2))
        return 0
    print(json.dumps(end_campaign(args.approve), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
