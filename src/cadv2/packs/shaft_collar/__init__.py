"""Translate the frozen shaft-collar rules and construction into shared operations."""

from __future__ import annotations

from hashlib import sha256
import json

from schema.set_screw_shaft_collar import validate_parameters

from ...model import Binding, ContractError, Feature, Graph, Node, Quantity, Ref, Requirement

FAMILY_ID = "set_screw_shaft_collar"
PACK_VERSION = "shaft-collar.v1"
SOURCE_COMMIT = "035f467142888edfd0bd7cd73906f9b155c8f43c"
SOURCE_AUDIT = "agent-work/data/DATA-003-single-family-audit/source-audit.md"
LICENSE_AUDIT = "agent-work/data/DATA-003-single-family-audit/license-matrix.md"
_PITCH = {3: 0.5, 4: 0.7, 5: 0.8, 6: 1.0, 8: 1.25, 10: 1.5, 12: 1.75}


class RuleRejection(ValueError):
    def __init__(self, errors: list[dict]):
        super().__init__("Frozen shaft-collar rules rejected the supplied parameters.")
        self.errors = errors


def validated_catalog(payload: dict) -> dict:
    checked = validate_parameters(payload)
    if not checked.ok:
        raise RuleRejection([error.as_dict() for error in checked.errors])
    return checked.normalized


def _revolved_profile(node_id, points):
    profile_id = f"{node_id}-profile"
    profile = Node(profile_id, "profile.polygon.v1", parameters={
        "points": Quantity(tuple(points), "mm"),
        "plane": Quantity("XZ", "1"),
    })
    solid = Node(node_id, "solid.revolve.v1", {"profile": Ref(profile_id)})
    return profile, solid


def _body_points(bore, outer, width, wall):
    chamfer = min(max(0.25, 0.012 * bore), 0.18 * wall, 0.08 * width)
    return (
        (bore / 2 + chamfer, 0), (outer / 2 - chamfer, 0), (outer / 2, chamfer),
        (outer / 2, width - chamfer), (outer / 2 - chamfer, width),
        (bore / 2 + chamfer, width), (bore / 2, width - chamfer), (bore / 2, chamfer),
    )


def _cutter_points(diameter, wall):
    pitch = _PITCH[diameter]
    major = diameter / 2
    minor = major - 0.5413 * pitch
    entry = major + 0.1 * pitch
    z_in, z_out = 0.5, 0.5 + wall
    z0, z1 = z_in + (entry - minor), z_out - (entry - minor)
    if minor <= 0 or z1 < z0:
        raise ContractError("PACK_GEOMETRY_DOMAIN", "Ring approximation falls outside the frozen domain.")
    turns = max(1, int((z1 - z0) / pitch))
    points = [(0.0, 0.0), (entry, 0.0), (entry, z_in), (minor, z0)]
    for index in range(turns):
        zk = z0 + index * pitch
        points.extend((
            (minor, zk + pitch / 8), (major, zk + pitch / 2 - pitch / 16),
            (major, zk + pitch / 2 + pitch / 16), (minor, zk + pitch - pitch / 8),
        ))
    points.extend(((minor, z1), (entry, z_out), (entry, wall + 1), (0.0, wall + 1)))
    return points


def _hole_nodes(name, target, bore, width, angle):
    radial = Node(f"{name}-radial", "shape.transform.v1", {"shape": Ref("hole-tool")}, {
        "axis": Quantity((0, 1, 0), "1"),
        "angle": Quantity(90, "deg"),
    })
    offset = Node(f"{name}-offset", "shape.transform.v1", {"shape": Ref(radial.id)}, {
        "translation": Quantity((bore / 2 - 0.5, 0, width * 0.5), "mm"),
    })
    placement = Node(f"{name}-angle", "shape.transform.v1", {"shape": Ref(offset.id)}, {
        "angle": Quantity(angle, "deg"),
    })
    cut = Node(f"{name}-cut", "boolean.cut.v1", {"base": Ref(target), "tool": Ref(placement.id)})
    return radial, offset, placement, cut


def _requirements(requirements, final):
    targets = {
        "bore": ("body", "feature:body", "locked"),
        "outer": ("body", "feature:body", "locked"),
        "width": ("body", "feature:body", "locked"),
        "hole_count": (final, "port:result", "locked"),
        "screw_length": ("body", "feature:body", "locked"),
    }
    for name in ("primary", "secondary") if final == "secondary-cut" else ("primary",):
        targets.update({
            f"{name}_angle": (f"{name}-angle", "parameter:angle", "editable"),
            f"{name}_center": (f"{name}-offset", "parameter:translation", "locked"),
            f"{name}_breakout": (f"{name}-cut", f"feature:radial_holes.{name}", "locked"),
            f"{name}_major_d": ("hole-tool", "port:result", "locked"),
            f"{name}_minor_d": ("hole-tool", "port:result", "locked"),
        })
    bindings = []
    for fact in requirements:
        if fact.id not in targets:
            raise ContractError("PACK_UNKNOWN_REQUIREMENT", f"No collar adapter mapping for {fact.id}.")
        node, target, mutability = targets[fact.id]
        bindings.append(Binding(fact.id, node, target, "realizes", fact.check_id, mutability))
        if fact.id == "hole_count" and final == "secondary-cut":
            bindings.append(Binding(fact.id, "primary-cut", "port:result", "supports", fact.check_id))
    return tuple(bindings)


def build_graph(payload: dict, *, requirements: tuple[Requirement, ...] = ()) -> Graph:
    resolved = validated_catalog(payload)
    requirements = tuple(requirements)
    bore, outer, width = (float(resolved[field]) for field in ("bore_d", "outer_d", "width"))
    wall = (outer - bore) / 2
    nodes = (
        *_revolved_profile("body", _body_points(bore, outer, width, wall)),
        *_revolved_profile("hole-tool", _cutter_points(resolved["screw_d"], wall)),
        *_hole_nodes("primary", "body", bore, width, 0),
    )
    features = (
        Feature("body", "part", Ref("body")),
        Feature("radial_holes.primary", "radial_holes", Ref("primary-cut")),
    )
    final = "primary-cut"
    if resolved["second_screw"]:
        nodes += _hole_nodes("secondary", final, bore, width, 135)
        features += (Feature("radial_holes.secondary", "radial_holes", Ref("secondary-cut")),)
        final = "secondary-cut"
    catalog_sha = sha256(json.dumps(resolved, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return Graph(
        FAMILY_ID, nodes, Ref(final), requirements, _requirements(requirements, final), features,
        {
            "pack_version": PACK_VERSION, "source_commit": SOURCE_COMMIT,
            "source_audit": SOURCE_AUDIT, "license_audit": LICENSE_AUDIT, "catalog_sha256": catalog_sha,
        },
    )
