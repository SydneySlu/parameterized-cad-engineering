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
        result = workplane.moveTo(*points[0])
        for index, point in enumerate(points[1:], start=1):
            if index - 1 == arc_index:
                result = result.threePointArc(midpoint, point)
            else:
                result = result.lineTo(*point)
        return result.close()
    raise TypeError(f"unknown profile geometry {profile.kind!r}")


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
})


def kernel_for(name):
    if name in KERNELS:
        return KERNELS[name]
    return PHASE3_KERNELS[name]
