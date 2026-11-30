"""Run the frozen experiment-one dual-track matrix and summarize metrics."""

import argparse
from collections import Counter
from dataclasses import replace
import importlib.util
import json
import math
from pathlib import Path
import sys

import cadquery as cq
from OCP.BRepAdaptor import BRepAdaptor_Surface

from cadv2 import Requirement, execute, validate_graph
from cadv2.packs.clevis_fork_head import RuleRejection as ClevisRejection, build_graph as build_clevis
from cadv2.packs.slotted_din_rail import RuleRejection as RailRejection, build_graph as build_rail
from cadv2.packs.speaker_pole_mount_socket import RuleRejection as SocketRejection, build_graph as build_socket
from cadv2.registry import OPERATIONS, PHASE3_OPERATIONS

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from experiments.exp1_legacy.runner import run_legacy_case  # noqa: E402


BUILDERS = {
    "slotted_din_rail": build_rail,
    "clevis_fork_head": build_clevis,
    "speaker_pole_mount_socket": build_socket,
}
FROZEN_REQUIREMENTS = Path(__file__).with_name("requirements-v1.json")


def _unique_json_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def _finite_number(value):
    try:
        return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)
    except OverflowError:
        return False


def _check_ids(label, supplied, frozen):
    counts = Counter(supplied)
    expected = set(frozen)
    missing = sorted(expected - counts.keys())
    unknown = sorted(counts.keys() - expected, key=repr)
    duplicate = sorted(key for key, count in counts.items() if count > 1)
    if missing or unknown or duplicate:
        raise ValueError(f"{label}: missing={missing}, unknown={unknown}, duplicate={duplicate}")


def _validate_denominator(document, frozen):
    denominator = document["denominator"]
    expected = frozen["denominator"]
    if (denominator["tracks"] != expected["tracks"]
            or type(denominator["logical_slots"]) is not int
            or denominator["logical_slots"] != expected["logical_slots"]):
        raise ValueError("Experiment one requires the frozen tracks and six track slots.")
    _check_ids("denominator.families", denominator["families"], expected["families"])
    frozen_families = {item["directory"]: item for item in frozen["families"]}
    definitions = document["families"]
    _check_ids("family directories", [item["directory"] for item in definitions], frozen_families)
    for definition in definitions:
        family = definition["directory"]
        canonical = frozen_families[family]
        if definition["family_id"] != canonical["family_id"]:
            raise ValueError(f"{family}: family_id must be {canonical['family_id']}")
        frozen_ids = {entry["id"] for entry in canonical["requirements"]}
        _check_ids(f"{family} requirement IDs",
                   [entry["id"] for entry in definition["requirements"]], frozen_ids)
        tolerances = {entry["id"]: entry["tolerance"] for entry in definition["requirements"]}
        for requirement_id, tolerance in tolerances.items():
            if not _finite_number(tolerance) or tolerance < 0:
                raise ValueError(f"{family} {requirement_id}: tolerance must be a nonnegative finite number")
        deformation = definition["deformation"]
        for group in ("expect_change", "expect_hold"):
            values = deformation[group]
            if not isinstance(values, dict):
                raise ValueError(f"{family}: deformation {group} must be an object")
            _check_ids(f"{family} deformation {group} IDs", values.keys(), canonical["deformation"][group])
        for requirement_id, delta in deformation["expect_change"].items():
            if not _finite_number(delta) or delta == 0:
                raise ValueError(f"{family} {requirement_id}: expected_delta must be a nonzero finite number")
            if abs(delta) <= tolerances[requirement_id]:
                raise ValueError(f"{family} {requirement_id}: absolute expected_delta must exceed tolerance")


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


def _socket_bottom_volume(shape, oracle, payload, outer_z, thickness):
    """Measure the complete inner bottom-wall cross-section against a solid disk."""
    if thickness is None or thickness <= 0:
        return None, None
    inner_radius = float(payload["bore_d"]) / 2 + 1
    reference = cq.Solid.makeCylinder(
        inner_radius, thickness, cq.Vector(0, 0, outer_z), cq.Vector(0, 0, 1))
    # The Oracle retains the external fillet within this full bore footprint.
    expected = oracle.intersect(reference)
    return expected.Volume(), expected.cut(shape).Volume()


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
        oracle = _oracle_shape(family, payload)
        thickness = float(payload["flange_t"])
        reference_volume, missing_volume = _socket_bottom_volume(
            shape, oracle, payload, oracle.BoundingBox().zmin, thickness)
        wall_matches = bottom_wall is not None and abs(bottom_wall - thickness) <= 0.001
        same_circle = len(centers) == 4 and max(radii) - min(radii) <= 0.01 if radii else False
        result.update({
            "cup_inner_bottom_z": inner_bottom,
            "cup_opening_z": opening_z,
            "cup_depth_from_opening": cavity_depth,
            "bottom_wall_thickness": bottom_wall,
            "closed_bottom_continuous": wall_matches and missing_volume is not None and missing_volume <= 1e-5,
            "bottom_reference_volume_mm3": reference_volume,
            "bottom_missing_volume_mm3": missing_volume,
            "mount_holes_same_circle": same_circle,
            "mount_hole_radii": radii,
        })
        result["cup_depth_matches_spec"] = cavity_depth is not None and abs(cavity_depth - float(payload["depth"])) <= 0.001
        result["bottom_wall_matches_spec"] = wall_matches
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
        actual_through = [center for center in hole_centers if
                          _probe_volume(shape, origin=(center[0], center[1], measured["zmin"] - 1),
                                        direction=(0, 0, 1), length=measured["bbox"]["z"] + 2,
                                        radius=max(0.1, hole_d / 2 - 0.2)) <= 1e-7]
        values = {"socket.cup_depth": None,
                  "socket.flange_od": box["x"],
                  "socket.flange_thickness": upper - lower if lower is not None and upper is not None else None,
                  "socket.mount_hole_diameter": 2 * holes[0]["radius"] if holes else None,
                  "socket.mount_hole_count": len(actual_through),
                  "socket.mount_hole_bcd": 2 * sum(math.hypot(x, y) for x, y in hole_centers) / len(hole_centers)
                  if len(actual_through) == 4 and max(math.hypot(x, y) for x, y in actual_through) -
                  min(math.hypot(x, y) for x, y in actual_through) <= 0.01 else None,
                  "socket.closed_bottom": bottom}
        features = _feature_checks(family, payload, shape)
        values["socket.cup_depth"] = features["cup_depth_from_opening"]
        values["socket.closed_bottom"] = features["closed_bottom_continuous"]
    if family != "speaker_pole_mount_socket":
        features = _feature_checks(family, payload, shape)
    return values, features


def _check_requirements(family, requirements, payload, shape):
    measured, features = _requirement_measurements(family, payload, shape)
    feature_requirements = {}
    if family == "slotted_din_rail":
        feature_requirements = {key: "through_slots" for key in measured if key.startswith("rail.slot_")}
    elif family == "clevis_fork_head":
        feature_requirements = {key: "pin_hole_through" for key in measured if key.startswith("clevis.pin_hole_")}
    checks = {}
    for item in requirements:
        value = measured.get(item.id)
        if isinstance(item.expected, bool):
            passed = value is item.expected
        else:
            passed = type(value) in (int, float) and abs(value - item.expected) <= item.tolerance
        feature = feature_requirements.get(item.id)
        check = {"measured": value, "expected": item.expected, "passed": passed}
        if feature is not None:
            check.update(feature_check=feature, feature_passed=features[feature])
            check["passed"] = passed and features[feature]
        checks[item.id] = check
    passed_count = sum(item["passed"] for item in checks.values())
    return {"passed": len(checks) == len(requirements) and passed_count == len(requirements),
            "measurements": measured,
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


def _graph_metrics(graph, checked):
    operations = [node.operation for node in graph.nodes]
    return {
        "total_operation_nodes": len(operations),
        "phase2_existing_reuse_rate": sum(item in OPERATIONS for item in operations) / len(operations),
        "cross_family_shared_reuse_rate": sum(
            item in OPERATIONS or item in PHASE3_OPERATIONS for item in operations) / len(operations),
        "operation_counts": {item: operations.count(item) for item in sorted(set(operations))},
        "binding_validation": len(checked.by_requirement) == len(graph.requirements),
    }


def _failure(stage, exc):
    return {"stage": stage, "error_type": type(exc).__name__, "message": str(exc)}


def _empty_coverage(requirements):
    checks = {item.id: {"measured": None, "expected": item.expected, "passed": False}
              for item in requirements}
    return {"passed": False, "passed_count": 0, "measured_count": 0, "total_count": len(requirements),
            "coverage": 0.0, "checks": checks}


def _set_terminal(result, passed):
    result.update(status="pass" if passed else "fail", passed=passed)


def _geometry_case(family, track, payload, requirements, destination, output, *, inject=False):
    result = {"family": family, "track": track, "coverage": _empty_coverage(requirements)}
    _set_terminal(result, False)
    stage = "build"
    try:
        if inject:
            raise RuntimeError("injected legal construction failure")
        if track == "legacy":
            built = run_legacy_case(family, payload, destination)
            if not built["passed"]:
                failure = built.get("failure", _failure("build", RuntimeError(built.get("error", "Legacy build rejected."))))
                result.update(failure=failure, stage=failure["stage"], error_type=failure["error_type"],
                              message=failure["message"])
                return result
            step = Path(built["step"])
        else:
            graph = BUILDERS[family](payload, requirements=requirements)
            checked = validate_graph(graph)
            result["graph_metrics"] = _graph_metrics(graph, checked)
            built = execute(graph, output_dir=destination)
            step = built.step_path
            persistent = destination / "part.step"
            if step != persistent:
                step.replace(persistent)
                step = persistent
        if not step.is_file() or not step.stat().st_size:
            raise ValueError("STEP output is not persistent and readable.")
        result["step"] = step.relative_to(output).as_posix()
        stage = "step_readback"
        readback = cq.importers.importStep(str(step)).val()
        measured = _measure(readback)
        stage = "verification"
        coverage = _check_requirements(family, requirements, payload, readback)
        result.update(readback=measured, coverage=coverage, feature_checks=coverage["features"],
                      feature_measurements=coverage["measurements"])
        oracle = _oracle_comparison(readback, _oracle_shape(family, payload))
        result["oracle"] = oracle
        valid = measured["valid"] and measured["solids"] == 1
        bindings_ok = track == "legacy" or result["graph_metrics"]["binding_validation"]
        _set_terminal(result, valid and coverage["passed"] and coverage["features"]["passed"]
                      and oracle["passed"] and bindings_ok)
    except Exception as exc:
        failure = _failure(getattr(exc, "stage", stage), exc)
        result.update(failure=failure, stage=failure["stage"], error_type=failure["error_type"],
                      message=failure["message"])
    return result


def _conflict_case(family, track, payload, code, requirements, destination):
    if track == "legacy":
        rejected = run_legacy_case(family, payload, destination, reject_only=True)
    else:
        try:
            BUILDERS[family](payload, requirements=requirements)
        except (RailRejection, ClevisRejection, SocketRejection) as exc:
            rejected = {"status": "rejected", "error_code": exc.errors[0]["code"]}
        except Exception as exc:
            rejected = {"status": "fail", "failure": _failure("rule_check", exc)}
        else:
            rejected = {"status": "accepted"}
        rejected.update(build_attempted=False, step_written=False)
    rejected["expected_error_code"] = code
    rejected["passed"] = (
        rejected["status"] == "rejected" and rejected.get("error_code") == code
        and not rejected["build_attempted"] and not rejected["step_written"]
        and not destination.exists()
    )
    return rejected


def _deformed_requirements(requirements, deltas):
    return tuple(replace(item, expected=item.expected + deltas[item.id])
                 if item.id in deltas else item for item in requirements)


def _matches(value, expected, tolerance):
    if isinstance(expected, bool):
        return value is expected
    return type(value) in (int, float) and type(expected) in (int, float) and abs(value - expected) <= tolerance


def _deformation_report(definition, requirements, base_values, changed_values):
    expected_deltas = definition["expect_change"]
    expected_invariants = definition["expect_hold"]
    tolerances = {item.id: item.tolerance for item in requirements}
    observed_deltas = {}
    for key in expected_deltas:
        first, second = base_values.get(key), changed_values.get(key)
        observed_deltas[key] = (second - first if type(first) in (int, float)
                                and type(second) in (int, float) else None)
    targets = {
        key: (_finite_number(observed_deltas[key])
              and abs(observed_deltas[key]) > tolerances[key]
              and (observed_deltas[key] > 0) == (expected > 0)
              and abs(observed_deltas[key] - expected) <= tolerances[key])
        for key, expected in expected_deltas.items()
    }
    invariants = {key: all(_matches(values.get(key), expected, tolerances[key])
                           for values in (base_values, changed_values))
                  and _matches(changed_values.get(key), base_values.get(key), tolerances[key])
                  for key, expected in expected_invariants.items()}
    return {"passed": all(targets.values()) and all(invariants.values()),
            "target_deltas": observed_deltas, "expected_target_deltas": expected_deltas,
            "changed_targets": targets, "held_invariants": invariants}


def _run_family(definition, tracks, output, injection):
    family = definition["directory"]
    legal = definition["legal_case"]
    conflict = definition["conflict_case"]
    deformation = definition["deformation"]
    reqs = _requirements(family, definition["requirements"])
    changes = deformation["expect_change"]
    varied_reqs = _deformed_requirements(reqs, changes)
    row = {"family": family, "slots": tracks, "conflict": {}, "deformation": {},
           "requirement_count": len(reqs), "coverage": {}, "requirement_coverage": {}}
    for track in tracks:
        destination = output / "artifacts" / track / family
        try:
            normal = _geometry_case(family, track, legal, reqs, destination / "legal", output,
                                    inject=injection == f"{family}:{track}")
        except Exception as exc:
            normal = {"family": family, "track": track, "coverage": _empty_coverage(reqs)}
            failure = _failure("legal", exc)
            normal.update(failure=failure, **failure)
            _set_terminal(normal, False)
        conflict_payload = {**legal, **conflict["overrides"]}
        try:
            rejected = _conflict_case(family, track, conflict_payload,
                                      conflict["expected_error_code"], reqs, destination / "conflict")
        except Exception as exc:
            failure = _failure("conflict", exc)
            rejected = {"status": "fail", "passed": False, "build_attempted": False,
                        "step_written": False, "failure": failure, **failure}
        varied_payload = {**legal, **deformation["overrides"]}
        try:
            varied = _geometry_case(family, track, varied_payload, varied_reqs,
                                    destination / "deformation", output)
        except Exception as exc:
            varied = {"family": family, "track": track, "coverage": _empty_coverage(reqs)}
            failure = _failure("deformation", exc)
            varied.update(failure=failure, **failure)
            _set_terminal(varied, False)
        change = _deformation_report(deformation, reqs, normal.get("feature_measurements", {}),
                                     varied.get("feature_measurements", {}))
        varied["parameter_deformation"] = change
        _set_terminal(varied, varied["passed"] and change["passed"])
        normal["legal_passed"] = normal["passed"]
        _set_terminal(normal, normal["passed"] and rejected["passed"] and varied["passed"])
        normal["failed_checks"] = [name for name, passed in (
            ("legal", normal["legal_passed"]), ("conflict", rejected["passed"]),
            ("deformation", varied["passed"])) if not passed]
        row[track] = normal
        row["conflict"][track] = rejected
        row["deformation"][track] = varied
        row["coverage"][track] = normal["coverage"]
        row["requirement_coverage"][track] = normal["coverage"]["coverage"]
    return row


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--requirements", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--inject-failure", choices=("slotted_din_rail:cadv2", "slotted_din_rail:legacy"))
    args = parser.parse_args(argv)
    output = ROOT / args.out
    output.mkdir(parents=True, exist_ok=False)
    try:
        frozen = json.loads(FROZEN_REQUIREMENTS.read_text(encoding="utf-8"))
        requirements_doc = json.loads((ROOT / args.requirements).read_text(encoding="utf-8"),
                                      object_pairs_hook=_unique_json_object)
        _validate_denominator(requirements_doc, frozen)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        failure = _failure("requirements_validation", exc)
        summary = {"version": "phase3.exp1.v1", "planned_slots": 6, "results": [],
                   "status": "fail", "passed": False, "failure": failure, **failure}
        (output / "exp1-results.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
        print(f"Requirements validation failed: {failure['message']}", file=sys.stderr)
        return 1
    tracks = requirements_doc["denominator"]["tracks"]
    planned_slots = requirements_doc["denominator"]["logical_slots"]
    definitions = requirements_doc["families"]
    results = [_run_family(item, tracks, output, args.inject_failure) for item in definitions]
    terminal_pass = all(item[track]["passed"] for item in results for track in tracks)
    from loc_accounting import build_report

    summary = {"version": "phase3.exp1.v1", "baseline": requirements_doc["baseline"],
               "planned_slots": planned_slots, "results": results, "passed": terminal_pass,
               "step_path_base": "output_directory", "step_license": "license_scope_uncertain",
               "hours": {"round1": "untracked_in_round1", "repair_round": "not_instrumented"}}
    try:
        summary["loc"] = build_report()
        summary["shared_core_accounting"] = {"primitives": summary["loc"]["primitive_accounting"]}
    except Exception as exc:
        summary["loc_failure"] = _failure("loc_accounting", exc)
        summary["passed"] = False
    (output / "exp1-results.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"planned_slots": planned_slots, "families": len(results), "passed": summary["passed"]}, indent=2))
    return 0 if summary["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
