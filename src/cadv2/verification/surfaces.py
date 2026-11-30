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
    slots = []
    for y, b in sides:
        if y < 0:
            continue
        opposite = [(q, ob) for q, ob in sides if q < 0 and
                    max(abs(ob.xmin-b.xmin), abs(ob.xmax-b.xmax)) < .001]
        lhs = [(p, r, eb) for p, r, eb in ends if abs(p[0] - b.xmin) < .001]
        rhs = [(p, r, eb) for p, r, eb in ends if abs(p[0] - b.xmax) < .001]
        if len(opposite) == len(lhs) == len(rhs) == 1:
            (p0,r0,b0), (p1,r1,b1) = lhs[0], rhs[0]
            x = (p0[0]+p1[0])/2
            blocked = blockage(shape, (x,0,bb.zmin-1), (0,0,1), bb.zlen+2, min(r0,r1)-.002)
            slots.append((x, y-opposite[0][0], 2*r0, 2*r1, p1[0]-p0[0]+r0+r1, b0.zlen, b1.zlen, blocked))
    slots.sort()
    return {"rail.length":bb.xlen, "rail.width":bb.ylen, "rail.height":bb.zlen,
            "rail.thickness":[t for s in slots for t in s[5:7]],
            "rail.slot_width":[w for s in slots for w in s[1:4]],
            "rail.slot_length":[s[4] for s in slots],
            "rail.slot_count":sum(s[7] <= 1e-5 for s in slots),
            "rail.slot_pitch":[b[0]-a[0] for a,b in zip(slots,slots[1:])]}, {"slots":slots}

def clevis(shape, config):
    bb = shape.BoundingBox()
    ears = {}
    for side in (-1,1):
        rows = [(p,r,b) for p,r,b in cylinders(shape,1)
                if b.zmin > bb.zmin+10 and side*(b.ymin+b.ymax) > 0]
        if len(rows) == 1:
            p,r,b = rows[0]
            ears[side] = [*p,2*r,b.ymin,b.ymax,blockage(shape,(p[0],b.ymin-.02,p[2]),(0,1,0),b.ylen+.04)]
    passages = list(ears.values())
    coaxes = len(passages) == 2 and math.hypot(passages[0][0]-passages[1][0],passages[0][2]-passages[1][2]) <= .001
    through = coaxes and max(e[-1] for e in passages) <= 1e-5 and abs(passages[0][0]) <= .001
    ys = [y for y,_ in planes(shape,1) if .1 < abs(y) < bb.ylen/2-.001]
    gap = min(y for y in ys if y>0) - max(y for y in ys if y<0)
    return {"clevis.pin_hole_diameter":[e[3] for e in passages],
            "clevis.pin_hole_axis_height":[e[2] for e in passages],
            "clevis.fork_gap":gap,"clevis.head_width":bb.xlen,
            "clevis.total_length":bb.zlen}, {"ears":ears,"through":through}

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
    layout = len(positions)==4 and all(sum(math.dist(p,q)<=tol for p in positions)==1 for q in cardinal)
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
    return {"socket.cup_depth":bb.zmax-z_inner,"socket.flange_od":bb.xlen,
            "socket.flange_thickness":bb.zmax-z_flange,"socket.mount_hole_count":len(positions),
            "socket.mount_hole_diameter":[a[2] for a in axes],
            "socket.mount_hole_bcd":[2*math.hypot(*a[:2]) for a in axes],
            "socket.mount_hole_layout":layout,
            "socket.closed_bottom":missing<=1e-5 and abs(z_inner-bb.zmin-2)<=.001,
            "socket.bottom_fillet_radius":radii or (0 if sharp else None)}, {
                "axes":axes,"fillet_faces":torus_extents,"sharp":sharp,"floor_missing":missing}
