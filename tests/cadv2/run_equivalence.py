"""Execute the frozen shaft collar acceptance matrix on both tracks."""

import argparse
from dataclasses import asdict
from pathlib import Path
from unittest.mock import patch
import json
import platform
import time

import cadquery as cq
from importlib.metadata import version

from cad_compilation import compile_ir
from cad_compilation.geometry import POLICY_ID, compare_native_repeat, compare_roundtrip, summarize
from cadv2 import Quantity, Requirement, apply_patch, execute, validate_graph
from cadv2.packs.shaft_collar import RuleRejection, build_graph, validated_catalog
from integration.schema_to_ir import build_ir_from_schema_payload

from .shaft_collar_cases import (
    ANGLE_TOLERANCE_DEG,
    CATALOG,
    DEFORMATIONS,
    LENGTH_TOLERANCE_MM,
    MEASUREMENT_VERSION,
    REJECTIONS,
    catalog_payload,
    facts_for,
)
from .shaft_collar_checks import check_facts, measure
from .test_cross_topology import run_combined_holes


def _legacy(payload, output):
    adapted = build_ir_from_schema_payload(payload)
    if adapted.status != "accepted":
        return adapted, None
    return adapted, compile_ir(adapted.ir_json, output_dir=output)


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _receipt(native, readback, repeat, roundtrip, step, digest, run_root):
    # Keep the tracked ledger compact. Native/readback scalar facts and the
    # frozen policy's error maxima are sufficient to audit the comparisons.
    metrics = ("is_valid", "solids", "shells", "faces", "edges", "vertices", "bbox_mm", "volume_mm3")
    return {
        "native": {key: native[key] for key in metrics},
        "readback": {key: readback[key] for key in metrics},
        "repeatability": repeat,
        "roundtrip": roundtrip,
        "step": {"path_from_run_root": str(Path(step).relative_to(run_root)), "sha256": digest},
    }


def _observe(shapes, facts, catalog_screw_length, bindings=None):
    return {
        medium: check_facts(measure(shape, catalog_screw_length), facts, bindings)
        for medium, shape in shapes.items()
    }


def _requirements(facts):
    return tuple(Requirement(**asdict(fact)) for fact in facts)


def _catalog_case(row, run_root):
    bore = row[0]
    case = run_root / f"catalog-bore-{bore:03}"
    source, payload = catalog_payload(bore)
    facts = facts_for(row)
    adapted, legacy = _legacy(payload, case / "old")
    _require(legacy is not None and legacy.ok, f"Old track failed: {legacy or adapted}")
    old_step = Path(legacy.step_path)
    old_readback = cq.importers.importStep(str(old_step)).val()
    # The old public entry point publishes summaries and STEP. Rebuild its
    # already validated IR for the independent native B measurement.
    from cad_compilation.compiler import _native_build

    old_shape, _ = _native_build(adapted.ir_document, cq)
    _require(compare_native_repeat(legacy.manifest["native_geometry"], summarize(old_shape))["pass"],
             "Native shape used for B does not repeat the old A geometry")
    old_screw = next(
        entry["value"] for entry in adapted.ir_document["parameters"] if entry["parameter_id"] == "screw_len"
    )
    graph = build_graph(payload, requirements=_requirements(facts))
    bindings = _bindings(graph)
    new = execute(graph, output_dir=case / "new")
    new_readback = cq.importers.importStep(str(new.step_path)).val()
    new_screw = validated_catalog(payload)["screw_len"]
    experiments = {
        "old": _observe({"native": old_shape, "readback": old_readback}, facts, old_screw),
        "new": _observe({"native": new.shape, "readback": new_readback}, facts, new_screw, bindings),
    }
    for track in experiments.values():
        for observations in track.values():
            _require(len(observations) == len(facts), "Missing planned observations")
    comparison = compare_roundtrip(legacy.manifest["native_geometry"], new.native)
    old_roundtrip = legacy.manifest["step_readback"]
    old_evidence = _receipt(
        legacy.manifest["native_geometry"], old_roundtrip["geometry"],
        legacy.manifest["native_repeatability"]["comparison"], old_roundtrip["comparison"], old_step,
        legacy.manifest["step"]["sha256"], run_root,
    )
    new_evidence = _receipt(
        new.native, new.readback, new.repeatability, new.roundtrip, new.step_path,
        new.step_sha256, run_root,
    )
    return {
        "bore_mm": bore,
        "fixture": str(source),
        "passed": comparison["pass"] and all(
            observation["passed"]
            for track in experiments.values() for observations in track.values() for observation in observations
        ),
        "A": {"old": old_evidence, "new": new_evidence, "old_new_native_comparison": comparison},
        "B": experiments,
    }


def _bindings(graph):
    validated = validate_graph(graph)
    upstream = {node.id: tuple(ref.node_id for ref in node.inputs.values()) for node in graph.nodes}
    transitive = {}
    for node_id in validated.order:
        dependencies = set(upstream[node_id])
        for predecessor in upstream[node_id]:
            dependencies.update(transitive[predecessor])
        transitive[node_id] = dependencies
    return {
        requirement_id: {
            "node_ids": sorted({binding.node_id for binding in bindings}),
            "dependency_ids": sorted({dep for binding in bindings for dep in transitive[binding.node_id]}),
        }
        for requirement_id, bindings in validated.by_requirement.items()
    }


def _rejection_case(name, parameters, expected, run_root):
    case = run_root / name
    payload = {"schema_version": "set_screw_shaft_collar.v0", "family_id": "set_screw_shaft_collar",
               "parameters": parameters}
    with patch("cad_compilation.compiler._native_build") as old_build, patch("cadv2.executor._build") as new_build:
        adapted, legacy = _legacy(payload, case / "old")
        try:
            graph = build_graph(payload)
        except RuleRejection as error:
            new = {"stage": "schema", "errors": error.errors}
        else:
            new = {"stage": "accepted", "errors": [], "node_count": len(graph.nodes)}
    old = {"stage": adapted.stage, "errors": adapted.errors}
    old_count, new_count = old_build.call_count, new_build.call_count
    no_artifacts = not case.exists()
    passed = (legacy is None and old["stage"] == new["stage"] == "schema" and old["errors"] == new["errors"]
              and tuple(item["code"] for item in old["errors"]) == expected and no_artifacts
              and old_count == new_count == 0)
    return {
        "case": name, "input": payload, "expected_codes": expected, "passed": passed,
        "old": old, "new": new, "old_cad_calls": old_count, "new_cad_calls": new_count, "no_artifacts": no_artifacts,
    }


def _observation_values(case, track, medium):
    items = case["B"][track][medium]
    values = {item["requirement_id"]: item["observed"] for item in items}
    values["wall"] = (values["outer"] - values["bore"]) / 2
    return values


def _matches(expected, actual, unit_tolerance):
    if isinstance(expected, bool):
        return actual is expected
    return actual is not None and abs(actual - expected) <= unit_tolerance


def _delta_unit(key, expected):
    if key.endswith("_angle"):
        return "deg", ANGLE_TOLERANCE_DEG
    if key == "hole_count" or isinstance(expected, bool):
        return "1", 0
    return "mm", LENGTH_TOLERANCE_MM


def _deformation_case(first, second, expected_delta, expected_added, catalog):
    case = {"source_bore_mm": first, "target_bore_mm": second,
            "changed_payload_parameter": "bore_d", "tracks": {}}
    if not catalog[first].get("B") or not catalog[second].get("B"):
        return {**case, "passed": False, "status": "not_run", "reason": "Required catalog run missing"}
    for track in ("old", "new"):
        case["tracks"][track] = {}
        for medium in ("native", "readback"):
            initial = _observation_values(catalog[first], track, medium)
            final = _observation_values(catalog[second], track, medium)
            observations = []
            for key, expected in expected_delta.items():
                actual = final[key] - initial[key]
                unit, tolerance = _delta_unit(key, expected)
                observations.append({
                    "requirement_id": key, "kind": "delta", "initial": initial[key], "final": final[key],
                    "expected": expected, "observed": actual, "unit": unit, "tolerance": tolerance,
                    "passed": _matches(expected, actual, tolerance),
                })
            for key, expected in expected_added.items():
                actual = final.get(key)
                unit, tolerance = _delta_unit(key, expected)
                observations.append({
                    "requirement_id": key, "kind": "new", "expected": expected, "observed": actual,
                    "unit": unit, "tolerance": tolerance,
                    "passed": key not in initial and _matches(expected, actual, tolerance),
                })
            case["tracks"][track][medium] = observations
    case["passed"] = all(item["passed"] for track in case["tracks"].values()
                         for medium in track.values() for item in medium)
    return case


def _seeded_defect(run_root):
    row = next(row for row in CATALOG if row[0] == 24)
    source, payload = catalog_payload(row[0])
    facts = facts_for(row)
    graph = build_graph(payload, requirements=_requirements(facts))
    defect_graph = apply_patch(graph, "primary_angle", {("primary-angle", "angle"): Quantity(20, "deg")})
    bindings = _bindings(defect_graph)
    output = run_root / "shifted-primary-angle"
    shifted = execute(defect_graph, output_dir=output)
    shifted_step = cq.importers.importStep(str(shifted.step_path)).val()
    observations = _observe(
        {"native": shifted.shape, "readback": shifted_step},
        facts, validated_catalog(payload)["screw_len"], bindings,
    )
    changed_nodes = [before.id for before, after in zip(graph.nodes, defect_graph.nodes, strict=True) if before != after]
    failed_checks = {medium: [item for item in items if not item["passed"]] for medium, items in observations.items()}
    traced = all(
        len(failed) == 1
        and failed[0]["requirement_id"] == "primary_angle"
        and abs(failed[0]["observed"] - 20) <= ANGLE_TOLERANCE_DEG
        and failed[0]["node_ids"] == ["primary-angle"]
        for failed in failed_checks.values()
    )
    a_passed = shifted.repeatability["pass"] and shifted.roundtrip["pass"]
    corrected_graph = apply_patch(defect_graph, "primary_angle", {("primary-angle", "angle"): Quantity(0, "deg")})
    corrected = execute(corrected_graph, output_dir=output / "corrected")
    corrected_step = cq.importers.importStep(str(corrected.step_path)).val()
    corrected_observations = _observe(
        {"native": corrected.shape, "readback": corrected_step},
        facts, validated_catalog(payload)["screw_len"], bindings,
    )
    restored = corrected_graph == graph and all(
        item["passed"] for medium in corrected_observations.values() for item in medium
    )
    return {
        "case": "shifted-primary-angle", "fixture": str(source), "changed_nodes": changed_nodes,
        "patch": {"node_id": "primary-angle", "parameter": "angle", "value": 20, "unit": "deg"},
        "passed": a_passed and traced and changed_nodes == ["primary-angle"] and restored,
        "A": {"passed": a_passed, "native_repeat": shifted.repeatability, "roundtrip": shifted.roundtrip,
              "step": {"path_from_run_root": str(shifted.step_path.relative_to(run_root)), "sha256": shifted.step_sha256}},
        "B": {"failed_checks": failed_checks, "observations": observations},
        "repair_recheck": {"passed": restored, "all_original_facts": corrected_observations,
                           "step": {"path_from_run_root": str(corrected.step_path.relative_to(run_root)),
                                    "sha256": corrected.step_sha256}},
    }


def _retain(case, callback):
    try:
        return callback()
    except Exception as error:
        return {**case, "passed": False, "status": "failed", "error_type": type(error).__name__, "error": str(error)[:600]}


def run(output):
    output.mkdir(parents=True, exist_ok=False)
    catalog = {
        row[0]: _retain({"bore_mm": row[0]}, lambda: _catalog_case(row, output))
        for row in CATALOG
    }
    rejections = [
        _retain({"case": name}, lambda: _rejection_case(name, parameters, expected, output))
        for name, parameters, expected in REJECTIONS
    ]
    deform = [_retain({"source_bore_mm": first, "target_bore_mm": second},
                      lambda: _deformation_case(first, second, expected, added, catalog))
              for first, second, expected, added in DEFORMATIONS]
    defect = _retain({"case": "shifted-primary-angle"}, lambda: _seeded_defect(output))
    cross_topology = _retain({"case": "combined-offset-holes"}, lambda: run_combined_holes(output / "cross-topology"))
    suites = {"catalog": list(catalog.values()), "rejections": rejections, "deformations": deform, "defect": [defect],
              "cross_topology": [cross_topology]}
    summary = {suite: {"passed": sum(case["passed"] for case in items), "total": len(items)}
               for suite, items in suites.items()}
    summary["B"] = {
        "passed": sum(o["passed"] for case in catalog.values() for track in case.get("B", {}).values()
                      for medium in track.values() for o in medium),
        "total": 4 * sum(len(facts_for(row)) for row in CATALOG),
    }
    return {
        "baseline": "eaf077aa2347a74034b063f625780a457de19efe",
        "environment": {"python": platform.python_version(), "platform": platform.system(),
                        "machine": platform.machine(), "cadquery": version("cadquery"),
                        "cadquery_ocp": version("cadquery-ocp"), "numpy": version("numpy"),
                        "jsonschema": version("jsonschema")},
        "policy": POLICY_ID, "measurement_version": MEASUREMENT_VERSION,
        "summary": summary, "passed": all(item["passed"] == item["total"] for item in summary.values()),
        **suites,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="New directory for raw STEP and JSON evidence")
    args = parser.parse_args()
    start = time.monotonic()
    result = run(args.out)
    (args.out / "equivalence-results.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps(result["summary"], ensure_ascii=False))
    print(f"elapsed_seconds={time.monotonic() - start:.3f}")
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
