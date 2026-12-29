#!/usr/bin/env python3
"""Install the built module and a profile that loads it into the sandbox home.

Runs inside the sandbox through sandbox.py --setup. The stock standard profile
is decoded, the blackswan module is added, the stock shelf is removed and the
module's "Unstable module tainting" notice is pre-acknowledged for this
throwaway session only.
"""

import os
import re
import shutil
import subprocess
from pathlib import Path

repo = Path(os.environ["BLACKSWAN_REPO"])
home = Path(os.environ["HOME"]) / ".e/e"

built = repo / "build/enlightenment/blackswan"
if not built.exists():
    raise SystemExit("run experiments/enlightenment/build.sh first")
shutil.copytree(built, home / "modules/blackswan")

data = Path(subprocess.check_output(["pkg-config", "--variable=pkgdatadir", "enlightenment"], text=True).strip())
profile = home / "config/standard"
shutil.copytree(data / "config/standard", profile)
cfg = profile / "e.cfg"
cfg.chmod(0o644)
text = subprocess.check_output(["eet", "-d", str(cfg), "config"], text=True)

text = text.replace('group "modules" list {', 'group "modules" list {\n'
                    '        group "E_Config_Module" struct {\n'
                    '            value "name" string: "blackswan";\n'
                    '            value "enabled" uchar: 1;\n'
                    '        }', 1)

start = text.find('    group "shelves" list {')
if start != -1:
    end = text.index("\n    }\n", start) + len("\n    }\n")
    text = text[:start] + text[end:]

text = re.sub(r"\n\}\s*$", '\n    group "bad_modules" list {\n'
              '        value "bad_modules" string: "blackswan";\n    }\n}\n', text)

source = Path(os.environ["BLACKSWAN_RUN"]) / "enlightenment-profile.txt"
source.write_text(text)
subprocess.check_call(["eet", "-e", str(cfg), "config", str(source), "1"])
