"""File-based control channel between the M3 harness and a preview taskbar.

The taskbar polls $BLACKSWAN_RUN/m3/command for one line "<seq> <verb> args"
and answers with $BLACKSWAN_RUN/m3/reply-<seq>.json. Observation events, when
enabled, are appended to $BLACKSWAN_RUN/m3/events.jsonl.
"""

import itertools
import json
import os
import time
from pathlib import Path


class Control:
    def __init__(self):
        self.dir = Path(os.environ["BLACKSWAN_RUN"]) / "m3"
        self.dir.mkdir(exist_ok=True)
        self.seq = itertools.count(1)
        self.aliases = {}

    def __call__(self, verb, *args, timeout=10.0):
        seq = next(self.seq)
        line = " ".join([str(seq), verb, *map(str, args)])
        tmp = self.dir / "command.tmp"
        tmp.write_text(line + "\n")
        tmp.rename(self.dir / "command")
        reply = self.dir / f"reply-{seq}.json"
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if reply.exists():
                data = json.loads(reply.read_text())
                reply.unlink()
                return data
            time.sleep(0.01)
        leftover = ""
        command = self.dir / "command"
        if command.exists():
            leftover = command.read_text(errors="replace").strip()
        runtime = Path(os.environ.get("BLACKSWAN_RUN", "/run/blackswan")) / "runtime.json"
        runtime_age = "absent"
        if runtime.exists():
            runtime_age = f"{time.time() - runtime.stat().st_mtime:.1f}s"
        raise TimeoutError(
            f"taskbar did not answer {line!r}; leftover_command={leftover!r}; runtime_age={runtime_age}"
        )

    def wait_ready(self, timeout=30.0):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            try:
                return self("list", timeout=1.0)
            except TimeoutError:
                pass
        raise RuntimeError("taskbar control channel never answered")

    def windows(self):
        return self("list")["windows"]

    def find(self, title, pixels=False):
        pid = self.aliases.get(title)
        for window in self("list", *(["pixels"] if pixels else []))["windows"]:
            if pid is not None:
                if window["pid"] == pid and not (title.startswith("BlackSwanProbe") and window["title"].endswith("b")):
                    return window
            elif window["title"] == title or window["title"].startswith(title + " "):
                return window
        return None

    def wait(self, title, predicate=lambda w: w is not None, timeout=8.0):
        deadline = time.monotonic() + timeout
        window = None
        while time.monotonic() < deadline:
            window = self.find(title)
            if predicate(window):
                return window
            time.sleep(0.1)
        return window

    def act(self, verb, window, *args):
        reply = self(verb, window["id"], *args)
        if not reply.get("ok"):
            raise RuntimeError(f"{verb} failed: {reply}")
        return reply

    def events(self):
        path = self.dir / "events.jsonl"
        if not path.exists():
            return []
        return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
