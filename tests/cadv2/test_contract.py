"""Focused contract, requirement binding and mutation guard tests."""

from dataclasses import replace
import json
import math
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from jsonschema import Draft202012Validator

from cadv2 import (
    Binding, ContractError, Feature, Graph, Node, OPERATIONS, Quantity, Ref, Requirement,
    apply_patch, execute, graph_json, graph_sha256, parse_graph, validate_graph,
)
from cadv2.backend import KERNELS
from cadv2.packs.shaft_collar import RuleRejection, build_graph


def fixture() -> Graph:
    profile = Node("section", "profile.circle.v1", parameters={"radius": Quantity(3, "mm")})
    body = Node("section-body", "solid.extrude.v1", {"profile": Ref(profile.id)}, {"distance": Quantity(10, "mm")})
    placed = Node("place", "shape.transform.v1", {"shape": Ref(body.id)}, {"angle": Quantity(0, "deg")})
    length = Requirement("length", "fixture.length", 10, "mm", 0.01, "measure.length.v1")
    angle = Requirement("angle", "fixture.angle", 0, "deg", 0.1, "measure.angle.v1")
    bindings = (
        Binding(length.id, body.id, "parameter:distance", "realizes", length.check_id, "editable"),
        Binding(length.id, placed.id, "feature:stock", "supports", length.check_id),
        Binding(angle.id, placed.id, "parameter:angle", "realizes", angle.check_id, "editable"),
    )
    return Graph("synthetic", (placed, body, profile), Ref(placed.id), (length, angle), bindings,
                 (Feature("stock", "root", Ref(placed.id)),), {"fixture": "contract.v1"})


class ContractTests(unittest.TestCase):
    def assert_rejected_before_build(self, graph, code):
        with TemporaryDirectory(prefix="cadv2-contract-rejected-") as output:
            with patch("cadv2.executor._build") as build:
                with self.assertRaises(ContractError) as error:
                    execute(graph, output_dir=output)
        self.assertEqual(error.exception.code, code)
        build.assert_not_called()

    def test_json_roundtrip_tracks_checked_bindings_and_dependencies(self):
        graph = fixture()
        parsed = parse_graph(graph_json(graph))
        self.assertEqual(graph, parsed)
        self.assertEqual(graph_sha256(graph), graph_sha256(parsed))
        checked = validate_graph(parsed)
        self.assertEqual(checked.order, ("section", "section-body", "place"))
        self.assertEqual(checked.dependencies["place"], ("section-body",))
        self.assertEqual(checked.by_requirement["length"], graph.bindings[:2])
        self.assertEqual(checked.by_node["place"], graph.bindings[1:])
        self.assertEqual(OPERATIONS.keys(), KERNELS.keys())

    def test_json_schema_covers_registry_without_accepting_supplementary_fields(self):
        schema_path = Path("agent-work/typed-cad-ir/PHASE-2/operation-graph-v1.schema.json")
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        Draft202012Validator.check_schema(schema)
        self.assertEqual(set(schema["$defs"]["node"]["properties"]["operation"]["enum"]), set(OPERATIONS))
        for raw in ('{"version":"x","version":"y"}', '{"extra":true}'):
            with self.subTest(raw=raw), self.assertRaises(ContractError):
                parse_graph(raw)

    def test_bad_operation_unit_and_port_are_rejected_before_build(self):
        placed, body, profile = fixture().nodes
        variations = (
            (replace(profile, operation="python.exec"), "UNKNOWN_OPERATION"),
            (replace(profile, parameters={"radius": Quantity(3, "deg")}), "UNIT_MISMATCH"),
            (replace(body, inputs={"profile": Ref(profile.id, "unregistered")}), "UNKNOWN_PORT"),
            (replace(body, inputs={"profile": Ref(placed.id)}), "PORT_TYPE_MISMATCH"),
        )
        for node, code in variations:
            graph = fixture()
            nodes = tuple(node if other.id == node.id else other for other in graph.nodes)
            with self.subTest(code=code):
                self.assert_rejected_before_build(replace(graph, nodes=nodes), code)

    def test_cycle_is_rejected_before_build(self):
        graph = fixture()
        placed, body, profile = graph.nodes
        cyclic = replace(placed, inputs={"shape": Ref(placed.id)})
        self.assert_rejected_before_build(replace(graph, nodes=(cyclic, body, profile)), "DEPENDENCY_CYCLE")

    def test_realizing_binding_must_be_upstream_of_result(self):
        graph = fixture()
        orphan = Node("orphan", "profile.circle.v1", parameters={"radius": Quantity(1, "mm")})
        orphan_req = Requirement("orphan_measure", "fixture.orphan", 1, "mm", 0.01, "measure.orphan.v1")
        orphan_binding = Binding(orphan_req.id, orphan.id, "parameter:radius", "realizes",
                                 orphan_req.check_id, "editable")
        graph = replace(
            graph,
            nodes=graph.nodes + (orphan,),
            requirements=graph.requirements + (orphan_req,),
            bindings=graph.bindings + (orphan_binding,),
        )
        self.assert_rejected_before_build(graph, "UNREACHABLE_BINDING")

    def test_supporting_binding_must_be_upstream_regardless_of_mutability(self):
        graph = fixture()
        orphan = Node("orphan", "profile.circle.v1", parameters={"radius": Quantity(1, "mm")})
        length = graph.requirements[0]
        for mutability in ("locked", "editable"):
            orphan_binding = Binding(length.id, orphan.id, "parameter:radius", "supports",
                                     length.check_id, mutability)
            with self.subTest(mutability=mutability):
                invalid = replace(
                    graph,
                    nodes=graph.nodes + (orphan,),
                    bindings=graph.bindings + (orphan_binding,),
                )
                self.assert_rejected_before_build(invalid, "UNREACHABLE_BINDING")

    def test_reachable_supporting_binding_is_indexed_and_stays_locked(self):
        graph = fixture()
        length = graph.requirements[0]
        support = Binding(length.id, "section", "parameter:radius", "supports", length.check_id)
        checked = validate_graph(replace(graph, bindings=graph.bindings + (support,)))
        self.assertIn(support, checked.by_requirement[length.id])
        self.assertEqual(checked.by_node["section"], (support,))

        editable = replace(support, mutability="editable")
        self.assert_rejected_before_build(replace(graph, bindings=graph.bindings + (editable,)), "INVALID_BINDING")

    def test_absent_duplicate_and_inconsistent_bindings_fail_closed(self):
        graph = fixture()
        first, second, third = graph.bindings
        variations = (
            ((replace(first, requirement_id="unknown"), second, third), "DANGLING_BINDING"),
            ((replace(first, check_id="catalog"), second, third), "INVALID_BINDING"),
            ((replace(first, target_ref="parameter:diameter"), second, third), "INVALID_BINDING"),
            ((first, second, third, first), "INVALID_BINDING"),
            ((second, third), "UNBOUND_REQUIREMENT"),
        )
        for bindings, code in variations:
            with self.subTest(code=code):
                self.assert_rejected_before_build(replace(graph, bindings=bindings), code)

    def test_patch_changes_only_declared_parameters_and_revalidates(self):
        graph = fixture()
        before = graph_sha256(graph)
        updated = apply_patch(graph, "length", {("section-body", "distance"): Quantity(11, "mm")})
        self.assertEqual(updated.nodes[1].parameters["distance"], Quantity(11, "mm"))
        self.assertNotEqual(before, graph_sha256(updated))
        self.assertEqual(before, graph_sha256(graph))
        self.assertEqual(updated.bindings, graph.bindings)
        self.assertEqual(updated.nodes[0], graph.nodes[0])
        cases = (
            ({"section-body": Quantity(11, "mm")}, "PATCH_OUT_OF_SCOPE"),
            ({("place", "angle"): Quantity(11, "deg")}, "PATCH_OUT_OF_SCOPE"),
            ({("section-body", "distance"): Quantity(11, "deg")}, "UNIT_MISMATCH"),
        )
        for updates, code in cases:
            with self.subTest(code=code), self.assertRaises(ContractError) as error:
                apply_patch(graph, "length", updates)
            self.assertEqual(error.exception.code, code)

    def test_locked_binding_overrides_editable_binding_for_same_target(self):
        graph = fixture()
        locked_req = Requirement("length_lock", "fixture.length_lock", 10, "mm", 0.01, "measure.length.v1")
        locked = Binding(locked_req.id, "section-body", "parameter:distance", "realizes",
                         locked_req.check_id, "locked")
        graph = replace(
            graph,
            requirements=graph.requirements + (locked_req,),
            bindings=graph.bindings + (locked,),
        )
        with self.assertRaises(ContractError) as error:
            apply_patch(graph, "length", {("section-body", "distance"): Quantity(11, "mm")})
        self.assertEqual(error.exception.code, "PATCH_LOCKED_TARGET")

    def test_profile_can_feed_two_extrusions_without_consuming_pending_wires(self):
        profile = Node("shared-profile", "profile.circle.v1",
                       parameters={"radius": Quantity(2, "mm")})
        first = Node("first-extrusion", "solid.extrude.v1",
                     {"profile": Ref(profile.id)}, {"distance": Quantity(7, "mm")})
        second = Node("second-extrusion", "solid.extrude.v1",
                      {"profile": Ref(profile.id)}, {"distance": Quantity(5, "mm")})
        cut = Node("stock-minus-tool", "boolean.cut.v1",
                   {"base": Ref(first.id), "tool": Ref(second.id)})
        graph = Graph("shared-profile", (cut, second, profile, first), Ref(cut.id),
                      provenance={"fixture": "shared-profile.v1"})
        with TemporaryDirectory(prefix="cadv2-shared-profile-") as output:
            result = execute(graph, output_dir=output)
        self.assertEqual(result.native["solids"], 1)
        self.assertAlmostEqual(result.native["volume_mm3"], math.pi * 2**2 * (7 - 5))
        self.assertTrue(result.roundtrip["pass"])

    def test_frozen_rules_are_enforced_before_graph_generation(self):
        with self.assertRaises(RuleRejection) as error:
            build_graph({"bore_d": 70, "second_screw": 1})
        self.assertIn("SECOND_SCREW_CONSTRAINT", {item["code"] for item in error.exception.errors})


if __name__ == "__main__":
    unittest.main()
