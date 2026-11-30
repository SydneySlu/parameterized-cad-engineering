"""Lightweight speaker pole mount socket domain pack for phase 3."""

from __future__ import annotations

from .._simple import (
    arc_polygon_profile, circle_profile, cut, extrude, graph, revolve, transform, union,
    validate_dimensions,
)

FAMILY_ID = "speaker_pole_mount_socket"
PACK_VERSION = "speaker-pole-mount-socket.v1"
SOURCE_COMMIT = "035f467142888edfd0bd7cd73906f9b155c8f43c"


class RuleRejection(ValueError):
    def __init__(self, errors):
        super().__init__("Frozen speaker socket rules rejected the supplied parameters.")
        self.errors = errors


def validate_parameters(payload):
    required = ("bore_d", "cup_outer_d", "flange_od", "flange_t", "depth", "hole_d", "hole_bcd", "bottom_radius")
    validate_dimensions(payload, required, RuleRejection)
    if abs(float(payload["hole_d"]) - 6.6) > 1e-9:
        raise RuleRejection([{"code": "CATALOG_MISMATCH", "field": "hole_d"}])
    p = dict(payload)
    inner = p["cup_outer_d"] - 2 * p["flange_t"]
    if (inner < p["bore_d"] + 2 or p["cup_outer_d"] >= 50.8
            or not p["cup_outer_d"] < p["hole_bcd"] < p["flange_od"]):
        raise RuleRejection([{"code": "GEOMETRY_RULE", "field": "cup_stack"}])
    if p["depth"] <= 2 * p["flange_t"] or p["bottom_radius"] >= p["cup_outer_d"] / 4:
        raise RuleRejection([{"code": "GEOMETRY_RULE", "field": "cup_depth_or_radius"}])
    return p


def build_graph(payload, *, requirements=()):
    p = validate_parameters(payload)
    depth = float(p.get("depth", 76.0))
    flange_t = float(p.get("flange_t", 3.0))
    outer = float(p.get("flange_od", 118.0))
    outer_r = float(p["cup_outer_d"]) / 2
    bottom_r = float(p["bottom_radius"])
    diagonal = 2**-0.5
    cup_profile = arc_polygon_profile("cup-profile", (
        (0, -depth), (outer_r - bottom_r, -depth),
        (outer_r, -depth + bottom_r), (outer_r, 0), (0, 0),
    ), arc_index=1, arc_midpoint=(outer_r - bottom_r * (1 - diagonal),
                                 -depth + bottom_r * (1 - diagonal)), plane="XZ")
    cup = revolve("cup-body", cup_profile.id)
    cup_placed = cup
    flange_profile = circle_profile("flange-profile", outer / 2)
    flange_body = extrude("flange-body", flange_profile.id, flange_t)
    joined = union("cup-flange", cup_placed.id, flange_body.id)
    cavity_profile = circle_profile("cavity-profile", float(p["bore_d"]) / 2 + 1)
    cavity_tool = extrude("cavity-tool", cavity_profile.id, depth + 1)
    cavity_placed = transform("cavity-placed", cavity_tool.id, translation=(0, 0, -depth + flange_t))
    root_radius = 2 * flange_t
    root_mid = root_radius * (1 - diagonal)
    root_profile = arc_polygon_profile("root-profile", (
        (outer_r, 0), (outer_r + root_radius, 0), (outer_r, -root_radius),
    ), arc_index=1, arc_midpoint=(outer_r + root_mid, -root_mid), plane="XZ")
    root = revolve("root-fillet", root_profile.id)
    joined_root = union("cup-flange-root", joined.id, root.id)
    nodes = [cup_profile, cup, flange_profile, flange_body, joined, root_profile, root, joined_root,
             cavity_profile, cavity_tool, cavity_placed,
             cut("cavity-cut", joined_root.id, cavity_placed.id)]
    current = "cavity-cut"
    hole_r = float(p.get("hole_bcd", 82.6)) / 2
    mount_diameter_targets, mount_center_targets, mount_count_targets = [], [], []
    for index, (x, y) in enumerate(((hole_r, 0), (0, hole_r), (-hole_r, 0), (0, -hole_r))):
        profile = circle_profile(f"mount-{index}-profile", float(p.get("hole_d", 6.6)) / 2)
        tool = extrude(f"mount-{index}-tool", profile.id, flange_t + 2)
        placed = transform(f"mount-{index}-placed", tool.id, translation=(x, y, -1))
        final = f"mount-{index}-cut"
        nodes.extend((profile, tool, placed, cut(final, current, placed.id)))
        current = final
        mount_diameter_targets.append((profile.id, "parameter:radius", "realizes", "locked"))
        mount_center_targets.append((placed.id, "parameter:translation", "realizes", "locked"))
        mount_count_targets.append((placed.id, "port:result", "realizes", "locked"))
    binding_specs = {
        "socket.cup_depth": (
            (flange_body.id, "parameter:distance", "realizes", "locked"),
            (cavity_placed.id, "parameter:translation", "realizes", "locked"),
            ("cavity-cut", "port:result", "supports", "locked"),
        ),
        "socket.flange_od": ("flange-profile", "parameter:radius", "realizes", "locked"),
        "socket.flange_thickness": ("flange-body", "parameter:distance", "realizes", "locked"),
        "socket.mount_hole_diameter": tuple(mount_diameter_targets),
        "socket.mount_hole_count": tuple(mount_count_targets),
        "socket.mount_hole_bcd": tuple(mount_center_targets),
        "socket.closed_bottom": ("cavity-placed", "parameter:translation", "realizes", "locked"),
        "socket.bottom_fillet_radius": ("cup-profile", "parameter:points", "realizes", "locked"),
    }
    return graph(FAMILY_ID, nodes, current, tuple(requirements), {
        "pack_version": PACK_VERSION,
        "source_commit": SOURCE_COMMIT,
        "source_ref": "work/benchcad-source/benchcad-2-035f467-raw/designs/speaker_pole_mount_socket",
    }, binding_specs)
