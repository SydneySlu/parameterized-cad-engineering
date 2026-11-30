"""Static operation specifications. This registry has no CAD dependency."""

from __future__ import annotations

from dataclasses import dataclass
from types import MappingProxyType
from typing import Mapping

from .model import Quantity


@dataclass(frozen=True)
class Parameter:
    unit: str
    kind: str
    default: Quantity | None = None


@dataclass(frozen=True)
class Operation:
    inputs: Mapping[str, str]
    parameters: Mapping[str, Parameter]
    output: str
    ordered_profiles: bool = False


def _spec(inputs, parameters, output, *, ordered_profiles=False):
    return Operation(MappingProxyType(inputs), MappingProxyType(parameters), output, ordered_profiles)


_profile_plane = Parameter("1", "plane", Quantity("XY", "1"))
_origin = Quantity((0, 0, 0), "mm")

OPERATIONS = MappingProxyType({
    "profile.polygon.v1": _spec({}, {"points": Parameter("mm", "polygon"), "plane": _profile_plane}, "profile"),
    "profile.circle.v1": _spec({}, {"radius": Parameter("mm", "positive"), "plane": _profile_plane}, "profile"),
    "solid.extrude.v1": _spec({"profile": "profile"}, {"distance": Parameter("mm", "nonzero")}, "solid"),
    "solid.revolve.v1": _spec({"profile": "profile"}, {
        "angle": Parameter("deg", "sweep", Quantity(360, "deg")),
        "axis_start": Parameter("mm", "vec2", Quantity((0, 0), "mm")),
        "axis_end": Parameter("mm", "vec2", Quantity((0, 1), "mm")),
    }, "solid"),
    "shape.transform.v1": _spec({"shape": "solid"}, {
        "axis": Parameter("1", "axis", Quantity((0, 0, 1), "1")),
        "pivot": Parameter("mm", "vec3", _origin),
        "angle": Parameter("deg", "number", Quantity(0, "deg")),
        "translation": Parameter("mm", "vec3", _origin),
    }, "solid"),
    "boolean.cut.v1": _spec({"base": "solid", "tool": "solid"}, {}, "solid"),
})

# Phase 3 operations are kept in a separate registry so the frozen phase 2
# v1 schema and compatibility assertions remain unchanged.
PHASE3_OPERATIONS = MappingProxyType({
    "profile.arc_polygon.v1": _spec({}, {
        "points": Parameter("mm", "polygon"),
        "arc_index": Parameter("1", "number"),
        "arc_midpoint": Parameter("mm", "vec2"),
        "plane": _profile_plane,
    }, "profile"),
    "boolean.union.v1": _spec({"left": "solid", "right": "solid"}, {}, "solid"),
    "boolean.intersect.v1": _spec({"left": "solid", "right": "solid"}, {}, "solid"),
    "profile.multi_arc_polygon.v1": _spec({}, {
        "points": Parameter("mm", "polygon"),
        "segments": Parameter("mm", "arc_midpoints"),
        "plane": _profile_plane,
    }, "profile"),
    "solid.loft.v1": _spec({}, {
        "stations": Parameter("mm", "stations"),
        "ruled": Parameter("1", "boolean", Quantity(False, "1")),
    }, "solid", ordered_profiles=True),
})


def operation_spec(name):
    if name in OPERATIONS:
        return OPERATIONS[name]
    return PHASE3_OPERATIONS[name]
