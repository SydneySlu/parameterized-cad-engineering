from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from runner import LEGACY_CASES, run_legacy_case


class LegacySmokeTests(unittest.TestCase):
    def test_each_legacy_family_has_a_valid_single_solid(self):
        for family, payload in LEGACY_CASES.items():
            with self.subTest(family=family), TemporaryDirectory() as output:
                result = run_legacy_case(family, payload, Path(output))
                self.assertTrue(result["passed"], result)
                self.assertEqual(result["solids"], 1)

    def test_rule_conflicts_are_rejected_before_build(self):
        from runner import LEGACY_CONFLICTS

        for family, payload in LEGACY_CONFLICTS.items():
            with self.subTest(family=family), TemporaryDirectory() as output:
                result = run_legacy_case(family, payload, Path(output))
                self.assertTrue(result["rejected"], result)
                self.assertFalse(Path(output, "part.step").exists())


if __name__ == "__main__":
    unittest.main()
