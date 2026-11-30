"""Serialize versioned graphs and validate JSON before it reaches a kernel."""

from dataclasses import asdict
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path

from .model import Binding, ContractError, Feature, Graph, Node, Quantity, Ref, Requirement
from .registry import PHASE3_OPERATIONS
from .validate import validate_graph


@lru_cache(maxsize=1)
def _json_validator():
    from jsonschema import Draft202012Validator

    schema_path = (Path(__file__).resolve().parents[2] / "agent-work" / "typed-cad-ir"
                   / "PHASE-2" / "operation-graph-v1.schema.json")
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    schema["$defs"]["node"]["properties"]["operation"]["enum"].extend(PHASE3_OPERATIONS)
    schema["$defs"]["quantity"]["properties"]["value"]["oneOf"].extend((
        {"type": "boolean"},
        {"type": "array", "minItems": 4, "items": {"type": "number"}},
        {"type": "array", "minItems": 1,
         "items": {"type": "array", "minItems": 3, "maxItems": 3, "items": {"type": "number"}}},
    ))
    return Draft202012Validator(schema)


def graph_json(graph: Graph) -> str:
    validate_graph(graph)
    return json.dumps(asdict(graph), ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def graph_sha256(graph: Graph) -> str:
    return sha256(graph_json(graph).encode()).hexdigest()


def _json_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ContractError("INVALID_GRAPH_JSON", f"Duplicate JSON key {key}.")
        result[key] = value
    return result


def _node(id, operation, inputs, parameters):
    return Node(id, operation, {key: Ref(**value) for key, value in inputs.items()},
                {key: Quantity(**value) for key, value in parameters.items()})


def _feature(id, scope, target):
    return Feature(id, scope, Ref(**target))


def _graph(family_id, nodes, result, requirements, bindings, features, provenance, version):
    return Graph(
        family_id, tuple(_node(**item) for item in nodes), Ref(**result),
        tuple(Requirement(**item) for item in requirements), tuple(Binding(**item) for item in bindings),
        tuple(_feature(**item) for item in features), provenance, version,
    )


def parse_graph(raw: str | bytes) -> Graph:
    if not isinstance(raw, (str, bytes)):
        raise ContractError("INVALID_GRAPH_JSON", "Expected serialized JSON text or bytes.")
    try:
        document = json.loads(raw, object_pairs_hook=_json_object)
        error = next(_json_validator().iter_errors(document), None)
        if error:
            raise ContractError("INVALID_GRAPH_JSON", f"JSON structure rejected at {error.json_path}: {error.message[:200]}")
        graph = _graph(**document)
    except ContractError:
        raise
    except (ValueError, TypeError, AttributeError) as exc:
        raise ContractError("INVALID_GRAPH_JSON", f"Invalid graph JSON: {str(exc)[:200]}") from exc
    validate_graph(graph)
    return graph
