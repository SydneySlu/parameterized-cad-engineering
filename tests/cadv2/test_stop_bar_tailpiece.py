"""Stop bar and shared loft acceptance against the pinned CAD runtime."""

from dataclasses import replace
import importlib.util
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import cadquery as cq

from cadv2 import Binding, ContractError, Graph, Node, Quantity, Ref, Requirement
from cadv2 import apply_patch, execute, graph_json, parse_graph, validate_graph
from cadv2.packs._simple import arc_polygon_profile, extrude, union
from cadv2.packs.stop_bar_tailpiece import DIMENSIONS, build_graph


DATA = Path(__file__).resolve().parents[2] / "agent-work/data/PHASE-3"


def load_acceptance():
    spec = importlib.util.spec_from_file_location("phase3_stop_bar_acceptance", DATA / "run_stop_bar.py")
    module = importlib.util.module_from_spec(spec)
    with patch.object(sys, "path", [str(DATA), *sys.path]):
        spec.loader.exec_module(module)
    return module


def shared_graph():
    profile = arc_polygon_profile("arc", ((0, 0), (3, 0), (3, 3), (0, 3)),
                                  arc_index=1, arc_midpoint=(4, 1.5))
    lofts = [
        Node(f"loft-{i}", "solid.loft.v1", {"section-1": Ref(profile.id), "section-0": Ref(profile.id)},
             {"stations": Quantity(stations, "mm"), "ruled": Quantity(True, "1")})
        for i, stations in enumerate(((0, 3), (2, 5)))
    ]
    extrusion = extrude("extrusion", profile.id, 6)
    fused = union("fused-lofts", lofts[0].id, lofts[1].id)
    result = union("result", fused.id, extrusion.id)
    return Graph("loft-fixture", (result, fused, extrusion, *lofts, profile), Ref(result.id))


class LoftTests(unittest.TestCase):
    def test_shared_profile_forms_two_lofts_and_extrusion_through_step(self):
        graph = shared_graph()
        encoded = graph_json(graph)
        self.assertEqual(graph_json(parse_graph(encoded)), encoded)
        with TemporaryDirectory() as directory:
            built = execute(parse_graph(encoded), output_dir=directory)
            self.assertTrue(built.roundtrip["pass"])
            self.assertEqual(built.native["solids"], 1)
            self.assertAlmostEqual(built.shape.BoundingBox().zlen, 6, places=5)

    def test_loft_ports_parameters_and_all_dead_binding_roles_rejected(self):
        graph = shared_graph()
        loft = graph.nodes[3]
        req = Requirement("extent", "fixture", 3, "mm", 0.01, "extent")
        other_plane = replace(graph.nodes[-1], id="other-plane",
                              parameters={**graph.nodes[-1].parameters, "plane": Quantity("XZ", "1")})
        mixed = replace(loft, inputs={**loft.inputs, "section-1": Ref(other_plane.id)})
        for changed, code in (
                (replace(loft, inputs={"section-0": loft.inputs["section-0"]}), "INPUT_PORTS"),
                (replace(loft, parameters={**loft.parameters, "stations": Quantity((0, 0), "mm")}),
                 "INVALID_PARAMETER"),
                (replace(loft, parameters={**loft.parameters, "ruled": Quantity(1, "1")}),
                 "INVALID_PARAMETER"),
                (mixed, "INVALID_PARAMETER")):
            with self.subTest(code=code), self.assertRaises(ContractError) as error:
                validate_graph(replace(graph, nodes=graph.nodes[:3] + (changed,) + graph.nodes[4:] + (other_plane,)))
            self.assertEqual(error.exception.code, code)
        for role, mutability in (("realizes", "editable"), ("realizes", "locked"),
                                 ("supports", "locked"), ("supports", "editable")):
            orphan = replace(loft, id="dead-loft")
            bindings = (
                Binding(req.id, loft.id, "parameter:stations", "realizes", req.check_id),
                Binding(req.id, orphan.id, "parameter:stations", role, req.check_id, mutability),
            )
            with self.subTest(role=role, mutability=mutability), self.assertRaises(ContractError) as error:
                validate_graph(replace(graph, nodes=(*graph.nodes, orphan), requirements=(req,), bindings=bindings))
            self.assertEqual(error.exception.code, "UNREACHABLE_BINDING")

    def test_loft_station_lock_wins_in_both_binding_orders(self):
        graph = shared_graph()
        loft = graph.nodes[3]
        first = Requirement("first", "fixture", 3, "mm", 0.01, "first")
        second = replace(first, id="second", check_id="second")
        bindings = (
            Binding(first.id, loft.id, "parameter:stations", "realizes", first.check_id, "editable"),
            Binding(second.id, loft.id, "parameter:stations", "realizes", second.check_id),
        )
        for ordered in (bindings, bindings[::-1]):
            with self.assertRaises(ContractError) as error:
                apply_patch(replace(graph, requirements=(first, second), bindings=ordered),
                            first.id, {(loft.id, "stations"): Quantity((0, 4), "mm")})
            self.assertEqual(error.exception.code, "PATCH_LOCKED_TARGET")


class StopBarTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.acceptance = load_acceptance()
        cls.definition = json.loads(cls.acceptance.REQUIREMENTS.read_text())
        cls.payload = cls.definition["legal_case"]
        cls.requirements = cls.acceptance._requirements("stop_bar_tailpiece", cls.definition["requirements"])

    def test_acceptance_measures_both_steps_and_rejects_before_build(self):
        with TemporaryDirectory() as directory:
            output = Path(directory) / "run"
            report = self.acceptance.run(output, self.definition)
            self.assertTrue(report["passed"], report)
            self.assertAlmostEqual(report["changes"]["target_deltas"]["stop_bar.string_pitch"], 0.1)
            self.assertEqual(report["conflict"]["actual_error_codes"], ["COUNTERBORE_STEP"])
            self.assertFalse(report["conflict"]["build_attempted"])
            self.assertFalse(report["conflict"]["step_written"])
            self.assertEqual(len(list(output.rglob("*.step"))), 2)
            for name in ("legal", "deformation"):
                row = report[name]
                self.assertEqual((row["passed_count"], row["total_count"]), (17, 17))
                self.assertTrue(row["oracle"]["passed"])
                self.assertTrue(cq.importers.importStep(str(output / row["step"])).val().isValid())

    def test_parameter_types_and_engineering_conflict_fail_before_graph(self):
        payloads = [({**self.payload, key: value}, "INVALID_PARAMETER")
                    for key in DIMENSIONS for value in (True, False, "1", float("inf"), 0)]
        payloads.append(({**self.payload, "web_d": 4}, "COUNTERBORE_STEP"))
        with patch("cadv2.packs.stop_bar_tailpiece._d_section") as section:
            for payload, code in payloads:
                with self.subTest(code=code, payload=payload), self.assertRaises(self.acceptance.RuleRejection) as error:
                    build_graph(payload, requirements=self.requirements)
                self.assertEqual(error.exception.errors[0]["code"], code)
            section.assert_not_called()

    def test_feature_bindings_cover_repeated_tools_and_both_depth_datums(self):
        graph = parse_graph(graph_json(build_graph(self.payload, requirements=self.requirements)))
        bindings = validate_graph(graph).by_requirement
        self.assertEqual(bindings.keys(), {req.id for req in self.requirements})
        for requirement, stems, suffix in (
            ("entry_diameter", ("front", "rear"), "profile"),
            ("web_diameter", ("web",), "profile"),
            ("string_pitch", ("front", "rear", "web"), "placed"),
            ("string_count", ("web",), "placed"),
            ("strings_through", ("front", "rear", "web"), "cut"),
        ):
            expected = {f"string-{stem}-{i}-{suffix}" for stem in stems for i in range(6)}
            self.assertEqual({b.node_id for b in bindings[f"stop_bar.{requirement}"]}, expected)
        for requirement, nodes in (
            ("stud_span", {"left-slot-placed", "right-slot-placed"}),
            ("slot_width", {"left-slot-profile", "right-slot-profile"}),
            ("overall_length", {"left-ear-plan", "right-ear-plan"}),
        ):
            self.assertEqual({b.node_id for b in bindings[f"stop_bar.{requirement}"]}, nodes)
        depth_nodes = {b.node_id for b in bindings["stop_bar.entry_depth"]}
        self.assertTrue({"station-20", "string-front-0-placed", "string-rear-0-placed"} <= depth_nodes)
        self.assertTrue(all(any(b.node_id != graph.result.node_id for b in group) for group in bindings.values()))

    def test_step_measurements_detect_small_defects_that_pass_oracle_global_limits(self):
        oracle = self.acceptance._oracle_shape("stop_bar_tailpiece", self.payload)
        plug = cq.Solid.makeCylinder(1.65, 0.15, (25.75, 0, 3.838), (0, 1, 0))
        slot_floor = cq.Solid.makeBox(8.2, 0.8, 0.15, (36.9, 1, 0))
        shoulder_notch = cq.Solid.makeBox(0.6, 1, 2, (32.2, -0.5, 8.8))
        cases = (
            ("strings_through", oracle.fuse(plug).clean()),
            ("slots_through", oracle.fuse(slot_floor).clean()),
            ("section_contours", oracle.cut(shoulder_notch).clean()),
        )
        with TemporaryDirectory() as directory:
            for feature, altered in cases:
                with self.subTest(feature=feature):
                    step = Path(directory) / f"{feature}.step"
                    altered.exportStep(str(step))
                    shape = cq.importers.importStep(str(step)).val()
                    result = self.acceptance.inspect_step(
                        shape, oracle, self.payload, self.requirements, self.definition["oracle"])
                    self.assertTrue(result["oracle"]["passed"], result)
                    self.assertTrue(result["valid_single_solid"], result)
                    self.assertFalse(result["passed"])
                    self.assertFalse(result["checks"][f"stop_bar.{feature}"]["passed"])
                    self.assertLess(result["passed_count"], result["total_count"])

    def test_all_five_packs_joint_acceptance(self):
        from tests.cadv2.run_equivalence import _catalog_case, _deformation_case, _rejection_case
        from tests.cadv2.shaft_collar_cases import CATALOG, DEFORMATIONS, REJECTIONS
        from run_exp1 import BUILDERS, _run_family

        frozen = json.loads((DATA / "requirements-v1.json").read_text())
        families = {"set_screw_shaft_collar", self.definition["family_id"]}
        with TemporaryDirectory() as directory:
            output = Path(directory)
            first, second, delta, added = DEFORMATIONS[0]
            collar = {row[0]: _catalog_case(row, output / "collar")
                      for row in CATALOG if row[0] in (first, second)}
            self.assertTrue(all(row["passed"] for row in collar.values()))
            self.assertTrue(_deformation_case(first, second, delta, added, collar)["passed"])
            self.assertTrue(_rejection_case(*REJECTIONS[2], output / "collar")["passed"])
            for definition in frozen["families"]:
                directory_name = definition["directory"]
                row = _run_family(definition, ["cadv2"], output, None)
                self.assertTrue(row["cadv2"]["passed"], row)
                families.add(BUILDERS[directory_name](definition["legal_case"]).family_id)
            self.assertTrue(self.acceptance.run(output / "stop-bar", self.definition)["passed"])
            self.assertEqual(families, {"set_screw_shaft_collar", *frozen["denominator"]["families"],
                                        "stop_bar_tailpiece"})
