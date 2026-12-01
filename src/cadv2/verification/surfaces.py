"""Independent B-Rep probes for the rail, fork, and socket."""

import math

import cadquery as cq
from OCP.BRepAdaptor import BRepAdaptor_Surface


def cylinders(shape, coord):
    for face in shape.Faces():
        if face.geomType() == "CYLINDER":
            obj = BRepAdaptor_Surface(face.wrapped).Cylinder()
            if 1 - abs(obj.Axis().Direction().Coord()[coord]) <= 1e-8:
                yield obj.Location().Coord(), obj.Radius(), face.BoundingBox()

def planes(shape, coord):
    for face in shape.Faces():
        if face.geomType() == "PLANE":
            obj = BRepAdaptor_Surface(face.wrapped).Plane()
            if 1 - abs(obj.Axis().Direction().Coord()[coord]) <= 1e-8:
                yield obj.Location().Coord()[coord], face.BoundingBox()

def blockage(shape, origin, axis, distance, radius=.35):
    tool = cq.Solid.makeCylinder(radius, distance, origin, axis)
    return abs(shape.intersect(tool).Volume())

def rail(shape, config):
    bb = shape.BoundingBox()
    sides = [(y, b) for y, b in planes(shape, 1)
             if 0.1 < abs(y) < 10 and abs(b.zmin - bb.zmin) < .001]
    ends = [(p, r, b) for p, r, b in cylinders(shape, 2)
            if abs(p[1]) < .001 and abs(b.zmin - bb.zmin) < .001]
    slots, ambiguous = [], []
    used = set()
    for y, b in sides:
        if y < 0:
            continue
        opposite = [(q, ob) for q, ob in sides if q < 0 and
                    max(abs(ob.xmin-b.xmin), abs(ob.xmax-b.xmax)) < .001]
        lhs = [(p, r, eb) for p, r, eb in ends if abs(p[0] - b.xmin) < .001]
        rhs = [(p, r, eb) for p, r, eb in ends if abs(p[0] - b.xmax) < .001]
        if max(len(opposite), len(lhs), len(rhs)) > 1:
            ambiguous.append((b.xmin, b.xmax))
            continue
        if len(opposite) == len(lhs) == len(rhs) == 1:
            (p0,r0,b0), (p1,r1,b1) = lhs[0], rhs[0]
            surfaces = {p0, p1}
            if len(surfaces) != 2 or used & surfaces:
                ambiguous.append((b.xmin, b.xmax))
                continue
            used.update(surfaces)
            x = (p0[0]+p1[0])/2
            blocked = blockage(shape, (x,0,bb.zmin-1), (0,0,1), bb.zlen+2, min(r0,r1)-.002)
            slots.append((x, y-opposite[0][0], 2*r0, 2*r1, p1[0]-p0[0]+r0+r1, b0.zlen, b1.zlen, blocked))
    slots.sort()
    measured = {"rail.length":bb.xlen, "rail.width":bb.ylen, "rail.height":bb.zlen,
            "rail.thickness":[t for s in slots for t in s[5:7]],
            "rail.slot_width":[w for s in slots for w in s[1:4]],
            "rail.slot_length":[s[4] for s in slots],
            "rail.slot_count":sum(s[7] <= 1e-5 for s in slots),
            "rail.slot_pitch":[b[0]-a[0] for a,b in zip(slots,slots[1:])]}
    reasons = {}
    if ambiguous:
        reasons = dict.fromkeys(("rail.thickness", "rail.slot_width", "rail.slot_length",
                                "rail.slot_count", "rail.slot_pitch"), "ambiguous_rail_slot_pairing")
    return measured, {"slots": slots, "ambiguous_slot_spans": ambiguous, "unverifiable": reasons}

def clevis(shape, config):
    bb = shape.BoundingBox()
    ears = {}
    pair = config["feature_pair_mm"]
    limit = config["probe_limit_mm3"]
    axes = [(point, radius, bounds) for point, radius, bounds in cylinders(shape, 1)
            if bounds.zmin > bb.zmin + 10]
    walls = [y for y, _ in planes(shape, 1) if .1 < abs(y) < bb.ylen / 2 - pair]
    inner = {-1: max((y for y in walls if y < 0), default=None),
             1: min((y for y in walls if y > 0), default=None)}
    outer = {-1: bb.ymin, 1: bb.ymax}
    for side in (-1, 1):
        ears[side] = [
            {"x": point[0], "z": point[2], "diameter": 2 * radius, "ymin": bounds.ymin,
             "ymax": bounds.ymax}
            for point, radius, bounds in axes if side * (bounds.ymin + bounds.ymax) > 0]
    passages = [rows[0] for rows in ears.values() if len(rows) == 1]
    through, reason = None, None
    if any(len(rows) > 1 for rows in ears.values()):
        reason = "ambiguous_clevis_ear_axes"
    elif any(value is None for value in inner.values()):
        reason = "unresolved_clevis_ear_walls"
    elif not passages:
        reason = "no_identified_clevis_ear_axis"
    else:
        for side, rows in ears.items():
            observed = rows[0] if rows else passages[0]
            lo, hi = sorted((inner[side], outer[side]))
            volume = blockage(shape, (observed["x"], lo - pair, observed["z"]),
                              (0, 1, 0), hi - lo + 2 * pair)
            if rows:
                observed["obstruction_mm3"] = volume
            else:
                through = False if volume > limit else None
                reason = ("material_blocks_missing_clevis_ear" if through is False
                          else "unresolved_clevis_ear_axis")
                missing_obstruction = volume
        if len(passages) == 2:
            left, right = passages
            coaxes = math.hypot(left["x"] - right["x"], left["z"] - right["z"]) <= pair
            if max(row["obstruction_mm3"] for row in passages) > limit:
                through, reason = False, "material_blocks_clevis_passage"
            elif not coaxes or max(abs(row["x"]) for row in passages) > pair:
                through, reason = False, "clevis_ear_axes_misaligned"
            else:
                through = True
    reasons = dict.fromkeys(("clevis.pin_hole_diameter", "clevis.pin_hole_axis_height"), reason) if through is None else {}
    gap = None if None in inner.values() else inner[1] - inner[-1]
    evidence = {"ears": ears, "through": through, "through_reason": reason, "unverifiable": reasons}
    if len(passages) == 1 and reason in {"material_blocks_missing_clevis_ear", "unresolved_clevis_ear_axis"}:
        evidence["missing_ear_obstruction_mm3"] = missing_obstruction
    return {"clevis.pin_hole_diameter":[e["diameter"] for e in passages],
            "clevis.pin_hole_axis_height":[e["z"] for e in passages],
            "clevis.fork_gap":gap,"clevis.head_width":bb.xlen,
            "clevis.total_length":bb.zlen}, evidence

def socket(shape, reference, facts, config):
    bb = shape.BoundingBox()
    z_planes = [z for z,_ in planes(shape,2)]
    z_inner = max(z for z in z_planes if z < -.001)
    z_flange = min(z for z in z_planes if z >= -.001)
    axes = []
    axial = list(cylinders(shape,2))
    for p,r,b in axial:
        if abs(b.zmin-z_flange) <= .001 and abs(b.zmax-bb.zmax) <= .001 and math.hypot(*p[:2]) > 25:
            value = blockage(shape,(p[0],p[1],z_flange-.01),(0,0,1),b.zlen+.02,r-.002)
            axes.append((p[0],p[1],2*r,value))
    axes.sort()
    positions = [a[:2] for a in axes if a[3] <= 1e-5]
    radius = facts["socket.mount_hole_bcd"]["expected"]/2
    tol = facts["socket.mount_hole_bcd"]["tolerance"]
    cardinal = [(radius,0),(0,radius),(-radius,0),(0,-radius)]
    matches = [sum(math.dist(p, q) <= tol for p in positions) for q in cardinal]
    layout = len(positions) == 4 and matches == [1] * 4
    reasons = {}
    for index, axis in enumerate(axes):
        if any(math.dist(axis[:2], other[:2]) <= config["surface_dedup_mm"]
               for other in axes[:index]):
            reasons.update(dict.fromkeys(("socket.mount_hole_count", "socket.mount_hole_diameter",
                                          "socket.mount_hole_bcd", "socket.mount_hole_layout"),
                                         "ambiguous_socket_mount_axis"))
            break
    if max(matches) > 1:
        reasons["socket.mount_hole_layout"] = "ambiguous_socket_cardinal_pairing"
    z_ref = reference.BoundingBox().zmin
    disk = cq.Solid.makeCylinder(18.5,2,(0,0,z_ref))
    missing = abs(reference.intersect(disk).cut(shape).Volume())
    radii = []
    torus_extents = []
    for face in shape.Faces():
        if face.geomType() != "TORUS":
            continue
        t = BRepAdaptor_Surface(face.wrapped).Torus()
        p = t.Location().Coord()
        extent = face.BoundingBox()
        r = t.MinorRadius()
        area_ratio = face.Area()/(2*math.pi*r*(t.MajorRadius()*math.pi/2+r))
        torus_extents.append([p, r, t.MajorRadius(), extent.zmin, extent.zmax, area_ratio])
        if (math.hypot(*p[:2]) <= .001 and abs(t.Axis().Direction().Z()) >= 1-1e-8
                and abs(extent.zmin-bb.zmin)<=.001 and abs(extent.zlen-r)<=.001
                and abs(area_ratio-1) <= .001):
            radii.append(r)
    sharp = any(abs(z-bb.zmin)<=.001 for z in z_planes) and any(
        abs(b.zmin-bb.zmin)<=.001 and math.hypot(*p[:2])<=.001 for p,r,b in axial)
    if len(radii) > 1:
        reasons["socket.bottom_fillet_radius"] = "ambiguous_socket_bottom_fillet"
    return {"socket.cup_depth":bb.zmax-z_inner,"socket.flange_od":bb.xlen,
            "socket.flange_thickness":bb.zmax-z_flange,"socket.mount_hole_count":len(positions),
            "socket.mount_hole_diameter":[a[2] for a in axes],
            "socket.mount_hole_bcd":[2*math.hypot(*a[:2]) for a in axes],
            "socket.mount_hole_layout":layout,
            "socket.closed_bottom":missing<=1e-5 and abs(z_inner-bb.zmin-2)<=.001,
            "socket.bottom_fillet_radius":radii or (0 if sharp else None)}, {
                "axes":axes,"fillet_faces":torus_extents,"sharp":sharp,"floor_missing":missing,
                "unverifiable": reasons}
