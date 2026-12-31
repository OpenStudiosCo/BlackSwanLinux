#!/usr/bin/env python3
"""Check whether Appearance accent commands reach the KDE palette."""

import json
import os
import sys
import time
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "tests/desktop")]
import m33  # noqa: E402
from m33 import wait_for  # noqa: E402


def theme():
    return (m33.Suite.control if False else None)


def inner():
    args = SimpleNamespace(size="1280x720", debug=False, no_animations=False, demo=False, headless=True)
    s = m33.Suite(args)
    out = {}
    try:
        s.start()
        wait_for(lambda: s.control("layout").get("ok"), 8)
        before = s.control("theme")
        hex_reply = s.control("theme", "accent", "#3d7eff")
        wait_for(lambda: not ((s.control("theme") or {}).get("theme") or {}).get("applying"), 8)
        time.sleep(1.0)
        after_hex = s.control("theme")
        kde = Path(os.environ["XDG_CONFIG_HOME"], "kdeglobals").read_text()
        out = {
            "before_focus": before.get("theme", {}).get("colors", {}).get("focus"),
            "hex_reply_ok": hex_reply.get("ok"),
            "after_hex_focus": after_hex.get("theme", {}).get("colors", {}).get("focus"),
            "after_hex_accent": after_hex.get("theme", {}).get("colors", {}).get("accent"),
            "kdeglobals": [ln for ln in kde.splitlines() if "Accent" in ln or "ColorScheme" in ln
                           or ln.startswith("DecorationFocus") or ln.startswith("BackgroundNormal")],
        }
    except Exception as error:
        import traceback
        traceback.print_exc()
        out["error"] = f"{type(error).__name__}: {error}"
    finally:
        Path(os.environ["BLACKSWAN_RUN"], "accent.json").write_text(json.dumps(out, indent=2) + "\n")
        s.cleanup()
    print(json.dumps(out))
    return 1 if out.get("error") else 0


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--inside":
        sys.exit(inner())
    size = "1280x720"
    name = f"m361-accent-{time.strftime('%Y%m%d-%H%M%S')}"
    cmd = [sys.executable, str(ROOT / "tools/sandbox.py"), "kwin", "--name", name,
           "--size", size, "--env", "KDE_FULL_SESSION=true", "--setup", "src/platform/kwin/setup.sh",
           "--env", "QT_PLUGIN_PATH=/home/repo/build/workloads/monitor/plugins", "--timeout", "90", "--headless",
           "--", "python3", "/home/repo/experiments/m3.6.1-results/increment5/accent_probe.py", "--inside"]
    code = m33.m3.run_sandbox(cmd)
    produced = ROOT / ".sandbox" / name / "accent.json"
    dest = ROOT / "experiments/m3.6.1-results/increment5/accent-probe.json"
    if produced.exists():
        dest.write_text(produced.read_text())
        print(produced.read_text())
    sys.exit(code)
