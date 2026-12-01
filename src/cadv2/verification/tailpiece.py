"""Section and passage measurements for the tailpiece."""

import math

import cadquery as cq
from OCP.BRepAdaptor import BRepAdaptor_Surface

from .surfaces import blockage, cylinders


def _section(shape, x):
    box = shape.BoundingBox()
    size = 2 * max(box.ylen, box.zlen)
    return shape.intersect(cq.Face.makePlane(size, size, (x, 0, 0), (1, 0, 0)))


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
    usable, unresolved = [], []
    obstruction, entries, depths, webs = [], [], [], []
    for (x, z), cylinder_faces in sorted(axes.items()):
        if len(cylinder_faces) != 3:
            unresolved.append((x, z))
            continue
        rear, web, front = sorted(cylinder_faces, key=lambda item: item[1].ymin)
        if not web[0] < min(rear[0], front[0]):
            unresolved.append((x, z))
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
    xs = [x for x, _ in usable]
    pitch = [b - a for a, b in zip(xs, xs[1:])]
    centered = len(xs) == 6 and all(abs(a + b) <= 0.001 for a, b in zip(xs, reversed(xs)))
    radius = payload["crown_r"]
    outer = 2.5 * payload["string_pitch"]
    base = payload["tab_t"] - 0.62 * payload["hole_d"]

    def elevation(x):
        return base + math.sqrt(radius**2 - x**2) - math.sqrt(radius**2 - outer**2)

    departures = [z - elevation(x) for x, z in usable]
    missing = []
    for index in range(6):
        x = (index - 2.5) * payload["string_pitch"]
        if all(abs(x - observed) > 0.001 for observed in xs):
            z = elevation(x)
            material = blockage(shape, (x, box.ymin - 1, z), (0, 1, 0), box.ylen + 2)
            missing.append({"x": x, "z": z, "obstruction_mm3": material})
    if any(v > limit for v in obstruction):
        through = False
    elif len(usable) == 6 and not unresolved:
        through = True
    elif len(usable) < 6 and not unresolved and any(row["obstruction_mm3"] > limit for row in missing):
        through = False
    else:
        through = None
    z_ok = (centered and all(abs(delta) <= 0.001 for delta in departures)) if not unresolved and xs else None
    return {
        "string_count": len(usable) if not unresolved else None,
        "string_pitch": pitch,
        "string_axis_elevation": z_ok,
        "entry_diameter": entries,
        "entry_depth": depths,
        "web_diameter": webs,
        "strings_through": through,
    }, {"axes": usable, "unresolved_axes": unresolved, "axis_elevation_errors_mm": departures,
        "expected_axes_not_found": missing, "obstruction_mm3": obstruction}


def measure(shape, oracle, facts, config):
    payload = {"crown_r": 300, "tab_t": 7, "hole_d": facts["stop_bar.entry_diameter"]["expected"],
               "string_pitch": facts["stop_bar.string_pitch"]["expected"]}
    box = shape.BoundingBox()
    sections = {x: _section(shape, x) for x in config["tail_section_x_mm"]}
    reference = {x: _section(oracle, x) for x in sections}
    area_delta = {x: sections[x].cut(other).Area() + other.cut(sections[x]).Area()
                  for x, other in reference.items()}
    sections_match = all(sections[x].Faces() and difference <= config["tail_section_area_tolerance_mm2"]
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
    surfaces = {axis: [(*point, radius, box) for point, radius, box in cylinders(shape, index)]
                for axis, index in (("Y", 1), ("Z", 2))}
    limit = config["probe_limit_mm3"]
    slots, slot_obstruction = _stud_slots(shape, surfaces["Z"], limit)
    strings, string_evidence = _strings(shape, surfaces["Y"], payload, box, limit)
    contours = [{"x": x, "width_mm": section.BoundingBox().ylen, "height_mm": section.BoundingBox().zlen,
                 "area_difference_mm2": area_delta[x]}
                for x, section in sections.items() if section.Faces()]
    return ({"stop_bar." + key: value for key, value in (values | slots | strings).items()},
            {"sections": contours, "slot_obstruction_mm3": slot_obstruction, "strings": string_evidence})
