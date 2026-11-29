from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from cadv2 import Requirement, execute, graph_json, parse_graph, validate_graph
from cadv2.packs.clevis_fork_head import RuleRejection as ClevisRejection, build_graph as build_clevis
from cadv2.packs.slotted_din_rail import RuleRejection as RailRejection, build_graph as build_rail
from cadv2.packs.speaker_pole_mount_socket import RuleRejection as SocketRejection, build_graph as build_socket
from cadv2.packs._simple import arc_polygon_profile, graph, union, revolve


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


if __name__ == "__main__":
    unittest.main()
