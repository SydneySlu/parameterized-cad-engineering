"""Verify the stop bar independently of the six experiment-one slots."""

import argparse
import json
import math
from pathlib import Path

import cadquery as cq
from OCP.BRepAdaptor import BRepAdaptor_Surface

from run_exp1 import (
    _deformation_report, _deformed_requirements, _finite_number, _graph_metrics,
    _matches, _oracle_comparison, _oracle_shape, _requirements,
)
from cadv2 import execute, graph_json, parse_graph, validate_graph
from cadv2.packs.stop_bar_tailpiece import FAMILY_ID, RuleRejection, build_graph


REQUIREMENTS = Path(__file__).with_name("stop-bar-requirements-v1.json")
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
    candidate = parse_graph(graph_json(build_graph(payload, requirements=requirements)))
    checked = validate_graph(candidate)
    built = execute(candidate, output_dir=output / label)
    step = cq.importers.importStep(str(built.step_path)).val()
    result = inspect_step(step, _oracle_shape(FAMILY_ID, payload), payload, requirements, limits)
    result.update(roundtrip=built.roundtrip["pass"],
                  step=built.step_path.relative_to(output).as_posix(),
                  bindings={key: len(bindings) for key, bindings in checked.by_requirement.items()},
                  graph_metrics=_graph_metrics(candidate, checked))
    result["passed"] &= result["roundtrip"] and result["graph_metrics"]["binding_validation"]
    return result


def run(output, definition):
    output.mkdir(parents=True, exist_ok=False)
    legal = definition["legal_case"]
    conflict = definition["conflict_case"]
    deformation = definition["deformation"]
    requirements = _requirements(FAMILY_ID, definition["requirements"])
    by_id = {item.id: item for item in requirements}
    targets, holds = deformation["expect_change"], deformation["expect_hold"]
    if not targets or targets.keys() & holds.keys() or targets.keys() | holds.keys() != by_id.keys():
        raise ValueError("Deformation must partition the frozen stop bar requirement IDs.")
    if any(not _finite_number(item.tolerance) or item.tolerance < 0 for item in requirements):
        raise ValueError("Stop bar tolerances must be nonnegative and finite.")
    if any(not _finite_number(delta) or abs(delta) <= by_id[key].tolerance for key, delta in targets.items()):
        raise ValueError("Stop bar deformation must exceed its tolerance.")
    expected_error = conflict["expected_error_code"]
    try:
        build_graph(legal | conflict["overrides"], requirements=requirements)
    except RuleRejection as exc:
        codes = [error["code"] for error in exc.errors]
    else:
        codes = []
    refusal = {"expected_error_code": expected_error, "actual_error_codes": codes,
               "build_attempted": False, "step_written": False, "passed": codes == [expected_error]}
    normal = _case(output, "legal", legal, requirements, definition["oracle"])
    varied = _case(output, "deformation", legal | deformation["overrides"],
                   _deformed_requirements(requirements, targets), definition["oracle"])
    change = _deformation_report(deformation, requirements, normal["measurements"], varied["measurements"])
    report = {"family": FAMILY_ID, "step_license": definition["step_license"], "legal": normal,
              "conflict": refusal, "deformation": varied, "changes": change,
              "passed": all(item["passed"] for item in (normal, varied, refusal, change))}
    (output / "stop-bar-results.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    report = run(args.out, json.loads(REQUIREMENTS.read_text()))
    print(json.dumps({key: report[key]["passed"] for key in ("legal", "conflict", "deformation", "changes")}))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
