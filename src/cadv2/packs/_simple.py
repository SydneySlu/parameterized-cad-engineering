"""Small graph-building helpers shared by phase 3 domain packs."""

from __future__ import annotations

from math import isfinite

from ..model import Binding, Feature, Graph, Node, Quantity, Ref, Requirement


def finite_number(value):
    return type(value) in (int, float) and (type(value) is int or isfinite(value))


def strict_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def validate_dimensions(payload, fields, reject):
    missing = [field for field in fields if field not in payload]
    if missing:
        raise reject([{"code": "MISSING_REQUIRED", "fields": missing}])
    invalid = [field for field in fields
               if not finite_number(payload[field]) or payload[field] <= 0]
    if invalid:
        raise reject([{"code": "INVALID_PARAMETER", "fields": invalid}])


def polygon_profile(node_id, points, plane="XY"):
    return Node(node_id, "profile.polygon.v1", parameters={
        "points": Quantity(tuple(tuple(point) for point in points), "mm"),
        "plane": Quantity(plane, "1"),
    })


def circle_profile(node_id, radius, plane="XY"):
    return Node(node_id, "profile.circle.v1", parameters={
        "radius": Quantity(float(radius), "mm"),
        "plane": Quantity(plane, "1"),
    })


def arc_polygon_profile(node_id, points, *, arc_index, arc_midpoint, plane="XY"):
    return Node(node_id, "profile.arc_polygon.v1", parameters={
        "points": Quantity(tuple(tuple(point) for point in points), "mm"),
        "arc_index": Quantity(arc_index, "1"),
        "arc_midpoint": Quantity(tuple(arc_midpoint), "mm"),
        "plane": Quantity(plane, "1"),
    })


def extrude(node_id, profile_id, distance):
    return Node(node_id, "solid.extrude.v1", {"profile": Ref(profile_id)}, {
        "distance": Quantity(float(distance), "mm"),
    })


def transform(node_id, source_id, *, translation=(0, 0, 0), angle=0, axis=(0, 0, 1)):
    return Node(node_id, "shape.transform.v1", {"shape": Ref(source_id)}, {
        "translation": Quantity(tuple(translation), "mm"),
        "angle": Quantity(float(angle), "deg"),
        "axis": Quantity(tuple(axis), "1"),
    })


def cut(node_id, base_id, tool_id):
    return Node(node_id, "boolean.cut.v1", {
        "base": Ref(base_id), "tool": Ref(tool_id),
    })


def union(node_id, left_id, right_id):
    return Node(node_id, "boolean.union.v1", {
        "left": Ref(left_id), "right": Ref(right_id),
    })


def intersect(node_id, left_id, right_id):
    return Node(node_id, "boolean.intersect.v1", {
        "left": Ref(left_id), "right": Ref(right_id),
    })


def revolve(node_id, profile_id):
    return Node(node_id, "solid.revolve.v1", {"profile": Ref(profile_id)})


def requirement_bindings(requirements, result_id, binding_specs=None):
    specs = binding_specs or {}
    bindings = []
    for item in requirements:
        spec = specs.get(
            item.id, (result_id, "port:result", "realizes", "locked"))
        targets = spec if spec and isinstance(spec[0], tuple) else (spec,)
        for node_id, target_ref, role, mutability in targets:
            bindings.append(Binding(item.id, node_id, target_ref, role, item.check_id, mutability))
    return tuple(bindings)


def graph(family_id, nodes, result_id, requirements=(), provenance=None, binding_specs=None):
    requirements = tuple(requirements)
    return Graph(
        family_id,
        tuple(nodes),
        Ref(result_id),
        requirements,
        requirement_bindings(requirements, result_id, binding_specs),
        (Feature("body", "part", Ref(result_id)),),
        provenance or {},
    )
