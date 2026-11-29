"""B-rep measurements for the frozen shaft collar geometry only."""

import math

from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.IntCurvesFace import IntCurvesFace_ShapeIntersector
from OCP.TopAbs import TopAbs_IN, TopAbs_OUT
from OCP.gp import gp_Dir, gp_Lin, gp_Pnt

from tests.cadv2.shaft_collar_cases import LENGTH_TOLERANCE_MM, MEASUREMENT_VERSION


def _stations(shape, location, direction, start, end):
    intersector = IntCurvesFace_ShapeIntersector()
    intersector.Load(shape.wrapped, LENGTH_TOLERANCE_MM / 10)
    intersector.Perform(gp_Lin(gp_Pnt(*location), gp_Dir(*direction)), start, end)
    if not intersector.IsDone():
        raise ValueError("B-rep segment intersection did not complete")
    return [intersector.WParameter(index) for index in range(1, intersector.NbPnt() + 1)]


def _radial_clearance(shape, direction, z, inner_r, outer_r):
    # A clear centerline crosses the entire radial wall. A control ray half a
    # turn away targets intact material in every frozen collar configuration.
    origin = (0.0, 0.0, z)
    start, end = inner_r - 0.2, outer_r + 0.2
    actual = _stations(shape, origin, direction, start, end)
    opposite = tuple(-coordinate for coordinate in direction)
    control = _stations(shape, origin, opposite, start, end)
    midpoint = (inner_r + outer_r) / 2
    classifier = BRepClass3d_SolidClassifier(shape.Solids()[0].wrapped)

    def state(axis):
        classifier.Perform(gp_Pnt(axis[0] * midpoint, axis[1] * midpoint, z), LENGTH_TOLERANCE_MM / 10)
        return classifier.State()

    return not actual and len(control) == 2 and state(direction) == TopAbs_OUT and state(opposite) == TopAbs_IN


def measure(shape, screw_length):
    """Find analytic surfaces and assess clear radial passages on a real shape."""
    axial_radii = set()
    radial = {}
    for face in shape.Faces():
        if face.geomType() != "CYLINDER":
            continue
        cylinder = BRepAdaptor_Surface(face.wrapped).Cylinder()
        x, y, z = cylinder.Location().Coord()
        dx, dy, dz = cylinder.Axis().Direction().Coord()
        radius = round(cylinder.Radius(), 9)
        if abs(abs(dz) - 1) < 1e-8 and math.hypot(x, y) < LENGTH_TOLERANCE_MM:
            axial_radii.add(radius)
        elif abs(dz) < 1e-8 and abs(x * dy - y * dx) < LENGTH_TOLERANCE_MM:
            # Use the face's observed radial position to orient the undirected
            # cylinder axis and avoid grouping holes on opposing rays.
            cx, cy, _ = face.Center().toTuple()
            if cx * dx + cy * dy < 0:
                dx, dy = -dx, -dy
            angle = round(math.degrees(math.atan2(dy, dx)) % 360, 8) % 360
            radial.setdefault((angle, round(z, 8)), set()).add(radius)

    inner_r, outer_r = sorted(axial_radii)
    bbox = shape.BoundingBox()
    result = {
        "bore": 2 * inner_r,
        "outer": 2 * outer_r,
        "wall": outer_r - inner_r,
        "width": round(bbox.zmax - bbox.zmin, 8),
        "hole_count": len(radial),
        "screw_length": screw_length,
    }
    # The fixture holes are separated by 135 degrees. Assign them to their
    # nearest semantic position using circular angle distance.
    remaining = set(radial)
    for prefix, nominal_angle in (("primary", 0), ("secondary", 135)):
        if not remaining:
            break
        angle, z = min(remaining, key=lambda item: (_angle_difference(item[0], nominal_angle), item))
        remaining.remove((angle, z))
        radii = sorted(radial[(angle, z)])
        angle_rad = math.radians(angle)
        direction = (math.cos(angle_rad), math.sin(angle_rad), 0.0)
        result.update({
            f"{prefix}_angle": angle,
            f"{prefix}_center": z - bbox.zmin,
            f"{prefix}_minor_d": 2 * radii[0],
            f"{prefix}_major_d": 2 * radii[-2] if len(radii) >= 3 else None,
            f"{prefix}_breakout": _radial_clearance(shape, direction, z, inner_r, outer_r),
        })
    return result


def _angle_difference(actual, expected):
    return abs((actual - expected + 180) % 360 - 180)


def check_facts(measured, facts, bindings=None):
    observations = []
    for fact in facts:
        actual = measured.get(fact.id)
        if isinstance(fact.expected, bool):
            passed = actual is fact.expected
        elif actual is None:
            passed = False
        elif fact.unit == "deg":
            passed = _angle_difference(actual, fact.expected) <= fact.tolerance
        else:
            passed = abs(actual - fact.expected) <= fact.tolerance
        matches = {"node_ids": [], "dependency_ids": []} if bindings is None else bindings[fact.id]
        observations.append({
            "requirement_id": fact.id,
            "source_ref": fact.source_ref,
            "expected": fact.expected,
            "observed": actual,
            "unit": fact.unit,
            "tolerance": fact.tolerance,
            "check_id": fact.check_id,
            "method_version": MEASUREMENT_VERSION,
            "passed": passed,
            **matches,
        })
    return observations
