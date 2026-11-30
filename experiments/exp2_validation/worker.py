"""One isolated construction or B-Rep measurement process."""

import sys
from contextlib import ExitStack
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter_ns
from unittest.mock import patch

from .io import decode, encode, write


def run_build(task, directory, started):
    import cadquery as cq
    from cadv2 import Node, Quantity, Requirement, execute, validate_graph
    from cadv2 import executor
    from cadv2.packs import (clevis_fork_head, shaft_collar, slotted_din_rail,
                             speaker_pole_mount_socket, stop_bar_tailpiece)
    from cadv2.registry import operation_spec

    packs = {pack.FAMILY_ID: pack for pack in (
        shaft_collar, slotted_din_rail, clevis_fork_head, speaker_pole_mount_socket,
        stop_bar_tailpiece)}
    pack = packs[task["family_id"]]
    endpoint = task["endpoint"]
    aliases = {"socket.mount_hole_layout": "socket.mount_hole_bcd"}
    names = list(dict.fromkeys(aliases.get(key, key) for key in task["requirement_ids"]))
    bound = tuple(Requirement(key, "phase4-binding-projection", 0, "1", 0, key) for key in names)
    try:
        graph = pack.build_graph(endpoint["parameters"], requirements=bound)
    except pack.RuleRejection as exc:
        return {"status": "rejected", "codes": [row["code"] for row in exc.errors]}
    if task["rules_only"]:
        raise ValueError("Rules accepted a rule-control input")

    nodes = {node.id: node for node in graph.nodes}
    for change in endpoint["node_changes"]:
        node = nodes[change["node"]]
        if "operation" in change:
            source, target = operation_spec(node.operation), operation_spec(change["operation"])
            if (source.inputs, source.output) != (target.inputs, target.output):
                raise ValueError("Replacement operation has incompatible ports")
            nodes[node.id] = Node(node.id, change["operation"], node.inputs,
                                  {key: Quantity(**value) for key, value in change["parameters"].items()})
        else:
            key = change["parameter"]
            nodes[node.id] = replace(node, parameters=node.parameters | {
                key: Quantity(change["value"], node.parameters[key].unit)})
    graph = replace(graph, nodes=tuple(nodes.values()))
    checked = validate_graph(graph)
    bindings = {}
    for key in task["requirement_ids"]:
        bindings[key] = [{
            "node_id": binding.node_id, "target": binding.target_ref, "role": binding.role,
            "mutability": binding.mutability,
            "dependency_ids": list(checked.dependencies[binding.node_id]),
        } for binding in checked.by_requirement[aliases.get(key, key)]
            if not (binding.node_id == graph.result.node_id and binding.target_ref == "port:result"
                    and pack in {speaker_pole_mount_socket, clevis_fork_head, slotted_din_rail})]
        if not bindings[key]:
            raise ValueError(f"Missing feature binding for {key}")

    def instrument(action, count, stage):
        def wrapped(*args, **kwargs):
            started(count, stage)
            return action(*args, **kwargs)
        return wrapped

    with ExitStack() as hooks:
        for obj, name, count, stage in (
            (executor, "_build", "native_builds", "build"),
            (cq.Shape, "exportStep", "step_exports", "step_export"),
            (cq.importers, "importStep", "step_imports", "step_readback"),
        ):
            hooks.enter_context(patch.object(obj, name, instrument(getattr(obj, name), count, stage)))
        built = execute(graph, output_dir=directory)
    if not built.shape.exportBrep(str(directory / "native.brep")):
        raise ValueError("Native B-Rep serialization failed")
    catalog = None
    if pack is shaft_collar:
        catalog = {"screw_length": pack.validated_catalog(endpoint["parameters"])["screw_len"]}
    return {"status": "pass", "graph_sha256": built.graph_sha256, "step": built.step_path.name,
            "step_sha256": built.step_sha256, "roundtrip": built.roundtrip,
            "repeatability": built.repeatability, "bindings": bindings, "catalog": catalog}


def run_check(task, started):
    import cadquery as cq
    from cadv2.verification import inspect

    reference = None
    if task["reference"] is not None:
        started("step_imports", "step_readback")
        reference = cq.importers.importStep(task["reference"]).val()
        if not reference.isValid() or len(reference.Solids()) != 1:
            raise ValueError("Reference is not a valid single solid")
    started("step_imports", "step_readback")
    step = cq.importers.importStep(task["step"]).val()
    native = cq.Shape.importBrep(task["native"])
    result = {}
    for key, shape in (("native", native), ("step", step)):
        started("measurements", "measurement")
        result[key] = inspect(task["family_id"], shape, task["facts"], task["config"],
                              reference=reference, catalog=task["catalog"])
    return result


def handle(mode, directory):
    started_at = perf_counter_ns()
    stage = {"build": "rules", "check": "measurement"}[mode]
    with (directory / "actions.jsonl").open("ab", buffering=0) as journal:
        def started(count, new_stage):
            nonlocal stage
            stage = new_stage
            journal.write(encode({"count": count, "stage": stage,
                                  "wall_time": datetime.now(timezone.utc).isoformat(),
                                  "elapsed_ns": perf_counter_ns() - started_at}))

        try:
            task = decode((directory / "input.json").read_bytes())
            result = run_build(task, directory, started) if mode == "build" else run_check(task, started)
            write(directory / "result.json", encode(result))
        except Exception as exc:
            write(directory / "error.json", encode({
                "stage": stage, "error_type": type(exc).__name__, "message": str(exc) or type(exc).__name__,
            }))
            return 1
    return 0


def main():
    import cadquery  # Warm the runtime while the other worker starts.

    mode, location = sys.argv[1:]
    root = Path(location)
    for line in sys.stdin:
        name = line.strip()
        if name not in {"nominal", "variation"}:
            return 1
        directory = root / name
        result = handle(mode, directory)
        write(directory / "done", str(result).encode("ascii"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
