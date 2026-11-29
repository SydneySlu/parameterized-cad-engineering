"""CadQuery implementations of the declared shared operations."""

from types import MappingProxyType


def _polygon(cq, inputs, *, points, plane):
    return cq.Workplane(plane).polyline(points).close()


def _circle(cq, inputs, *, radius, plane):
    return cq.Workplane(plane).circle(radius)


def _extrude(cq, inputs, *, distance):
    return inputs["profile"].extrude(distance).val()


def _revolve(cq, inputs, *, angle, axis_start, axis_end):
    return inputs["profile"].revolve(angle, (*axis_start, 0), (*axis_end, 0)).val()


def _transform(cq, inputs, *, axis, pivot, angle, translation):
    shape = inputs["shape"]
    axis_end = tuple(start + component for start, component in zip(pivot, axis))
    # Invoke zero-angle rotations and zero translations in the original
    # operation order to preserve the frozen native comparison behavior.
    return shape.rotate(tuple(pivot), axis_end, angle).translate(tuple(translation))


def _cut(cq, inputs):
    return cq.Workplane(obj=inputs["base"]).cut(inputs["tool"]).val()


KERNELS = MappingProxyType({
    "profile.polygon.v1": _polygon,
    "profile.circle.v1": _circle,
    "solid.extrude.v1": _extrude,
    "solid.revolve.v1": _revolve,
    "shape.transform.v1": _transform,
    "boolean.cut.v1": _cut,
})
