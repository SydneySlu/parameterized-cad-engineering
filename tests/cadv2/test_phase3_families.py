import importlib.util
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import cadquery as cq

from cadv2 import Requirement, execute, graph_json, parse_graph, validate_graph
from cadv2.packs.clevis_fork_head import RuleRejection as ClevisRejection, build_graph as build_clevis
from cadv2.packs.slotted_din_rail import RuleRejection as RailRejection, build_graph as build_rail
from cadv2.packs.speaker_pole_mount_socket import RuleRejection as SocketRejection, build_graph as build_socket
from cadv2.packs._simple import arc_polygon_profile, graph, union, revolve
from cadv2.registry import PHASE3_OPERATIONS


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

    def _frozen_requirements(self, family):
        document = json.loads(Path("agent-work/data/PHASE-3/requirements-v1.json").read_text())
        definition = next(item for item in document["families"] if item["directory"] == family)
        from cadv2 import Requirement
        return tuple(Requirement(item["id"], f"phase3.{family}.{item['check']}",
                                 item["expected"], item["unit"], item["tolerance"], item["check"])
                     for item in definition["requirements"])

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
        from cadv2.backend import PHASE3_KERNELS
        self.assertEqual(set(manifest["operations"]), set(PHASE3_KERNELS))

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

    def test_all_frozen_requirements_bind_to_feature_instances(self):
        cases = ((build_rail, RAIL, "slotted_din_rail"),
                 (build_clevis, CLEVIS, "clevis_fork_head"),
                 (build_socket, SOCKET, "speaker_pole_mount_socket"))
        def instances(patterns):
            return {pattern.format(index) for index in range(4) for pattern in patterns}

        expected_nodes = {
            "rail.slot_width": instances(("slot-{}-profile", "slot-{}-second-profile")),
            "rail.slot_length": instances(("slot-{}-bridge-profile", "slot-{}-union-b")),
            "rail.slot_count": instances(("slot-{}-union-b",)),
            "rail.slot_pitch": instances(("slot-{}-bridge",)),
            "socket.mount_hole_diameter": instances(("mount-{}-profile",)),
            "socket.mount_hole_count": instances(("mount-{}-placed",)),
            "socket.mount_hole_bcd": instances(("mount-{}-placed",)),
            "socket.cup_depth": {"flange-body", "cavity-placed", "cavity-cut"},
        }
        for builder, payload, family in cases:
            requirements = self._frozen_requirements(family)
            graph_value = builder(payload, requirements=requirements)
            checked = validate_graph(graph_value)
            for requirement_id, bindings in checked.by_requirement.items():
                targets = {item.node_id for item in bindings}
                if requirement_id in expected_nodes:
                    self.assertEqual(targets, expected_nodes[requirement_id], requirement_id)
                self.assertNotIn(graph_value.result.node_id, targets)
                self.assertTrue(all(item.mutability == "locked" for item in bindings))
            self.assertEqual(len(checked.by_requirement), len(requirements))

    def test_geometry_probes_reject_five_counterexamples(self):
        spec = importlib.util.spec_from_file_location("phase3_exp1", "agent-work/data/PHASE-3/run_exp1.py")
        exp1 = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(exp1)
        from experiments.exp1_legacy.runner import build_rail, build_rail_ir, build_clevis, build_clevis_ir, build_socket, build_socket_ir

        def readback(shape):
            with TemporaryDirectory() as output:
                step = Path(output) / "counterexample.step"
                shape.exportStep(str(step))
                return cq.importers.importStep(str(step)).val()

        rail = build_rail(build_rail_ir(RAIL))
        rail_plug = cq.Workplane("XY").box(6.3, 6.3, 0.05).translate((-37.5, 0, 0.025)).val()
        rail_blind = readback(rail.fuse(rail_plug))
        self.assertFalse(exp1._feature_checks("slotted_din_rail", RAIL, rail_blind)["passed"])
        rail_coverage = exp1._check_requirements(
            "slotted_din_rail", self._frozen_requirements("slotted_din_rail"), RAIL, rail_blind)
        self.assertLess(rail_coverage["coverage"], 1.0)
        self.assertTrue(any(not item["passed"] for key, item in rail_coverage["checks"].items()
                            if key.startswith("rail.slot_")))

        clevis = build_clevis(build_clevis_ir(CLEVIS))
        plug = cq.Solid.makeCylinder(3, 0.05, cq.Vector(0, 4.5, 24), cq.Vector(0, 1, 0))
        blocked_clevis = readback(clevis.fuse(plug, tol=1e-6))
        self.assertFalse(exp1._feature_checks("clevis_fork_head", CLEVIS, blocked_clevis)["passed"])
        clevis_coverage = exp1._check_requirements(
            "clevis_fork_head", self._frozen_requirements("clevis_fork_head"), CLEVIS, blocked_clevis)
        self.assertLess(clevis_coverage["coverage"], 1.0)
        self.assertFalse(clevis_coverage["checks"]["clevis.pin_hole_diameter"]["passed"])

        socket = build_socket(build_socket_ir(SOCKET))
        raised = readback(socket.fuse(cq.Workplane("XY").workplane(offset=-74).circle(18.5).extrude(0.1).val()))
        self.assertFalse(exp1._feature_checks("speaker_pole_mount_socket", SOCKET, raised)["passed"])
        socket_requirements = self._frozen_requirements("speaker_pole_mount_socket")
        for x in (0, 5, 16):
            with self.subTest(bottom_hole_x=x):
                hole = cq.Solid.makeCylinder(1, 4, cq.Vector(x, 0, -77), cq.Vector(0, 0, 1))
                pierced = readback(socket.cut(hole))
                bottom_coverage = exp1._check_requirements(
                    "speaker_pole_mount_socket", socket_requirements, SOCKET, pierced)
                self.assertFalse(bottom_coverage["features"]["closed_bottom_continuous"])
                self.assertFalse(bottom_coverage["checks"]["socket.closed_bottom"]["passed"])
                self.assertEqual(bottom_coverage["passed_count"], 6)
                self.assertAlmostEqual(bottom_coverage["features"]["bottom_missing_volume_mm3"],
                                       6.2831853, places=5)
        off_circle = socket.cut(cq.Solid.makeCylinder(3.3, 4, cq.Vector(30, 0, -1), cq.Vector(0, 0, 1)))
        self.assertFalse(exp1._feature_checks("speaker_pole_mount_socket", SOCKET, off_circle)["passed"])

    def test_exp1_rejects_frozen_denominator_changes_before_build(self):
        root = Path(__file__).resolve().parents[2]
        runner = root / "agent-work/data/PHASE-3/run_exp1.py"
        frozen = (runner.parent / "requirements-v1.json").read_text(encoding="utf-8")
        cases = ("missing requirement", "missing family", "unknown requirement",
                 "duplicate requirement", "duplicate family", "unknown family",
                 "wrong family ID", "unknown denominator family", "unknown hold", "overlapping change")
        with TemporaryDirectory(prefix="phase3-exp1-frozen-denominator-") as temporary:
            directory = Path(temporary)
            requirements_path = directory / "requirements.json"
            for case in cases:
                with self.subTest(case=case):
                    document = json.loads(frozen)
                    families = document["families"]
                    rail = families[0]
                    requirements = rail["requirements"]
                    deformation = rail["deformation"]
                    if case == "missing requirement":
                        requirements.pop(1)
                        del deformation["expect_hold"]["rail.width"]
                        expected = "requirement IDs: missing=['rail.width']"
                    elif case == "missing family":
                        families.pop()
                        document["denominator"]["families"].pop()
                        expected = "denominator.families: missing=['speaker_pole_mount_socket']"
                    elif case == "unknown requirement":
                        requirements.append({**requirements[1], "id": "rail.unknown"})
                        expected = "unknown=['rail.unknown']"
                    elif case == "duplicate requirement":
                        requirements[1] = requirements[0]
                        expected = "duplicate=['rail.length']"
                    elif case == "duplicate family":
                        families[1] = rail
                        expected = "duplicate=['slotted_din_rail']"
                    elif case == "unknown family":
                        families[-1]["directory"] = "unregistered"
                        expected = "unknown=['unregistered']"
                    elif case == "wrong family ID":
                        rail["family_id"] = families[-1]["family_id"]
                        expected = "family_id must be slotted_din_rail_th35_7_5"
                    elif case == "unknown denominator family":
                        document["denominator"]["families"].append("unregistered")
                        expected = "unknown=['unregistered']"
                    elif case == "unknown hold":
                        deformation["expect_hold"]["rail.unknown"] = 35.0
                        expected = "expect_hold IDs: missing=[], unknown=['rail.unknown']"
                    else:
                        deformation["expect_change"]["rail.width"] = 1.0
                        expected = "expect_change IDs: missing=[], unknown=['rail.width']"
                    requirements_path.write_text(json.dumps(document), encoding="utf-8")
                    output = directory / case
                    execution = subprocess.run(
                        [sys.executable, str(runner), "--requirements", str(requirements_path),
                         "--out", str(output)], cwd=root, capture_output=True, text=True, check=False)
                    self.assertEqual(execution.returncode, 1, execution.stdout + execution.stderr)
                    summary = json.loads((output / "exp1-results.json").read_text(encoding="utf-8"))
                    self.assertEqual((summary["status"], summary["passed"]), ("fail", False))
                    self.assertEqual((summary["planned_slots"], summary["results"]), (6, []))
                    self.assertEqual(summary["failure"]["stage"], "requirements_validation")
                    self.assertEqual(summary["failure"]["error_type"], "ValueError")
                    self.assertIn(expected, summary["failure"]["message"])
                    self.assertFalse((output / "artifacts").exists())

    def test_exp1_rejects_reclassified_groups_and_invalid_deformation_values(self):
        root = Path(__file__).resolve().parents[2]
        runner = root / "agent-work/data/PHASE-3/run_exp1.py"
        frozen = (runner.parent / "requirements-v1.json").read_text(encoding="utf-8")
        cup, flange = "socket.cup_depth", "socket.flange_od"

        def fresh_socket():
            document = json.loads(frozen)
            socket = next(item for item in document["families"]
                          if item["directory"] == "speaker_pole_mount_socket")
            return document, socket

        cases = []
        for delta, tolerance in ((0.0005, 0.001), (19, 20), (-19, 19)):
            document, socket = fresh_socket()
            socket["deformation"]["overrides"]["depth"] = 76.0
            socket["deformation"]["expect_change"][cup] = delta
            next(item for item in socket["requirements"] if item["id"] == cup)["tolerance"] = tolerance
            cases.append(("delta within tolerance", json.dumps(document),
                          "socket.cup_depth: absolute expected_delta must exceed tolerance"))
        for delta in (0, 1):
            document, socket = fresh_socket()
            deformation = socket["deformation"]
            deformation["expect_change"] = {flange: delta}
            del deformation["expect_hold"][flange]
            deformation["expect_hold"][cup] = 76.0
            deformation["overrides"]["depth"] = 76.0
            cases.append((f"reclassified with delta {delta}", json.dumps(document),
                          "expect_change IDs: missing=['socket.cup_depth'], unknown=['socket.flange_od']"))
        document, socket = fresh_socket()
        for group, key in (("expect_change", cup), ("expect_hold", flange)):
            pair = json.dumps({key: socket["deformation"][group][key]})[1:-1]
            source = json.dumps(document).replace(pair, f"{pair}, {pair}", 1)
            cases.append((f"duplicate {group}", source, f"Duplicate JSON key: {key}"))
        for value in (0, 0.0, True, False, "19", float("inf"), float("nan"), 10**400):
            document, socket = fresh_socket()
            socket["deformation"]["expect_change"][cup] = value
            cases.append(("invalid delta", json.dumps(document),
                          "socket.cup_depth: expected_delta must be a nonzero finite number"))
        for value in (True, False, -0.001, "0.001", float("inf"), float("nan")):
            document, socket = fresh_socket()
            entry = next(item for item in socket["requirements"] if item["id"] == cup)
            entry["tolerance"] = value
            cases.append(("invalid tolerance", json.dumps(document),
                          "socket.cup_depth: tolerance must be a nonnegative finite number"))

        with TemporaryDirectory(prefix="phase3-exp1-deformation-preflight-") as temporary:
            directory = Path(temporary)
            requirements_path = directory / "requirements.json"
            for index, (case, source, expected) in enumerate(cases):
                with self.subTest(case=case, index=index):
                    requirements_path.write_text(source, encoding="utf-8")
                    output = directory / str(index)
                    result = subprocess.run(
                        [sys.executable, str(runner), "--requirements", str(requirements_path),
                         "--out", str(output)], cwd=root, capture_output=True, text=True, check=False)
                    self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                    summary = json.loads((output / "exp1-results.json").read_text(encoding="utf-8"))
                    self.assertEqual((summary["status"], summary["passed"], summary["results"]),
                                     ("fail", False, []))
                    self.assertEqual(summary["stage"], "requirements_validation")
                    self.assertIn(expected, summary["failure"]["message"])
                    self.assertFalse((output / "artifacts").exists())
                    self.assertEqual(list(output.rglob("*.step")), [])

    def test_exp1_evaluates_nonzero_expected_delta_overrides(self):
        root = Path(__file__).resolve().parents[2]
        runner = root / "agent-work/data/PHASE-3/run_exp1.py"
        frozen = (runner.parent / "requirements-v1.json").read_text(encoding="utf-8")
        target = "socket.cup_depth"
        with TemporaryDirectory(prefix="phase3-exp1-expected-delta-") as temporary:
            directory = Path(temporary)
            requirements_path = directory / "requirements.json"
            for index, (expected, depth, actual, exit_code) in enumerate((
                    (19.002, 95, 19, 1), (-19, 95, 19, 1), (-19, 57, -19, 0),
                    (19, 76, 0, 1), (0.0015, 76.00075, 0.00075, 1))):
                with self.subTest(expected=expected, depth=depth):
                    document = json.loads(frozen)
                    socket = next(item for item in document["families"]
                                  if item["directory"] == "speaker_pole_mount_socket")
                    socket["deformation"]["expect_change"][target] = expected
                    socket["deformation"]["overrides"]["depth"] = depth
                    requirements_path.write_text(json.dumps(document), encoding="utf-8")
                    output = directory / str(index)
                    result = subprocess.run(
                        [sys.executable, str(runner), "--requirements", str(requirements_path),
                         "--out", str(output)], cwd=root, capture_output=True, text=True, check=False)
                    self.assertEqual(result.returncode, exit_code, result.stdout + result.stderr)
                    matrix = json.loads((output / "exp1-results.json").read_text(encoding="utf-8"))
                    self.assertEqual(matrix["passed"], exit_code == 0)
                    row = next(item for item in matrix["results"] if item["family"] == socket["directory"])
                    for track in row["slots"]:
                        slot = row["deformation"][track]
                        delta = slot["parameter_deformation"]
                        self.assertAlmostEqual(delta["target_deltas"][target], actual)
                        self.assertEqual(delta["expected_target_deltas"][target], expected)
                        self.assertEqual(delta["changed_targets"][target], exit_code == 0)
                        self.assertEqual(slot["status"], "pass" if exit_code == 0 else "fail")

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

            normal_output = directory / "normal-output"
            rail["requirements"][0]["tolerance"] = 1.001
            tolerated_path = directory / "requirements-tolerated.json"
            tolerated_path.write_text(json.dumps(requirements), encoding="utf-8")
            normal = subprocess.run(
                [sys.executable, str(runner), "--requirements", str(tolerated_path),
                 "--out", str(normal_output)], cwd=root, capture_output=True, text=True,
                check=False)
            self.assertEqual(normal.returncode, 0, normal.stdout + normal.stderr)
            normal_matrix = json.loads((normal_output / "exp1-results.json").read_text())
            for family_row in normal_matrix["results"]:
                for track in ("legacy", "cadv2"):
                    for slot in (family_row[track], family_row["deformation"][track]):
                        step = normal_output / slot["step"]
                        self.assertTrue(step.is_file(), step)
                        self.assertTrue(cq.importers.importStep(str(step)).val().isValid())

            signed_doc = json.loads(requirements_path.read_text())
            socket = next(item for item in signed_doc["families"]
                          if item["directory"] == "speaker_pole_mount_socket")
            socket["deformation"]["overrides"]["depth"] = 57
            socket["conflict_case"]["overrides"]["hole_d"] = 6.6
            rail_variant = signed_doc["families"][0]
            rail_variant["conflict_case"]["expected_error_code"] = "WRONG_CODE"
            signed_doc["families"][1]["deformation"]["expect_change"]["clevis.total_length"] = 120
            with_path = directory / "signed-delta.json"
            with_path.write_text(json.dumps(signed_doc))
            signed_output = directory / "signed-output"
            signed = subprocess.run([sys.executable, str(runner), "--requirements", str(with_path),
                                     "--out", str(signed_output)], cwd=root, capture_output=True,
                                    text=True, check=False)
            self.assertEqual(signed.returncode, 1, signed.stdout + signed.stderr)
            signed_matrix = json.loads((signed_output / "exp1-results.json").read_text())
            rail_row, clevis_row, socket_row = signed_matrix["results"]
            for track in ("legacy", "cadv2"):
                self.assertFalse(rail_row["conflict"][track]["passed"])
                self.assertEqual(rail_row["conflict"][track]["expected_error_code"], "WRONG_CODE")
                self.assertEqual(socket_row["conflict"][track]["status"], "accepted")
                self.assertFalse(socket_row["conflict"][track]["passed"])
                delta = socket_row["deformation"][track]["parameter_deformation"]
                self.assertAlmostEqual(delta["target_deltas"]["socket.cup_depth"], -19)
                self.assertEqual(delta["expected_target_deltas"]["socket.cup_depth"], 19)
                self.assertFalse(delta["passed"])
                report = clevis_row["deformation"][track]["parameter_deformation"]
                self.assertEqual(report["expected_target_deltas"]["clevis.total_length"], 120)
                self.assertFalse(report["passed"])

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
            self.assertEqual(failed_slot["failure"]["stage"], "build")
            self.assertEqual(failed_slot["error_type"], "RuntimeError")
            self.assertTrue(failed_slot["message"])
            self.assertEqual((failed_slot["stage"], failed_slot["error_type"], failed_slot["message"]),
                             ("build", "RuntimeError", failed_slot["failure"]["message"]))

            spec = importlib.util.spec_from_file_location("phase3_exp1_legacy_failure", runner)
            exp1 = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(exp1)
            from experiments.exp1_legacy import runner as legacy
            make_ir, _ = legacy.BUILDERS["slotted_din_rail"]
            make_socket_ir, build_legacy_socket = legacy.BUILDERS["speaker_pole_mount_socket"]

            def broken_constructor(ir):
                raise RuntimeError("injected legacy constructor failure")

            def pierced_socket(ir):
                shape = build_legacy_socket(ir)
                hole = cq.Solid.makeCylinder(1, ir.flange_t + 2, cq.Vector(5, 0, -ir.depth - 1))
                return shape.cut(hole)

            legacy_failure_output = directory / "legacy-injected-output"
            with patch.dict(legacy.BUILDERS, {"slotted_din_rail": (make_ir, broken_constructor),
                                             "speaker_pole_mount_socket": (make_socket_ir, pierced_socket)}), \
                    patch.dict(sys.modules, {"loc_accounting": self._loc_module()}):
                self.assertEqual(exp1.main(["--requirements", str(requirements_path),
                                            "--out", str(legacy_failure_output)]), 1)
            legacy_matrix = json.loads((legacy_failure_output / "exp1-results.json").read_text())
            self.assertEqual(sum(len(row["slots"]) for row in legacy_matrix["results"]), 6)
            legacy_failed = legacy_matrix["results"][0]["legacy"]
            self.assertEqual((legacy_failed["status"], legacy_failed["passed"]), ("fail", False))
            self.assertEqual(legacy_failed["failure"], {"stage": "build", "error_type": "RuntimeError",
                                                       "message": "injected legacy constructor failure"})
            pierced = legacy_matrix["results"][2]["legacy"]
            self.assertEqual((pierced["status"], pierced["passed"]), ("fail", False))
            self.assertTrue(pierced["oracle"]["passed"])
            self.assertFalse(pierced["feature_checks"]["closed_bottom_continuous"])
            self.assertEqual(pierced["coverage"]["coverage"], 6 / 7)

    def _loc_module(self):
        path = Path("agent-work/data/PHASE-3/loc_accounting.py")
        spec = importlib.util.spec_from_file_location("phase3_loc_accounting", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    def test_loc_accounting_partitions_legacy_code_and_excludes_frozen_pack(self):
        report = self._loc_module().build_report()
        legacy_sum = (report["legacy_fixture_loc"]
                      + report["legacy_shared_implementation"]["effective_loc"]
                      + sum(item["effective_loc"] for item in report["legacy_tracks"].values()))
        self.assertEqual(legacy_sum, report["legacy_runner_file_loc"])
        self.assertEqual(report["new_track_common"]["frozen_phase2_loc_excluded"], 121)
        self.assertEqual(
            report["new_track_common"]["phase3_increment_loc"],
            sum(item["net"] for item in report["new_track_common"]["diff"].values()))
        self.assertEqual(report["tests"]["cadv2"]["current_effective_loc"],
                         sum(1 for path in Path("tests/cadv2").rglob("*.py")
                             for line in path.read_text().splitlines()
                             if line.strip() and not line.lstrip().startswith("#")))


if __name__ == "__main__":
    unittest.main()
