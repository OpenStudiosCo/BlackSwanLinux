"""Keep benchmark sessions from running at the same time on one machine."""

import fcntl
import os
import subprocess
from contextlib import contextmanager
from pathlib import Path

LOCK = Path(os.environ.get("XDG_RUNTIME_DIR") or "/tmp") / f"blackswan-bench-{os.getuid()}.lock"


def active_sessions():
    try:
        out = subprocess.run(["systemctl", "--user", "list-units", "--type=scope", "--state=active",
                              "--plain", "--no-legend", "blackswan-*"],
                             capture_output=True, text=True, timeout=5).stdout
    except (OSError, subprocess.TimeoutExpired):
        return []
    return [line.split()[0] for line in out.splitlines() if line.strip()]


@contextmanager
def exclusive(label):
    handle = open(LOCK, "a+")
    try:
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            handle.seek(0)
            raise SystemExit(f"another benchmark is running: {handle.read().strip() or 'unknown'}")
        running = active_sessions()
        if running:
            raise SystemExit(f"a sandbox session is already active: {', '.join(running)}")
        handle.seek(0)
        handle.truncate()
        handle.write(f"{label} (pid {os.getpid()})\n")
        handle.flush()
        yield
    finally:
        handle.close()
