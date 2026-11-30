"""GE101Z-class stop bar knowledge pack."""

import math

from ...model import ContractError, Node, Quantity, Ref
from .._simple import (
    circle_profile, cut, extrude, graph, intersect, polygon_profile, transform,
    union, validate_dimensions,
)

FAMILY_ID = "stop_bar_tailpiece"
PACK_VERSION = "stop-bar-tailpiece.v1"
SOURCE_COMMIT = "035f467142888edfd0bd7cd73906f9b155c8f43c"
DIMENSIONS = (
    "overall_l", "stud_span", "bar_w", "bar_h", "tab_t", "crown_r", "ramp_len",
    "string_pitch", "hole_d", "slot_w", "web_d",
)
ENTRY_DEPTH = 4.5
STRING_COUNT = 6


class RuleRejection(ValueError):
    def __init__(self, errors):
        super().__init__("Stop bar engineering rules rejected the supplied parameters.")
        self.errors = errors


def _drop(radius, x):
    return radius - math.sqrt(radius * radius - x * x)


def validate_parameters(payload):
    validate_dimensions(payload, DIMENSIONS, RuleRejection)
    try:
        p = {name: float(payload[name]) for name in DIMENSIONS}
    except OverflowError as exc:
        raise RuleRejection([{"code": "INVALID_PARAMETER", "fields": DIMENSIONS}]) from exc
    length, span, width, height, tab, radius, ramp, pitch, entry, slot, web = p.values()
    shoulder = (span - slot) / 2 - ramp
    outer_string = 2.5 * pitch
    if not 0 < shoulder < radius or outer_string >= radius or width <= 2 * ENTRY_DEPTH:
        raise RuleRejection([{"code": "SECTION_DOMAIN"}])
    rules = (
        ((length - span) / 2 <= math.hypot(width / 2, slot / 2 + 0.05), "EAR_CLEARANCE"),
        (5 * pitch + entry > span - slot - 6, "STRING_SLOT_CLEARANCE"),
        (shoulder + 0.35 * ramp < outer_string + entry / 2 + 1, "RAMP_CLEARANCE"),
        (height - _drop(radius, shoulder) < tab + 2, "CROWN_CLEARANCE"),
        (slot > width - 3.5, "SLOT_BACK_WALL"),
        (tab - 1.12 * entry < 0.8, "STRING_BASE_WEB"),
        (web > entry - 1.5, "COUNTERBORE_STEP"),
    )
    errors = [{"code": code} for rejected, code in rules if rejected]
    if errors:
        raise RuleRejection(errors)
    return p


def _section(node_id, points, segments, plane):
    return Node(node_id, "profile.multi_arc_polygon.v1", parameters={
        "points": Quantity(points, "mm"),
        "segments": Quantity(segments, "mm"),
        "plane": Quantity(plane, "1"),
    })


def _d_section(node_id, width, height):
    half = width / 2
    rise = min(0.58 * height, 0.90 * half)
    land = height - rise
    blend = min(0.20 * width, 0.45 * rise, 0.45 * half)
    crown = ((half - blend) ** 2 + rise ** 2 - blend ** 2) / (2 * (rise - blend))
    cy, cz = half - blend, height - crown
    distance = math.hypot(cy, land - cz)
    ty, tz = crown * cy / distance, cz + crown * (land - cz) / distance
    angle = math.atan2(tz - land, ty - cy) / 2
    my, mz = cy + blend * math.cos(angle), land + blend * math.sin(angle)
    points = ((-half, 0), (-half, land), (-ty, tz), (ty, tz), (half, land), (half, 0))
    return _section(node_id, points, ((1, -my, mz), (2, 0, height), (3, my, mz)), "YZ")


def _stations(ear, height, tab, radius, ramp):
    shoulder = ear - ramp
    shoulder_height = height - _drop(radius, shoulder)
    half = [(x, height - _drop(radius, x)) for x in (shoulder * i / 5 for i in range(6))]
    half.extend((shoulder + ramp * i / 14,
                 tab + (shoulder_height - tab) * (1 + math.cos(math.pi * i / 14)) / 2)
                for i in range(1, 15))
    half.append((ear + 1.4, tab))
    return sorted({(round(sign * x, 6), z) for x, z in half for sign in (-1, 1)})


def _ear(nodes, name, side, stud, ear, lobe, width, tab):
    join, tip = side * (ear - 1), stud + side * lobe
    half, radius = width / 2 - 0.15, 0.35 * lobe
    k = 0.2929 * radius
    plan = _section(f"{name}-plan", (
        (join, half), (tip - side * radius, half), (tip, half - radius),
        (tip, radius - half), (tip - side * radius, -half), (join, -half),
    ), ((1, tip - side * k, half - k), (3, tip - side * k, k - half)), "XY")
    blank = extrude(f"{name}-blank", plan.id, tab)
    cap = _d_section(f"{name}-tab-section", width, tab)
    cap_span = extrude(f"{name}-tab-span", cap.id, 4 * lobe)
    cap_fit = transform(f"{name}-tab-fit", cap_span.id, translation=(stud - 2 * lobe, 0, 0))
    capped = intersect(f"{name}-capped", blank.id, cap_fit.id)
    inboard, outboard = join - side, tip + side * 2
    wedge = polygon_profile(f"{name}-slope", (
        (inboard, 0), (inboard, tab + 2), (outboard, 0.55 * tab), (outboard, 0),
    ), "XZ")
    wedge_span = extrude(f"{name}-slope-span", wedge.id, -2 * width)
    wedge_fit = transform(f"{name}-slope-fit", wedge_span.id, translation=(0, -width, 0))
    tapered = intersect(f"{name}-tapered", capped.id, wedge_fit.id)
    trim = _d_section(f"{name}-trim-section", width - 0.06, tab - 0.03)
    trim_span = extrude(f"{name}-trim-span", trim.id, abs(tip - join) + 2)
    trim_fit = transform(f"{name}-trim-fit", trim_span.id, translation=(min(join, tip) - 1, 0, 0))
    finished = intersect(f"{name}-finished", tapered.id, trim_fit.id)
    nodes.extend((plan, blank, cap, cap_span, cap_fit, capped, wedge, wedge_span,
                  wedge_fit, tapered, trim, trim_span, trim_fit, finished))
    return finished


def _bore(nodes, name, diameter, length, x, y, z):
    profile = circle_profile(f"{name}-profile", diameter / 2, "XZ")
    bore = extrude(f"{name}-bore", profile.id, length)
    tool = transform(f"{name}-placed", bore.id, translation=(x, y, z))
    nodes.extend((profile, bore, tool))
    return tool


def _slot(nodes, name, stud, width, height, tab, slot):
    reach, radius = width / 2 + 1, slot / 2
    profile = _section(f"{name}-profile", (
        (-radius, 0), (radius, 0), (radius, reach), (-radius, reach),
    ), ((0, 0, -radius),), "XY")
    cutter = extrude(f"{name}-cutter", profile.id, 3 * max(height, tab))
    tool = transform(f"{name}-placed", cutter.id, translation=(stud, 0, -tab))
    nodes.extend((profile, cutter, tool))
    return tool


def _targets(nodes, field=None):
    return tuple((node.id, f"parameter:{field}" if field else "port:result", "realizes", "locked")
                 for node in nodes)


def build_graph(payload, *, requirements=()):
    p = validate_parameters(payload)
    length, span, width, height, tab, radius, ramp, pitch, entry, slot, web = p.values()
    ear, lobe = (span - slot) / 2, (length - span) / 2
    stations = _stations(ear, height, tab, radius, ramp)
    profiles = [_d_section(f"station-{i}", width, z) for i, (_, z) in enumerate(stations)]
    loft = Node("crowned-body", "solid.loft.v1",
                {f"section-{i}": Ref(section.id) for i, section in enumerate(profiles)},
                {"stations": Quantity(tuple(x for x, _ in stations), "mm"), "ruled": Quantity(True, "1")})
    nodes = [*profiles, loft]
    body = loft
    for side, name in ((-1, "left-ear"), (1, "right-ear")):
        tool = _ear(nodes, name, side, side * span / 2, ear, lobe, width, tab)
        body = union(f"{name}-joined", body.id, tool.id)
        nodes.append(body)

    profile_nodes = {node.id: node for node in nodes}
    bindings = {
        "overall_length": _targets([profile_nodes[f"{side}-ear-plan"] for side in ("left", "right")], "points"),
        "section_width": _targets(profiles, "points"),
        "crest_height": _targets([profiles[len(profiles) // 2]], "segments"),
        "crown_height": _targets(profiles, "segments") + _targets([loft], "stations"),
        "ramp_height": _targets(profiles, "segments") + _targets([loft], "stations"),
        "shoulder_height": _targets(profiles, "segments") + _targets([loft], "stations"),
        "section_contours": _targets(profiles, "points") + _targets(profiles, "segments") + _targets([loft]),
    }
    bore_groups = (
        ("web", web, 3 * width, 1.5 * width),
        ("rear", entry, ENTRY_DEPTH + 0.2, -width / 2 + ENTRY_DEPTH),
        ("front", entry, ENTRY_DEPTH + 0.2, width / 2 + 0.2),
    )
    for group, diameter, distance, y in bore_groups:
        for index in range(STRING_COUNT):
            x = (index - 2.5) * pitch
            z = tab - 0.62 * entry + _drop(radius, 2.5 * pitch) - _drop(radius, x)
            name = f"string-{group}-{index}"
            tool = _bore(nodes, name, diameter, distance, x, y, z)
            profile, bore, _ = nodes[-3:]
            body = cut(f"{name}-cut", body.id, tool.id)
            nodes.append(body)
            bindings["strings_through"] = bindings.get("strings_through", ()) + _targets([body])
            for check in ("string_pitch", "string_axis_elevation"):
                bindings[check] = bindings.get(check, ()) + _targets([tool], "translation")
            check = "web_diameter" if group == "web" else "entry_diameter"
            bindings[check] = bindings.get(check, ()) + _targets([profile], "radius")
            check = "string_count" if group == "web" else "entry_depth"
            targets = _targets([tool]) if group == "web" else (
                _targets([tool], "translation") + _targets([bore], "distance"))
            bindings[check] = bindings.get(check, ()) + targets
    bindings["entry_depth"] += _targets(profiles, "points")
    for side, name in ((-1, "left-slot"), (1, "right-slot")):
        tool = _slot(nodes, name, side * span / 2, width, height, tab, slot)
        profile, _, _ = nodes[-3:]
        body = cut(f"{name}-cut", body.id, tool.id)
        nodes.append(body)
        for check, targets in (
            ("stud_span", _targets([tool], "translation")),
            ("slot_width", _targets([profile], "points")),
            ("slots_through", _targets([tool], "translation") + _targets([body])),
        ):
            bindings[check] = bindings.get(check, ()) + targets
    specs = {f"stop_bar.{key}": value for key, value in bindings.items()}
    requirements = tuple(requirements)
    unknown = {req.id for req in requirements} - specs.keys()
    if unknown:
        raise ContractError("PACK_UNKNOWN_REQUIREMENT", f"No stop bar adapter mapping for {sorted(unknown)}.")
    return graph(FAMILY_ID, nodes, body.id, requirements,
                 {"pack": PACK_VERSION, "benchcad": SOURCE_COMMIT}, specs)
