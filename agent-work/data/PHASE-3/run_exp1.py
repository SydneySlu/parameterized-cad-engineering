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
                           "location": (location.X(), location.Y(), location.Z()),
                           "area": face.Area()})
    return cylinders, planes


def _probe_volume(shape, *, origin, direction, length, radius=0.35):
    tool = cq.Solid.makeCylinder(radius, length, cq.Vector(*origin), cq.Vector(*direction))
    probe = cq.Workplane(obj=tool)
    return cq.Workplane(obj=shape).intersect(probe).val().Volume()


def _material_intervals(shape, zmin, zmax, step=0.25):
    intervals = []
    start = None
    cursor = zmin
    while cursor < zmax:
        length = min(step, zmax - cursor)
        volume = _probe_volume(shape, origin=(0, 0, cursor), direction=(0, 0, 1), length=length)
        occupied = volume > 1e-7
        if occupied and start is None:
            start = cursor
        if not occupied and start is not None:
            intervals.append((start, cursor))
            start = None
        cursor += length
    if start is not None:
        intervals.append((start, zmax))
    return intervals


def _feature_checks(family, payload, shape):
    measured = _measure(shape)
    cylinders, planes = _surface_inventory(shape)
    result = {}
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
        probes = [_probe_volume(shape, origin=(center, 0, measured["zmin"] - 1),
                                direction=(0, 0, 1), length=measured["bbox"]["z"] + 2)
                  for center in centers]
        result["through_slots"] = bool(centers) and all(volume <= 1e-7 for volume in probes)
        result["slot_probe_volumes"] = probes
    elif family == "clevis_fork_head":
        pin_height = float(payload["l2"])
        width = float(payload["a"])
        blocked_probe = _probe_volume(shape, origin=(0, -width / 2 - 2, pin_height),
                                      direction=(0, 1, 0), length=width + 4, radius=0.35)
        result["pin_hole_through"] = blocked_probe <= 1e-7
        result["pin_probe_volume"] = blocked_probe
    else:
        hole_d = float(payload["hole_d"])
        holes = [face for face in cylinders if abs(face["radius"] - hole_d / 2) <= 0.001
                 and abs(abs(face["axis"][2]) - 1) <= 0.001]
        centers = sorted({(round(face["location"][0], 4), round(face["location"][1], 4))
                          for face in holes})
        radii = [math.hypot(x, y) for x, y in centers]
        flange_planes = [face for face in planes if abs(abs(face["normal"][2]) - 1) <= 0.001]
        opening_z = max((face["location"][2] for face in flange_planes), default=None)
        negative_planes = [face for face in flange_planes if face["location"][2] < -0.01]
        inner_bottom = max((face["location"][2] for face in negative_planes), default=None)
        bottom_wall = inner_bottom - measured["zmin"] if inner_bottom is not None else None
        cavity_depth = (opening_z - inner_bottom) if opening_z is not None and inner_bottom is not None else None
        bottom_probe = _probe_volume(shape, origin=(0, 0, measured["zmin"] - 0.1),
                                     direction=(0, 0, 1), length=2.0, radius=0.35)
        same_circle = len(centers) == 4 and max(radii) - min(radii) <= 0.01 if radii else False
        result.update({
            "cup_inner_bottom_z": inner_bottom,
            "cup_opening_z": opening_z,
            "cup_depth_from_opening": cavity_depth,
            "bottom_wall_thickness": bottom_wall,
            "closed_bottom_continuous": bottom_probe > 1e-7 and (bottom_wall or 0) >= 0.5,
            "bottom_probe_volume": bottom_probe,
            "mount_holes_same_circle": same_circle,
            "mount_hole_radii": radii,
        })
        result["cup_depth_matches_spec"] = cavity_depth is not None and abs(cavity_depth - float(payload["depth"])) <= 0.001
        result["bottom_wall_matches_spec"] = bottom_wall is not None and abs(bottom_wall - float(payload["flange_t"])) <= 0.001
    result["passed"] = all(value for key, value in result.items()
                            if key.endswith("through") or key.endswith("slots")
                            or key.endswith("continuous") or key.endswith("circle")
                            or key.endswith("matches_spec"))
    return result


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
        values = {"socket.cup_depth": None,
                  "socket.flange_od": box["x"],
                  "socket.flange_thickness": upper - lower if lower is not None and upper is not None else None,
                  "socket.mount_hole_diameter": 2 * holes[0]["radius"] if holes else None,
                  "socket.mount_hole_count": len(holes),
                  "socket.mount_hole_bcd": 2 * sum(math.hypot(x, y) for x, y in hole_centers) / len(hole_centers)
                  if len(hole_centers) == 4 and max(math.hypot(x, y) for x, y in hole_centers) -
                  min(math.hypot(x, y) for x, y in hole_centers) <= 0.01 else None,
                  "socket.closed_bottom": bottom}
        features = _feature_checks(family, payload, shape)
        values["socket.cup_depth"] = features["cup_depth_from_opening"]
        values["socket.closed_bottom"] = features["closed_bottom_continuous"]
    if family != "speaker_pole_mount_socket":
        features = _feature_checks(family, payload, shape)
    return values, features


def _check_requirements(family, requirements, payload, shape):
    measured, features = _requirement_measurements(family, payload, shape)
    checks = {}
    for item in requirements:
        value = measured.get(item.id)
        passed = isinstance(value, bool) and value == item.expected or (
            isinstance(value, (int, float)) and abs(float(value) - float(item.expected)) <= float(item.tolerance))
        checks[item.id] = {"measured": value, "expected": item.expected, "passed": passed}
    passed_count = sum(item["passed"] for item in checks.values())
    return {"passed": len(checks) == len(requirements) and passed_count == len(requirements),
            "passed_count": passed_count, "measured_count": sum(item["measured"] is not None for item in checks.values()),
            "total_count": len(requirements), "coverage": passed_count / len(requirements) if requirements else 0.0,
            "checks": checks, "features": features}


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
    passed = (native["valid"] and returned["valid"] and native["solids"] == returned["solids"] == 1
              and result.roundtrip["pass"] and (coverage["passed"] or not check_requirements)
              and coverage["features"]["passed"] and oracle["passed"])
    return {"passed": passed, "status": "pass" if passed else "fail", "native": native, "readback": returned,
            "coverage": coverage, "oracle": oracle,
            "feature_measurements": _requirement_measurements(family, payload, readback)[0],
            "feature_checks": _requirement_measurements(family, payload, readback)[1],
            "nodes": len(graph.nodes), "step": str(result.step_path), "graph_metrics": graph_metrics}


def _new_terminal(family, payload, requirements, output, *, check_requirements=True):
    try:
        result = _new_case(family, payload, requirements, output, check_requirements=check_requirements)
    except Exception as exc:
        return {"passed": False, "status": "fail", "error": str(exc)}
    return result


def _failure_slot(family, track, stage, exc, *, requirement_count=0):
    return {"family": family, "track": track, "status": "fail", "passed": False,
            "failure": {"stage": stage, "type": type(exc).__name__, "message": str(exc)},
            "coverage": {"passed_count": 0, "measured_count": 0, "total_count": requirement_count,
                         "coverage": 0.0, "passed": False, "checks": {}}}


def _normalize_terminal(item, family, track):
    passed = bool(item.get("passed"))
    item["family"] = family
    item["track"] = track
    item["passed"] = passed
    item["status"] = "pass" if passed else "fail"
    return item


def _deformation_report(family, base_values, changed_values, tolerance=0.001):
    changed = {"slotted_din_rail": {"rail.length": 50.0, "rail.slot_count": 2},
               "clevis_fork_head": {"clevis.pin_hole_axis_height": 12.0, "clevis.total_length": 12.1347034251},
               "speaker_pole_mount_socket": {"socket.cup_depth": 19.0}}
    holds = {"slotted_din_rail": ("rail.width", "rail.height", "rail.thickness", "rail.slot_width", "rail.slot_length", "rail.slot_pitch"),
             "clevis_fork_head": ("clevis.pin_hole_diameter", "clevis.fork_gap"),
             "speaker_pole_mount_socket": ("socket.flange_od", "socket.flange_thickness", "socket.mount_hole_diameter", "socket.mount_hole_count", "socket.mount_hole_bcd")}
    target_deltas = {key: (float(changed_values[key]) - float(base_values[key]))
                     if key in base_values and key in changed_values else None for key in changed[family]}
    target_results = {key: delta is not None and abs(abs(delta) - expected_delta) <= max(tolerance, expected_delta * 0.01)
                      for (key, expected_delta), delta in zip(changed[family].items(), target_deltas.values())}
    invariant_results = {key: key in base_values and key in changed_values and
                         abs(float(changed_values[key]) - float(base_values[key])) <= tolerance
                         for key in holds[family]}
    return {"passed": all(target_results.values()) and all(invariant_results.values()),
            "target_deltas": target_deltas, "expected_target_deltas": changed[family],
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
    parser.add_argument("--inject-failure", choices=("slotted_din_rail:legacy", "slotted_din_rail:cadv2"))
    args = parser.parse_args()
    requirements_doc = _read_source(ROOT / args.requirements)
    output = ROOT / args.out
    output.mkdir(parents=True, exist_ok=False)
    results = []
    for family in ("slotted_din_rail", "clevis_fork_head", "speaker_pole_mount_socket"):
        entries = next(item["requirements"] for item in requirements_doc["families"] if item["directory"] == family)
        reqs = _requirements(family, entries)
        legal = LEGACY_CASES[family]
        try:
            if args.inject_failure == f"{family}:legacy":
                raise RuntimeError("injected legal legacy construction failure")
            with TemporaryDirectory(prefix=f"phase3-{family}-legacy-") as legacy_dir:
                legacy = run_legacy_case(family, legal, Path(legacy_dir))
                if legacy["status"] == "pass":
                    legacy_shape = cq.importers.importStep(legacy["step"]).val()
                    legacy["coverage"] = _check_requirements(family, reqs, legal, legacy_shape)
                    legacy["oracle"] = _oracle_comparison(legacy_shape, _oracle_shape(family, legal))
                    legacy["feature_measurements"], legacy["feature_checks"] = _requirement_measurements(family, legal, legacy_shape)
                    legacy["passed"] = legacy["coverage"]["passed"] and legacy["oracle"]["passed"] and legacy["feature_checks"]["passed"]
                legacy = _normalize_terminal(legacy, family, "legacy")
        except Exception as exc:
            legacy = _failure_slot(family, "legacy", "legal", exc, requirement_count=len(reqs))
        try:
            if args.inject_failure == f"{family}:cadv2":
                raise RuntimeError("injected legal cadv2 construction failure")
            with TemporaryDirectory(prefix=f"phase3-{family}-new-") as new_dir:
                new = _new_case(family, legal, reqs, Path(new_dir))
                new = _normalize_terminal(new, family, "cadv2")
        except Exception as exc:
            new = _failure_slot(family, "cadv2", "legal", exc, requirement_count=len(reqs))
        legacy_conflict = run_legacy_case(family, LEGACY_CONFLICTS[family], output / f"{family}-legacy-conflict")
        expected_codes = {"slotted_din_rail": "SLOT_WIDTH_EXCEEDS_WEB",
                          "clevis_fork_head": "CATALOG_MISMATCH",
                          "speaker_pole_mount_socket": "CATALOG_MISMATCH"}
        legacy_conflict["passed"] = (
            legacy_conflict.get("status") == "rejected"
            and legacy_conflict.get("error_code") == expected_codes[family]
            and legacy_conflict.get("build_attempted") is False
            and legacy_conflict.get("step_written") is False
        )
        try:
            BUILDERS[family](LEGACY_CONFLICTS[family], requirements=reqs)
        except Exception as exc:
            error_code = getattr(exc, "errors", [{}])[0].get("code", "RULE_REJECTED")
            new_conflict = {"passed": error_code == expected_codes[family], "status": "rejected",
                            "build_attempted": False, "step_written": False,
                            "error": str(exc), "error_code": error_code}
        else:
            new_conflict = {"passed": False, "status": "fail", "build_attempted": True,
                            "step_written": False, "error_code": "ACCEPTED_UNEXPECTEDLY"}
        deformation = dict(legal)
        if family == "slotted_din_rail":
            deformation.update(model_index=0, rail_length=50, slot_count=2)
        elif family == "clevis_fork_head":
            deformation.update(is_long=1, l1=24, l2=36, l3=43)
        else:
            deformation.update(depth=95)
        try:
            with TemporaryDirectory(prefix=f"phase3-{family}-deformation-") as deformation_dir:
                deformation_result = run_legacy_case(family, deformation, Path(deformation_dir))
                if deformation_result["status"] == "pass":
                    shape = cq.importers.importStep(deformation_result["step"]).val()
                    deformation_result["coverage"] = _check_requirements(family, reqs, deformation, shape)
                    deformation_result["oracle"] = _oracle_comparison(shape, _oracle_shape(family, deformation))
                    deformation_result["feature_measurements"], deformation_result["feature_checks"] = _requirement_measurements(family, deformation, shape)
                    deformation_result["passed"] = deformation_result["oracle"]["passed"] and deformation_result["feature_checks"]["passed"]
                deformation_result = _normalize_terminal(deformation_result, family, "legacy-deformation")
        except Exception as exc:
            deformation_result = _failure_slot(family, "legacy-deformation", "deformation", exc, requirement_count=len(reqs))
        try:
            with TemporaryDirectory(prefix=f"phase3-{family}-new-deformation-") as deformation_dir:
                new_deformation = _new_terminal(family, deformation, reqs, Path(deformation_dir), check_requirements=False)
                new_deformation = _normalize_terminal(new_deformation, family, "cadv2-deformation")
        except Exception as exc:
            new_deformation = _failure_slot(family, "cadv2-deformation", "deformation", exc, requirement_count=len(reqs))
        deformation_result["parameter_deformation"] = _deformation_report(
            family, legacy.get("feature_measurements", {}),
            deformation_result.get("feature_measurements", {}))
        if new_deformation.get("status") == "pass":
            new_deformation["parameter_deformation"] = _deformation_report(
                family, new.get("feature_measurements", {}),
                new_deformation.get("feature_measurements", {}))
        else:
            new_deformation["parameter_deformation"] = {"passed": False, "error": "deformation build did not produce measurements"}
        results.append({"family": family, "slots": ["legacy", "cadv2"],
                        "legacy": legacy, "cadv2": new,
                        "legacy_operation_reuse": {"phase2_existing": "not_applicable_legacy_vertical",
                                                   "cross_family_shared": "not_applicable_legacy_vertical"},
                        "conflict": {"legacy": legacy_conflict, "cadv2": new_conflict},
                        "deformation": {"legacy": deformation_result, "cadv2": new_deformation},
                        "requirement_count": len(reqs),
                        "measured_requirement_count": len(legacy.get("coverage", {}).get("checks", {})),
                        "requirement_coverage": {
                            "legacy": legacy.get("coverage", {}).get("coverage", 0.0),
                            "cadv2": new.get("coverage", {}).get("coverage", 0.0),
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
        item[track].get("status") == "pass" and item[track].get("passed") is True
        and item[track].get("coverage", {}).get("passed") is True
        and item[track].get("oracle", {}).get("passed") is True
        and item[track].get("feature_checks", item[track].get("coverage", {}).get("features", {})).get("passed") is True
        for item in results for track in ("legacy", "cadv2")
    ) and all(
        all(item["conflict"][track].get("passed") is True for track in ("legacy", "cadv2"))
        and all(item["deformation"][track].get("status") == "pass"
                and item["deformation"][track].get("passed") is True
                and item["deformation"][track].get("parameter_deformation", {}).get("passed") is True
                for track in ("legacy", "cadv2"))
        and item["cadv2"].get("graph_metrics", {}).get("binding_validation") is True
        for item in results
    )
    print(json.dumps({"planned_slots": 6, "families": 3, "passed": terminal_pass}, indent=2))
    return 0 if terminal_pass else 1


if __name__ == "__main__":
    raise SystemExit(main())
