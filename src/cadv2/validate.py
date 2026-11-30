"""Validate graph structure and derive its requirement indexes."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Mapping
from dataclasses import replace
from graphlib import CycleError, TopologicalSorter
import math
import re

from .model import Binding, ContractError, Feature, Graph, Node, Quantity, Ref, Requirement, ValidatedGraph, VERSION
from .registry import OPERATIONS, PHASE3_OPERATIONS, operation_spec

_IDENTIFIER = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_.-]*")
_UNITS = {"mm", "deg", "1"}


def _require(valid, code, message, node_id=None):
    if not valid:
        raise ContractError(code, message, node_id=node_id)


def _identifier(value):
    return isinstance(value, str) and _IDENTIFIER.fullmatch(value) is not None


def _number(value):
    try:
        return type(value) in (int, float) and math.isfinite(value)
    except OverflowError:
        return False


def _vector(value, size):
    return isinstance(value, (tuple, list)) and len(value) == size and all(map(_number, value))


_VALUE_TYPES = {
    "number": _number,
    "positive": lambda v: _number(v) and v > 0,
    "nonzero": lambda v: _number(v) and v != 0,
    "sweep": lambda v: _number(v) and 0 < v <= 360,
    "polygon": lambda v: isinstance(v, (tuple, list)) and len(v) >= 3 and all(_vector(p, 2) for p in v),
    "vec2": lambda v: _vector(v, 2),
    "vec3": lambda v: _vector(v, 3),
    "axis": lambda v: _vector(v, 3) and any(v),
    "plane": lambda v: isinstance(v, str) and v in {"XY", "XZ", "YZ"},
    "arc_midpoints": lambda v: isinstance(v, (tuple, list)) and bool(v) and all(_vector(p, 3) for p in v),
    "stations": lambda v: isinstance(v, (tuple, list)) and len(v) >= 2
    and all(map(_number, v)) and all(a < b for a, b in zip(v, v[1:])),
    "boolean": lambda v: type(v) is bool,
}


def operation_parameters(node: Node) -> dict:
    spec = operation_spec(node.operation)
    return {
        name: node.parameters.get(name, parameter.default).value
        for name, parameter in spec.parameters.items()
    }


def _check_parameters(node):
    spec = operation_spec(node.operation)
    _require(set(node.parameters) <= spec.parameters.keys(), "UNKNOWN_PARAMETER", "Unregistered operation parameter.", node.id)
    for name, parameter in spec.parameters.items():
        quantity = node.parameters.get(name, parameter.default)
        _require(isinstance(quantity, Quantity), "INVALID_PARAMETER", f"Missing or untyped parameter {name}.", node.id)
        _require(quantity.unit == parameter.unit, "UNIT_MISMATCH", f"{name} requires {parameter.unit}.", node.id)
        _require(_VALUE_TYPES[parameter.kind](quantity.value), "INVALID_PARAMETER", f"Invalid value for {name}.", node.id)
    if node.operation == "solid.revolve.v1":
        values = operation_parameters(node)
        _require(tuple(values["axis_start"]) != tuple(values["axis_end"]), "INVALID_PARAMETER", "Revolve needs a nonzero axis.", node.id)
    if node.operation == "profile.arc_polygon.v1":
        index = node.parameters["arc_index"].value
        points = node.parameters["points"].value
        _require(type(index) is int and 0 <= index < len(points) - 1,
                 "INVALID_PARAMETER", "Arc index must identify a polygon segment.", node.id)
    if node.operation == "profile.multi_arc_polygon.v1":
        values = operation_parameters(node)
        indices = [segment[0] for segment in values["segments"]]
        _require(len(set(indices)) == len(indices) and all(
            type(i) is int and 0 <= i < len(values["points"]) for i in indices),
            "INVALID_PARAMETER", "Arc indices must identify distinct polygon segments.", node.id)


def _input_types(node, spec):
    if spec.ordered_profiles:
        stations = operation_parameters(node)["stations"]
        return {f"section-{index}": "profile" for index in range(len(stations))}
    return spec.inputs


def _output_type(reference, nodes, owner=None):
    _require(isinstance(reference, Ref) and _identifier(reference.node_id) and reference.node_id in nodes,
             "UNKNOWN_REFERENCE", "Output reference must name a graph node.", owner)
    _require(reference.port == "result", "UNKNOWN_PORT", "Unregistered output port.", owner)
    return operation_spec(nodes[reference.node_id].operation).output


def validate_graph(graph: Graph) -> ValidatedGraph:
    _require(isinstance(graph, Graph) and graph.version == VERSION, "GRAPH_VERSION", "Unsupported graph version.")
    _require(_identifier(graph.family_id), "INVALID_FAMILY_ID", "Expected a stable opaque family ID.")
    _require(isinstance(graph.provenance, Mapping)
             and all(_identifier(k) and isinstance(v, str) and v for k, v in graph.provenance.items()),
             "INVALID_PROVENANCE", "Provenance keys and source records must be nonempty strings.")
    _require(all(isinstance(value, (list, tuple)) for value in (graph.nodes, graph.features, graph.requirements, graph.bindings)),
             "INVALID_GRAPH", "Nodes, features, requirements and bindings must be sequences.")
    nodes = {}
    for node in graph.nodes:
        _require(isinstance(node, Node) and _identifier(node.id) and node.id not in nodes,
                 "DUPLICATE_OR_INVALID_NODE", "Expected unique valid node IDs.")
        _require(_identifier(node.operation) and node.operation in (set(OPERATIONS) | set(PHASE3_OPERATIONS)),
                 "UNKNOWN_OPERATION", "Operation is outside the versioned allowlist.", node.id)
        _require(isinstance(node.inputs, Mapping) and isinstance(node.parameters, Mapping),
                 "INVALID_NODE", "Node ports and parameters must be named maps.", node.id)
        _check_parameters(node)
        nodes[node.id] = node

    sorter = TopologicalSorter()
    dependencies = {}
    for node in nodes.values():
        spec = operation_spec(node.operation)
        expected = _input_types(node, spec)
        _require(node.inputs.keys() == expected.keys(), "INPUT_PORTS", "Input ports must match operation spec.", node.id)
        for name, reference in node.inputs.items():
            _require(_output_type(reference, nodes, node.id) == expected[name],
                     "PORT_TYPE_MISMATCH", f"Incompatible type at port {name}.", node.id)
        if spec.ordered_profiles:
            planes = {operation_parameters(nodes[ref.node_id])["plane"] for ref in node.inputs.values()}
            _require(len(planes) == 1, "INVALID_PARAMETER", "Loft sections must have a common plane.", node.id)
        dependencies[node.id] = tuple(dict.fromkeys(node.inputs[name].node_id for name in expected))
        sorter.add(node.id, *dependencies[node.id])
    try:
        order = tuple(sorter.static_order())
    except CycleError as exc:
        raise ContractError("DEPENDENCY_CYCLE", "Operation graph must be acyclic.") from exc
    _require(_output_type(graph.result, nodes) == "solid", "RESULT_TYPE", "Graph must return a solid port.")
    reachable = set()
    pending = [graph.result.node_id]
    while pending:
        node_id = pending.pop()
        if node_id in reachable:
            continue
        reachable.add(node_id)
        pending.extend(dependencies[node_id])

    features = {}
    for feature in graph.features:
        _require(isinstance(feature, Feature) and _identifier(feature.id) and _identifier(feature.scope)
                 and feature.id not in features, "INVALID_FEATURE", "Expected unique named features with explicit scopes.")
        _output_type(feature.target, nodes)
        features[feature.id] = feature

    requirements = {}
    for requirement in graph.requirements:
        _require(isinstance(requirement, Requirement) and _identifier(requirement.id)
                 and requirement.id not in requirements, "INVALID_REQUIREMENT", "Expected unique requirement IDs.")
        _require(_identifier(requirement.check_id) and isinstance(requirement.source_ref, str) and requirement.source_ref.strip()
                 and isinstance(requirement.unit, str) and requirement.unit in _UNITS
                 and _number(requirement.tolerance) and requirement.tolerance >= 0,
                 "INVALID_REQUIREMENT", "Requirement needs a source, check, unit and nonnegative tolerance.")
        _require(_number(requirement.expected) or (requirement.unit == "1"
                 and isinstance(requirement.expected, (str, bool)) and requirement.tolerance == 0),
                 "INVALID_REQUIREMENT", "Invalid requirement expectation.")
        requirements[requirement.id] = requirement

    by_requirement = defaultdict(list)
    by_node = defaultdict(list)
    keys = set()
    for binding in graph.bindings:
        _require(isinstance(binding, Binding) and isinstance(binding.target_ref, str)
                 and _identifier(binding.requirement_id) and binding.requirement_id in requirements
                 and _identifier(binding.node_id) and binding.node_id in nodes,
                 "DANGLING_BINDING", "Binding must name a requirement and node.")
        _require(binding.node_id in reachable, "UNREACHABLE_BINDING",
                 "A binding must target a node reachable upstream of graph.result.", binding.node_id)
        kind, _, target = binding.target_ref.partition(":")
        node = nodes[binding.node_id]
        target_valid = (
            (kind == "parameter" and target in node.parameters)
            or (kind == "port" and target == "result")
            or (kind == "feature" and target in features and features[target].target.node_id == node.id)
        )
        key = (binding.requirement_id, binding.node_id, binding.target_ref)
        _require(target_valid and key not in keys and binding.check_id == requirements[binding.requirement_id].check_id
                 and binding.role in ("realizes", "supports") and binding.mutability in ("locked", "editable")
                 and (binding.mutability == "locked" or (kind == "parameter" and binding.role == "realizes")),
                 "INVALID_BINDING", "Binding target, check, role or mutability is invalid.", node.id)
        keys.add(key)
        by_requirement[binding.requirement_id].append(binding)
        by_node[binding.node_id].append(binding)

    for req_id in requirements:
        _require(any(binding.role == "realizes" for binding in by_requirement[req_id]),
                 "UNBOUND_REQUIREMENT", f"Requirement {req_id} needs a realizing binding.")
    return ValidatedGraph(
        order,
        dependencies,
        {key: tuple(bindings) for key, bindings in by_requirement.items()},
        {node_id: tuple(by_node[node_id]) for node_id in nodes},
    )


def apply_patch(graph: Graph, requirement_id: str, updates: dict[tuple[str, str], Quantity]) -> Graph:
    _require(_identifier(requirement_id), "PATCH_OUT_OF_SCOPE", "Patch must name a requirement.")
    checked = validate_graph(graph)
    bindings = checked.by_requirement.get(requirement_id, ())
    allowed = {(item.node_id, item.target_ref.removeprefix("parameter:"))
               for item in bindings if item.mutability == "editable"}
    locked = {
        (item.node_id, item.target_ref)
        for items in checked.by_requirement.values()
        for item in items
        if item.mutability == "locked"
    }
    _require(isinstance(updates, dict) and bool(updates) and updates.keys() <= allowed, "PATCH_OUT_OF_SCOPE",
             "Only explicitly writable parameters for the failed requirement may change.")
    for node_id, parameter in updates:
        _require((node_id, f"parameter:{parameter}") not in locked, "PATCH_LOCKED_TARGET",
                 "A locked binding overrides an editable binding for the same target.", node_id)
    nodes = []
    for node in graph.nodes:
        edits = {field: value for (node_id, field), value in updates.items() if node_id == node.id}
        nodes.append(replace(node, parameters={**node.parameters, **edits}) if edits else node)
    patched = replace(graph, nodes=tuple(nodes))
    validate_graph(patched)
    return patched
