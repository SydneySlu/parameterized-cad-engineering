from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import cadquery as cq
from runner import LEGACY_CASES, run_legacy_case


RAIL_PAYLOAD = LEGACY_CASES["slotted_din_rail"]
CLEVIS_PAYLOAD = LEGACY_CASES["clevis_fork_head"]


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

    def test_constructor_consumes_each_compiled_ir_field(self):
        from dataclasses import replace
        from runner import (build_rail, build_rail_ir, build_clevis, build_clevis_ir,
                            build_socket, build_socket_ir)

        cases = (
            (build_rail_ir(LEGACY_CASES["slotted_din_rail"]), build_rail,
             "length", 101.0, "x"),
            (build_clevis_ir(LEGACY_CASES["clevis_fork_head"]), build_clevis,
             "a", 13.0, "x"),
            (build_socket_ir(LEGACY_CASES["speaker_pole_mount_socket"]), build_socket,
             "depth", 79.0, "z"),
        )
        for ir, constructor, field, value, axis in cases:
            with self.subTest(field=field), TemporaryDirectory() as output:
                original = constructor(ir)
                altered = constructor(replace(ir, **{field: value}))
                step = Path(output, "altered.step")
                altered.exportStep(str(step))
                readback = cq.importers.importStep(str(step)).val()
                actual = getattr(readback.BoundingBox(), f"{axis}len")
                expected = value + ir.flange_t if field == "depth" else value
                self.assertNotAlmostEqual(getattr(original.BoundingBox(), f"{axis}len"), actual)
                self.assertAlmostEqual(actual, expected, places=3)

    def test_legacy_and_cadv2_rule_boundaries_match(self):
        from runner import LegacyRuleError, build_rail_ir, build_clevis_ir, build_socket_ir
        from cadv2.packs.slotted_din_rail import RuleRejection as RailRejection, validate_parameters as validate_rail
        from cadv2.packs.clevis_fork_head import RuleRejection as ClevisRejection, validate_parameters as validate_clevis
        from cadv2.packs.speaker_pole_mount_socket import RuleRejection as SocketRejection, validate_parameters as validate_socket

        cases = (
            (RAIL_PAYLOAD, build_rail_ir, validate_rail, RailRejection, (
                ({}, None), ({"slot_count": 4.5}, "CATALOG_MISMATCH"),
                ({"model_index": 1.5}, "CATALOG_MISMATCH"),
                ({"slot_width": 27}, "SLOT_WIDTH_EXCEEDS_WEB"),
                ({"slot_pitch": 18}, "SLOT_PITCH_CONFLICT"),
                ({"rail_thickness": 3.75}, "THICKNESS_EXCEEDS_HEIGHT"),
                ({"rail_width": 27}, "GEOMETRY_RULE"),
                ({"side_relief": 1}, "UNSUPPORTED_SIDE_RELIEF"),
            )),
            (CLEVIS_PAYLOAD, build_clevis_ir, validate_clevis, ClevisRejection, (
                ({}, None), ({"is_long": 0.5}, "CATALOG_MISMATCH"),
                ({"d2": 5}, "CATALOG_MISMATCH"), ({"b": 5}, "CATALOG_MISMATCH"),
            )),
            (LEGACY_CASES["speaker_pole_mount_socket"], build_socket_ir, validate_socket, SocketRejection, (
                ({}, None), ({"hole_d": 6}, "CATALOG_MISMATCH"),
                ({"hole_bcd": 120}, "GEOMETRY_RULE"), ({"depth": 4}, "GEOMETRY_RULE"),
                ({"bottom_radius": 10.25}, "GEOMETRY_RULE"),
                ({"cup_outer_d": 50.8}, "GEOMETRY_RULE"),
            )),
        )
        discrete_codes = {"slot_count": "CATALOG_MISMATCH", "model_index": "CATALOG_MISMATCH",
                          "side_relief": "UNSUPPORTED_SIDE_RELIEF", "is_long": "CATALOG_MISMATCH"}
        for base, legacy_check, cadv2_check, rejection, variants in cases:
            inputs = [({**base, **overrides}, expected) for overrides, expected in variants]
            for field in base:
                missing = "CATALOG_MISMATCH" if field == "model_index" else "MISSING_REQUIRED"
                if field == "side_relief":
                    missing = None
                inputs.append(({key: value for key, value in base.items() if key != field}, missing))
                type_error = discrete_codes.get(field, "INVALID_PARAMETER")
                invalid_values = [str(base[field]), True, False]
                if field in discrete_codes:
                    invalid_values.extend((float(base[field]), base[field] + 0.5))
                inputs.extend(({**base, field: value}, type_error) for value in invalid_values)
            for payload, expected in inputs:
                with self.subTest(family=legacy_check.__name__, payload=payload):
                    outcomes = []
                    for check, error in ((legacy_check, LegacyRuleError), (cadv2_check, rejection)):
                        try:
                            check(payload)
                        except error as exc:
                            outcomes.append(exc.code if isinstance(exc, LegacyRuleError) else exc.errors[0]["code"])
                        else:
                            outcomes.append(None)
                    self.assertEqual(outcomes, [expected, expected])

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
