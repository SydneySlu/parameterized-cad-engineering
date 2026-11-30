"""Verify the stop bar independently of the six experiment-one slots."""

import argparse
import json
import math
from pathlib import Path

import cadquery as cq
from OCP.BRepAdaptor import BRepAdaptor_Surface

from run_exp1 import (
    _check_ids, _deformation_report, _deformed_requirements, _failure,
    _finite_number, _graph_metrics, _matches, _oracle_comparison, _oracle_shape,
    _requirements, _unique_json_object,
)
from cadv2 import execute, graph_json, parse_graph, validate_graph
from cadv2.packs.stop_bar_tailpiece import FAMILY_ID, RuleRejection, build_graph


FROZEN_REQUIREMENTS = Path(__file__).with_name("stop-bar-requirements-v1.json")
REQUIREMENTS = FROZEN_REQUIREMENTS
ID = "stop_bar."


def _section(shape, x):
    box = shape.BoundingBox()
    size = 2 * max(box.ylen, box.zlen)
    return shape.intersect(cq.Face.makePlane(size, size, (x, 0, 0), (1, 0, 0)))


def _cylinders(shape):
    result = {"Y": [], "Z": []}
    for face in shape.Faces():
        if face.geomType() != "CYLINDER":
            continue
        cylinder = BRepAdaptor_Surface(face.wrapped).Cylinder()
        axis, centre = cylinder.Axis().Direction(), cylinder.Location()
        for direction, component in (("Y", axis.Y()), ("Z", axis.Z())):
            if abs(component) > 1 - 1e-8:
                result[direction].append((centre.X(), centre.Y(), centre.Z(),
                                          cylinder.Radius(), face.BoundingBox()))
    return result


def _consistent(values, expected_count, spread=0.0005):
    if len(values) == expected_count and max(values) - min(values) <= spread:
        return sum(values) / len(values)
    return None


def _number_or_none(value, passed):
    return value if passed else None


def _material_volume(shape, probe):
    return abs(shape.intersect(probe).Volume())


def _stud_slots(shape, cylinders, limit):
    ends = sorted((x, r) for x, y, _, r, box in cylinders
                  if abs(y) < 0.001 and abs(box.ymin + r) < 0.001 and abs(box.ymax) < 0.001)
    if len(ends) != 2:
        return {"stud_span": None, "slot_width": None, "slots_through": False}, []
    box = shape.BoundingBox()
    walls = []
    for face in shape.Faces():
        if face.geomType() != "PLANE":
            continue
        plane = BRepAdaptor_Surface(face.wrapped).Plane()
        if abs(plane.Axis().Direction().X()) > 1 - 1e-8:
            bounds = face.BoundingBox()
            if bounds.ymin >= -0.001 and bounds.ylen > 1:
                walls.append(plane.Location().X())
    obstruction, widths = [], []
    z_start, height = box.zmin - 1, box.zlen + 2
    for x, radius in ends:
        left = [wall for wall in walls if abs(wall - (x - radius)) < 0.001]
        right = [wall for wall in walls if abs(wall - (x + radius)) < 0.001]
        if len(left) == len(right) == 1:
            widths.append(right[0] - left[0])
        # Inset the measured wall to avoid tangent boolean artifacts.
        inner = radius - 0.002
        end = cq.Solid.makeCylinder(inner, height, (x, 0, z_start))
        mouth = cq.Solid.makeBox(2 * inner, box.ymax + 1, height, (x - inner, 0, z_start))
        obstruction.append(_material_volume(shape, end.fuse(mouth)))
    through = all(v <= limit for v in obstruction)
    return {
        "stud_span": _number_or_none(ends[1][0] - ends[0][0], through),
        "slot_width": _number_or_none(_consistent(widths, 2), through),
        "slots_through": through,
    }, obstruction


def _strings(shape, cylinders, payload, box, limit):
    axes = {}
    for x, _, z, radius, extent in cylinders:
        key = (round(x, 7), round(z, 7))
        axes.setdefault(key, []).append((radius, extent))
    usable = []
    obstruction, entries, depths, webs = [], [], [], []
    for (x, z), cylinder_faces in sorted(axes.items()):
        if len(cylinder_faces) != 3:
            continue
        rear, web, front = sorted(cylinder_faces, key=lambda item: item[1].ymin)
        if not web[0] < min(rear[0], front[0]):
            continue
        usable.append((x, z))
        entries.extend((2 * rear[0], 2 * front[0]))
        webs.append(2 * web[0])
        depths.extend((web[1].ymin - box.ymin, box.ymax - web[1].ymax))
        probes = ((web[0], (box.ymin - 1), (box.ymax + 1)),
                  (rear[0], box.ymin - 1, web[1].ymin - 0.002),
                  (front[0], web[1].ymax + 0.002, box.ymax + 1))
        obstruction.extend(_material_volume(
            shape, cq.Solid.makeCylinder(radius - 0.002, end - start, (x, start, z), (0, 1, 0)))
            for radius, start, end in probes)
    through = len(usable) == 6 and len(axes) == 6 and all(v <= limit for v in obstruction)
    xs = [x for x, _ in usable]
    pitch = _consistent([b - a for a, b in zip(xs, xs[1:])], 5)
    centered = len(xs) == 6 and all(abs(a + b) <= 0.001 for a, b in zip(xs, reversed(xs)))
    radius = payload["crown_r"]
    outer = 2.5 * payload["string_pitch"]
    base = payload["tab_t"] - 0.62 * payload["hole_d"]
    z_ok = through and all(abs(z - (base + math.sqrt(radius**2 - x**2)
                                   - math.sqrt(radius**2 - outer**2))) <= 0.001
                           for x, z in usable)
    return {
        "string_count": len(usable) if through else None,
        "string_pitch": _number_or_none(pitch, through and centered),
        "string_axis_elevation": z_ok,
        "entry_diameter": _number_or_none(_consistent(entries, 12), through),
        "entry_depth": _number_or_none(_consistent(depths, 12), through),
        "web_diameter": _number_or_none(_consistent(webs, 6), through),
        "strings_through": through,
    }, obstruction


def measure_requirements(shape, oracle, payload, limits):
    box = shape.BoundingBox()
    sections = {x: _section(shape, x) for x in limits["section_x_mm"]}
    reference = {x: _section(oracle, x) for x in sections}
    area_delta = {x: sections[x].cut(other).Area() + other.cut(sections[x]).Area()
                  for x, other in reference.items()}
    sections_match = all(sections[x].Faces() and difference <= limits["section_area_tolerance_mm2"]
                         for x, difference in area_delta.items())
    centre = sections[0].BoundingBox()
    values = {
        "overall_length": box.xlen,
        "section_width": centre.ylen,
        "crest_height": centre.zmax - box.zmin,
        "section_contours": sections_match,
    }
    for key, x in (("crown_height", 18), ("ramp_height", 32.5), ("shoulder_height", 36.5)):
        values[key] = _consistent([sections[sign * x].BoundingBox().zmax - box.zmin
                                   for sign in (-1, 1) if sections[sign * x].Faces()], 2)
    cylinders = _cylinders(shape)
    limit = limits["probe_volume_tolerance_mm3"]
    slots, slot_obstruction = _stud_slots(shape, cylinders["Z"], limit)
    strings, string_obstruction = _strings(shape, cylinders["Y"], payload, box, limit)
    return ({ID + key: value for key, value in (values | slots | strings).items()},
            {"section_difference_mm2": area_delta, "slot_obstruction_mm3": slot_obstruction,
             "string_obstruction_mm3": string_obstruction})


def inspect_step(shape, oracle, payload, requirements, limits):
    measurements, details = measure_requirements(shape, oracle, payload, limits)
    checks = {
        item.id: {"measured": measurements[item.id], "expected": item.expected,
                  "passed": _matches(measurements[item.id], item.expected, item.tolerance)}
        for item in requirements
    }
    comparison = _oracle_comparison(shape, oracle)
    actual, reference = shape.BoundingBox(), oracle.BoundingBox()
    comparison["bbox_extrema_delta_mm"] = {
        axis: getattr(actual, axis) - getattr(reference, axis)
        for axis in ("xmin", "xmax", "ymin", "ymax", "zmin", "zmax")
    }
    comparison["passed"] = (
        all(abs(delta) <= limits["bbox_tolerance_mm"] for delta in
            (*comparison["bbox_delta_mm"].values(), *comparison["bbox_extrema_delta_mm"].values()))
        and comparison["relative_volume_error"] <= limits["relative_volume_tolerance"]
    )
    valid = shape.isValid() and len(shape.Solids()) == 1
    passed_count = sum(check["passed"] for check in checks.values())
    return {"passed": valid and comparison["passed"] and passed_count == len(checks),
            "valid_single_solid": valid, "passed_count": passed_count, "total_count": len(checks),
            "coverage": passed_count / len(checks),
            "checks": checks, "measurements": measurements, "geometry": details, "oracle": comparison}


def _case(output, label, payload, requirements, limits):
    stage = "build"
    result = {}
    try:
        candidate = parse_graph(graph_json(build_graph(payload, requirements=requirements)))
        checked = validate_graph(candidate)
        built = execute(candidate, output_dir=output / label)
        stage = "step_readback"
        result["step"] = built.step_path.relative_to(output).as_posix()
        result["roundtrip"] = built.roundtrip["pass"]
        step = cq.importers.importStep(str(built.step_path)).val()
        stage = "verification"
        result.update(inspect_step(step, _oracle_shape(FAMILY_ID, payload), payload, requirements, limits))
        result["bindings"] = {key: len(bindings) for key, bindings in checked.by_requirement.items()}
        result["graph_metrics"] = _graph_metrics(candidate, checked)
        result["passed"] &= result["roundtrip"] and result["graph_metrics"]["binding_validation"]
    except Exception as exc:
        return {**result, **_failed(getattr(exc, "stage", stage), exc)}
    result["status"] = "pass" if result["passed"] else "fail"
    return result


def _reject_nonfinite(token):
    raise ValueError(f"Non-finite JSON number: {token}")


def _parse_finite_float(token):
    value = float(token)
    if not math.isfinite(value):
        _reject_nonfinite(token)
    return value


def _read_requirements(path):
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_unique_json_object,
                      parse_constant=_reject_nonfinite, parse_float=_parse_finite_float)


def _validate_requirements(definition, frozen):
    if definition["family_id"] != FAMILY_ID:
        raise ValueError(f"family_id must be {FAMILY_ID}")
    _check_ids("requirement IDs", [item["id"] for item in definition["requirements"]],
               [item["id"] for item in frozen["requirements"]])
    deformation = definition["deformation"]
    for group in ("expect_change", "expect_hold"):
        values = deformation[group]
        if not isinstance(values, dict):
            raise ValueError(f"deformation {group} must be an object")
        _check_ids(f"deformation {group} IDs", values.keys(), frozen["deformation"][group])
    requirements = _requirements(FAMILY_ID, definition["requirements"])
    tolerances = {}
    for item in requirements:
        if not _finite_number(item.tolerance) or item.tolerance < 0:
            raise ValueError(f"{item.id}: tolerance must be a nonnegative finite number")
        if not (_finite_number(item.expected) or isinstance(item.expected, bool)):
            raise ValueError(f"{item.id}: expected must be a finite number or boolean")
        tolerances[item.id] = item.tolerance
    for key, expected in deformation["expect_hold"].items():
        if not (_finite_number(expected) or isinstance(expected, bool)):
            raise ValueError(f"{key}: expected hold must be a finite number or boolean")
    for key, delta in deformation["expect_change"].items():
        if not _finite_number(delta) or delta == 0:
            raise ValueError(f"{key}: expected_delta must be a nonzero finite number")
        if abs(delta) <= tolerances[key]:
            raise ValueError(f"{key}: absolute expected_delta must exceed tolerance")
    return requirements


def _failed(stage, exc):
    failure = _failure(stage, exc)
    return {"status": "fail", "passed": False, "failure": failure, **failure}


def _conflict(payload, expected_error, requirements):
    refusal = {"expected_error_code": expected_error, "build_attempted": False, "step_written": False}
    try:
        build_graph(payload, requirements=requirements)
    except RuleRejection as exc:
        codes = [error["code"] for error in exc.errors]
    except Exception as exc:
        return {**refusal, **_failed("rule_check", exc)}
    else:
        codes = []
    passed = codes == [expected_error]
    return dict(refusal, actual_error_codes=codes, passed=passed, status="pass" if passed else "fail")


def _accept(output, definition, frozen):
    try:
        requirements = _validate_requirements(definition, frozen)
        legal = definition["legal_case"]
        conflict = definition["conflict_case"]
        expected_error = conflict["expected_error_code"]
        if not isinstance(expected_error, str) or not expected_error.strip():
            raise ValueError("conflict_case.expected_error_code must be a nonempty string")
        conflict_payload = legal | conflict["overrides"]
        deformation = definition["deformation"]
        varied_payload = legal | deformation["overrides"]
        varied_requirements = _deformed_requirements(requirements, deformation["expect_change"])
        if any(item.id in deformation["expect_change"] and not _finite_number(item.expected)
               for item in varied_requirements):
            raise ValueError("Deformed requirement expectation must remain finite")
        limits = definition["oracle"]
        step_license = definition["step_license"]
    except (ValueError, KeyError, TypeError) as exc:
        return {**_failed("requirements_validation", exc), "requirements_validation": str(exc)}

    normal = _case(output, "legal", legal, requirements, limits)
    refusal = _conflict(conflict_payload, expected_error, requirements)
    varied = _case(output, "deformation", varied_payload, varied_requirements, limits)
    try:
        change = _deformation_report(deformation, requirements, normal.get("measurements", {}),
                                     varied.get("measurements", {}))
    except Exception as exc:
        change = _failed("verification", exc)
    passed = all(item["passed"] for item in (normal, refusal, varied, change))
    report = {"step_license": step_license, "legal": normal, "conflict": refusal,
              "deformation": varied, "changes": change, "passed": passed,
              "status": "pass" if passed else "fail"}
    first_failure = next((item["failure"] for item in (normal, refusal, varied, change)
                          if "failure" in item), None)
    if first_failure is not None:
        report.update(failure=first_failure, **first_failure)
    return report


def run(output, definition=None, *, requirements_path=None):
    output.mkdir(parents=True, exist_ok=False)
    try:
        frozen = _read_requirements(FROZEN_REQUIREMENTS)
        if definition is None:
            path = requirements_path if requirements_path is not None else REQUIREMENTS
            definition = frozen if path == FROZEN_REQUIREMENTS else _read_requirements(path)
    except (OSError, ValueError) as exc:
        report = {**_failed("requirements_validation", exc), "requirements_validation": str(exc)}
    else:
        report = _accept(output, definition, frozen)
    report["family"] = FAMILY_ID
    (output / "stop-bar-results.json").write_text(
        json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--requirements", type=Path, default=REQUIREMENTS)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    report = run(args.out, requirements_path=args.requirements)
    summary = {key: report[key] for key in ("status", "passed", "stage", "message") if key in report}
    summary.update({key: report[key]["passed"] for key in ("legal", "conflict", "deformation", "changes")
                    if key in report})
    print(json.dumps(summary))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
