"""Run the frozen experiment-one dual-track matrix and summarize metrics."""

import argparse
import importlib.util
import json
import math
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import cadquery as cq
from OCP.BRepAdaptor import BRepAdaptor_Surface

from cadv2 import Requirement, execute, validate_graph
from cadv2.packs.clevis_fork_head import build_graph as build_clevis
from cadv2.packs.slotted_din_rail import build_graph as build_rail
from cadv2.packs.speaker_pole_mount_socket import build_graph as build_socket

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "experiments" / "exp1_legacy"))
from runner import LEGACY_CASES, LEGACY_CONFLICTS, run_legacy_case  # noqa: E402


BUILDERS = {
    "slotted_din_rail": build_rail,
    "clevis_fork_head": build_clevis,
    "speaker_pole_mount_socket": build_socket,
}


def _requirements(family, entries):
    return tuple(Requirement(item["id"], f"phase3.{family}.{item['check']}", item["expected"],
                             item["unit"], item["tolerance"], item["check"])
                   for item in entries)


def _measure(shape):
    box = shape.BoundingBox()
    return {"solids": len(shape.Solids()), "valid": shape.isValid(),
            "bbox": {"x": box.xlen, "y": box.ylen, "z": box.zlen},
            "zmin": box.zmin, "zmax": box.zmax,
            "volume_mm3": shape.Volume()}


def _surface_inventory(shape):
    cylinders, planes = [], []
    for face in shape.Faces():
        adaptor = BRepAdaptor_Surface(face.wrapped)
        bounds = face.BoundingBox()
        if face.geomType() == "CYLINDER":
            cylinder = adaptor.Cylinder()
            axis = cylinder.Axis().Direction()
            location = cylinder.Axis().Location()
            cylinders.append({"radius": cylinder.Radius(), "axis": (axis.X(), axis.Y(), axis.Z()),
                              "location": (location.X(), location.Y(), location.Z()),
                              "bbox": (bounds.xlen, bounds.ylen, bounds.zlen)})
        elif face.geomType() == "PLANE":
            plane = adaptor.Plane()
            normal, location = plane.Axis().Direction(), plane.Location()
            planes.append({"normal": (normal.X(), normal.Y(), normal.Z()),
                           "location": (location.X(), location.Y(), location.Z())})
    return cylinders, planes


def _requirement_measurements(family, payload, shape):
    measured = _measure(shape)
    cylinders, planes = _surface_inventory(shape)
    box = measured["bbox"]
    if family == "slotted_din_rail":
        radius = float(payload["slot_width"]) / 2
        slots = [face for face in cylinders if abs(face["radius"] - radius) <= 0.001
                 and abs(abs(face["axis"][2]) - 1) <= 0.001]
        axes = sorted({round(face["location"][0], 4) for face in slots})
        end_gap = min((right - left for left, right in zip(axes, axes[1:])), default=None)
        remaining, centers = list(axes), []
        while len(remaining) >= 2 and end_gap is not None:
            left = remaining.pop(0)
            partner = next((index for index, right in enumerate(remaining)
                            if abs(right - left - end_gap) <= 0.01), None)
            if partner is None:
                break
            centers.append((left + remaining.pop(partner)) / 2)
        centers.sort()
        values = {"rail.length": box["x"], "rail.width": box["y"], "rail.height": box["z"],
                  "rail.thickness": max((face["bbox"][2] for face in slots), default=None),
                  "rail.slot_width": 2 * slots[0]["radius"] if slots else None,
                  "rail.slot_length": end_gap + 2 * radius if end_gap is not None else None,
                  "rail.slot_count": len(centers),
                  "rail.slot_pitch": min((right - left for left, right in zip(centers, centers[1:])), default=None)}
    elif family == "clevis_fork_head":
        pin_holes = [face for face in cylinders if abs(face["radius"] - payload["d1"] / 2) <= 0.001
                     and abs(abs(face["axis"][1]) - 1) <= 0.001]
        side_planes = [abs(face["location"][1]) for face in planes
                       if abs(abs(face["normal"][1]) - 1) <= 0.001]
        half_width = max(side_planes, default=0)
        inner_faces = [position for position in side_planes if position < half_width - 0.001]
        values = {"clevis.pin_hole_diameter": 2 * pin_holes[0]["radius"] if pin_holes else None,
                  "clevis.pin_hole_axis_height": pin_holes[0]["location"][2] if pin_holes else None,
                  "clevis.fork_gap": 2 * min(inner_faces) if inner_faces else None, "clevis.head_width": box["x"],
                  "clevis.total_length": box["z"]}
    else:
        hole_d = float(payload["hole_d"])
        holes = [face for face in cylinders if abs(face["radius"] - hole_d / 2) <= 0.001
                 and abs(abs(face["axis"][2]) - 1) <= 0.001]
        hole_centers = sorted({(round(face["location"][0], 4), round(face["location"][1], 4))
                               for face in holes})
        bottom = any(abs(face["location"][2] - measured["zmin"]) <= 0.001
                     and abs(abs(face["normal"][2]) - 1) <= 0.001 for face in planes)
        flange_levels = sorted({round(face["location"][2], 4) for face in planes
                                if abs(abs(face["normal"][2]) - 1) <= 0.001
                                and -1 <= face["location"][2] <= 4})
        lower = min((z for z in flange_levels if abs(z) <= 0.01), default=None)
        upper = min((z for z in flange_levels if z > 0.01), default=None)
        bottom = bottom and measured["solids"] == 1
        values = {"socket.cup_depth": lower - measured["zmin"] if lower is not None else None,
                  "socket.flange_od": box["x"],
                  "socket.flange_thickness": upper - lower if lower is not None and upper is not None else None,
                  "socket.mount_hole_diameter": 2 * holes[0]["radius"] if holes else None,
                  "socket.mount_hole_count": len(holes),
                  "socket.mount_hole_bcd": 2 * max((math.hypot(x, y) for x, y in hole_centers), default=0)
                  if len(hole_centers) == 4 else None,
                  "socket.closed_bottom": bottom}
    return values


def _check_requirements(family, requirements, payload, shape):
    measured = _requirement_measurements(family, payload, shape)
    checks = {}
    for item in requirements:
        value = measured.get(item.id)
        passed = isinstance(value, bool) and value == item.expected or (
            isinstance(value, (int, float)) and abs(float(value) - float(item.expected)) <= float(item.tolerance))
        checks[item.id] = {"measured": value, "expected": item.expected, "passed": passed}
    return {"passed": len(checks) == len(requirements) and all(item["passed"] for item in checks.values()),
            "checks": checks}


def _oracle_shape(family, payload):
    source = ROOT / "work/benchcad-source/benchcad-2-035f467-raw/designs" / family / "part.py"
    module_dir = str(source.parent)
    sys.path.insert(0, module_dir)
    try:
        spec = importlib.util.spec_from_file_location(f"phase3_oracle_{family}", source)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    finally:
        sys.path.remove(module_dir)
    values = {key: value for key, value in payload.items() if key != "model_index"}
    result = module.build(**values)
    return result.val() if hasattr(result, "val") else result


def _oracle_comparison(shape, oracle):
    actual, reference = _measure(shape), _measure(oracle)
    deltas = {axis: actual["bbox"][axis] - reference["bbox"][axis] for axis in ("x", "y", "z")}
    volume_error = abs(actual["volume_mm3"] - reference["volume_mm3"]) / reference["volume_mm3"]
    return {"passed": all(abs(value) <= 0.05 for value in deltas.values()) and volume_error <= 0.01,
            "bbox_delta_mm": deltas, "relative_volume_error": volume_error,
            "actual_face_count": len(shape.Faces()), "oracle_face_count": len(oracle.Faces()),
            "actual_volume_mm3": actual["volume_mm3"], "oracle_volume_mm3": reference["volume_mm3"]}


def _new_case(family, payload, requirements, output, *, check_requirements=True):
    graph = BUILDERS[family](payload, requirements=requirements)
    result = execute(graph, output_dir=output)
    readback = cq.importers.importStep(str(result.step_path)).val()
    native = _measure(result.shape)
    returned = _measure(readback)
    coverage = _check_requirements(family, requirements, payload, readback)
    oracle = _oracle_comparison(readback, _oracle_shape(family, payload))
    phase2_ids = {"profile.polygon.v1", "profile.circle.v1", "solid.extrude.v1",
                  "solid.revolve.v1", "shape.transform.v1", "boolean.cut.v1"}
    phase3_ids = {"boolean.union.v1", "boolean.intersect.v1", "profile.arc_polygon.v1"}
    operations = [node.operation for node in graph.nodes]
    graph_metrics = {
        "total_operation_nodes": len(operations),
        "phase2_existing_reuse_rate": sum(item in phase2_ids for item in operations) / len(operations),
        "cross_family_shared_reuse_rate": sum(item in phase2_ids | phase3_ids for item in operations) / len(operations),
        "operation_counts": {item: operations.count(item) for item in sorted(set(operations))},
        "binding_validation": len(validate_graph(graph).by_requirement) == len(requirements),
    }
    return {"passed": native["valid"] and returned["valid"] and native["solids"] == returned["solids"] == 1
            and result.roundtrip["pass"] and (coverage["passed"] or not check_requirements) and oracle["passed"], "native": native, "readback": returned,
            "coverage": coverage, "oracle": oracle,
            "feature_measurements": _requirement_measurements(family, payload, readback),
            "nodes": len(graph.nodes), "step": str(result.step_path), "graph_metrics": graph_metrics}


def _new_terminal(family, payload, requirements, output, *, check_requirements=True):
    try:
        result = _new_case(family, payload, requirements, output, check_requirements=check_requirements)
    except Exception as exc:
        return {"passed": False, "status": "failed", "error": str(exc)}
    return {"passed": result["passed"], "status": "pass" if result["passed"] else "failed", **result}


def _deformation_report(family, base_values, changed_values, tolerance=0.001):
    changed = {"slotted_din_rail": ("rail.length", "rail.slot_count"),
               "clevis_fork_head": ("clevis.pin_hole_axis_height", "clevis.total_length"),
               "speaker_pole_mount_socket": ("socket.cup_depth",)}
    holds = {"slotted_din_rail": ("rail.width", "rail.height", "rail.thickness", "rail.slot_width", "rail.slot_length", "rail.slot_pitch"),
             "clevis_fork_head": ("clevis.pin_hole_diameter", "clevis.fork_gap"),
             "speaker_pole_mount_socket": ("socket.flange_od", "socket.flange_thickness", "socket.mount_hole_diameter", "socket.mount_hole_count", "socket.mount_hole_bcd")}
    target_results = {key: abs(float(changed_values[key]) - float(base_values[key])) > tolerance
                      for key in changed[family]}
    invariant_results = {key: abs(float(changed_values[key]) - float(base_values[key])) <= tolerance
                         for key in holds[family]}
    return {"passed": all(target_results.values()) and all(invariant_results.values()),
            "changed_targets": target_results, "held_invariants": invariant_results}


def _read_source(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _loc_summary():
    from loc_accounting import build_report
    return build_report()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--requirements", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    requirements_doc = _read_source(ROOT / args.requirements)
    output = ROOT / args.out
    output.mkdir(parents=True, exist_ok=False)
    results = []
    for family in ("slotted_din_rail", "clevis_fork_head", "speaker_pole_mount_socket"):
        entries = next(item["requirements"] for item in requirements_doc["families"] if item["directory"] == family)
        reqs = _requirements(family, entries)
        legal = LEGACY_CASES[family]
        with TemporaryDirectory(prefix=f"phase3-{family}-legacy-") as legacy_dir:
            legacy = run_legacy_case(family, legal, Path(legacy_dir))
            if legacy["passed"]:
                legacy_shape = cq.importers.importStep(legacy["step"]).val()
                legacy["coverage"] = _check_requirements(family, reqs, legal, legacy_shape)
                legacy["oracle"] = _oracle_comparison(legacy_shape, _oracle_shape(family, legal))
                legacy["feature_measurements"] = _requirement_measurements(family, legal, legacy_shape)
                legacy["passed"] = legacy["passed"] and legacy["coverage"]["passed"] and legacy["oracle"]["passed"]
        with TemporaryDirectory(prefix=f"phase3-{family}-new-") as new_dir:
            new = _new_case(family, legal, reqs, Path(new_dir))
        legacy_conflict = run_legacy_case(family, LEGACY_CONFLICTS[family], output / f"{family}-legacy-conflict")
        try:
            BUILDERS[family](LEGACY_CONFLICTS[family], requirements=reqs)
        except Exception as exc:
            new_conflict = {"passed": True, "status": "rejected_as_expected", "error": str(exc)}
        else:
            new_conflict = {"passed": False, "status": "accepted_unexpectedly"}
        deformation = dict(legal)
        if family == "slotted_din_rail":
            deformation.update(model_index=0, rail_length=50, slot_count=2)
        elif family == "clevis_fork_head":
            deformation.update(is_long=1, l1=24, l2=36, l3=43)
        else:
            deformation.update(depth=95)
        with TemporaryDirectory(prefix=f"phase3-{family}-deformation-") as deformation_dir:
            deformation_result = run_legacy_case(family, deformation, Path(deformation_dir))
            if deformation_result["passed"]:
                shape = cq.importers.importStep(deformation_result["step"]).val()
                deformation_result["coverage"] = _check_requirements(family, reqs, deformation, shape)
                deformation_result["oracle"] = _oracle_comparison(shape, _oracle_shape(family, deformation))
                deformation_result["feature_measurements"] = _requirement_measurements(family, deformation, shape)
                deformation_result["passed"] = deformation_result["passed"] and deformation_result["oracle"]["passed"]
        with TemporaryDirectory(prefix=f"phase3-{family}-new-deformation-") as deformation_dir:
            new_deformation = _new_terminal(family, deformation, reqs, Path(deformation_dir), check_requirements=False)
        deformation_result["parameter_deformation"] = _deformation_report(
            family, legacy.get("feature_measurements", {}),
            deformation_result.get("feature_measurements", {}))
        new_deformation["parameter_deformation"] = _deformation_report(
            family, new.get("feature_measurements", {}),
            new_deformation.get("feature_measurements", {}))
        results.append({"family": family, "slots": ["legacy", "cadv2"],
                        "legacy": legacy, "cadv2": new,
                        "legacy_operation_reuse": {"phase2_existing": "not_applicable_legacy_vertical",
                                                   "cross_family_shared": "not_applicable_legacy_vertical"},
                        "conflict": {"legacy": legacy_conflict, "cadv2": new_conflict},
                        "deformation": {"legacy": deformation_result, "cadv2": new_deformation},
                        "requirement_count": len(reqs),
                        "measured_requirement_count": len(legacy.get("coverage", {}).get("checks", {})),
                        "requirement_coverage": {
                            "legacy": len(legacy.get("coverage", {}).get("checks", {})) / len(reqs),
                            "cadv2": len(new.get("coverage", {}).get("checks", {})) / len(reqs),
                            "scope": "all_frozen_ids_brep_step",
                        },
                        "coverage": {"legacy": legacy.get("coverage"), "cadv2": new.get("coverage")}})
    summary = {"version": "phase3.exp1.v1", "baseline": requirements_doc["baseline"],
               "planned_slots": requirements_doc["denominator"]["logical_slots"],
               "results": results, "loc": _loc_summary(),
               "shared_core_accounting": {"primitives": _loc_summary()["primitive_accounting"]},
               "hours": {"round1": "untracked_in_round1", "repair_round": "not_instrumented",
                         "shared_core": "not_recorded", "legacy_adaptation": "not_recorded",
                         "cadv2_adaptation": "not_recorded"}}
    (output / "exp1-results.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    terminal_pass = all(
        item["legacy"]["passed"] and item["cadv2"]["passed"]
        and item["conflict"]["legacy"]["passed"] and item["conflict"]["cadv2"]["passed"]
        and item["deformation"]["legacy"]["passed"] and item["deformation"]["cadv2"]["passed"]
        and item["deformation"]["legacy"]["parameter_deformation"]["passed"]
        and item["deformation"]["cadv2"]["parameter_deformation"]["passed"]
        and item["legacy"]["coverage"]["passed"] and item["cadv2"]["coverage"]["passed"]
        and item["legacy"]["oracle"]["passed"] and item["cadv2"]["oracle"]["passed"]
        and item["cadv2"]["graph_metrics"]["binding_validation"]
        for item in results
    )
    print(json.dumps({"planned_slots": 6, "families": 3, "passed": terminal_pass}, indent=2))
    return 0 if terminal_pass else 1


if __name__ == "__main__":
    raise SystemExit(main())
