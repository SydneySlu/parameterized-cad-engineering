"""Execute a shared graph and verify its native and STEP geometry."""

from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

from .backend import kernel_for
from .model import Graph
from .serialization import graph_sha256
from .validate import operation_parameters, validate_graph


class ExecutionError(RuntimeError):
    def __init__(self, stage: str, message: str, *, node_id: str | None = None):
        super().__init__(message)
        self.stage = stage
        self.node_id = node_id


@dataclass(frozen=True)
class ExecutionResult:
    shape: Any
    native: dict
    readback: dict
    repeatability: dict
    roundtrip: dict
    step_path: Path
    step_sha256: str
    graph_sha256: str
    nodes: tuple[str, ...]


def _build(cq, graph, order):
    nodes = {node.id: node for node in graph.nodes}
    outputs = {}
    for node_id in order:
        node = nodes[node_id]
        inputs = {key: outputs[ref.node_id] for key, ref in node.inputs.items()}
        try:
            outputs[node_id] = kernel_for(node.operation)(cq, inputs, **operation_parameters(node))
        except Exception as exc:
            raise ExecutionError("build", f"{node.operation} failed: {str(exc)[:250]}", node_id=node_id) from exc
    return outputs[graph.result.node_id]


def execute(graph: Graph, *, output_dir: str | Path) -> ExecutionResult:
    checked = validate_graph(graph)
    graph_digest = graph_sha256(graph)
    try:
        import cadquery as cq
    except ImportError as exc:
        raise ExecutionError("runtime", "The pinned CadQuery runtime is unavailable.") from exc

    from cad_compilation.geometry import compare_native_repeat, compare_roundtrip, summarize

    shape = _build(cq, graph, checked.order)
    repeated = _build(cq, graph, checked.order)
    stage = "post_geometry"
    try:
        native = summarize(shape)
        repeatability = compare_native_repeat(native, summarize(repeated))
        if not repeatability["pass"]:
            raise ExecutionError(stage, "Native repeat differs under frozen comparison.")
        stage = "step_export"
        output = Path(output_dir)
        output.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(prefix=".cadv2-", dir=output) as scratch:
            staged = Path(scratch) / "part.step"
            shape.exportStep(str(staged))
            raw = staged.read_bytes()
            if not raw:
                raise ExecutionError(stage, "STEP export produced an empty file.")
            stage = "step_readback"
            readback = summarize(cq.importers.importStep(str(staged)).val())
            roundtrip = compare_roundtrip(native, readback)
            if not roundtrip["pass"]:
                raise ExecutionError(stage, "STEP geometry differs under frozen comparison.")
            digest = sha256(raw).hexdigest()
            step_path = output / f"{digest}.step"
            staged.replace(step_path)
    except ExecutionError:
        raise
    except Exception as exc:
        raise ExecutionError(stage, str(exc)[:350]) from exc
    return ExecutionResult(shape, native, readback, repeatability, roundtrip, step_path, digest, graph_digest, checked.order)
