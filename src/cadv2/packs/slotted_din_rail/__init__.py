"""Lightweight slotted DIN rail domain pack for phase 3."""

from __future__ import annotations

from .._simple import (
    circle_profile, cut, extrude, graph, polygon_profile, strict_int, transform, union,
    validate_dimensions,
)

FAMILY_ID = "slotted_din_rail_th35_7_5"
PACK_VERSION = "slotted-din-rail.v1"
SOURCE_COMMIT = "035f467142888edfd0bd7cd73906f9b155c8f43c"


class RuleRejection(ValueError):
    def __init__(self, errors):
        super().__init__("Frozen slotted DIN rail rules rejected the supplied parameters.")
        self.errors = errors


def validate_parameters(payload):
    dimensions = ("rail_length", "rail_width", "rail_height", "rail_thickness", "slot_width",
                  "slot_length", "profile_inner_width", "slot_pitch")
    if "slot_count" in payload and not strict_int(payload["slot_count"]):
        raise RuleRejection([{"code": "CATALOG_MISMATCH", "field": "slot_count"}])
    validate_dimensions(payload, dimensions + ("slot_count",), RuleRejection)
    side_relief = payload.get("side_relief", 0)
    if not strict_int(side_relief) or side_relief != 0:
        raise RuleRejection([{"code": "UNSUPPORTED_SIDE_RELIEF", "field": "side_relief"}])
    rows = ((50, 2), (100, 4), (300, 12), (600, 24))
    index = payload.get("model_index")
    if (not strict_int(index) or index not in range(len(rows))
            or (payload["rail_length"], payload["slot_count"]) != rows[index]):
        raise RuleRejection([{"code": "CATALOG_MISMATCH", "field": "model_index"}])
    if payload["slot_width"] >= payload["profile_inner_width"]:
        raise RuleRejection([{"code": "SLOT_WIDTH_EXCEEDS_WEB", "field": "slot_width"}])
    if payload["slot_pitch"] <= payload["slot_length"]:
        raise RuleRejection([{"code": "SLOT_PITCH_CONFLICT", "field": "slot_pitch"}])
    if payload["rail_thickness"] * 2 >= payload["rail_height"]:
        raise RuleRejection([{"code": "THICKNESS_EXCEEDS_HEIGHT", "field": "rail_thickness"}])
    if (payload["rail_width"] <= payload["profile_inner_width"]
            or abs((payload["rail_width"] - payload["profile_inner_width"]) / 2 - 4.0) > 1e-9
            or abs(payload["rail_length"] - payload["slot_count"] * payload["slot_pitch"]) > 1e-9
            or payload["slot_length"] <= payload["slot_width"]
            or (payload["slot_count"] - 1) * payload["slot_pitch"] + payload["slot_length"] > payload["rail_length"]):
        raise RuleRejection([{"code": "GEOMETRY_RULE", "field": "rail_profile_or_pattern"}])
    return dict(payload)


def build_graph(payload, *, requirements=()):
    p = validate_parameters(payload)
    length, width, height, thickness = (float(p[key]) for key in ("rail_length", "rail_width", "rail_height", "rail_thickness"))
    inner = float(p["profile_inner_width"])
    half = width / 2
    inner_half = inner / 2
    profile = polygon_profile("rail-profile", (
        (-inner_half, 0), (inner_half, 0), (inner_half, height - thickness),
        (half, height - thickness), (half, height), (inner_half - thickness, height),
        (inner_half - thickness, thickness), (thickness - inner_half, thickness),
        (thickness - inner_half, height), (-half, height),
        (-half, height - thickness), (-inner_half, height - thickness),
    ), "YZ")
    body = extrude("rail-body", profile.id, length)
    centered = transform("rail-centered", body.id, translation=(-length / 2, 0, 0))
    nodes = [profile, body, centered]
    current = centered.id
    count = int(p["slot_count"])
    slot_width_targets, slot_length_targets, slot_count_targets, slot_pitch_targets = [], [], [], []
    first_center = -float(p["slot_pitch"]) * (count - 1) / 2
    for index in range(count):
        center = first_center + index * float(p["slot_pitch"])
        radius = float(p["slot_width"]) / 2
        straight = float(p["slot_length"]) - float(p["slot_width"])
        slot_profile = circle_profile(f"slot-{index}-profile", radius)
        first_tool = extrude(f"slot-{index}-first-tool", slot_profile.id, height + 2)
        first = transform(f"slot-{index}-first", first_tool.id,
                          translation=(center - straight / 2, 0, -1))
        second_profile = circle_profile(f"slot-{index}-second-profile", radius)
        second_tool = extrude(f"slot-{index}-second-tool", second_profile.id, height + 2)
        second = transform(f"slot-{index}-second", second_tool.id,
                           translation=(center + straight / 2, 0, -1))
        bridge_profile = polygon_profile(f"slot-{index}-bridge-profile", (
            (-straight / 2, -radius), (straight / 2, -radius),
            (straight / 2, radius), (-straight / 2, radius),
        ))
        bridge_tool = extrude(f"slot-{index}-bridge-tool", bridge_profile.id, height + 2)
        bridge = transform(f"slot-{index}-bridge", bridge_tool.id, translation=(center, 0, -1))
        first_union = union(f"slot-{index}-union-a", first.id, bridge.id)
        slot_tool = union(f"slot-{index}-union-b", first_union.id, second.id)
        final = f"rail-cut-{index}"
        nodes.extend((slot_profile, first_tool, first, second_profile, second_tool, second,
                      bridge_profile, bridge_tool, bridge, first_union, slot_tool,
                      cut(final, current, slot_tool.id)))
        current = final
        slot_width_targets.extend((node.id, "parameter:radius", "realizes", "locked")
                                  for node in (slot_profile, second_profile))
        slot_length_targets.extend((
            (bridge_profile.id, "parameter:points", "realizes", "locked"),
            (slot_tool.id, "port:result", "supports", "locked"),
        ))
        slot_count_targets.append((slot_tool.id, "port:result", "realizes", "locked"))
        slot_pitch_targets.append((bridge.id, "parameter:translation", "realizes", "locked"))
    binding_specs = {
        "rail.length": ("rail-body", "parameter:distance", "realizes", "locked"),
        "rail.width": ("rail-profile", "parameter:points", "realizes", "locked"),
        "rail.height": ("rail-profile", "parameter:points", "realizes", "locked"),
        "rail.thickness": ("rail-profile", "parameter:points", "realizes", "locked"),
        "rail.slot_width": tuple(slot_width_targets),
        "rail.slot_length": tuple(slot_length_targets),
        "rail.slot_count": tuple(slot_count_targets),
        "rail.slot_pitch": tuple(slot_pitch_targets),
    }
    return graph(FAMILY_ID, nodes, current, requirements, {
        "pack_version": PACK_VERSION,
        "source_commit": SOURCE_COMMIT,
        "source_ref": "work/benchcad-source/benchcad-2-035f467-raw/designs/slotted_din_rail",
    }, binding_specs)
