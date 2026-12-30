#!/usr/bin/env python3
"""Local QEMU/KVM Ubuntu 26.04 development machine.

  vm.py setup                     check the host, fetch the image and create credentials
  vm.py provision                 build the base, plasma and blackswan images with Ansible
  vm.py start [--session S] [--size WxH] [--gui]
  vm.py stop
  vm.py connect [command...]      open SSH to the running guest
  vm.py test [--results DIR]      run the session tests on fresh overlays
  vm.py reset                     discard the working overlays
  vm.py clean                     remove everything under build/vm

State lives in build/vm. The guest password is in build/vm/password.
"""

import argparse
import hashlib
import json
import os
import re
import secrets
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
STATE = ROOT / "build/vm"
MANIFEST = json.loads((HERE / "packages.json").read_text())
CLOUD = STATE / "cloud.img"
KEY = STATE / "id_ed25519"
PID = STATE / "qemu.pid"
QMP = STATE / "qmp.sock"
USER = "blackswan"
PORT = 22260
DISK = "32G"
MIN_FREE = 25 * 10**9
SESSIONS = ("plasma", "blackswan")
FIRMWARE = Path("/usr/share/edk2/x64")
REPO = f"/home/{USER}/BlackSwanLinux"


def run(*cmd, **kw):
    subprocess.check_call([str(c) for c in cmd], **kw)


def sha256(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def fetch(url, dest):
    run("curl", "--fail", "--silent", "--show-error", "--location", "--proto", "=https", "--retry", "3", "-o", dest, url)


def setup():
    for tool in ("qemu-system-x86_64", "qemu-img", "ansible-playbook", "genisoimage", "ssh", "ssh-keygen",
                 "rsync", "curl", "openssl"):
        if not shutil.which(tool):
            sys.exit(f"{tool} is required")
    if not os.access("/dev/kvm", os.R_OK | os.W_OK):
        sys.exit("/dev/kvm is not accessible")
    STATE.mkdir(parents=True, exist_ok=True)
    os.chmod(STATE, 0o700)
    spec = MANIFEST["cloud_image"]
    base, name = spec["url"].rsplit("/", 1)
    if not CLOUD.exists():
        free = shutil.disk_usage(STATE).free
        if free < MIN_FREE:
            sys.exit(f"{free / 1e9:.0f} GB free; {MIN_FREE / 1e9:.0f} GB is needed")
        sums = STATE / "SHA256SUMS"
        fetch(f"{base}/SHA256SUMS", sums)
        published = {n.lstrip("*"): d for d, n in (l.split() for l in sums.read_text().splitlines() if l)}
        if published.get(name) != spec["sha256"]:
            sys.exit(f"published checksum of {name} does not match packages.json")
        part = STATE / "cloud.part"
        fetch(spec["url"], part)
        if sha256(part) != spec["sha256"]:
            part.unlink()
            sys.exit(f"{name} failed checksum verification")
        part.rename(CLOUD)
        os.chmod(CLOUD, 0o444)
    if not KEY.exists():
        run("ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-C", "blackswan-vm", "-f", KEY)
    password = STATE / "password"
    if not password.exists():
        password.write_text(secrets.token_hex(8) + "\n")
        os.chmod(password, 0o600)
    seed()
    print(f"VM state is in {STATE}")


def seed():
    d = STATE / "seed"
    d.mkdir(exist_ok=True)
    hashed = subprocess.check_output(["openssl", "passwd", "-6", "-stdin"],
                                     input=(STATE / "password").read_text(), text=True).strip()
    user_data = {
        "hostname": "blackswan-vm",
        "users": [{"name": USER, "groups": ["sudo"], "sudo": "ALL=(ALL) NOPASSWD:ALL", "shell": "/bin/bash",
                   "lock_passwd": False, "passwd": hashed,
                   "ssh_authorized_keys": [KEY.with_suffix(".pub").read_text().strip()]}],
        "ssh_pwauth": False,
        "package_update": False,
    }
    (d / "user-data").write_text("#cloud-config\n" + json.dumps(user_data, indent=2) + "\n")
    (d / "meta-data").write_text("instance-id: blackswan-vm\nlocal-hostname: blackswan-vm\n")
    run("genisoimage", "-quiet", "-output", STATE / "seed.iso", "-volid", "cidata", "-joliet", "-rock",
        d / "user-data", d / "meta-data")


def overlay(name, backing):
    path = STATE / f"{name}.qcow2"
    if not path.exists():
        run("qemu-img", "create", "-q", "-f", "qcow2", "-F", "qcow2", "-b", backing, path, DISK)
        shutil.copyfile(FIRMWARE / "OVMF_VARS.4m.fd", STATE / f"{name}.vars")
    return path


def running():
    try:
        pid = int(PID.read_text())
        os.kill(pid, 0)
        return pid
    except (FileNotFoundError, ValueError, ProcessLookupError):
        return None


def ssh_opts():
    return ["-i", str(KEY), "-p", str(PORT), "-o", f"UserKnownHostsFile={STATE / 'known_hosts'}",
            "-o", "StrictHostKeyChecking=accept-new", "-o", "IdentitiesOnly=yes", "-o", "LogLevel=ERROR",
            "-o", "ConnectTimeout=5", "-o", "ServerAliveInterval=15"]


def ssh(command, check=True, capture=False, timeout=None, log=None):
    cmd = ["ssh", *ssh_opts(), "-o", "BatchMode=yes", f"{USER}@127.0.0.1", command]
    if log:
        with open(log, "ab") as f:
            r = subprocess.run(cmd, stdout=f, stderr=subprocess.STDOUT, timeout=timeout, stdin=subprocess.DEVNULL)
    else:
        r = subprocess.run(cmd, capture_output=capture, text=True, timeout=timeout, stdin=subprocess.DEVNULL)
    if check and r.returncode:
        raise RuntimeError(f"guest command failed ({r.returncode}): {command}\n{r.stderr if capture else ''}")
    return r


def boot(disk, size="1280x720", gui=False):
    if running():
        sys.exit("a VM is already running; use vm.py stop")
    w, h = size.split("x")
    QMP.unlink(missing_ok=True)
    cmd = ["qemu-system-x86_64", "-name", "blackswan-vm", "-machine", "q35,accel=kvm", "-cpu", "host",
           "-smp", "4", "-m", "8G",
           "-drive", f"if=pflash,format=raw,readonly=on,file={FIRMWARE / 'OVMF_CODE.4m.fd'}",
           "-drive", f"if=pflash,format=raw,file={disk.with_suffix('.vars')}",
           "-drive", f"file={disk},if=virtio,format=qcow2,discard=unmap",
           "-drive", f"file={STATE / 'seed.iso'},if=virtio,format=raw,readonly=on",
           "-netdev", f"user,id=net0,hostfwd=tcp:127.0.0.1:{PORT}-:22", "-device", "virtio-net-pci,netdev=net0",
           "-vga", "none", "-device", f"virtio-vga,xres={w},yres={h}",
           "-device", "qemu-xhci", "-device", "usb-tablet", "-device", "virtio-rng-pci",
           "-display", "gtk" if gui else "none",
           "-serial", f"file:{STATE / 'serial.log'}",
           "-qmp", f"unix:{QMP},server=on,wait=off",
           "-pidfile", str(PID)]
    with open(STATE / "qemu.log", "wb") as log:
        subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, start_new_session=True)
    deadline = time.monotonic() + 180
    time.sleep(2)
    while time.monotonic() < deadline:
        if not running():
            sys.exit(f"QEMU exited: {(STATE / 'qemu.log').read_text()}")
        if ssh("true", check=False, capture=True).returncode == 0:
            return
        time.sleep(2)
    sys.exit(f"guest did not answer SSH; see {STATE / 'serial.log'}")


def qmp(command, **arguments):
    with socket.socket(socket.AF_UNIX) as s:
        s.connect(str(QMP))
        f = s.makefile("rw")
        f.readline()
        for c in ({"execute": "qmp_capabilities"}, {"execute": command, "arguments": arguments}):
            f.write(json.dumps(c) + "\n")
            f.flush()
            while True:
                reply = json.loads(f.readline())
                if "event" not in reply:
                    break
            if "error" in reply:
                raise RuntimeError(reply["error"])
        return reply["return"]


def screenshot(path):
    path = Path(path).resolve()
    path.parent.mkdir(parents=True, exist_ok=True)
    qmp("screendump", filename=str(path), format="png")
    return path


def keys(*names):
    qmp("send-key", keys=[{"type": "qcode", "data": n} for n in names])


def stop():
    pid = running()
    if not pid:
        return
    try:
        ssh("sudo systemctl poweroff", check=False, capture=True, timeout=15)
    except subprocess.TimeoutExpired:
        pass
    deadline = time.monotonic() + 60
    while running() and time.monotonic() < deadline:
        time.sleep(1)
    if running():
        os.kill(pid, 15)
        time.sleep(2)
    PID.unlink(missing_ok=True)


def sync():
    rsh = " ".join(["ssh", *ssh_opts()])
    run("rsync", "-a", "--delete", "--exclude", "/build/", "--exclude", "/.sandbox/", "--exclude", "/.git/",
        "--exclude", "__pycache__", "--exclude", "/wallpapers/", "--exclude", "/benchmarks/results/raw/",
        "-e", rsh, f"{ROOT}/", f"{USER}@127.0.0.1:{REPO}/")


def ansible(stage):
    inventory = STATE / "inventory"
    inventory.write_text(f"[vm]\nblackswan-vm ansible_host=127.0.0.1 ansible_port={PORT} ansible_user={USER} "
                         f"ansible_ssh_private_key_file={KEY}\n")
    env = dict(os.environ, ANSIBLE_CONFIG=str(ROOT / "provisioning/ansible.cfg"),
               ANSIBLE_LOCAL_TEMP=str(STATE / "ansible-tmp"), ANSIBLE_HOME=str(STATE / "ansible-home"),
               ANSIBLE_SSH_ARGS=f"-o UserKnownHostsFile={STATE / 'known_hosts'} -o StrictHostKeyChecking=accept-new "
                                "-o ControlMaster=auto -o ControlPersist=60s",
               ANSIBLE_SSH_CONTROL_PATH_DIR=str(STATE / "cp"), ANSIBLE_NOCOLOR="1", PYTHONWARNINGS="ignore")
    cmd = ["ansible-playbook", "-i", str(inventory), str(HERE / "site.yml"), "-e", f"stage={stage}",
           "-e", "vm_host=true", "-e", f"desktop_user={USER}", "-e", f"source_dir={REPO}"]
    log = STATE / f"provision-{stage}.log"
    log.unlink(missing_ok=True)
    for attempt in (1, 2):
        with open(log, "a") as f:
            start_at = f.tell()
            r = subprocess.run(cmd, env=env, stdout=f, stderr=subprocess.STDOUT, cwd=ROOT / "provisioning")
        output = log.read_bytes()[start_at:].decode(errors="replace")
        if r.returncode:
            sys.exit(f"provisioning {stage} failed; see {log}\n{output[-3000:]}")
        recap = re.search(r"blackswan-vm\s+:\s+ok=(\d+)\s+changed=(\d+)", output)
        print(f"{stage} pass {attempt}: {recap.group(0)}", flush=True)
    if int(recap.group(2)):
        sys.exit(f"provisioning {stage} is not idempotent; see {log}")
    return int(recap.group(2))


def provision():
    if not CLOUD.exists():
        sys.exit("run vm.py setup first")
    if running():
        sys.exit("stop the running VM first")
    report = {}
    base = STATE / "base.qcow2"
    if not base.exists():
        free = shutil.disk_usage(STATE).free
        if free < MIN_FREE:
            sys.exit(f"{free / 1e9:.0f} GB free; {MIN_FREE / 1e9:.0f} GB is needed")
        if not (STATE / "base-wip.qcow2").exists():
            (STATE / "known_hosts").unlink(missing_ok=True)
        disk = overlay("base-wip", CLOUD)
        boot(disk)
        try:
            ssh("cloud-init status --wait", check=False, capture=True)
            sync()
            report["base"] = ansible("base")
        finally:
            stop()
        finish("base-wip", "base")
    for stage in SESSIONS:
        if (STATE / f"{stage}.qcow2").exists():
            continue
        disk = overlay(f"{stage}-wip", base)
        boot(disk)
        try:
            sync()
            report[stage] = ansible(stage)
        finally:
            stop()
        finish(f"{stage}-wip", stage)
    if report:
        path = STATE / "provision.json"
        previous = json.loads(path.read_text())["second_pass_changes"] if path.exists() else {}
        path.write_text(json.dumps({"second_pass_changes": {**previous, **report}}, indent=2) + "\n")


def finish(wip, name):
    (STATE / f"{wip}.qcow2").rename(STATE / f"{name}.qcow2")
    (STATE / f"{wip}.vars").unlink()
    os.chmod(STATE / f"{name}.qcow2", 0o444)


def start(session, size, gui, fresh=False):
    image = STATE / f"{session}.qcow2"
    if not image.exists():
        sys.exit(f"{image.name} is missing; run vm.py provision")
    name = f"run-{session}"
    if fresh:
        discard(name)
    boot(overlay(name, image), size, gui)
    print(f"{session} VM running; vm.py connect opens SSH")


def discard(name):
    for suffix in (".qcow2", ".vars"):
        (STATE / f"{name}{suffix}").unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("mode", choices=["setup", "provision", "start", "stop", "connect", "test", "reset", "clean"])
    parser.add_argument("command", nargs="*")
    parser.add_argument("--session", choices=SESSIONS, default="blackswan")
    parser.add_argument("--size", default="1280x720")
    parser.add_argument("--gui", action="store_true", help="show the guest display in a window")
    parser.add_argument("--results", type=Path, help="directory for test results")
    parser.add_argument("--only", help="comma-separated test phases")
    args = parser.parse_args()
    mode = args.mode
    if mode == "setup":
        setup()
    elif mode == "provision":
        provision()
    elif mode == "start":
        if not re.fullmatch(r"\d+x\d+", args.size):
            parser.error("--size must be WxH")
        start(args.session, args.size, args.gui)
    elif mode == "stop":
        stop()
    elif mode == "connect":
        if not running():
            sys.exit("no VM is running")
        os.execvp("ssh", ["ssh", *ssh_opts(), f"{USER}@127.0.0.1", *args.command])
    elif mode == "test":
        sys.path.insert(0, str(ROOT / "experiments/vm"))
        import run_tests
        return run_tests.main(sys.modules[__name__], args.results, args.only)
    elif mode == "reset":
        stop()
        for s in SESSIONS:
            discard(f"run-{s}")
    elif mode == "clean":
        stop()
        if STATE.exists():
            shutil.rmtree(STATE)
    return 0


if __name__ == "__main__":
    sys.exit(main())
