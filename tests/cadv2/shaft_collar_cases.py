"""Frozen truth for the dual-track shaft collar probe."""

from dataclasses import dataclass
from pathlib import Path
import json


ROOT = Path(__file__).resolve().parents[2]
INPUTS = Path("agent-work/data/RET-001-retrieval-manifest/inputs")
RULE_SOURCE = "src/schema/set_screw_shaft_collar.py"
GEOMETRY_SOURCE = "agent-work/typed-cad-ir/IR-001-v0/mapping.md"
LENGTH_TOLERANCE_MM = 1e-5
ANGLE_TOLERANCE_DEG = 1e-5
MEASUREMENT_VERSION = "shaft-collar-brep.v1"


@dataclass(frozen=True)
class Fact:
    id: str
    source_ref: str
    expected: int | float | bool
    unit: str
    tolerance: float
    check_id: str


# CAD-003 catalog values with the separate ISO 261 pitch used by the
# revolved-ring approximation. Review this truth independently of the pack.
CATALOG = (
    (5, 10, 3, 4, 6, 0.5),
    (6, 12, 4, 5, 8, 0.7),
    (8, 16, 4, 6, 8, 0.7),
    (10, 20, 5, 8, 10, 0.8),
    (12, 22, 6, 8, 12, 1.0),
    (16, 28, 6, 8, 12, 1.0),
    (20, 32, 6, 8, 14, 1.0),
    (24, 40, 8, 12, 16, 1.25),
    (30, 45, 8, 10, 16, 1.25),
    (35, 56, 8, 12, 16, 1.25),
    (40, 63, 10, 16, 18, 1.5),
    (50, 80, 10, 16, 18, 1.5),
    (60, 90, 10, 16, 20, 1.5),
    (70, 100, 10, 20, 20, 1.5),
    (80, 110, 12, 20, 22, 1.75),
)

REJECTIONS = (
    ("missing-bore", {}, ("MISSING_REQUIRED",)),
    ("illegal-catalog", {"bore_d": 71}, ("CATALOG_CHOICE",)),
    ("extra-second-screw-at-70", {"bore_d": 70, "second_screw": 1}, ("SECOND_SCREW_CONSTRAINT",)),
    ("missing-second-screw-at-80", {"bore_d": 80, "second_screw": 0}, ("SECOND_SCREW_CONSTRAINT",)),
    ("explicit-catalog-conflict", {"bore_d": 20, "screw_len": 9}, ("CATALOG_MISMATCH",)),
    ("outer-diameter-too-small", {"bore_d": 20, "outer_d": 19},
     ("CATALOG_MISMATCH", "OUTER_DIAMETER_NOT_GREATER", "WALL_THICKNESS_TOO_SMALL")),
    ("thin-wall", {"bore_d": 20, "outer_d": 24}, ("CATALOG_MISMATCH", "WALL_THICKNESS_TOO_SMALL")),
    ("width-too-small", {"bore_d": 20, "width": 8}, ("CATALOG_MISMATCH", "WIDTH_SUPPORT_TOO_SMALL")),
)

# Values are expected changes (second measurement minus first measurement).
DEFORMATIONS = (
    (24, 30, {
        "bore": 6, "outer": 5, "wall": -0.5, "width": 0, "primary_angle": 0,
        "primary_center": 0, "primary_major_d": 0, "hole_count": 0,
    }, {}),
    (70, 80, {
        "bore": 10, "outer": 10, "wall": 0, "width": 2,
        "primary_angle": 0, "primary_center": 1, "primary_major_d": 2,
        "hole_count": 1, "screw_length": 0,
    }, {"secondary_angle": 135, "secondary_center": 11, "secondary_breakout": True}),
)


def catalog_payload(bore):
    path = INPUTS / f"catalog-bore-{bore:03}.json"
    return path, json.loads((ROOT / path).read_text())


def facts_for(row):
    bore, outer, major, screw_length, width, pitch = row
    minor = major - 2 * 0.5413 * pitch
    second = bore == 80
    facts = [
        Fact("bore", RULE_SOURCE, bore, "mm", LENGTH_TOLERANCE_MM, "axial-cylinders"),
        Fact("outer", RULE_SOURCE, outer, "mm", LENGTH_TOLERANCE_MM, "axial-cylinders"),
        Fact("width", RULE_SOURCE, width, "mm", LENGTH_TOLERANCE_MM, "bbox-z-range"),
        Fact("hole_count", GEOMETRY_SOURCE, 2 if second else 1, "1", 0, "radial-axis-count"),
        Fact("screw_length", RULE_SOURCE, screw_length, "mm", 0, "catalog-parameter"),
    ]
    for prefix, angle in (("primary", 0), ("secondary", 135)) if second else (("primary", 0),):
        facts.extend((
            Fact(f"{prefix}_angle", GEOMETRY_SOURCE, angle, "deg", ANGLE_TOLERANCE_DEG, "radial-axis-angle"),
            Fact(f"{prefix}_center", GEOMETRY_SOURCE, width / 2, "mm", LENGTH_TOLERANCE_MM, "radial-axis-height"),
            Fact(f"{prefix}_major_d", GEOMETRY_SOURCE, major, "mm", LENGTH_TOLERANCE_MM, "ring-major-diameter"),
            Fact(f"{prefix}_minor_d", GEOMETRY_SOURCE, minor, "mm", LENGTH_TOLERANCE_MM, "ring-minor-diameter"),
            Fact(f"{prefix}_breakout", GEOMETRY_SOURCE, True, "1", 0, "radial-segment-void"),
        ))
    return facts
