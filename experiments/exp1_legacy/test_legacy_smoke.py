from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import cadquery as cq
from runner import LEGACY_CASES, run_legacy_case


class LegacySmokeTests(unittest.TestCase):
    def test_each_legacy_family_has_a_valid_single_solid(self):
        for family, payload in LEGACY_CASES.items():
            with self.subTest(family=family), TemporaryDirectory() as output:
                result = run_legacy_case(family, payload, Path(output))
                self.assertTrue(result["passed"], result)
                self.assertEqual(result["solids"], 1)
                self.assertTrue(result["valid"])
                self.assertTrue(result["step_written"])

    def test_rule_conflicts_are_rejected_before_build(self):
        from runner import LEGACY_CONFLICTS

        for family, payload in LEGACY_CONFLICTS.items():
            with self.subTest(family=family), TemporaryDirectory() as output:
                result = run_legacy_case(family, payload, Path(output))
                self.assertEqual(result["status"], "rejected", result)
                self.assertFalse(result["passed"], result)
                self.assertTrue(result["rejected"], result)
                self.assertFalse(result["build_attempted"], result)
                self.assertFalse(result["step_written"], result)
                self.assertFalse(Path(output, "part.step").exists())

    def test_parameter_deformations_change_geometry_and_roundtrip(self):
        from runner import build_rail, build_rail_ir, build_clevis, build_clevis_ir, build_socket, build_socket_ir

        cases = (
            ("slotted_din_rail", {**LEGACY_CASES["slotted_din_rail"], "model_index": 0,
                                   "rail_length": 50, "slot_count": 2}, build_rail_ir, build_rail, 50.0),
            ("clevis_fork_head", {**LEGACY_CASES["clevis_fork_head"], "is_long": 1,
                                   "l1": 24, "l2": 36, "l3": 43}, build_clevis_ir, build_clevis, 42.7389354275),
            ("speaker_pole_mount_socket", {**LEGACY_CASES["speaker_pole_mount_socket"], "depth": 95},
             build_socket_ir, build_socket, 97.0),
        )
        for family, payload, make_ir, constructor, expected_height in cases:
            with self.subTest(family=family), TemporaryDirectory() as output:
                shape = constructor(make_ir(payload))
                path = Path(output, "deformed.step")
                shape.exportStep(str(path))
                readback = cq.importers.importStep(str(path)).val()
                self.assertTrue(readback.isValid())
                self.assertEqual(len(readback.Solids()), 1)
                measured = readback.BoundingBox().xlen if family == "slotted_din_rail" else readback.BoundingBox().zlen
                self.assertAlmostEqual(measured, expected_height, places=3)


if __name__ == "__main__":
    unittest.main()
