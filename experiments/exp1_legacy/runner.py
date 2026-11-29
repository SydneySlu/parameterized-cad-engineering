"""Isolated legacy vertical CAD chains for the three experiment families."""

from pathlib import Path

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


def build_rail_ir(payload):
    p = dict(payload)
    rows = ((50, 2), (100, 4), (300, 12), (600, 24))
    index = int(p.get("model_index", -1))
    if not 0 <= index < len(rows) or p["rail_length"] != rows[index][0] or p["slot_count"] != rows[index][1]:
        raise ValueError("rail catalog row mismatch")
    if p["slot_width"] >= p["profile_inner_width"] or p["slot_pitch"] <= p["slot_length"]:
        raise ValueError("rail slot rules rejected")
    return {"kind": "rail", "parameters": p, "section": "thin-wall-hat", "slots": int(p["slot_count"])}


def build_rail(ir):
    p = ir["parameters"]
    width, inner, t, h = (float(p[k]) for k in ("rail_width", "profile_inner_width", "rail_thickness", "rail_height"))
    ret = (width - inner) / 2
    body = cq.Workplane("XY").box(p["rail_length"], inner, t).translate((0, 0, t / 2))
    centers = [(i - (ir["slots"] - 1) / 2) * p["slot_pitch"] for i in range(ir["slots"])]
    body = body.faces(">Z").workplane().pushPoints([(x, 0) for x in centers]).slot2D(p["slot_length"], p["slot_width"]).cutThruAll()
    for sign in (-1, 1):
        wall = cq.Workplane("XY").box(p["rail_length"], t, h - t).translate((0, sign * (inner / 2 - t / 2), (h + t) / 2))
        flange = cq.Workplane("XY").box(p["rail_length"], ret, t).translate((0, sign * (inner / 2 + ret / 2), h - t / 2))
        body = body.union(wall).union(flange)
    return body.val()


def build_clevis_ir(payload):
    p = dict(payload)
    if p["b"] != 6 or p["d1"] != 6 or p["is_long"] not in (0, 1):
        raise ValueError("clevis catalog row mismatch")
    row = ((12, 24, 31, 9), (24, 36, 43, 9))[p["is_long"]]
    if (p["l1"], p["l2"], p["l3"], p["l4"]) != row:
        raise ValueError("clevis dimensions mismatch")
    return {"kind": "clevis", "parameters": p, "head": "spherical-clipped-square", "slot_floor": p["l2"] - p["l1"]}


def build_clevis(ir):
    p = ir["parameters"]
    l1, l2, l3, l4 = (float(p[k]) for k in ("l1", "l2", "l3", "l4"))
    a, b, d1, d2, d3 = (float(p[k]) for k in ("a", "b", "d1", "d2", "d3"))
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
    if p["hole_d"] != 6.6 or not p["cup_outer_d"] < p["hole_bcd"] < p["flange_od"]:
        raise ValueError("socket catalog row mismatch")
    if p["cup_outer_d"] - 2 * p["flange_t"] < p["bore_d"] + 2:
        raise ValueError("socket wall clearance rejected")
    return {"kind": "socket", "parameters": p, "cup": "filleted-closed-cup", "hole_centers": 4}


def build_socket(ir):
    p = ir["parameters"]
    outer, depth, t = float(p["cup_outer_d"]) / 2, float(p["depth"]), float(p["flange_t"])
    cup = cq.Workplane("XY").workplane(offset=-depth).circle(outer).extrude(depth).edges("<Z").fillet(float(p["bottom_radius"]))
    flange = cq.Workplane("XY").circle(float(p["flange_od"]) / 2).extrude(t)
    result = cup.union(flange)
    root = 2 * t
    mid = root * (1 - 2**-.5)
    fillet = cq.Workplane("XZ").moveTo(outer, 0).lineTo(outer + root, 0).threePointArc((outer + mid, -mid), (outer, -root)).close().revolve(360, (0, 0), (0, 1))
    result = result.union(fillet)
    cavity = cq.Workplane("XY").workplane(offset=-depth + t).circle(float(p["bore_d"]) / 2 + 1).extrude(depth + t)
    result = result.cut(cavity)
    hole_r = float(p["hole_bcd"]) / 2
    centers = [(hole_r, 0), (0, hole_r), (-hole_r, 0), (0, -hole_r)]
    return result.faces(">Z").workplane().pushPoints(centers).hole(float(p["hole_d"])).val()


BUILDERS = {
    "slotted_din_rail": (build_rail_ir, build_rail),
    "clevis_fork_head": (build_clevis_ir, build_clevis),
    "speaker_pole_mount_socket": (build_socket_ir, build_socket),
}


def run_legacy_case(family, payload, output):
    output.mkdir(parents=True, exist_ok=True)
    ir_builder, constructor = BUILDERS[family]
    try:
        ir = ir_builder(payload)
    except Exception as exc:
        return {"family": family, "status": "rejected", "passed": True,
                "rejected": True, "build_attempted": False, "step_written": False, "error": str(exc)}
    try:
        shape = constructor(ir)
        step = output / "part.step"
        shape.exportStep(str(step))
        readback = cq.importers.importStep(str(step)).val()
        passed = shape.isValid() and len(shape.Solids()) == 1 and readback.isValid() and len(readback.Solids()) == 1
        return {"family": family, "status": "pass" if passed else "fail", "passed": passed,
                "rejected": False,
                "build_attempted": True, "step_written": step.exists(), "valid": readback.isValid(),
                "solids": len(readback.Solids()),
                "step": str(step), "volume_mm3": readback.Volume(),
                "bbox_mm": (readback.BoundingBox().xlen, readback.BoundingBox().ylen,
                            readback.BoundingBox().zlen)}
    except Exception as exc:
        return {"family": family, "status": "fail", "passed": False,
                "rejected": False,
                "build_attempted": True, "step_written": (output / "part.step").exists(), "error": str(exc)}
