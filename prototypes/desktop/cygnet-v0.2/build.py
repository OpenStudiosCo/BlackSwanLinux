#!/usr/bin/env python3
"""Rebuild Cygnet v0.2 from Cygnet v0.1 and the selected visual treatment.

The functional source is the preserved Cygnet v0.1 prototype. This script
adds the comparison strip, Dark/Light tokens, Perth photographs, DM Mono
and Lucide sidebar icons. It writes only prototypes/desktop/Cygnet-v0.2.html.
It does not overwrite Cygnet v0.1 or Cygnet-Studies.html.
"""
import base64
import hashlib
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
DESKTOP = HERE.parent
REPO = DESKTOP.parent.parent
ORIGINAL = DESKTOP / "Cygnet v0.1.html"
STUDIES = DESKTOP / "Cygnet-Studies.html"
OUTPUT = DESKTOP / "Cygnet-v0.2.html"
LICENSE = REPO / "LICENSE"
V01_SHA256 = "5b92ef9cff97f870ec4cfb6ec53dae289440915798ea9130f86b625d1d7d3d6d"


def uri(data, mime="image/svg+xml"):
    return "url(data:" + mime + ";base64," + base64.b64encode(data).decode() + ")"


def main():
    if OUTPUT.resolve() in {ORIGINAL.resolve(), STUDIES.resolve()}:
        raise SystemExit("refusing to overwrite Cygnet v0.1 or Cygnet Studies")

    raw = ORIGINAL.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != V01_SHA256:
        raise SystemExit(f"Cygnet v0.1 hash mismatch: {digest}")

    html = raw.decode()
    styles = (HERE / "palette.css").read_text() + (HERE / "surface.css").read_text()
    styles += "@font-face{font-family:DMMono;src:" + uri((HERE / "DMMono.ttf").read_bytes(), "font/ttf") + "}"
    logo = re.search("const logo='(.*?)';", html)[1].replace(
        '<svg ', '<svg xmlns="http://www.w3.org/2000/svg" '
    )
    for look, fg, file in [("ink", "#f7f3ea", "DSC_0080.jpg"), ("linen", "#1c2627", "DSC_0054.jpg")]:
        styles += "[data-look=" + look + "]{--swan:" + uri(logo.replace("currentColor", fg).encode()) + "}"
        styles += (
            "[data-photo=" + look + "] body.clean #artboard #photo{background-image:"
            + uri((HERE / file).read_bytes(), "image/jpeg")
            + ";background-position:center}"
        )
    styles += "[data-photo=plain] body.clean #artboard #photo{background:var(--bg)}"
    for j, name in enumerate(
        "layout-dashboard blocks settings-2 cpu power activity history users-round list-tree".split()
    ):
        styles += (
            '[data-look] #nav button[data-a="view:'
            + str(j)
            + '"]{--icon:'
            + uri((HERE / "icons" / f"{name}.svg").read_bytes())
            + "}"
        )
    html = html.replace("'swan.", "'bs04.swan.").replace("</style>", "</style><style>" + styles + "</style>", 1)
    page = (HERE / "frame.html").read_text().replace(
        "CONTENT", json.dumps(html, ensure_ascii=False).replace("</", "<\\/")
    )
    notices = [
        (HERE / "README.md").read_text(),
        LICENSE.read_text(),
        (HERE / "DMMono.txt").read_text(),
        (HERE / "Lucide-LICENSE.txt").read_text(),
        (HERE / "Feather-LICENSE.txt").read_text(),
    ]
    for text in notices:
        page += "\n<!--\n" + text.replace("-->", "-- >") + "\n-->"
    OUTPUT.write_text(page)
    print(hashlib.sha256(OUTPUT.read_bytes()).hexdigest(), OUTPUT)


if __name__ == "__main__":
    main()
