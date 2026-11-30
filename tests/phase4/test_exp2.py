"""Verify the signed inputs, independent measurements, and observation boundary."""

import json
import os
import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from experiments.exp2_validation.assets import LABELS, MANIFEST, load, read_labels
from experiments.exp2_validation.events import verify_events
from experiments.exp2_validation.io import DATA, ROOT, decode, ledger, path_parts, validators
from experiments.exp2_validation.isolation import worker_options
from experiments.exp2_validation.run import run
from experiments.exp2_validation.score import _agreement, _is_hit, load_observations, score
from experiments.exp2_validation.worker import run_build, run_check
from cadv2.verification import compare_deformation, inspect


DATA_ROOT = ROOT / DATA
SMOKE = {
    "0300c4e0-1256-4667-a256-7359675f95dc",  # Confirmed angular defect.
    "2c6a6e31-04ad-413e-a425-23a7c4db4039",  # Correct tailpiece.
    "1217ae3d-5135-46ef-b060-a12c2210ce21",  # Rejected control.
    "1ff340a3-c19a-4f9f-a6e3-5b64ab0ea61b",  # Controlled timeout.
}
TIMEOUT = "1ff340a3-c19a-4f9f-a6e3-5b64ab0ea61b"


class TestContracts(unittest.TestCase):
    def test_strict_json_and_relative_paths(self):
        with TemporaryDirectory():
            for content in (b'{"k":1,"k":2}', b'{"k":NaN}', b'{"k":Infinity}', b'{"k":-Infinity}',
                            b'{"k":1e400}', b'{"k":-1e400}', b'{"k":"\\u0000"}', b'[]'):
                with self.subTest(content=content), self.assertRaises(ValueError):
                    decode(content)
            for name in ("../asset", "/asset", "a//b", "a/./b", "C:/a", "https://a", "a/%2e", "a\\b"):
                with self.subTest(name=name), self.assertRaises(ValueError):
                    path_parts(name)

    def test_public_ingress_rejects_private_labels_and_unknown_fields(self):
        assets = ledger()
        with TemporaryDirectory() as temp:
            root = Path(temp)
            copied = root / MANIFEST
            copied.write_bytes(b'{"items":[],"pair_key":"unexpected"}')
            for path in (DATA_ROOT / LABELS, copied):
                with self.subTest(path=path.name):
                    out = root / path.stem
                    self.assertEqual(run(path, out), 1)
                    self.assertFalse(list(out.rglob("*.step")))
                    lock, summary, _ = load_observations(out, assets)
                    self.assertEqual(lock["mode"], "input_rejected")
                    self.assertEqual(sum(summary["counts"].values()), 0)
                    self.assertEqual(len(summary["slots"]), 80)
                    self.assertEqual(decode((out / "failure.json").read_bytes())["stage"], "input_validation")

    def test_worker_cannot_open_labels_git_or_calibration(self):
        with TemporaryDirectory() as temp:
            command, options = worker_options(Path(temp))
            paths = (DATA_ROOT / LABELS, ROOT / ".git/HEAD", ROOT / "work/stage4/freeze-v1/probe.py")
            probe = ("import pathlib, sys\n"
                     "for name in sys.argv[1:]:\n"
                     "    try: pathlib.Path(name).read_bytes()\n"
                     "    except PermissionError: continue\n"
                     "    raise AssertionError('worker read a private input')\n")
            result = subprocess.run([*command, "-c", probe, *map(str, paths)],
                                    capture_output=True, timeout=5, **options)
            self.assertEqual(result.returncode, 0, result.stderr.decode())

    def test_selected_smoke_records_and_rescores_all_slots(self):
        assets = ledger()
        with TemporaryDirectory() as temp:
            root = Path(temp)
            observations, scored = root / "observations", root / "scored"
            self.assertEqual(run(DATA_ROOT / MANIFEST, observations,
                                 selected=SMOKE, timeout_sample=TIMEOUT), 0)
            lock, summary, reports = load_observations(observations, assets)
            self.assertEqual(lock["mode"], "smoke")
            terminal = {(row["sample_id"], row["condition"]): row["status"] for row in summary["slots"]}
            self.assertEqual(terminal["2c6a6e31-04ad-413e-a425-23a7c4db4039", "ABC"], "pass")
            self.assertEqual(terminal["0300c4e0-1256-4667-a256-7359675f95dc", "AB"], "fail")
            self.assertEqual(terminal["1217ae3d-5135-46ef-b060-a12c2210ce21", "RULE"], "rejected")
            self.assertEqual(terminal[TIMEOUT, "A"], "timeout")
            self.assertEqual(reports[TIMEOUT, "A"]["failure"]["error_type"], "TimeoutExpired")
            self.assertFalse(list((observations / "samples" / TIMEOUT).glob("*.step")))
            self.assertEqual(summary["counts"]["native_builds"], 8)
            self.assertFalse(any(summary["external"].values()))
            self.assertEqual(score(DATA_ROOT / LABELS, observations, scored), 0)
            self.assertEqual(decode((scored / "summary.json").read_bytes()), summary)
            row = next(row for row in lock["artifacts"] if row["path"].endswith(f"{TIMEOUT}/a-failure.json"))
            (observations / row["path"]).write_bytes(b'{"message":"changed"}')
            self.assertEqual(score(DATA_ROOT / LABELS, observations, root / "tampered"), 1)
            self.assertTrue((root / "tampered/failure.json").exists())

    def test_running_exception_preserves_schema_and_failure_reference(self):
        with TemporaryDirectory() as temp:
            out = Path(temp) / "observations"
            with patch("experiments.exp2_validation.run.worker_options", side_effect=RuntimeError("controlled")):
                self.assertEqual(run(DATA_ROOT / MANIFEST, out, selected={TIMEOUT}), 0)
            lock, _, reports = load_observations(out, ledger())
            row = reports[TIMEOUT, "A"]["failure"]
            self.assertEqual(row, {"status": "fail", "stage": "build",
                                   "error_type": "RuntimeError", "message": "controlled"})
            locked = {artifact["path"]: artifact for artifact in lock["artifacts"]}
            raw = (out / "events.jsonl").read_bytes()
            event_validator = validators(ledger())["event"]
            self.assertTrue(list(verify_events(out, raw, event_validator, locked)))
            events = [json.loads(line) for line in raw.splitlines()]
            terminal = next(event for event in events if event["sample_id"] == TIMEOUT
                            and event["condition"] == "A" and event["stage"] == "terminal")
            self.assertFalse(event_validator.is_valid(terminal | {"error_type": "RuntimeError"}))
            terminal["outputs"].clear()
            with self.assertRaisesRegex(ValueError, "lacks geometry or failure evidence"):
                list(verify_events(out, json.dumps(terminal).encode(), event_validator, locked))


class TestMeasurements(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.assets, _, _, cls.candidates, cls.requirements, cls.config, cls.refs = load(DATA_ROOT / MANIFEST)
        cls.labels = read_labels(DATA_ROOT / LABELS, cls.assets)["items"]

    def build(self, sample, state, root):
        candidate = self.candidates[sample]
        facts = self.requirements[sample]["states"][state]
        return run_build({"family_id": candidate["family_id"], "endpoint": candidate["endpoints"][state],
                          "requirement_ids": list(facts), "rules_only": False}, root, lambda *_: None)

    def measure(self, sample, state, root, build, catalog=None):
        requirement = self.requirements[sample]
        asset = requirement["reference_by_state"].get(state)
        reference = None
        if asset is not None:
            reference = root / "reference.step"
            reference.write_bytes(self.refs[asset])
        measured = run_check({"family_id": requirement["family_id"], "facts": requirement["states"][state],
                              "config": self.config, "catalog": build["catalog"] if catalog is None else catalog,
                              "step": str(root / build["step"]), "native": str(root / "native.brep"),
                              "reference": str(reference) if reference else None}, lambda *_: None)
        return {"state": state, "measured": measured, "bindings": build["bindings"]}

    def test_five_families_correct_B_and_C(self):
        rows = {}
        for row in self.labels:
            if row["group"] != "rule_rejection":
                rows.setdefault((row["family_id"], row["group"]), []).append(row)
        for (family, group), choices in rows.items():
            for row in choices:
                sample = row["sample_id"]
                with self.subTest(family=family, sample=sample), TemporaryDirectory() as temp:
                    root = Path(temp)
                    reports = {}
                    for state in ("nominal",) if group == "B" else ("nominal", "variation"):
                        dest = root / state
                        build = self.build(sample, state, dest)
                        self.assertEqual(build["status"], "pass")
                        reports[state] = self.measure(sample, state, dest, build)
                        self.assertTrue(_agreement(reports[state]))
                    nominal = reports["nominal"]
                    variation = reports.get("variation")
                    readings = nominal["measured"]["step"]["requirements"]
                    if group != "B":
                        self.assertTrue(all(value["status"] == "pass" for value in readings.values()))
                        plan = self.requirements[sample]["deformation"]
                        variation["deformation"] = {view: compare_deformation(
                            nominal["measured"][view], variation["measured"][view], plan)
                            for view in ("native", "step")}
                        self.assertTrue(_agreement(variation))
                    if group == "correct":
                        self.assertTrue(all(row["status"] == "pass" for row in
                                            variation["deformation"]["step"]["requirements"].values()))
                    else:
                        self.assertTrue(_is_hit(row["defects"][0], nominal, variation, self.config["noise_max"]))

    def test_clevis_ambiguous_ear_axes_native_and_step(self):
        import cadquery as cq

        row = next(row for row in self.labels if row["family_id"] == "clevis_fork_head"
                   and any(defect["category"] == "hole_position" for defect in row.get("defects", ())))
        facts = self.requirements[row["sample_id"]]["states"]["nominal"]
        key = "clevis.pin_hole_axis_height"
        with TemporaryDirectory() as temp:
            base = cq.Solid.makeBox(14, 14, 12, (-7, -7, 0))
            negative = cq.Solid.makeBox(14, 3, 18, (-7, -7, 12))
            positive = cq.Solid.makeBox(14, 3, 18, (-7, 4, 12))
            normal = base.fuse(negative, positive).cut(cq.Solid.makeCylinder(3, 16, (0, -8, 24), (0, 1, 0)))
            shape = normal.cut(cq.Solid.makeCylinder(1.5, 4, (0, 4, 17), (0, 1, 0)))
            step = str(Path(temp) / "ambiguous.step")
            shape.exportStep(step)
            for view, solid in (("native", shape), ("step", cq.importers.importStep(step).val())):
                with self.subTest(view=view):
                    self.assertTrue(solid.isValid())
                    self.assertEqual(len(solid.Solids()), 1)
                    observed = inspect(row["family_id"], solid, facts, self.config)
                    self.assertEqual(sorted(map(len, observed["geometry"]["ears"].values())), [1, 2])
                    self.assertIsNone(observed["geometry"]["through"])
                    checked = observed["requirements"][key]
                    self.assertEqual(checked["status"], "unverifiable")
                    self.assertEqual(checked["reason"], "ambiguous_clevis_ear_axes")
                    self.assertEqual(observed["requirements"]["clevis.pin_hole_diameter"]["status"],
                                     "unverifiable")
                    report = {"state": "nominal", "measured": {"step": observed},
                              "bindings": {key: [{"node_id": "ear-hole"}]}}
                    self.assertFalse(_is_hit(row["defects"][0], report, None, self.config["noise_max"]))

    def test_score_rejects_fail_without_observed_deviation(self):
        row = next(row for row in self.labels if row["family_id"] == "clevis_fork_head"
                   and any(defect["category"] == "hole_position" for defect in row.get("defects", ())))
        defect = row["defects"][0]
        key, predicate = defect["requirement_id"], defect["evidence_predicate"]
        with TemporaryDirectory():
            for actual, hit in (([24.0], False), ([24.0005], False), ([], False),
                                ([None, 25.0], False), ([False], False), ([24.0, 25.0], True)):
                with self.subTest(actual=actual):
                    reading = {**predicate, "actual": actual, "status": "fail"}
                    report = {"state": "nominal", "measured": {"step": {"requirements": {key: reading}}},
                              "bindings": {key: [{"node_id": "ear-hole"}]}}
                    self.assertEqual(_is_hit(defect, report, None, self.config["noise_max"]), hit)

    def test_all_rules_reject_without_physical_actions(self):
        for row in self.labels:
            if row["group"] != "rule_rejection":
                continue
            with self.subTest(family=row["family_id"]), TemporaryDirectory() as temp:
                candidate = self.candidates[row["sample_id"]]
                counts = []
                report = run_build({"family_id": row["family_id"], "rules_only": True, "requirement_ids": [],
                                    "endpoint": candidate["endpoints"]["nominal"]}, Path(temp),
                                   lambda *args: counts.append(args))
                self.assertEqual(report, {"status": "rejected", "codes": row["expected_error_codes"]})
                self.assertEqual(counts, [])
                self.assertFalse(list(Path(temp).iterdir()))

    def test_blind_result_is_independent_of_label_availability(self):
        sample = "0300c4e0-1256-4667-a256-7359675f95dc"
        with TemporaryDirectory() as temp:
            root = Path(temp)
            path = root / "first"
            self.assertEqual(run(DATA_ROOT / MANIFEST, path, selected={sample}), 0)
            original_open = os.open

            def open_without_labels(path, *args, **kwargs):
                if isinstance(path, (str, Path)) and Path(path).name == LABELS:
                    raise PermissionError("Labels unavailable to the blind run")
                return original_open(path, *args, **kwargs)

            with patch("os.open", side_effect=open_without_labels):
                self.assertEqual(run(DATA_ROOT / MANIFEST, root / "unlabelled", selected={sample}), 0)
            _, a, _ = load_observations(path, self.assets)
            _, b, _ = load_observations(root / "unlabelled", self.assets)
            def decisions(summary):
                return [(r["sample_id"], r["condition"], r["status"]) for r in summary["slots"]]
            self.assertEqual(decisions(a), decisions(b))

    def test_geometry_checks_ignore_changed_catalog_declarations(self):
        sample = "0300c4e0-1256-4667-a256-7359675f95dc"
        with TemporaryDirectory() as temp:
            root = Path(temp)
            build = self.build(sample, "nominal", root)
            a = self.measure(sample, "nominal", root, build)["measured"]["step"]["requirements"]
            b = self.measure(sample, "nominal", root, build, {"screw_length": 999})[
                "measured"]["step"]["requirements"]
            self.assertNotEqual(a.pop("screw_length"), b.pop("screw_length"))
            self.assertEqual(a, b)

    def test_geometry_change_with_same_declared_parameters_is_detected(self):
        sample = "0300c4e0-1256-4667-a256-7359675f95dc"
        with TemporaryDirectory() as temp:
            root = Path(temp)
            endpoint = self.candidates[sample]["endpoints"]["nominal"]
            normal = root / "normal"
            with patch.dict(endpoint, node_changes=[]):
                build = self.build(sample, "nominal", normal)
            ok = self.measure(sample, "nominal", normal, build)["measured"]["step"]["requirements"]
            altered = root / "altered"
            build = self.build(sample, "nominal", altered)
            bad = self.measure(sample, "nominal", altered, build)["measured"]["step"]["requirements"]
            self.assertEqual(ok["primary_angle"]["status"], "pass")
            self.assertEqual(bad["primary_angle"]["status"], "fail")
            self.assertAlmostEqual(bad["primary_angle"]["actual"], 20)

    def test_socket_new_mapping_preserves_the_original_bindings(self):
        from cadv2 import Requirement, validate_graph
        from cadv2.packs import speaker_pole_mount_socket as pack

        with TemporaryDirectory():
            sample = next(row for row in self.requirements.values() if row["family_id"] == pack.FAMILY_ID)
            ids = set(sample["states"]["nominal"]) - {"socket.mount_hole_layout", "socket.bottom_fillet_radius"}
            old = tuple(Requirement(key, "test", 0, "1", 0, key) for key in sorted(ids))
            added = Requirement("socket.bottom_fillet_radius", "test", 3, "mm", .001, "fillet")
            params = self.candidates[sample["id"]]["endpoints"]["nominal"]["parameters"]
            baseline = pack.build_graph(params, requirements=old)
            mapped = pack.build_graph(params, requirements=(*old, added))
            self.assertEqual(len(baseline.bindings), 18)
            self.assertEqual(mapped.bindings[:-1], baseline.bindings)
            self.assertEqual(mapped.nodes, baseline.nodes)
            self.assertEqual(mapped.result, baseline.result)
            binding = mapped.bindings[-1]
            self.assertEqual((binding.node_id, binding.target_ref, binding.mutability),
                             ("cup-profile", "parameter:points", "locked"))
            checked = validate_graph(mapped)
            pending = [mapped.result.node_id]
            reachable = set()
            while pending:
                node_id = pending.pop()
                if node_id not in reachable:
                    reachable.add(node_id)
                    pending.extend(checked.dependencies[node_id])
            self.assertIn("cup-profile", reachable)

    def test_adr_0031_graph_invariants(self):
        from tests.cadv2.test_contract import ContractTests

        with TemporaryDirectory():
            for name in ("test_realizing_binding_must_be_upstream_of_result",
                         "test_locked_binding_overrides_editable_binding_for_same_target",
                         "test_profile_can_feed_two_extrusions_without_consuming_pending_wires"):
                with self.subTest(invariant=name):
                    case = ContractTests(name)
                    getattr(case, name)()
