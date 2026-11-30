"""Verify the locked observations and independently score the frozen slots."""

import argparse
from collections import Counter
from math import isfinite
from pathlib import Path
import sys

from .assets import MANIFEST, read_labels
from .events import COUNTS, summarize, verify_events
from .io import (decode, digest, encode, failure, frozen_file, ledger,
                 path_parts, read, validators, verify, write)
from .run import output_directory


def load_observations(root, assets):
    raw_manifest = frozen_file(MANIFEST, assets)
    plan = decode(raw_manifest)
    manifest_hash = digest(raw_manifest)
    validation = validators(assets)
    lock = decode(read(root, "observation-lock.json"))
    if (set(lock) != {"version", "run_id", "mode", "manifest_sha256", "artifacts"}
            or lock["version"] != "phase4.observations.v1"
            or lock["mode"] not in {"formal", "smoke", "input_rejected"}
            or lock["manifest_sha256"] != manifest_hash
            or type(lock["artifacts"]) is not list):
        raise ValueError("Invalid observation lock")
    locked, contents = {}, {}
    artifact_validator = validation["event"].evolve(schema=validation["event"].schema["$defs"]["artifact"])
    for row in lock["artifacts"]:
        artifact_validator.validate(row)
        path = row["path"]
        path_parts(path)
        if path in locked:
            raise ValueError(f"Repeated locked artifact: {path}")
        locked[path] = row
        contents[path] = verify(read(root, path), row)
    if locked["events.jsonl"]["role"] != "events" or locked["environment.json"]["role"] != "environment":
        raise ValueError("Missing locked environment or event stream")
    actual_paths = {path.relative_to(root).as_posix() for path in root.rglob("*") if not path.is_dir()}
    if actual_paths != set(locked) | {"observation-lock.json"}:
        raise ValueError("Observation directory contains missing or unlocked artifacts")
    raw = contents["events.jsonl"]
    events = list(verify_events(root, raw, validation["event"], locked))
    summary = summarize(raw, events, plan, manifest_hash)
    validation["summary"].validate(summary)
    if summary["run_id"] != lock["run_id"] or summary["environment_sha256"] != digest(contents["environment.json"]):
        raise ValueError("Observation identity or environment did not match")
    if lock["mode"] == "input_rejected":
        if set(locked) != {"environment.json", "events.jsonl", "failure.json"} or any(
                row["status"] != "fail" or row["outputs"] != [locked["failure.json"]]
                for row in events if row["stage"] == "terminal"):
            raise ValueError("Invalid preflight rejection ledger")
        if (any(summary["counts"].values())
                or decode(contents["failure.json"])["stage"] != "input_validation"):
            raise ValueError("Rejected inputs must stop before construction")
        return lock, summary, {}
    expected_files = {"events.jsonl", "environment.json"}
    reports = {}
    for row in events:
        if row["stage"] != "terminal":
            continue
        key = row["sample_id"], row["condition"]
        outputs = {}
        for item in row["outputs"]:
            role, path = item["role"], item["path"]
            if role in outputs or path in expected_files or not path.startswith(f"samples/{key[0]}/"):
                raise ValueError("Unexpected output ownership")
            expected_files.add(path)
            outputs[role] = contents[path] if role == "step" else decode(contents[path])
        status = row["status"]
        normal_roles = {"A": {"construction", "step"}, "AB": {"measurement"},
                        "ABC": {"deformation", "step"}, "RULE": {"rules"}}
        if ("failure" not in outputs and status != "not_run"
                and (set(outputs) != normal_roles[key[1]]
                     or (key[1] == "RULE") != (status == "rejected"))):
            raise ValueError("Unexpected terminal output roles")
        if status == "not_run" and (outputs or lock["mode"] != "smoke"):
            raise ValueError("An unexecuted slot is allowed only in smoke mode")
        if "step" in outputs and digest(outputs["step"]) != outputs[
                "construction" if key[1] == "A" else "deformation"]["step_sha256"]:
            raise ValueError("STEP does not match its observation")
        reports[key] = outputs
    if expected_files != set(locked):
        raise ValueError("Locked artifacts are not all referenced by the event stream")
    return lock, summary, reports


def _checks(report, view="step"):
    return report["measured"][view]["requirements"]


def _confirmed_deviation(actual, predicate):
    values = actual if isinstance(actual, list) else [actual]
    expected = predicate["expected"]
    if not values:
        return False
    if type(expected) is bool:
        return all(type(value) is bool for value in values) and any(value is not expected for value in values)
    if not all(type(value) is int or (type(value) is float and isfinite(value)) for value in values):
        return False
    differences = [value - expected for value in values]
    if predicate["unit"] == "deg":
        differences = [(delta + 180) % 360 - 180 for delta in differences]
    return any(abs(delta) > predicate["tolerance"] for delta in differences)


def _is_hit(defect, report, variation, noise):
    key, layer = defect["requirement_id"], defect["layer"]
    predicate = defect["evidence_predicate"]
    evidence = variation if layer == "C" else report
    if evidence is None or evidence["state"] != predicate["state"]:
        return False
    observed = _checks(evidence).get(key)
    if (predicate["required_result"] != "geometrically_confirmed_fail"
            or observed is None or observed["status"] != "fail" or observed["actual"] is None
            or not evidence["bindings"].get(key)
            or any(observed[field] != predicate[field] for field in ("check", "expected", "tolerance", "unit"))
            or not _confirmed_deviation(observed["actual"], predicate)):
        return False
    if predicate["requires_nominal_AB_pass"] and (report is None or any(
            row["status"] != "pass" for row in _checks(report).values() if row["domain"] == "geometry")):
        return False
    if layer == "B":
        return True
    result = variation["deformation"]["step"]
    primary = result["requirements"][result["primary"]]
    own = result["requirements"][key]
    if own["status"] != "fail":
        return False
    behavior = predicate["primary_delta_behavior"]
    if behavior == "within_noise_of_zero":
        return (bool(primary["actual_delta"]) and abs(primary["expected_delta"]) > predicate["tolerance"]
                and all(abs(value) <= noise[predicate["unit"]] for value in primary["actual_delta"]))
    if behavior == "target_pass_and_non_target_fails":
        return (primary["status"] == "pass" and bool(own["actual_delta"])
                and any(abs(value) > predicate["tolerance"] for value in own["actual_delta"]))
    return False


def _agreement(report):
    native, step = _checks(report, "native"), _checks(report)
    if {key: r["status"] for key, r in native.items()} != {key: r["status"] for key, r in step.items()}:
        return False
    if "deformation" in report:
        views = report["deformation"]
        return ({key: r["status"] for key, r in views["native"]["requirements"].items()}
                == {key: r["status"] for key, r in views["step"]["requirements"].items()})
    return True


def _coverage(rows, states, reports, public, noise):
    detected_b, detected_c = [], []
    missed = {}
    rule_pass, rule_fail = [], []
    completed, c_unverifiable = 0, []
    agreement, disagreements = 0, []
    false_rejections = {key: [] for key in ("A", "AB", "ABC")}
    invalid_correct = {key: [] for key in false_rejections}
    unavailable, catalog, associated = [], [], []
    denominator, correct, geometry = 0, 0, 0
    nominal_states = Counter()
    for row in rows:
        sample, group = row["sample_id"], row["group"]
        if group == "rule_rejection":
            observed = reports[sample, "RULE"].get("rules", {})
            (rule_pass if observed.get("codes") == row["expected_error_codes"] else rule_fail).append(sample)
            continue
        nominal = reports[sample, "AB"].get("measurement")
        variation = reports[sample, "ABC"].get("deformation")
        for report in (nominal, variation):
            if report is not None:
                agreement += 1
                if not _agreement(report):
                    disagreements.append([sample, report["state"]])
        if variation:
            completed += 1
            c_unverifiable.extend([sample, key] for key, evidence in
                                  variation["deformation"]["step"]["requirements"].items()
                                  if evidence["status"] == "unverifiable")
        count = 0
        for key, fact in public[sample]["states"]["nominal"].items():
            status = _checks(nominal)[key]["status"] if nominal else states[sample, "AB"]
            if fact["domain"] == "catalog":
                catalog.append([sample, key, status])
                continue
            count += 1
            nominal_states[status] += 1
            if status not in {"pass", "fail"} or nominal is None:
                unavailable.append([sample, key, status])
            elif status == "fail" and all(
                    defect["layer"] != "B" or defect["requirement_id"] != key
                    for defect in row.get("defects", [])):
                associated.append([sample, key])
        geometry += count
        if group == "correct":
            correct += 1
            for condition in false_rejections:
                status = states[sample, condition]
                has_measurements = condition == "A" or (nominal if condition == "AB" else variation)
                if status == "fail" and has_measurements:
                    false_rejections[condition].append(sample)
                if status != "pass":
                    invalid_correct[condition].append([sample, status])
                report = nominal if condition == "AB" else variation if condition == "ABC" else None
                if report is not None and any(r["status"] == "unverifiable" for r in _checks(report).values()):
                    if [sample, "unverifiable"] not in invalid_correct[condition]:
                        invalid_correct[condition].append([sample, "unverifiable"])
        for defect in row.get("defects", []):
            denominator += 1
            is_b = defect["layer"] == "B"
            eligible = states[sample, "A"] == "pass" and (is_b or states[sample, "AB"] == "pass")
            if eligible and _is_hit(defect, nominal, variation, noise):
                (detected_b if is_b else detected_c).append(defect["id"])
            else:
                missed[defect["id"]] = states[sample, "AB" if is_b else "ABC"]
    checked = geometry - len(unavailable)
    hits = {"A": [], "AB": detected_b, "ABC": detected_b + detected_c}
    return {
        "defects": {"denominator": denominator, "hits": hits,
                    "increments": {"AB_minus_A": len(detected_b), "ABC_minus_AB": len(detected_c)},
                    "rates": {key: {"detection": len(ids) / denominator, "miss": 1 - len(ids) / denominator}
                              for key, ids in hits.items()}, "unconfirmed": missed, "associated": associated},
        "correct": {"denominator": correct, "false_rejection_ids": false_rejections,
                    "false_rejection_rates": {key: len(ids) / correct for key, ids in false_rejections.items()},
                    "unexpected": invalid_correct},
        "nominal_geometry": {"denominator": geometry, "checked": checked, "rate": checked / geometry,
                             "states": dict(nominal_states), "unavailable": unavailable},
        "deformation": {"denominator": len(rows) - len(rule_pass) - len(rule_fail), "observed": completed,
                        "unverifiable": c_unverifiable},
        "catalog": catalog, "rules": {"matched": rule_pass, "unmatched": rule_fail},
        "native_step": {"compared": agreement, "disagreements": disagreements},
    }


def score(labels, observations, out):
    observations = observations.resolve()
    resolved_out = out.resolve()
    if resolved_out.is_relative_to(observations) or observations.is_relative_to(resolved_out):
        raise ValueError("Scoring output and observations must be separate")
    out = output_directory(out)
    try:
        assets = ledger()
        lock, summary, reports = load_observations(observations, assets)
        if lock["mode"] == "input_rejected":
            raise ValueError("The execution inputs were rejected before CAD")
        truth = read_labels(labels, assets)
        config = decode(frozen_file("measurement-config-v1.json", assets))
        public = {row["id"]: row for row in decode(frozen_file("requirements-v1.json", assets))["samples"]}
        states = {(row["sample_id"], row["condition"]): row["status"] for row in summary["slots"]}
        tables = {}
        for family in [*sorted({row["family_id"] for row in truth["items"]}), "all"]:
            subset = [row for row in truth["items"] if family in {"all", row["family_id"]}]
            table = _coverage(subset, states, reports, public, config["noise_max"])
            groups = [row for row in summary["groups"] if row["family_id"] == family]
            rule_actions = next(row["physical_counts"] for row in groups if row["condition"] == "RULE")
            table["rule_actions_zero"] = rule_actions == dict.fromkeys(COUNTS, 0)
            table["conditions"] = {row["condition"]: row for row in groups}
            tables[family] = table
        overall = tables["all"]
        increments = overall["defects"]["increments"]
        agreement = overall["native_step"]
        gates = {"native_step": agreement["compared"] == 50 and not agreement["disagreements"],
                 "correct_controls": not any(overall["correct"]["unexpected"].values()),
                 "B_increment": increments["AB_minus_A"] >= 1, "C_increment": increments["ABC_minus_AB"] >= 1,
                 "rules": len(overall["rules"]["matched"]) == 5 and overall["rule_actions_zero"],
                 "zero_external_budget": all(value == 0 for value in summary["external"].values()),
                 "three_independent_rounds": "pending_multi_round_review"}
        write(out / "summary.json", encode(summary))
        write(out / "scores.json", encode({"mode": lock["mode"], "gates": gates, "tables": tables}))
    except Exception as exc:
        failure(out, "failure.json", "fail", "input_validation", exc)
        return 1
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--labels", type=Path, required=True)
    parser.add_argument("--observations", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        return score(args.labels, args.observations, args.out)
    except (OSError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
