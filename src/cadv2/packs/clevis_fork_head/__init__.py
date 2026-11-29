"""Lightweight clevis fork head domain pack for phase 3."""

from __future__ import annotations

import math

from .._simple import arc_polygon_profile, circle_profile, cut, extrude, graph, intersect, polygon_profile, revolve, transform, union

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
    variant = payload["is_long"]
    if type(variant) not in (int, float) or variant not in (0, 1):
        raise RuleRejection([{"code": "CATALOG_MISMATCH", "field": "is_long"}])
    variant = int(variant)
    expected.update({"l1": (12.0, 24.0)[variant], "l2": (24.0, 36.0)[variant],
                     "l3": (31.0, 43.0)[variant]})
    if any(abs(float(payload[key]) - value) > 1e-9 for key, value in expected.items()):
        raise RuleRejection([{"code": "CATALOG_MISMATCH", "field": "selected_row"}])
    if not payload["l3"] - payload["l2"] > payload["d1"] / 2:
        raise RuleRejection([{"code": "INVALID_HEAD_CLEARANCE", "field": "l3"}])
    return dict(payload)


def build_graph(payload, *, requirements=()):
    p = validate_parameters(payload)
    height = float(p["l3"])
    width = float(p.get("a", 12.0))
    l4, root = float(p["l4"]), float(p["l2"] - p["l1"])
    radius = float(p["d3"]) / 2
    span = height - l4
    sphere_radius = (span * span + radius * radius) / (2 * span)
    sphere_center = height - sphere_radius
    overlap = max(0.01, 0.005 * (root - l4))
    bevel = 0.1 * float(p["d2"])
    shank_profile = polygon_profile("shank-profile", (
        (0, 0), (radius - bevel, 0), (radius, bevel),
        (radius, l4 + overlap), (0, l4 + overlap),
    ), "XZ")
    shank = revolve("shank", shank_profile.id)
    cap_base = l4 - 2 * overlap
    start_angle = math.asin((cap_base - sphere_center) / sphere_radius)
    mid_angle = (start_angle + math.pi / 2) / 2
    sphere_mid = (sphere_radius * math.cos(mid_angle),
                  sphere_center + sphere_radius * math.sin(mid_angle))
    sphere_profile = arc_polygon_profile("sphere-profile", (
        (sphere_radius * math.cos(start_angle), cap_base),
        (0, height), (0, cap_base),
    ), arc_index=0, arc_midpoint=sphere_mid, plane="XZ")
    sphere = revolve("forged-sphere", sphere_profile.id)
    envelope_profile = polygon_profile("head-envelope-profile", (
        (-width / 2, -width / 2), (width / 2, -width / 2),
        (width / 2, width / 2), (-width / 2, width / 2),
    ), "XY")
    envelope_body = extrude("head-envelope", envelope_profile.id, span + 2 * overlap)
    envelope = transform("head-envelope-placed", envelope_body.id, translation=(0, 0, l4 - overlap))
    crown = intersect("forged-head", sphere.id, envelope.id)
    body = union("body", shank.id, crown.id)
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
    # The frozen M6 row uses the 1 mm coarse pitch for its simplified thread.
    bore_radius = (float(p["d2"]) - 1) / 2
    bore_profile = polygon_profile("thread-core-profile", (
        (0, 0), (bore_radius + bevel, 0), (bore_radius, bevel),
        (bore_radius, root + overlap), (0, root + overlap),
    ), "XZ")
    bore_tool = revolve("thread-core-tool", bore_profile.id)
    final = cut("thread-core-cut", pin_cut.id, bore_tool.id)
    nodes = [shank_profile, shank, sphere_profile, sphere, envelope_profile, envelope_body, envelope,
             crown, body, slot_profile, slot_tool, slot_placed, slot_cut,
             pin_profile, pin_tool, pin_placed, pin_cut, bore_profile, bore_tool, final]
    binding_specs = {
        "clevis.pin_hole_diameter": ("pin-profile", "parameter:radius", "realizes", "locked"),
        "clevis.pin_hole_axis_height": ("pin-placed", "parameter:translation", "realizes", "locked"),
        "clevis.fork_gap": ("fork-slot-profile", "parameter:points", "realizes", "locked"),
        "clevis.head_width": ("head-envelope-profile", "parameter:points", "realizes", "locked"),
        "clevis.total_length": ("sphere-profile", "parameter:points", "realizes", "locked"),
    }
    return graph(FAMILY_ID, nodes, final.id, tuple(requirements), {
        "pack_version": PACK_VERSION,
        "source_commit": SOURCE_COMMIT,
        "source_ref": "work/benchcad-source/benchcad-2-035f467-raw/designs/clevis_fork_head",
    }, binding_specs)
