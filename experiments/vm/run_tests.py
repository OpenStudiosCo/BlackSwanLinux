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
    "blackswan-lifecycle": ("blackswan", "1280x720", "lifecycle"),
    "integration": ("blackswan", "1280x720", None),
    "desktop-suites": ("blackswan", "1280x720", None),
}
# Phases run only when named, for measurements outside the regular validation.
EXTRA = {
    "optional-integration": ("blackswan", "1280x720", None),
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
    reboot(vm)


def reboot(vm):
    boot_id = vm.ssh("cat /proc/sys/kernel/random/boot_id", capture=True).stdout
    vm.ssh("sudo systemctl reboot", check=False, capture=True, timeout=30)
    deadline = time.monotonic() + 180
    while time.monotonic() < deadline:
        time.sleep(3)
        r = vm.ssh("cat /proc/sys/kernel/random/boot_id", check=False, capture=True)
        if r.returncode == 0 and r.stdout != boot_id:
            return
    raise RuntimeError("guest did not reboot")


def build_tests(vm):
    """Build the test helpers once the session has started, with limited parallelism."""
    vm.ssh("for i in $(seq 60); do pgrep -x blackswan-shell >/dev/null && break; sleep 1; done; sleep 10",
           capture=True, timeout=120)
    vm.ssh(f"cd {vm.REPO} && cmake -S experiments/custom-shell -B build/custom-shell -DBLACKSWAN_TESTS=ON "
           "&& cmake --build build/custom-shell --parallel 2", capture=True, timeout=900)


def integration(vm):
    out = {}
    build_tests(vm)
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


def desktop_suites(vm):
    """The desktop suites in guest sandboxes. Animations are forced on only for suites that test them."""
    suites = (("m33", "test", "presentation-test", True), ("m331", "test", "m331-test", True),
              ("m340", "test", "m340-test", True), ("m341", "capture", "m341-capture", False),
              ("m342", "scripts", "m342-scripts", False), ("m342", "animations", "m342-animations", True),
              ("m342", "display", "m342-display", False))
    out = {}
    build_tests(vm)
    for script, mode, result, animated in suites:
        name = f"{script}-{mode}"
        log = vm.STATE / f"test-{name}.log"
        log.unlink(missing_ok=True)
        env = "KWIN_EFFECTS_FORCE_ANIMATIONS=1 " if animated else ""
        command = (f"cd {vm.REPO} && {env}experiments/custom-shell/{script}.py {mode} --headless --no-build "
                   "--results /tmp/vm-results")
        r = vm.ssh(command, check=False, log=log, timeout=2400)
        out[name] = {"ok": r.returncode == 0, "forced_animations": animated}
        got = vm.ssh(f"cat /tmp/vm-results/{result}-1280x720.json", check=False, capture=True)
        if got.returncode == 0:
            out[name]["result"] = json.loads(got.stdout)
        if r.returncode:
            out[name]["output"] = log.read_text(errors="replace")[-3000:]
        print(f"{'PASS' if r.returncode == 0 else 'FAIL'} {name}", flush=True)
    r = vm.ssh(f"cd {vm.REPO} && experiments/custom-shell/m342.py boundaries", check=False, capture=True)
    out["m342-boundaries"] = {"ok": r.returncode == 0, "output": r.stdout[-1500:]}
    return {"phase": "desktop-suites", "checks": out}


def lifecycle(vm, session, shots):
    first = drive(vm, session, "lifecycle", shots)
    reboot(vm)
    second = drive(vm, session, "rebooted", shots)
    first.setdefault("checks", {}).update(second.get("checks", {}))
    if "error" in second:
        first.setdefault("error", second["error"])
    first["rebooted_logs"] = second.get("logs")
    return first


def optional_integration(vm, session, shots):
    """Install the optional integration packages on this overlay and measure the result."""
    sys.path.insert(0, str(ROOT / "provisioning"))
    import requirements
    names = " ".join(requirements.packages(groups=["integration"]))
    vm.ssh(f"sudo apt-get update -qq && sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -qq "
           f"--no-install-recommends {names}", capture=True, timeout=900)
    reboot(vm)
    result = drive(vm, session, "footprint", shots)
    result["phase"] = "optional-integration"
    return result


def main(vm, results, only=None):
    results = Path(results) if results else vm.STATE / "results" / time.strftime("%Y%m%d-%H%M%S")
    names = only.split(",") if only else list(PHASES)
    phases = {**PHASES, **EXTRA}
    unknown = [n for n in names if n not in phases]
    if unknown:
        sys.exit(f"unknown phases: {', '.join(unknown)}")
    targets = {n: result_files.reserve_or_exit(results, f"{n}.json") for n in names}
    shots = vm.STATE / "shots" / time.strftime("%Y%m%d-%H%M%S")
    failed = []
    for name in names:
        session, size, phase = phases[name]
        print(f"== {name}", flush=True)
        vm.start(session, size, False, fresh=True)
        try:
            vm.sync()
            prepare(vm, phase)
            if name == "blackswan-lifecycle":
                result = lifecycle(vm, session, shots)
            elif name == "desktop-suites":
                result = desktop_suites(vm)
            elif name == "optional-integration":
                result = optional_integration(vm, session, shots)
            else:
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
