"""Versioned data types for the shared CAD operation graph."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Mapping

VERSION = "cadv2.operation-graph.v1"


class ContractError(ValueError):
    def __init__(self, code: str, message: str, *, node_id: str | None = None):
        super().__init__(message)
        self.code = code
        self.node_id = node_id


@dataclass(frozen=True)
class Quantity:
    value: object
    unit: str


@dataclass(frozen=True)
class Ref:
    node_id: str
    port: str = "result"


@dataclass(frozen=True)
class Node:
    id: str
    operation: str
    inputs: Mapping[str, Ref] = field(default_factory=dict)
    parameters: Mapping[str, Quantity] = field(default_factory=dict)


@dataclass(frozen=True)
class Requirement:
    id: str
    source_ref: str
    expected: bool | str | int | float
    unit: str
    tolerance: float
    check_id: str


@dataclass(frozen=True)
class Binding:
    requirement_id: str
    node_id: str
    target_ref: str
    role: str
    check_id: str
    mutability: str = "locked"


@dataclass(frozen=True)
class Feature:
    id: str
    scope: str
    target: Ref


@dataclass(frozen=True)
class Graph:
    family_id: str
    nodes: tuple[Node, ...]
    result: Ref
    requirements: tuple[Requirement, ...] = ()
    bindings: tuple[Binding, ...] = ()
    features: tuple[Feature, ...] = ()
    provenance: Mapping[str, str] = field(default_factory=dict)
    version: str = VERSION


@dataclass(frozen=True)
class ValidatedGraph:
    order: tuple[str, ...]
    dependencies: Mapping[str, tuple[str, ...]]
    by_requirement: Mapping[str, tuple[Binding, ...]]
    by_node: Mapping[str, tuple[Binding, ...]]
