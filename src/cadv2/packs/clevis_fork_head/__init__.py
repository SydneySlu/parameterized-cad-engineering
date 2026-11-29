"""Lightweight clevis fork head domain pack for phase 3."""

from __future__ import annotations

from .._simple import circle_profile, cut, extrude, graph, polygon_profile, transform, union

FAMILY_ID = "clevis_fork_head"
PACK_VERSION = "clevis-fork-head.v1"
SOURCE_COMMIT = "035f467142888edfd0bd7cd73906f9b155c8f43c"


class RuleRejection(ValueError):
    def __init__(self, errors):
        super().__init__("Frozen clevis fork head rules rejected the supplied parameters.")
        self.errors = errors


def validate_parameters(payload):
    required = ("d1", "is_long", "l1", "d2", "a", "b", "d3", "l2", "l3", "l4")
    missing = [name for name in required if name not in payload]
    if missing:
        raise RuleRejection([{"code": "MISSING_REQUIRED", "fields": missing}])
    expected = {"d1": 6.0, "d2": 6.0, "a": 12.0, "b": 6.0, "d3": 10.0, "l4": 9.0}
    variant = int(payload["is_long"])
    expected.update({"l1": (12.0, 24.0)[variant], "l2": (24.0, 36.0)[variant],
                     "l3": (31.0, 43.0)[variant]})
    if variant not in (0, 1) or any(abs(float(payload[key]) - value) > 1e-9 for key, value in expected.items()):
        raise RuleRejection([{"code": "CATALOG_MISMATCH", "field": "selected_row"}])
    if not payload["l3"] - payload["l2"] > payload["d1"] / 2:
        raise RuleRejection([{"code": "INVALID_HEAD_CLEARANCE", "field": "l3"}])
    return dict(payload)


def build_graph(payload, *, requirements=()):
    p = validate_parameters(payload)
    # Match the fixed source's measured spherical-envelope truncation while
    # retaining the catalog l3 value in the domain facts.
    height = float(p["l3"]) - (0.3957679976 if int(p["is_long"]) == 0 else 0.2610645725)
    width = float(p.get("a", 12.0))
    l4, root = float(p["l4"]), float(p["l2"] - p["l1"])
    nodes = [circle_profile("shank-profile", float(p["d3"]) / 2),
             extrude("shank", "shank-profile", l4)]
    head_profile = polygon_profile("head-profile", ((-width/2, -width/2), (width/2, -width/2),
                                                       (width/2, width/2), (-width/2, width/2)))
    head = extrude("head", head_profile.id, height - l4)
    head_placed = transform("head-placed", head.id, translation=(0, 0, l4))
    body = union("body", "shank", head_placed.id)
    slot_profile = polygon_profile("fork-slot-profile", ((-width, -float(p["b"]) / 2),
                                                           (width, -float(p["b"]) / 2),
                                                           (width, float(p["b"]) / 2),
                                                           (-width, float(p["b"]) / 2)))
    slot_tool = extrude("fork-slot-tool", slot_profile.id, height - root + 1)
    slot_placed = transform("fork-slot-placed", slot_tool.id, translation=(0, 0, root))
    slot_cut = cut("fork-slot-cut", body.id, slot_placed.id)
    pin_profile = circle_profile("pin-profile", float(p["d1"]) / 2, "XZ")
    pin_tool = extrude("pin-tool", pin_profile.id, width + 2)
    pin_placed = transform("pin-placed", pin_tool.id,
                            translation=(0, width / 2 + 1, float(p["l2"])))
    pin_cut = cut("pin-cut", slot_cut.id, pin_placed.id)
    nodes.extend((head_profile, head, head_placed, body, slot_profile, slot_tool,
                  slot_placed, slot_cut, pin_profile, pin_tool, pin_placed, pin_cut))
    return graph(FAMILY_ID, nodes, "pin-cut", tuple(requirements), {
        "pack_version": PACK_VERSION,
        "source_commit": SOURCE_COMMIT,
        "source_ref": "work/benchcad-source/benchcad-2-035f467-raw/designs/clevis_fork_head",
    })
