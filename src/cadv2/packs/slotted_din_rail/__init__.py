"""Lightweight slotted DIN rail domain pack for phase 3."""

from __future__ import annotations

from .._simple import circle_profile, cut, extrude, graph, polygon_profile, transform, union

FAMILY_ID = "slotted_din_rail_th35_7_5"
PACK_VERSION = "slotted-din-rail.v1"
SOURCE_COMMIT = "035f467142888edfd0bd7cd73906f9b155c8f43c"


class RuleRejection(ValueError):
    def __init__(self, errors):
        super().__init__("Frozen slotted DIN rail rules rejected the supplied parameters.")
        self.errors = errors


def validate_parameters(payload):
    required = ("rail_length", "rail_width", "rail_height", "rail_thickness", "slot_width",
                "slot_length", "slot_count", "profile_inner_width", "slot_pitch")
    missing = [name for name in required if name not in payload]
    if missing:
        raise RuleRejection([{"code": "MISSING_REQUIRED", "fields": missing}])
    rows = ((50.0, 2), (100.0, 4), (300.0, 12), (600.0, 24))
    index = int(payload.get("model_index", -1))
    if index < 0 or index >= len(rows) or abs(float(payload["rail_length"]) - rows[index][0]) > 1e-9 \
            or int(payload["slot_count"]) != rows[index][1]:
        raise RuleRejection([{"code": "CATALOG_MISMATCH", "field": "model_index"}])
    if payload["slot_width"] >= payload["profile_inner_width"]:
        raise RuleRejection([{"code": "SLOT_WIDTH_EXCEEDS_WEB", "field": "slot_width"}])
    if payload["slot_pitch"] <= payload["slot_length"]:
        raise RuleRejection([{"code": "SLOT_PITCH_CONFLICT", "field": "slot_pitch"}])
    if payload["rail_thickness"] * 2 >= payload["rail_height"]:
        raise RuleRejection([{"code": "THICKNESS_EXCEEDS_HEIGHT", "field": "rail_thickness"}])
    return dict(payload)


def _reqs(requirements):
    return tuple(requirements)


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
    binding_specs = {
        "rail.length": ("rail-body", "parameter:distance", "realizes", "locked"),
        "rail.width": ("rail-profile", "parameter:points", "realizes", "locked"),
        "rail.height": ("rail-profile", "parameter:points", "realizes", "locked"),
        "rail.thickness": ("rail-profile", "parameter:points", "realizes", "locked"),
        "rail.slot_width": ("slot-0-profile", "parameter:radius", "realizes", "locked"),
        "rail.slot_length": ("slot-0-bridge-profile", "parameter:points", "realizes", "locked"),
        "rail.slot_count": (f"rail-cut-{count - 1}", "port:result", "realizes", "locked"),
        "rail.slot_pitch": ("slot-0-first", "parameter:translation", "realizes", "locked"),
    }
    return graph(FAMILY_ID, nodes, current, _reqs(requirements), {
        "pack_version": PACK_VERSION,
        "source_commit": SOURCE_COMMIT,
        "source_ref": "work/benchcad-source/benchcad-2-035f467-raw/designs/slotted_din_rail",
    }, binding_specs)
