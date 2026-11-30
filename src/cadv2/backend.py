"""CadQuery implementations of the declared shared operations."""

from dataclasses import dataclass
from types import MappingProxyType


@dataclass(frozen=True)
class ProfileGeometry:
    kind: str
    value: object
    plane: str


def _polygon(cq, inputs, *, points, plane):
    return ProfileGeometry("polygon", tuple(tuple(point) for point in points), plane)


def _circle(cq, inputs, *, radius, plane):
    return ProfileGeometry("circle", radius, plane)


def _arc_polygon(cq, inputs, *, points, arc_index, arc_midpoint, plane):
    return ProfileGeometry("arc_polygon", (tuple(tuple(point) for point in points),
                                           int(arc_index), tuple(arc_midpoint)), plane)


def _multi_arc_polygon(cq, inputs, *, points, segments, plane):
    return ProfileGeometry("multi_arc_polygon", (tuple(map(tuple, points)), tuple(map(tuple, segments))), plane)


def _profile_workplane(cq, profile):
    if not isinstance(profile, ProfileGeometry):
        raise TypeError("profile input is not a registered profile geometry")
    workplane = cq.Workplane(profile.plane)
    if profile.kind == "polygon":
        return workplane.polyline(profile.value).close()
    if profile.kind == "circle":
        return workplane.circle(profile.value)
    if profile.kind == "arc_polygon":
        points, arc_index, midpoint = profile.value
        arcs = {arc_index: midpoint}
    elif profile.kind == "multi_arc_polygon":
        points, segments = profile.value
        arcs = {index: (x, y) for index, x, y in segments}
    else:
        raise TypeError(f"unknown profile geometry {profile.kind!r}")
    result = workplane.moveTo(*points[0])
    endpoints = (*points[1:], points[0]) if len(points) - 1 in arcs else points[1:]
    for index, point in enumerate(endpoints):
        if index in arcs:
            result = result.threePointArc(arcs[index], point)
        else:
            result = result.lineTo(*point)
    return result.close()


def _loft(cq, inputs, *, stations, ruled):
    wires = []
    for index, station in enumerate(stations):
        workplane = _profile_workplane(cq, inputs[f"section-{index}"])
        wires.append(workplane.val().translate(workplane.plane.zDir * station))
    return cq.Solid.makeLoft(wires, ruled).clean()


def _extrude(cq, inputs, *, distance):
    return _profile_workplane(cq, inputs["profile"]).extrude(distance).val()


def _revolve(cq, inputs, *, angle, axis_start, axis_end):
    return _profile_workplane(cq, inputs["profile"]).revolve(
        angle, (*axis_start, 0), (*axis_end, 0)
    ).val()


def _transform(cq, inputs, *, axis, pivot, angle, translation):
    shape = inputs["shape"]
    axis_end = tuple(start + component for start, component in zip(pivot, axis))
    # Invoke zero-angle rotations and zero translations in the original
    # operation order to preserve the frozen native comparison behavior.
    return shape.rotate(tuple(pivot), axis_end, angle).translate(tuple(translation))


def _cut(cq, inputs):
    return cq.Workplane(obj=inputs["base"]).cut(inputs["tool"]).val()


def _union(cq, inputs):
    return cq.Workplane(obj=inputs["left"]).union(inputs["right"]).val()


def _intersect(cq, inputs):
    return cq.Workplane(obj=inputs["left"]).intersect(inputs["right"]).val()


KERNELS = MappingProxyType({
    "profile.polygon.v1": _polygon,
    "profile.circle.v1": _circle,
    "solid.extrude.v1": _extrude,
    "solid.revolve.v1": _revolve,
    "shape.transform.v1": _transform,
    "boolean.cut.v1": _cut,
})


PHASE3_KERNELS = MappingProxyType({
    "profile.arc_polygon.v1": _arc_polygon,
    "boolean.union.v1": _union,
    "boolean.intersect.v1": _intersect,
    "profile.multi_arc_polygon.v1": _multi_arc_polygon,
    "solid.loft.v1": _loft,
})


def kernel_for(name):
    if name in KERNELS:
        return KERNELS[name]
    return PHASE3_KERNELS[name]
