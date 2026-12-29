"""Host side of vm.py test. Each phase runs on a fresh overlay."""

import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments/shared"))
import results as result_files  # noqa: E402

PHASES = {
    "plasma-footprint": ("plasma", "1280x720", "footprint"),
    "blackswan-footprint": ("blackswan", "1280x720", "footprint"),
    "plasma-session": ("plasma", "1280x720", "session"),
    "blackswan-session": ("blackswan", "1280x720", "session"),
    "blackswan-1080p": ("blackswan", "1920x1080", "session --brief"),
    "blackswan-flight": ("blackswan", "1280x720", "flight"),
    "blackswan-nolock": ("blackswan", "1280x720", "nolock"),
    "blackswan-monitor": ("blackswan", "1280x720", "monitor"),
    "integration": ("blackswan", "1280x720", None),
}
KEEP = ("blackswan-1280x720-previews", "blackswan-1920x1080-previews", "blackswan-1280x720-locked",
        "plasma-1280x720-previews", "plasma-1280x720-locked", "blackswan-1280x720-cube", "blackswan-1280x720-video", "blackswan-1280x720-greeter",
        "blackswan-1280x720-menu")


def pixels(path, points):
    if not points:
        return []
    from PIL import Image
    with Image.open(path) as image:
        image = image.convert("RGB")
        return [list(image.getpixel(tuple(p))) for p in points]


def click(vm, x, y, size):
    w, h = size

    def send(events):
        vm.qmp("input-send-event", events=events)
    send([{"type": "abs", "data": {"axis": "x", "value": x * 32767 // w}},
          {"type": "abs", "data": {"axis": "y", "value": y * 32767 // h}}])
    time.sleep(0.3)
    for down in (True, False):
        send([{"type": "btn", "data": {"down": down, "button": "left"}}])
        time.sleep(0.1)
    send([{"type": "abs", "data": {"axis": "x", "value": 0}}, {"type": "abs", "data": {"axis": "y", "value": 0}}])


def drive(vm, session, phase, shots):
    cmd = ["ssh", *vm.ssh_opts(), "-o", "BatchMode=yes", f"{vm.USER}@127.0.0.1",
           f"python3 -u {vm.REPO}/experiments/vm/session_test.py {session} {phase}"]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    result = None
    for line in proc.stdout:
        if line.startswith("@host "):
            req = json.loads(line[6:])
            reply = {}
            if req["action"] == "screenshot":
                path = vm.screenshot(shots / f"{req['name']}.png")
                reply["pixels"] = pixels(path, req["points"])
            elif req["action"] == "keys":
                vm.keys(*req["keys"])
            elif req["action"] == "click":
                click(vm, req["x"], req["y"], req["size"])
            proc.stdin.write(json.dumps(reply) + "\n")
            proc.stdin.flush()
        elif line.startswith("@result "):
            result = json.loads(line[8:])
        else:
            print(line, end="", flush=True)
    proc.wait()
    return result or {"session": session, "phase": phase, "error": f"guest test exited with {proc.returncode}"}


def prepare(vm, phase):
    """Change the session launcher of this disposable overlay and reboot into it."""
    setting = {"nolock": "BLACKSWAN_KWIN_ARGS=--no-lockscreen",
               "flight": "KWIN_EFFECTS_FORCE_ANIMATIONS=1",
               "monitor": f"QT_PLUGIN_PATH={vm.REPO}/build/workloads/monitor/plugins"}.get(phase)
    if not setting:
        return
    vm.ssh(f"sudo sed -i '1a export {setting}' /usr/local/bin/blackswan-session")
    boot_id = vm.ssh("cat /proc/sys/kernel/random/boot_id", capture=True).stdout
    vm.ssh("sudo systemctl reboot", check=False, capture=True, timeout=30)
    deadline = time.monotonic() + 180
    while time.monotonic() < deadline:
        time.sleep(3)
        r = vm.ssh("cat /proc/sys/kernel/random/boot_id", check=False, capture=True)
        if r.returncode == 0 and r.stdout != boot_id:
            return
    raise RuntimeError("guest did not reboot")


def integration(vm):
    out = {}
    steps = {
        "unit-tests": "experiments/shared/build.py tests",
        "benchmark-tests": "python3 -m unittest discover benchmarks/tests",
        "scenario-minimize": "experiments/shared/scenario.py kwin minimize --headless --name vm-minimize",
        "m32-test": "experiments/custom-shell/m32.py test --headless --no-build --results /tmp/vm-results",
        "m341-test": "experiments/custom-shell/m341.py test --headless --no-build --results /tmp/vm-results",
        "m341-persist": "experiments/custom-shell/m341.py persist --headless --no-build --results /tmp/vm-results",
    }
    for name, command in steps.items():
        log = vm.STATE / f"test-{name}.log"
        log.unlink(missing_ok=True)
        r = vm.ssh(f"cd {vm.REPO} && {command}", check=False, log=log, timeout=900)
        out[name] = {"ok": r.returncode == 0, "output": log.read_text(errors="replace")[-1500:]}
        print(f"{'PASS' if r.returncode == 0 else 'FAIL'} {name}", flush=True)
    for name, path in (("scenario-minimize", f"{vm.REPO}/.sandbox/vm-minimize/scenario.json"),
                       ("m32-test", "/tmp/vm-results/scheduled-test.json"),
                       ("m341-test", "/tmp/vm-results/m341-test-1280x720.json"),
                       ("m341-persist", "/tmp/vm-results/m341-persist-1280x720.json")):
        r = vm.ssh(f"cat {path}", check=False, capture=True)
        if r.returncode == 0:
            out[name]["result"] = json.loads(r.stdout)
            del out[name]["output"]
    return {"phase": "integration", "checks": out}


def main(vm, results, only=None):
    results = Path(results) if results else vm.STATE / "results" / time.strftime("%Y%m%d-%H%M%S")
    names = only.split(",") if only else list(PHASES)
    unknown = [n for n in names if n not in PHASES]
    if unknown:
        sys.exit(f"unknown phases: {', '.join(unknown)}")
    targets = {n: result_files.reserve_or_exit(results, f"{n}.json") for n in names}
    shots = vm.STATE / "shots" / time.strftime("%Y%m%d-%H%M%S")
    failed = []
    for name in names:
        session, size, phase = PHASES[name]
        print(f"== {name}", flush=True)
        vm.start(session, size, False, fresh=True)
        try:
            vm.sync()
            prepare(vm, phase)
            result = drive(vm, session, phase, shots) if phase else integration(vm)
        finally:
            vm.stop()
            vm.discard(f"run-{session}")
        result_files.write_new(targets[name], json.dumps(result, indent=2) + "\n")
        bad = [k for k, v in result.get("checks", {}).items() if not v["ok"]]
        if bad or "error" in result:
            failed.append(name)
            print(f"{name} failed: {result.get('error') or ', '.join(bad)}", flush=True)
    for shot in KEEP:
        source, dest = shots / f"{shot}.png", results / "screenshots" / f"{shot}.png"
        if source.exists() and not dest.exists():
            result_files.copy_new(source, dest)
    print(f"results in {results}")
    return 1 if failed else 0
