"""Construct distinct block and collar topologies with one core executor."""

from dataclasses import replace
from tempfile import TemporaryDirectory
from unittest import TestCase

import cadquery as cq

from cadv2 import Ref, execute, validate_graph
from cadv2.probes.gopr import inspect_shape, make_graph


def run_combined_holes(output):
    holes = ({"offset": (-4, 2), "depth": 3}, {"offset": (3, -2), "through": True})
    source = make_graph(holes)
    renamed = {node.id: f"alternate-{index}" for index, node in enumerate(source.nodes)}
    nodes = tuple(
        replace(
            node,
            id=renamed[node.id],
            inputs={port: Ref(renamed[ref.node_id], ref.port) for port, ref in node.inputs.items()},
        )
        for node in reversed(source.nodes)
    )
    graph = replace(source, family_id="probe.combined-holes", nodes=nodes, result=Ref(renamed[source.result.node_id]))
    order = validate_graph(graph).order
    result = execute(graph, output_dir=output)
    readback = cq.importers.importStep(str(result.step_path)).val()
    inspected = {medium: inspect_shape(shape, holes)
                 for medium, shape in (("native", result.shape), ("readback", readback))}
    passed = (
        len(order) == 10 and result.repeatability["pass"] and result.roundtrip["pass"]
        and result.native["solids"] == result.readback["solids"] == 1
        and all(item["pass"] and [hole["through"] for hole in item["holes"]] == [False, True]
                for item in inspected.values())
    )
    return {
        "passed": passed, "graph_family_id": graph.family_id, "node_order": order, "expected_holes": holes,
        "roundtrip": result.roundtrip, "repeatability": result.repeatability, "observations": inspected,
        "step_sha256": result.step_sha256, "step_file": result.step_path.name,
    }


class CrossTopologyTests(TestCase):
    def test_combined_offset_blind_and_through_holes_with_renamed_shuffled_graph(self):
        # Keep test artifacts outside the ignored run-output tree. The test
        # only needs an ephemeral executor destination and must never create
        # directories under work/stage2 during normal unit-test execution.
        with TemporaryDirectory(prefix="cadv2-cross-topology-") as temporary:
            result = run_combined_holes(temporary)
            self.assertTrue(result["passed"], result)
