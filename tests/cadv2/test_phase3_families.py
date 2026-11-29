from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from cadv2 import Requirement, execute, graph_json, parse_graph, validate_graph
from cadv2.packs.clevis_fork_head import RuleRejection as ClevisRejection, build_graph as build_clevis
from cadv2.packs.slotted_din_rail import RuleRejection as RailRejection, build_graph as build_rail
from cadv2.packs.speaker_pole_mount_socket import RuleRejection as SocketRejection, build_graph as build_socket
from cadv2.packs._simple import arc_polygon_profile, graph, union, revolve
from cadv2.registry import PHASE3_OPERATIONS
import json
from pathlib import Path
import subprocess
import sys


RAIL = {"rail_length": 100, "rail_width": 35, "rail_height": 7.5, "rail_thickness": 1,
        "slot_width": 6.3, "slot_length": 18, "slot_count": 4,
        "profile_inner_width": 27, "slot_pitch": 25, "model_index": 1}
CLEVIS = {"d1": 6, "is_long": 0, "l1": 12, "d2": 6, "a": 12, "b": 6,
          "d3": 10, "l2": 24, "l3": 31, "l4": 9}
SOCKET = {"bore_d": 35, "cup_outer_d": 41, "flange_od": 118, "flange_t": 2,
          "depth": 76, "hole_d": 6.6, "hole_bcd": 82.6, "bottom_radius": 3}


class Phase3FamilyTests(unittest.TestCase):
    def _requirements(self):
        return (Requirement("body", "phase3.body", True, "1", 0, "body.valid"),)

    def _execute(self, builder, payload):
        graph = builder(payload, requirements=self._requirements())
        self.assertEqual(validate_graph(graph).by_requirement["body"][0].node_id, graph.result.node_id)
        self.assertEqual(graph_json(parse_graph(graph_json(graph))), graph_json(graph))
        with TemporaryDirectory(prefix="cadv2-phase3-family-") as output:
            result = execute(graph, output_dir=output)
        self.assertEqual(result.native["solids"], 1)
        self.assertTrue(result.roundtrip["pass"])

    def test_three_legal_families_execute_and_roundtrip(self):
        for builder, payload in ((build_rail, RAIL), (build_clevis, CLEVIS), (build_socket, SOCKET)):
            with self.subTest(builder=builder):
                self._execute(builder, payload)

    def test_three_rules_reject_before_graph_generation(self):
        cases = ((build_rail, {**RAIL, "slot_width": 28}, RailRejection),
                 (build_clevis, {**CLEVIS, "b": 5}, ClevisRejection),
                 (build_socket, {**SOCKET, "hole_d": 6}, SocketRejection))
        for builder, payload, error_type in cases:
            with self.subTest(builder=builder), self.assertRaises(error_type):
                builder(payload)

    def test_parameter_deformations_change_target_family_dimensions(self):
        self._execute(build_rail, {**RAIL, "model_index": 0, "rail_length": 50, "slot_count": 2})
        self._execute(build_clevis, {**CLEVIS, "is_long": 1, "l1": 24, "l2": 36, "l3": 43})
        self._execute(build_socket, {**SOCKET, "depth": 95})

    def test_arc_profile_is_shared_by_two_revolutions(self):
        profile = arc_polygon_profile("shared-arc-profile", ((0, 0), (0, 5), (0, 0)),
                                      arc_index=0, arc_midpoint=(2.5, 2.5), plane="XZ")
        first = revolve("first-revolution", profile.id)
        second = revolve("second-revolution", profile.id)
        result = union("combined-revolutions", first.id, second.id)
        built = graph("arc-profile-reuse-fixture", (profile, first, second, result), result.id)
        with TemporaryDirectory(prefix="cadv2-arc-profile-reuse-") as output:
            execution = execute(built, output_dir=output)
        self.assertEqual(execution.native["solids"], 1)
        self.assertTrue(execution.roundtrip["pass"])

    def test_phase3_extension_manifest_is_strict_and_complete(self):
        manifest = json.loads(Path("agent-work/typed-cad-ir/PHASE-3/operation-graph-v1-extensions.json").read_text())
        self.assertEqual(set(manifest["operations"]), set(PHASE3_OPERATIONS))
        self.assertNotIn("solid.loft.v1", manifest["operations"])

    def test_feature_bindings_target_distinct_reachable_nodes(self):
        cases = ((build_rail, RAIL, ("rail.length", "rail.width")),
                 (build_clevis, CLEVIS, ("clevis.pin_hole_diameter", "clevis.fork_gap")),
                 (build_socket, SOCKET, ("socket.cup_depth", "socket.flange_od")))
        for builder, payload, requirement_ids in cases:
            with self.subTest(builder=builder):
                requirements = tuple(Requirement(requirement_id, "phase3.req", True, "1", 0, requirement_id)
                                    for requirement_id in requirement_ids)
                graph_value = builder(payload, requirements=requirements)
                checked = validate_graph(graph_value)
                targets = [binding.node_id for binding in graph_value.bindings]
                self.assertTrue(all(node_id in checked.order for node_id in targets))
                self.assertGreaterEqual(len(set(targets)), 2)

    def test_geometry_probes_reject_five_counterexamples(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("phase3_exp1", "agent-work/data/PHASE-3/run_exp1.py")
        exp1 = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(exp1)
        from experiments.exp1_legacy.runner import build_rail, build_rail_ir, build_clevis, build_clevis_ir, build_socket, build_socket_ir

        rail = build_rail(build_rail_ir(RAIL))
        rail_blind = rail.fuse(__import__("cadquery").Workplane("XY").box(6.3, 6.3, 1).translate((-37.5, 0, 0.5)).val())
        self.assertFalse(exp1._feature_checks("slotted_din_rail", RAIL, rail_blind)["passed"])

        clevis = build_clevis(build_clevis_ir(CLEVIS))
        plug = __import__("cadquery").Solid.makeCylinder(3, 2, __import__("cadquery").Vector(0, 0, 24), __import__("cadquery").Vector(0, 1, 0))
        self.assertFalse(exp1._feature_checks("clevis_fork_head", CLEVIS, clevis.fuse(plug))["passed"])

        socket = build_socket(build_socket_ir(SOCKET))
        cq = __import__("cadquery")
        raised = socket.fuse(cq.Workplane("XY").workplane(offset=-74).circle(18.5).extrude(4).val())
        self.assertFalse(exp1._feature_checks("speaker_pole_mount_socket", SOCKET, raised)["passed"])
        bottom_hole = socket.cut(cq.Solid.makeCylinder(1, 4, cq.Vector(0, 0, -77), cq.Vector(0, 0, 1)))
        self.assertFalse(exp1._feature_checks("speaker_pole_mount_socket", SOCKET, bottom_hole)["passed"])
        off_circle = socket.cut(cq.Solid.makeCylinder(3.3, 4, cq.Vector(30, 0, -1), cq.Vector(0, 0, 1)))
        self.assertFalse(exp1._feature_checks("speaker_pole_mount_socket", SOCKET, off_circle)["passed"])

    def test_exp1_mismatch_and_construction_failure_keep_failed_matrix_slots(self):
        root = Path(__file__).resolve().parents[2]
        runner = root / "agent-work/data/PHASE-3/run_exp1.py"
        requirements_path = root / "agent-work/data/PHASE-3/requirements-v1.json"
        requirements = json.loads(requirements_path.read_text(encoding="utf-8"))
        rail = next(item for item in requirements["families"]
                    if item["directory"] == "slotted_din_rail")
        rail["requirements"][0]["expected"] = 101.0
        with TemporaryDirectory(prefix="phase3-exp1-failure-matrix-") as temporary:
            directory = Path(temporary)
            mismatch_path = directory / "requirements-mismatch.json"
            mismatch_path.write_text(json.dumps(requirements), encoding="utf-8")
            mismatch_output = directory / "mismatch-output"
            mismatch = subprocess.run(
                [sys.executable, str(runner), "--requirements", str(mismatch_path),
                 "--out", str(mismatch_output)], cwd=root, capture_output=True, text=True,
                check=False)
            self.assertEqual(mismatch.returncode, 1, mismatch.stdout + mismatch.stderr)
            mismatch_matrix = json.loads((mismatch_output / "exp1-results.json").read_text())
            self.assertEqual(len(mismatch_matrix["results"]), 3)
            for track in ("legacy", "cadv2"):
                slot = mismatch_matrix["results"][0][track]
                self.assertEqual(slot["status"], "fail")
                self.assertFalse(slot["passed"])
                self.assertEqual(slot["coverage"]["passed_count"], 7)
                self.assertEqual(slot["coverage"]["total_count"], 8)
                self.assertEqual(slot["coverage"]["coverage"], 7 / 8)

            failure_output = directory / "injected-output"
            injected = subprocess.run(
                [sys.executable, str(runner), "--requirements", str(requirements_path),
                 "--out", str(failure_output), "--inject-failure", "slotted_din_rail:cadv2"],
                cwd=root, capture_output=True, text=True, check=False)
            self.assertEqual(injected.returncode, 1, injected.stdout + injected.stderr)
            failure_matrix = json.loads((failure_output / "exp1-results.json").read_text())
            self.assertEqual(len(failure_matrix["results"]), 3)
            failed_slot = failure_matrix["results"][0]["cadv2"]
            self.assertEqual(failed_slot["status"], "fail")
            self.assertEqual(failed_slot["failure"]["stage"], "legal")


if __name__ == "__main__":
    unittest.main()
