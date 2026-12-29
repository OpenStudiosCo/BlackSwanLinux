"""Launchers and in-session measurements for the 3D and video workloads."""

import json
import math
import os
import re
import shutil
import socket
import statistics
import subprocess
import threading
import time
from pathlib import Path

FIELD = {"light": 16, "medium": 1024, "heavy": 8192}
SOFTWARE_RENDERERS = ("llvmpipe", "softpipe", "swrast", "software", "swiftshader", "lavapipe")
MEDIA_PRESETS = ("h264-720p30", "h264-1080p30", "h264-1080p60", "hevc-2160p60", "vp9-1080p30", "av1-1080p30")


PROBES = {"probe": (), "probe-static": ("--static",), "probe-pair": ("--second-animated",)}


class Unsupported(Exception):
    pass


def percentile(values, q):
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, max(0, math.ceil(q * len(ordered)) - 1))]


def frame_times(values):
    if len(values) < 2:
        return None
    slow = sorted(values, reverse=True)[:max(1, len(values) // 100)]
    result = {
        "samples": len(values),
        "mean_ms": round(statistics.mean(values), 3),
        "p50_ms": round(percentile(values, 0.50), 3),
        "p95_ms": round(percentile(values, 0.95), 3),
        "p99_ms": round(percentile(values, 0.99), 3),
        "max_ms": round(max(values), 3),
    }
    if len(values) >= 100:
        result["low_1pct_fps"] = round(1000 / statistics.mean(slow), 1)
    return result


def classify(fps, frame_ms, cpu_ms, gpu_ms, target, vsync, refresh, cpu_pct):
    """Judge what limits an OpenGL workload from its own timings."""
    if not fps or frame_ms is None or fps < 1:
        return "undetermined"
    limit = target if target else (refresh if vsync else 0)
    if limit and fps >= 0.95 * limit:
        return "frame-limited"
    gpu = gpu_ms or 0
    cpu = cpu_ms or 0
    if cpu >= 0.6 * frame_ms and cpu >= 0.8 * gpu:
        return "cpu-bound"
    if gpu >= 0.6 * frame_ms and gpu > cpu:
        return "gpu-bound"
    if cpu >= 0.5 * frame_ms or (not limit and cpu_pct is not None and cpu_pct >= 80 and cpu > gpu):
        return "cpu-bound"
    return "undetermined"


def parse(name):
    """Turn a workload name into its launch parameters."""
    if name in PROBES:
        return {"kind": "probe", "mode": name}
    if name == "cube":
        return {"kind": "gl", "mode": "cube"}
    m = re.fullmatch(r"swarm-(\d+)(?:-c(\d+))?", name)
    if m:
        return {"kind": "gl", "mode": "swarm", "count": int(m[1]), "complexity": int(m[2] or 0)}
    m = re.fullmatch(r"field-(light|medium|heavy|\d+)", name)
    if m:
        key = m[1]
        return {"kind": "gl", "mode": "field", "complexity": FIELD.get(key, int(key) if key.isdigit() else 0)}
    m = re.fullmatch(r"video-([a-z0-9-]+)", name)
    if m and (m[1] in MEDIA_PRESETS or m[1] == "user"):
        return {"kind": "video", "preset": m[1]}
    raise ValueError(f"unknown workload {name!r}")


class App:
    windows = 1
    animated = True

    def __init__(self, repo, run, ident, size, software=False):
        self.repo, self.run, self.id, self.size, self.software = Path(repo), Path(run), ident, size, software
        self.proc = None
        self.info = {}

    def spawn(self, cmd, env=None):
        self.log = self.run / "logs" / f"bench-{self.id}.log"
        with open(self.log, "wb") as log:
            self.proc = subprocess.Popen(cmd, env=env or dict(os.environ), stdout=log, stderr=subprocess.STDOUT,
                                         stdin=subprocess.DEVNULL)

    @property
    def pid(self):
        return self.proc.pid

    def logtext(self):
        return self.log.read_text(errors="replace")

    def stop(self):
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(5)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait()


class GlApp(App):
    kind = "gl"

    def __init__(self, repo, run, ident, size, spec, fps=0, vsync=True, seed=1, instancing=True, software=False):
        super().__init__(repo, run, ident, size, software)
        self.spec, self.fps, self.vsync, self.seed, self.instancing = spec, fps, vsync, seed, instancing
        self.stats = self.run / f"gl-{ident}.jsonl"
        self.offset = 0
        self.events = []

    def start(self):
        binary = self.repo / "build/workloads/glwork"
        if not binary.exists():
            raise Unsupported("glwork is not built (needs a C++ compiler, CMake and Qt 6 OpenGL)")
        cmd = [str(binary), self.spec["mode"], "--id", self.id, "--size", f"{self.size[0]}x{self.size[1]}",
               "--fps", str(self.fps), "--vsync", "1" if self.vsync else "0", "--seed", str(self.seed),
               "--stats", str(self.stats)]
        for key in ("count", "complexity"):
            if key in self.spec:
                cmd += [f"--{key}", str(self.spec[key])]
        if not self.instancing:
            cmd.append("--no-instancing")
        env = dict(os.environ, QT_QPA_PLATFORM="wayland")
        env.pop("QT_PLUGIN_PATH", None)
        if self.software:
            env.update(LIBGL_ALWAYS_SOFTWARE="1", GALLIUM_DRIVER="llvmpipe")
            mesa = next(iter(Path("/usr/share/glvnd/egl_vendor.d").glob("*mesa*.json")), None)
            if mesa:
                env["__EGL_VENDOR_LIBRARY_FILENAMES"] = str(mesa)
        self.stats.unlink(missing_ok=True)
        self.spawn(cmd, env)
        deadline = time.monotonic() + 15
        while time.monotonic() < deadline:
            ready = next((e for e in self.read() if e["event"] == "ready"), None)
            if ready:
                self.info = {k: v for k, v in ready.items() if k not in ("event", "wall", "id")}
                return ready
            if self.proc.poll() is not None:
                break
            time.sleep(0.05)
        raise Unsupported(f"glwork did not start: {self.logtext().strip()[-300:]}")

    def read(self):
        if not self.stats.exists():
            return self.events
        with open(self.stats, "rb") as f:
            f.seek(self.offset)
            data = f.read()
        end = data.rfind(b"\n") + 1
        self.offset += end
        for line in data[:end].splitlines():
            self.events.append(json.loads(line))
        return self.events

    def begin(self):
        self.started = time.time()

    def halt(self):
        self.stopped = time.time()

    def end(self, cpu_pct):
        stop = self.stopped
        # Take the one-second reports whose midpoint falls inside the sample.
        time.sleep(max(0.0, stop + 0.6 - time.time()))
        blocks = [e for e in self.read() if e["event"] == "frames" and self.started <= e["wall"] - e["span"] / 2 <= stop]
        span = sum(e["span"] for e in blocks)
        frames = sum(e["count"] for e in blocks)
        times = [x for e in blocks for x in e["frame_ms"]]
        cpu = [x for e in blocks for x in e["cpu_ms"]]
        gpu = [x for e in blocks for x in e["gpu_ms"]]
        fps = frames / span if span else None
        cpu_ms = statistics.median(cpu) if cpu else None
        gpu_ms = statistics.median(gpu) if gpu else None
        frame_ms = statistics.mean(times) if times else None
        return {
            "app_fps": round(fps, 2) if fps is not None else None,
            "frame_time": frame_times(times),
            "cpu_submit_ms": round(cpu_ms, 4) if cpu_ms is not None else None,
            "gpu_render_ms": round(gpu_ms, 4) if gpu_ms is not None else None,
            "bound": classify(fps, frame_ms, cpu_ms, gpu_ms, self.fps, self.vsync, self.info.get("refresh") or 60, cpu_pct),
            "client_size": blocks[-1]["size"] if blocks else None,
        }

    def pulse(self, on):
        path = Path(str(self.stats) + ".pulse")
        if on:
            path.write_text("400")
        else:
            path.unlink(missing_ok=True)
        time.sleep(1.2)

    def pulses(self, since):
        return [(e["wall"], e["level"]) for e in self.read() if e["event"] == "pulse" and e["wall"] >= since]

    latency_reference = "client frame submission"


class MpvApp(App):
    kind = "video"

    def __init__(self, repo, run, ident, size, media, software=False, gpu_context=None):
        super().__init__(repo, run, ident, size, software)
        self.gpu_context = gpu_context
        self.media = Path(media)
        self.sock_path = self.run / f"mpv-{ident}.sock"
        self.tracer = None

    def start(self):
        if not shutil.which("mpv"):
            raise Unsupported("mpv is not installed")
        if not self.media.exists():
            raise Unsupported(f"missing media {self.media.name}")
        cmd = ["mpv", "--no-config", "--terminal=yes", "--loop-file=inf", "--keep-open=no",
               f"--hwdec={'no' if self.software else 'auto-safe'}", "--ao=null",
               "--no-border", f"--geometry={self.size[0]}x{self.size[1]}", "--keepaspect-window=no",
               "--force-window=yes", "--osc=no", "--osd-level=0", "--no-input-default-bindings",
               "--cursor-autohide=always", "--no-audio-display",
               "--msg-level=all=warn,vo=v,vd=v,cplayer=info",
               f"--input-ipc-server={self.sock_path}", f"--title=BlackSwanVideo {self.id}", str(self.media)]
        if self.gpu_context:
            cmd.insert(1, f"--gpu-context={self.gpu_context}")
        env = dict(os.environ)
        env.pop("DISPLAY", None)  # keep mpv from starting Xwayland
        self.spawn(cmd, env)
        deadline = time.monotonic() + 20
        while time.monotonic() < deadline and not self.sock_path.exists():
            if self.proc.poll() is not None:
                raise Unsupported(f"mpv exited: {self.logtext().strip()[-300:]}")
            time.sleep(0.05)
        self.sock = socket.socket(socket.AF_UNIX)
        self.sock.settimeout(5)
        self.sock.connect(str(self.sock_path))
        self.io = self.sock.makefile("rwb")
        self.seq = 0
        while time.monotonic() < deadline:
            if self.proc.poll() is not None:
                raise Unsupported(f"mpv exited: {self.logtext().strip()[-300:]}")
            pos = self.get("time-pos")
            if self.get("vo-configured") and pos:
                break
            time.sleep(0.1)
        else:
            raise Unsupported(f"playback did not start: {self.logtext().strip()[-300:]}")
        time.sleep(0.5)
        self.info = self.describe()
        return self.info

    def call(self, *command):
        self.seq += 1
        self.io.write(json.dumps({"command": list(command), "request_id": self.seq}).encode() + b"\n")
        self.io.flush()
        while True:
            line = self.io.readline()
            if not line:
                raise RuntimeError("mpv closed its control socket")
            reply = json.loads(line)
            if reply.get("request_id") == self.seq:
                return reply.get("data") if reply.get("error") == "success" else None

    def get(self, prop):
        return self.call("get_property", prop)

    def describe(self):
        log = self.logtext()
        renderer = None
        for pattern in (r"GL_RENDERER='([^']+)'", r"Device Name:\s*(.+)", r"GPU name:\s*(.+)"):
            m = re.search(pattern, log)
            if m:
                renderer = m[1].strip()
                break
        vo, ctx = self.get("current-vo"), self.get("current-gpu-context")
        hw = self.get("hwdec-current")
        params = self.get("video-dec-params") or {}
        notes = [line.strip() for line in log.splitlines()
                 if re.search(r"(?i)(falling back|fallback|software decoding|hardware decoding|failed to|could not)", line)
                 and "Command line" not in line]
        if renderer:
            accel = "software" if any(s in renderer.lower() for s in SOFTWARE_RENDERERS) else "hardware"
        elif vo in ("x11", "wlshm", "null", None):
            accel = "software"
        else:
            accel = "unknown"
        hw_active = bool(hw and hw != "no" and params.get("hw-pixelformat"))
        return {
            "player": self.get("mpv-version"),
            "media": self.media.name,
            "codec": self.get("video-format"),
            "decoder": self.get("current-tracks/video/decoder"),
            "hwdec": hw or "no",
            "hwdec_interop": self.get("hwdec-interop"),
            "hardware_decoding": hw_active,
            "decoder_pixelformat": params.get("pixelformat"),
            "video_size": [params.get("w"), params.get("h")],
            "container_fps": self.get("container-fps"),
            "video_output": vo,
            "gpu_context": ctx,
            "renderer": renderer,
            "acceleration": accel,
            "audio_output": self.get("current-ao"),
            "fallback_path": "none" if hw_active else ("software decoding requested" if self.software
                                                         else "hardware decoding unavailable; software decoding"),
            "log_notes": list(dict.fromkeys(notes))[:12],
        }

    def snapshot(self):
        return {
            "t": time.monotonic(), "pos": self.get("time-pos"),
            "vo_drops": self.get("frame-drop-count") or 0,
            "dec_drops": self.get("decoder-frame-drop-count") or 0,
            "delayed": self.get("vo-delayed-frame-count") or 0,
        }

    def begin(self):
        self.first = self.prev = self.snapshot()
        self.acc = {"vo_drops": 0, "dec_drops": 0, "delayed": 0, "advance": 0.0}
        self.sync, self.vf = [], []
        self.duration = self.get("duration") or 0
        self.running = threading.Event()
        self.poller = threading.Thread(target=self.poll, daemon=True)
        self.poller.start()

    def step(self):
        now = self.snapshot()
        for k in ("vo_drops", "dec_drops", "delayed"):
            d = now[k] - self.prev[k]
            self.acc[k] += d if d >= 0 else now[k]
        if now["pos"] is not None and self.prev["pos"] is not None:
            d = now["pos"] - self.prev["pos"]
            self.acc["advance"] += d if d >= 0 else d + self.duration
        self.prev = now

    def poll(self):
        while not self.running.is_set():
            self.step()
            a = self.get("avsync")
            if a is not None:
                self.sync.append(a * 1000)
            v = self.get("estimated-vf-fps")
            if v:
                self.vf.append(v)
            self.running.wait(0.25)

    def halt(self):
        self.running.set()
        self.poller.join()
        self.step()

    def end(self, cpu_pct):
        span = self.prev["t"] - self.first["t"]
        nominal = self.info.get("container_fps") or 0
        timeline = self.acc["advance"] * nominal / span if span else 0
        return {
            "nominal_fps": round(nominal, 2),
            "app_fps": None,
            "estimated_decoder_fps": round(timeline - self.acc["dec_drops"] / span, 2),
            "estimated_filter_fps": round(statistics.median(self.vf), 2) if self.vf else None,
            "realtime_ratio": round(self.acc["advance"] / span, 3),
            "estimated_output_fps": round(timeline - (self.acc["dec_drops"] + self.acc["vo_drops"]) / span, 2),
            "dropped_frames": self.acc["vo_drops"] + self.acc["dec_drops"],
            "decoder_dropped_frames": self.acc["dec_drops"],
            "delayed_frames": self.acc["delayed"],
            "avsync_ms": {
                "mean": round(statistics.mean(self.sync), 2),
                "max_abs": round(max(abs(x) for x in self.sync), 2),
            } if self.sync else None,
        }

    latency_reference = "player timeline position (includes player output latency)"

    def pulse(self, on):
        target = self.media.with_name(self.media.stem + "-latency.mkv") if on else self.media
        if not on:
            self.tracing.set()
            self.tracer.join()
        self.call("loadfile", str(target), "replace")
        deadline = time.monotonic() + 10
        time.sleep(0.5)
        while time.monotonic() < deadline and not (self.get("vo-configured") and self.get("time-pos")):
            time.sleep(0.05)
        time.sleep(0.8)
        if on:
            self.marks = []
            self.tracing = threading.Event()
            self.tracer = threading.Thread(target=self.trace, daemon=True)
            self.tracer.start()

    def trace(self):
        last = None
        while not self.tracing.is_set():
            pos = self.get("time-pos")
            now = time.time()
            if pos is not None:
                phase = pos % 1.0
                level = int(phase >= 0.5)
                if last is not None and level != last:
                    edge = 0.5 if level else 0.0
                    self.marks.append((now - (phase - edge), level))
                last = level
            time.sleep(0.002)

    def pulses(self, since):
        return [m for m in self.marks if m[0] >= since]

    def stop(self):
        super().stop()
        self.sock_path.unlink(missing_ok=True)


class ProbeApp(App):
    """The shared Qt Quick probe as a benchmark workload."""
    kind = "probe"
    latency_reference = "probe colour change"
    serial = 0

    def __init__(self, repo, run, ident, size, mode):
        super().__init__(repo, run, ident, size)
        self.mode = mode
        self.animated = mode != "probe-static"
        self.windows = 2 if mode == "probe-pair" else 1
        ProbeApp.serial += 1
        self.number = 1000 + ProbeApp.serial

    def start(self):
        from scenario import Probe
        self.probe = Probe(self.number, *PROBES[self.mode])
        self.proc = self.probe.proc
        event = self.probe.ready()
        api = event.get("graphicsApi")
        self.info = {"api": f"Qt Quick {api}", "platform": event.get("windowSystem"), "mode": self.mode,
                     "acceleration": "software" if api == "Software" else "hardware"}
        return self.info

    def begin(self):
        self.started = time.time()

    def halt(self):
        self.stopped = time.time()

    def end(self, cpu_pct):
        time.sleep(max(0.0, self.stopped + 0.6 - time.time()))
        blocks = [e for e in list(self.probe.events)
                  if e["event"] == "frames" and self.started <= e["wall"] - 0.5 <= self.stopped]
        if not blocks:
            return {"app_fps": None}
        first = statistics.mean(e["fps"] for e in blocks)
        out = {"app_fps": round(first, 2)}
        if self.windows == 2:
            second = statistics.mean(e.get("second_fps", 0) for e in blocks)
            out["app_fps"] = round(first + second, 2)
            title = f"BlackSwanProbe {self.number}"
            out["window_fps"] = {title: round(first, 2), title + "b": round(second, 2)}
        return out

    def stop(self):
        if self.proc:
            self.probe.stop()
            self.proc = None
