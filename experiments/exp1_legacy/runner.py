"""Isolated legacy vertical CAD chains for the three experiment families."""

from dataclasses import dataclass
from math import isfinite

import cadquery as cq
from OCP.TopoDS import (TopoDS_Shape, TopoDS_Face, TopoDS_Edge, TopoDS_Vertex,
                        TopoDS_Wire, TopoDS_Shell, TopoDS_Solid, TopoDS_Compound, TopoDS_CompSolid)

for _topods_class in (TopoDS_Shape, TopoDS_Face, TopoDS_Edge, TopoDS_Vertex,
                      TopoDS_Wire, TopoDS_Shell, TopoDS_Solid, TopoDS_Compound, TopoDS_CompSolid):
    if not hasattr(_topods_class, "HashCode"):
        _topods_class.HashCode = lambda self, ub=2147483647: id(self) % ub

LEGACY_CASES = {
    "slotted_din_rail": {"rail_length": 100, "rail_width": 35, "rail_height": 7.5, "rail_thickness": 1,
                         "slot_width": 6.3, "slot_length": 18, "slot_count": 4, "profile_inner_width": 27,
                         "slot_pitch": 25, "side_relief": 0, "model_index": 1},
    "clevis_fork_head": {"d1": 6, "is_long": 0, "l1": 12, "d2": 6, "a": 12, "b": 6,
                         "d3": 10, "l2": 24, "l3": 31, "l4": 9},
    "speaker_pole_mount_socket": {"bore_d": 35, "cup_outer_d": 41, "flange_od": 118, "flange_t": 2,
                                   "depth": 76, "hole_d": 6.6, "hole_bcd": 82.6, "bottom_radius": 3},
}
LEGACY_CONFLICTS = {
    "slotted_din_rail": {**LEGACY_CASES["slotted_din_rail"], "slot_width": 28},
    "clevis_fork_head": {**LEGACY_CASES["clevis_fork_head"], "b": 5},
    "speaker_pole_mount_socket": {**LEGACY_CASES["speaker_pole_mount_socket"], "hole_d": 6},
}


class LegacyRuleError(ValueError):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def _finite_number(value):
    return type(value) in (int, float) and (type(value) is int or isfinite(value))


def _strict_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def _check_required_dimensions(payload, fields):
    missing = [field for field in fields if field not in payload]
    if missing:
        raise LegacyRuleError("MISSING_REQUIRED", f"missing dimensions: {missing}")
    invalid = [field for field in fields
               if not _finite_number(payload[field]) or payload[field] <= 0]
    if invalid:
        raise LegacyRuleError("INVALID_PARAMETER", f"invalid dimensions: {invalid}")


@dataclass(frozen=True)
class RailIR:
    length: float
    width: float
    height: float
    thickness: float
    slot_width: float
    slot_length: float
    slot_count: int
    inner_width: float
    slot_pitch: float


@dataclass(frozen=True)
class ClevisIR:
    d1: float
    is_long: int
    l1: float
    d2: float
    a: float
    b: float
    d3: float
    l2: float
    l3: float
    l4: float


@dataclass(frozen=True)
class SocketIR:
    bore_d: float
    cup_outer_d: float
    flange_od: float
    flange_t: float
    depth: float
    hole_d: float
    hole_bcd: float
    bottom_radius: float


def build_rail_ir(payload):
    p = dict(payload)
    if "slot_count" in p and not _strict_int(p["slot_count"]):
        raise LegacyRuleError("CATALOG_MISMATCH", "rail slot count must be an integer")
    _check_required_dimensions(p, ("rail_length", "rail_width", "rail_height", "rail_thickness",
                                   "slot_width", "slot_length", "profile_inner_width", "slot_pitch", "slot_count"))
    side_relief = p.get("side_relief", 0)
    if not _strict_int(side_relief) or side_relief != 0:
        raise LegacyRuleError("UNSUPPORTED_SIDE_RELIEF", "rail experiment uses the plain return profile")
    rows = ((50, 2), (100, 4), (300, 12), (600, 24))
    index = p.get("model_index")
    if (not _strict_int(index) or index not in range(len(rows))
            or (p["rail_length"], p["slot_count"]) != rows[index]):
        raise LegacyRuleError("CATALOG_MISMATCH", "rail catalog row mismatch")
    if p["slot_width"] >= p["profile_inner_width"]:
        raise LegacyRuleError("SLOT_WIDTH_EXCEEDS_WEB", "rail slot rules rejected")
    if p["slot_pitch"] <= p["slot_length"]:
        raise LegacyRuleError("SLOT_PITCH_CONFLICT", "slot pitch must exceed slot length")
    if p["rail_thickness"] * 2 >= p["rail_height"]:
        raise LegacyRuleError("THICKNESS_EXCEEDS_HEIGHT", "rail wall thickness exceeds section height")
    if (p["rail_width"] <= p["profile_inner_width"]
            or abs((p["rail_width"] - p["profile_inner_width"]) / 2 - 4.0) > 1e-9
            or abs(p["rail_length"] - p["slot_count"] * p["slot_pitch"]) > 1e-9
            or p["slot_length"] <= p["slot_width"]
            or (p["slot_count"] - 1) * p["slot_pitch"] + p["slot_length"] > p["rail_length"]):
        raise LegacyRuleError("GEOMETRY_RULE", "rail profile or centered slot pattern rejected")
    return RailIR(float(p["rail_length"]), float(p["rail_width"]), float(p["rail_height"]),
                  float(p["rail_thickness"]), float(p["slot_width"]), float(p["slot_length"]),
                  p["slot_count"], float(p["profile_inner_width"]), float(p["slot_pitch"]))


def build_rail(ir):
    ret = (ir.width - ir.inner_width) / 2
    body = cq.Workplane("XY").box(ir.length, ir.inner_width, ir.thickness).translate((0, 0, ir.thickness / 2))
    centers = [(i - (ir.slot_count - 1) / 2) * ir.slot_pitch for i in range(ir.slot_count)]
    body = body.faces(">Z").workplane().pushPoints([(x, 0) for x in centers]).slot2D(ir.slot_length, ir.slot_width).cutThruAll()
    for sign in (-1, 1):
        wall = cq.Workplane("XY").box(ir.length, ir.thickness, ir.height - ir.thickness).translate((0, sign * (ir.inner_width / 2 - ir.thickness / 2), (ir.height + ir.thickness) / 2))
        flange = cq.Workplane("XY").box(ir.length, ret, ir.thickness).translate((0, sign * (ir.inner_width / 2 + ret / 2), ir.height - ir.thickness / 2))
        body = body.union(wall).union(flange)
    return body.val()


def build_clevis_ir(payload):
    p = dict(payload)
    _check_required_dimensions(p, ("d1", "l1", "d2", "a", "b", "d3", "l2", "l3", "l4"))
    if "is_long" not in p:
        raise LegacyRuleError("MISSING_REQUIRED", "missing is_long")
    variant = p["is_long"]
    if not _strict_int(variant) or variant not in (0, 1):
        raise LegacyRuleError("CATALOG_MISMATCH", "clevis variant mismatch")
    if (p["d1"], p["d2"], p["a"], p["b"], p["d3"], p["l4"]) != (6, 6, 12, 6, 10, 9):
        raise LegacyRuleError("CATALOG_MISMATCH", "clevis catalog row mismatch")
    row = ((12, 24, 31), (24, 36, 43))[int(variant)]
    if (p["l1"], p["l2"], p["l3"]) != row:
        raise LegacyRuleError("CATALOG_MISMATCH", "clevis dimensions mismatch")
    return ClevisIR(*(float(p[key]) if key != "is_long" else int(p[key])
                      for key in ("d1", "is_long", "l1", "d2", "a", "b", "d3", "l2", "l3", "l4")))


def build_clevis(ir):
    l1, l2, l3, l4 = ir.l1, ir.l2, ir.l3, ir.l4
    a, b, d1, d2, d3 = ir.a, ir.b, ir.d1, ir.d2, ir.d3
    root, radius = l2 - l1, d3 / 2
    span = l3 - l4
    sphere_r = (span * span + radius * radius) / (2 * span)
    sphere_z = l3 - sphere_r
    overlap = max(.01, .005 * (root - l4))
    head = cq.Workplane(obj=cq.Solid.makeSphere(sphere_r, cq.Vector(0, 0, sphere_z), angleDegrees1=-90)).intersect(
        cq.Workplane("XY").box(a, a, span + 2 * overlap).translate((0, 0, (l4 + l3) / 2))).clean()
    chamfer = .1 * d2
    shank = cq.Workplane("XZ").moveTo(0, 0).lineTo(radius - chamfer, 0).lineTo(radius, chamfer).lineTo(radius, l4 + overlap).lineTo(0, l4 + overlap).close().revolve(360, (0, 0), (0, l4 + overlap))
    result = shank.union(head).clean()
    slot_h = l3 - root + 1
    result = result.cut(cq.Workplane("XY").box(a + 2, b, slot_h).translate((0, 0, root + slot_h / 2)))
    pin = cq.Workplane("XZ").center(0, l2).circle(d1 / 2).extrude(a / 2 + 1, both=True)
    result = result.cut(pin)
    core = {4: .7, 5: .8, 6: 1, 8: 1.25, 10: 1.5, 12: 1.75, 14: 2, 16: 2}[int(d2)]
    bore = (d2 - core) / 2
    result = result.cut(cq.Workplane("XY").circle(bore).extrude(root + overlap))
    result = result.cut(cq.Workplane(obj=cq.Solid.makeCone(bore + chamfer, bore, chamfer, cq.Vector(0, 0, 0), cq.Vector(0, 0, 1))))
    return result.val()


def build_socket_ir(payload):
    p = dict(payload)
    _check_required_dimensions(p, ("bore_d", "cup_outer_d", "flange_od", "flange_t",
                                   "depth", "hole_d", "hole_bcd", "bottom_radius"))
    if abs(p["hole_d"] - 6.6) > 1e-9:
        raise LegacyRuleError("CATALOG_MISMATCH", "socket catalog row mismatch")
    if (p["cup_outer_d"] - 2 * p["flange_t"] < p["bore_d"] + 2
            or p["cup_outer_d"] >= 50.8 or not p["cup_outer_d"] < p["hole_bcd"] < p["flange_od"]):
        raise LegacyRuleError("GEOMETRY_RULE", "socket wall clearance or diameter ordering rejected")
    if p["depth"] <= 2 * p["flange_t"] or p["bottom_radius"] >= p["cup_outer_d"] / 4:
        raise LegacyRuleError("GEOMETRY_RULE", "socket depth or bottom radius rejected")
    return SocketIR(*(float(p[key]) for key in ("bore_d", "cup_outer_d", "flange_od", "flange_t", "depth", "hole_d", "hole_bcd", "bottom_radius")))


def build_socket(ir):
    outer, depth, t = ir.cup_outer_d / 2, ir.depth, ir.flange_t
    cup = cq.Workplane("XY").workplane(offset=-depth).circle(outer).extrude(depth).edges("<Z").fillet(ir.bottom_radius)
    flange = cq.Workplane("XY").circle(ir.flange_od / 2).extrude(t)
    result = cup.union(flange)
    root = 2 * t
    mid = root * (1 - 2**-.5)
    fillet = cq.Workplane("XZ").moveTo(outer, 0).lineTo(outer + root, 0).threePointArc((outer + mid, -mid), (outer, -root)).close().revolve(360, (0, 0), (0, 1))
    result = result.union(fillet)
    cavity = cq.Workplane("XY").workplane(offset=-depth + t).circle(ir.bore_d / 2 + 1).extrude(depth + t)
    result = result.cut(cavity)
    hole_r = ir.hole_bcd / 2
    centers = [(hole_r, 0), (0, hole_r), (-hole_r, 0), (0, -hole_r)]
    return result.faces(">Z").workplane().pushPoints(centers).hole(ir.hole_d).val()


BUILDERS = {
    "slotted_din_rail": (build_rail_ir, build_rail),
    "clevis_fork_head": (build_clevis_ir, build_clevis),
    "speaker_pole_mount_socket": (build_socket_ir, build_socket),
}


def run_legacy_case(family, payload, output, *, reject_only=False):
    ir_builder, constructor = BUILDERS[family]
    result = {"family": family, "status": "fail", "passed": False, "rejected": False,
              "build_attempted": False, "step_written": False}
    stage = "rule_check"
    step = output / "part.step"
    try:
        try:
            ir = ir_builder(payload)
        except LegacyRuleError as exc:
            return dict(result, status="rejected", rejected=True, error_code=exc.code,
                        failure={"stage": stage, "error_type": type(exc).__name__, "message": str(exc)})
        if reject_only:
            return dict(result, status="accepted")
        stage = "build"
        result["build_attempted"] = True
        shape = constructor(ir)
        if not shape.isValid() or len(shape.Solids()) != 1:
            raise ValueError("Legacy construction did not produce a valid single solid.")
        stage = "step_export"
        output.mkdir(parents=True, exist_ok=True)
        shape.exportStep(str(step))
        result["step_written"] = step.is_file()
        if not result["step_written"] or not step.stat().st_size:
            raise ValueError("STEP export produced no data.")
        stage = "step_readback"
        readback = cq.importers.importStep(str(step)).val()
        solids = len(readback.Solids())
        if not readback.isValid() or solids != 1:
            raise ValueError("STEP readback did not produce a valid single solid.")
        box = readback.BoundingBox()
        return dict(result, status="pass", passed=True, valid=True, solids=solids, step=str(step),
                    volume_mm3=readback.Volume(), bbox_mm=(box.xlen, box.ylen, box.zlen))
    except Exception as exc:
        return dict(result, step_written=step.is_file(),
                    failure={"stage": stage, "error_type": type(exc).__name__, "message": str(exc)})
