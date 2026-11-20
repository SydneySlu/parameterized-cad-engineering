#!/usr/bin/env python3
"""Read-only checks for the architecture presentation handoff bundle."""

from __future__ import annotations

import json
from pathlib import Path
import re
import struct
import sys
from xml.etree import ElementTree


HERE = Path(__file__).resolve().parent
ASSETS = HERE.parent / "ppt-assets"
REQUIRED_DOCS = (
    "README.md",
    "presentation-content.md",
    "speaker-notes.md",
    "slide-outline.md",
    "assets-index.md",
    "production-handoff.md",
)


def require_file(path: Path) -> None:
    if not path.is_file():
        raise ValueError(f"Missing file: {path}")


def check_links(path: Path) -> int:
    text = path.read_text(encoding="utf-8")
    count = 0
    for target in re.findall(r"\[[^\]\n]+\]\(([^)\n]+)\)", text):
        target = target.strip("<>")
        if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", target) or target.startswith("#"):
            continue
        target = target.split("#", 1)[0]
        if not target:
            continue
        require_file((path.parent / target).resolve())
        count += 1
    return count


def check_png(path: Path) -> tuple[int, int]:
    require_file(path)
    with path.open("rb") as image_file:
        header = image_file.read(24)
    if len(header) != 24 or header[:8] != b"\x89PNG\r\n\x1a\n" or header[12:16] != b"IHDR":
        raise ValueError(f"Invalid PNG header: {path}")
    width, height = struct.unpack(">II", header[16:24])
    if width <= 0 or height <= 0:
        raise ValueError(f"Invalid PNG dimensions: {path}")
    return width, height


def check_content_structure(content: str, outline: str) -> int:
    parts = re.findall(r"^## (第[一二三四五]部分)：", content, re.MULTILINE)
    expected_parts = [f"第{number}部分" for number in "一二三四五"]
    units = re.findall(r"^### (C\d{2})：", content, re.MULTILINE)
    outline_units = re.findall(r"^\| (C\d{2}) \|", outline, re.MULTILINE)
    expected_units = [f"C{i:02d}" for i in range(1, 24)]
    if parts != expected_parts:
        raise ValueError("Page content must contain the five agreed parts in order")
    if units != expected_units or outline_units != expected_units:
        raise ValueError("Page content / visual outline must align on C01-C23 in order")
    return len(units)


def main() -> int:
    link_count = 0
    for name in REQUIRED_DOCS:
        doc = HERE / name
        require_file(doc)
        link_count += check_links(doc)

    content = (HERE / "presentation-content.md").read_text(encoding="utf-8")
    outline = (HERE / "slide-outline.md").read_text(encoding="utf-8")
    unit_count = check_content_structure(content, outline)

    pngs = sorted(ASSETS.glob("*.png"))
    svgs = sorted(ASSETS.glob("*.svg"))
    if not pngs:
        raise ValueError(f"No PNG assets found: {ASSETS}")
    for path in pngs:
        check_png(path)
    for path in svgs:
        ElementTree.parse(path)

    provenance_path = ASSETS / "step-preview-provenance.json"
    require_file(provenance_path)
    provenance = json.loads(provenance_path.read_text(encoding="utf-8"))
    for record in provenance.get("records", []):
        check_png(ASSETS / record["image"])
        if not re.fullmatch(r"[a-f0-9]{64}", record["step_sha256"]):
            raise ValueError("Invalid SHA-256 in archived preview provenance")

    print(f"PASS: {len(REQUIRED_DOCS)} documents; {link_count} local links; 5 parts / {unit_count} aligned content units (not slide count)")
    print(f"PASS: {len(pngs)} PNG headers; {len(svgs)} SVG XML files; preview provenance JSON")
    print("Read-only material checks; no model, CAD, network, or experiment execution")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError, KeyError, json.JSONDecodeError, ElementTree.ParseError) as error:
        print(f"FAIL: {error}", file=sys.stderr)
        sys.exit(1)
