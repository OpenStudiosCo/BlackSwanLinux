#!/usr/bin/env python3
"""Resolve the common desktop requirements into a distribution's packages.

  requirements.py ubuntu-26.04 desktop session
"""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def load(distribution="ubuntu-26.04"):
    requirements = json.loads((HERE / "requirements.json").read_text())["groups"]
    manifest = json.loads((HERE / distribution / "packages.json").read_text())
    return requirements, manifest


def packages(distribution="ubuntu-26.04", groups=None):
    """Packages for the named groups, or for every group."""
    requirements, manifest = load(distribution)
    mapping = manifest["packages"]
    out = []
    for group in groups or requirements:
        for name in requirements[group]["requires"]:
            if name not in mapping:
                raise KeyError(f"{distribution} has no packages for {name}")
            out += [p for p in mapping[name] if p not in out]
    return out


if __name__ == "__main__":
    print("\n".join(packages(sys.argv[1], sys.argv[2:])))
