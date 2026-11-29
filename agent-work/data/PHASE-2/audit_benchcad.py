"""Reproduce the Phase 2 BenchCAD eligibility audit using the frozen raw snapshot."""

from __future__ import annotations

import argparse
import hashlib
import inspect
import json
import math
import os
import platform
import subprocess
import sys
import tempfile
from importlib.metadata import version
from pathlib import Path

import cadquery as cq
import numpy as np
from OCP.BRepAdaptor import BRepAdaptor_Surface


ROOT = Path(__file__).resolve().parents[3]
COMMIT = "035f467142888edfd0bd7cd73906f9b155c8f43c"
SOURCE = ROOT / "work/benchcad-source/benchcad-2-035f467-raw"
POSITION_TOL_MM = 0.001
VOLUME_REL_TOL = 1e-4
CLI_TIMEOUT_SECONDS = 180
CASE_TIMEOUT_SECONDS = 120
EXPECTED_RUNTIME = {
    "platform": "Darwin-arm64",
    "python": "3.11.18",
    "cadquery": "2.3.0",
    "cadquery-ocp": "7.9.3.0",
    "numpy": "1.26.4",
}

# Single independent input or catalog selector changes per pair. Other input
# fields are copied from the baseline or resolved by the frozen spec.refine.
CASES = {
    "slotted_din_rail": {
        "base": {"model_index": 0, "side_relief": 0},
        "change": {"model_index": 3},
        "conflict": {"slot_count": 3},
        "features": {"slot_count": (2, 24), "length_mm": (50, 600),
                     "width_mm": (35, 35), "height_mm": (7.5, 7.5),
                     "slot_pitch_mm": (25, 25), "slot_width_mm": (6.3, 6.3)},
    },
    "clevis_fork_head": {
        "base": {"d1": 6, "is_long": 0},
        "change": {"is_long": 1},
        "conflict": {"b": 5},
        "features": {"pin_d_mm": (6, 6), "pin_axis_z_mm": (24, 36),
                     "fork_gap_mm": (6, 6)},
    },
    "speaker_pole_mount_socket": {
        "base": {"bore_d": 35, "flange_od": 118, "flange_t": 2, "depth": 76,
                 "hole_d": 6.6, "hole_bcd": 82.6, "bottom_radius": 3},
        "change": {"depth": 95},
        "conflict": {"hole_d": 6},
        "features": {"flange_holes": (4, 4), "flange_d_mm": (118, 118),
                     "hole_d_mm": (6.6, 6.6), "bolt_circle_mm": (82.6, 82.6),
                     "cup_depth_mm": (76, 95), "bottom_closed": (True, True)},
    },
    "stop_bar_tailpiece": {
        "base": {"overall_l": 102, "stud_span": 82, "bar_w": 18, "bar_h": 12.75,
                 "tab_t": 7, "crown_r": 300, "ramp_len": 9, "string_pitch": 10.3,
                 "hole_d": 5.1, "slot_w": 8, "web_d": 3},
        "change": {"string_pitch": 10.4},
        "conflict": {"web_d": 4},
        "features": {"string_holes": (6, 6), "string_pitch_mm": (10.3, 10.4),
                     "web_d_mm": (3, 3), "entry_d_mm": (5.1, 5.1), "length_mm": (102, 102)},
    },
    "metric_plastic_cable_gland": {
        "base": {"size_index": 2, "tightened": 0},
        "change": {"tightened": 1},
        "conflict": {"overall_len": 36},
        "features": {"length_mm": (37, 34), "hex_flats_mm": (25, 25),
                     "axial_bore_mm": (13, 13)},
    },
    "minifix_cam_housing": {
        "base": {"variant": 7, "web_thickness": 1, "neck_slot_width": 3,
                 "has_markings": 0},
        "change": {"variant": 3},
        "conflict": {"housing_height": 16},
        "features": {"casting_depth_mm": (13.5, 14.5), "rim_height_mm": (0, 1)},
    },
    "single_row_deep_groove_ball_bearing": {
        "base": {"designation": 6000},
        "change": {"designation": 6001},
        "difficulty": "easy",
        "conflict": {"outer_d": 25},
        "component": "outer_ring",
        "features": {"outside_mm": (26, 28), "width_mm": (8, 8),
                     "toroidal_raceways": (1, 1)},
    },
    "t_handle_ball_lock_pin": {
        "base": {"catalog_index": 0},
        "change": {"catalog_index": 1},
        "difficulty": "easy",
        "conflict": {"pin_d": 6},
        "component": "shaft",
        "features": {"axial_length_mm": (16, 26), "shaft_d_mm": (5, 5),
                     "pockets": (2, 2), "pocket_axis_x_mm": (6, 6)},
    },
}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def repo_path(path: Path) -> str:
    return os.path.relpath(path, ROOT)


def audit_snapshot() -> dict:
    path = SOURCE / "SNAPSHOT-MANIFEST.json"
    manifest = json.loads(path.read_text(encoding="utf-8"))
    entries = {row["path"]: row for row in manifest["files"]}
    if (manifest["commit"] != COMMIT or len(entries) != 217
            or manifest["file_count_tree"] != 217 or manifest["downloaded_count"] != 217):
        raise ValueError("unexpected snapshot identity")
    verified = {}
    for relative, row in entries.items():
        blob = (SOURCE / relative).read_bytes()
        digest = hashlib.sha256(blob).hexdigest()
        git_blob = hashlib.sha1(f"blob {len(blob)}\0".encode() + blob).hexdigest()
        if digest != row["sha256"] or git_blob != row["blob_sha"] or len(blob) != row["bytes"]:
            raise ValueError(f"snapshot file differs from manifest: {relative}")
        if relative in ("LICENSE", "README.md", "docs/STATUS.md") or (
            relative.startswith(tuple(f"designs/{name}/" for name in CASES))
            and Path(relative).name in ("family.json", "part.py", "spec.py", "NOTES.md", "anchor.json")
        ):
            verified[relative] = {"sha256": digest, "git_blob": git_blob, "raw_url": row["raw_url"]}
    return {
        "status": "pass", "source": repo_path(SOURCE), "commit": COMMIT,
        "file_count": len(entries), "manifest_sha256": sha256(path), "review_files": verified,
    }


def adapt_surfaces(shape, geometry):
    return [BRepAdaptor_Surface(face.wrapped) for face in shape.Faces() if face.geomType() == geometry]


def unique(values):
    return sorted(set(round(value, 6) for value in values))


def regular_pitch(positions):
    pitches = unique(b - a for a, b in zip(positions, positions[1:]))
    return pitches[0] if len(pitches) == 1 else None


def cylinders(shape, direction):
    for surface in adapt_surfaces(shape, "CYLINDER"):
        cylinder = surface.Cylinder()
        axis = cylinder.Axis()
        if abs(abs(axis.Direction().Coord(direction)) - 1.0) < 1e-7:
            yield cylinder.Radius(), axis.Location().Coord()


def measure_rail(shape, params):
    bb = shape.BoundingBox()
    slot_walls = [(r, point) for r, point in cylinders(shape, 3) if abs(point[1]) < 1e-6]
    ends = unique(point[0] for _, point in slot_walls)
    pairs = list(zip(ends[::2], ends[1::2], strict=True))
    centers = unique((a + b) / 2 for a, b in pairs)
    widths = unique(2 * radius for radius, _ in slot_walls)
    return {"slot_count": len(centers), "length_mm": bb.xlen, "width_mm": bb.ylen,
            "height_mm": bb.zlen, "slot_pitch_mm": regular_pitch(centers),
            "slot_width_mm": widths[0] if len(widths) == 1 else None}


def measure_clevis(shape, params):
    pin_faces = [(r, point) for r, point in cylinders(shape, 2) if abs(point[0]) < 1e-6]
    pin_d = unique(2 * r for r, _ in pin_faces)
    pin_z = unique(point[2] for _, point in pin_faces)
    wall_planes = set()
    for surface in adapt_surfaces(shape, "PLANE"):
        plane = surface.Plane()
        if abs(abs(plane.Axis().Direction().Y()) - 1.0) < 1e-7:
            wall_planes.add(round(abs(plane.Location().Y()), 6))
    positive_offsets = [value for value in wall_planes if value > POSITION_TOL_MM]
    return {"pin_d_mm": pin_d[0] if len(pin_d) == 1 else None,
            "pin_axis_z_mm": pin_z[0] if len(pin_z) == 1 else None,
            "fork_gap_mm": 2 * min(positive_offsets) if positive_offsets else None}


def measure_socket(shape, params):
    bb = shape.BoundingBox()
    coaxial = []
    holes = []
    for r, (x, y, _) in cylinders(shape, 3):
        if math.hypot(x, y) < POSITION_TOL_MM:
            coaxial.append(2 * r)
        else:
            holes.append((r, x, y))
    axes = {(round(x, 6), round(y, 6)) for _, x, y in holes}
    bcds = unique(2 * math.hypot(x, y) for x, y in axes)
    diameters = unique(2 * r for r, _, _ in holes)
    axis_below = shape.isInside(cq.Vector(0, 0, bb.zmin + 0.5))
    axis_above = shape.isInside(cq.Vector(0, 0, bb.zmin + params["flange_t"] + 0.5))
    return {"flange_holes": len(axes), "flange_d_mm": max(coaxial),
            "hole_d_mm": diameters[0] if len(diameters) == 1 else None,
            "bolt_circle_mm": bcds[0] if len(bcds) == 1 else None,
            "cup_depth_mm": -bb.zmin, "bottom_closed": axis_below and not axis_above}


def measure_tailpiece(shape, params):
    # The six Y-directed stepped bores follow the longitudinal crown.
    axes = [(r, x, z) for r, (x, _, z) in cylinders(shape, 2) if abs(x) > POSITION_TOL_MM]
    positions = unique(x for _, x, _ in axes)
    radii = unique(r for r, _, _ in axes)
    return {"string_holes": len(positions), "string_pitch_mm": regular_pitch(positions),
            "web_d_mm": 2 * min(radii), "entry_d_mm": 2 * max(radii),
            "length_mm": shape.BoundingBox().xlen}


def measure_gland(shape, params):
    plane_distances = {}
    for face in shape.Faces():
        if face.geomType() != "PLANE" or face.Center().z <= 0:
            continue
        plane = BRepAdaptor_Surface(face.wrapped).Plane()
        n = plane.Axis().Direction()
        if abs(n.Z()) < 1e-7:
            distance = abs(n.X() * plane.Location().X() + n.Y() * plane.Location().Y())
            plane_distances.setdefault(round(distance, 6), {}).setdefault(
                (round(n.X(), 5), round(n.Y(), 5)), 0.0
            )
            plane_distances[round(distance, 6)][(round(n.X(), 5), round(n.Y(), 5))] += face.Area()
    # The exterior wrench faces supply six normals at a common offset from the axis.
    hex_offsets = {d: sum(normals.values()) for d, normals in plane_distances.items()
                   if len(normals) == 6}
    inner_bores = []
    for face in shape.Faces():
        if face.geomType() != "CYLINDER":
            continue
        cylinder = BRepAdaptor_Surface(face.wrapped).Cylinder()
        if (abs(abs(cylinder.Axis().Direction().Z()) - 1.0) < 1e-7
                and face.BoundingBox().zlen > 10.0):
            inner_bores.append(2 * cylinder.Radius())
    return {"length_mm": shape.BoundingBox().zlen,
            "hex_flats_mm": 2 * max(hex_offsets, key=hex_offsets.get) if hex_offsets else None,
            "axial_bore_mm": min(inner_bores) if inner_bores else None}


def measure_minifix(shape, _params):
    bb = shape.BoundingBox()
    return {"casting_depth_mm": -bb.zmin, "rim_height_mm": bb.zmax}


def measure_bearing(shape, _params):
    bb = shape.BoundingBox()
    # Chamfer and groove faces may split at the seam. Count distinct toroidal supports.
    tori = set()
    for surface in adapt_surfaces(shape, "TORUS"):
        torus = surface.Torus()
        if abs(abs(torus.Axis().Direction().Z()) - 1.0) < 1e-7:
            tori.add((round(torus.MajorRadius(), 6), round(torus.MinorRadius(), 6)))
    return {"outside_mm": bb.xlen, "width_mm": bb.zlen, "toroidal_raceways": len(tori)}


def measure_shaft(shape, _params):
    bb = shape.BoundingBox()
    centers = {tuple(round(coordinate, 6) for coordinate in surface.Sphere().Location().Coord())
               for surface in adapt_surfaces(shape, "SPHERE")}
    axes = unique(point[0] for point in centers)
    return {"axial_length_mm": bb.xlen, "shaft_d_mm": bb.ylen,
            "pockets": len(centers), "pocket_axis_x_mm": axes[0] if len(axes) == 1 else None}


MEASURE = dict(zip(CASES, (
    measure_rail, measure_clevis, measure_socket, measure_tailpiece, measure_gland,
    measure_minifix, measure_bearing, measure_shaft,
), strict=True))


def compare_feature(actual, expected) -> bool:
    if isinstance(expected, bool):
        return actual is expected
    return actual is not None and math.isclose(actual, expected, abs_tol=POSITION_TOL_MM, rel_tol=0.0)


def shape_state(shape) -> dict:
    bbox = shape.BoundingBox()
    return {"valid": shape.isValid(), "solids": len(shape.Solids()), "shells": len(shape.Shells()),
            "volume_mm3": shape.Volume(), "bounding_box_mm": [
                bbox.xmin, bbox.xmax, bbox.ymin, bbox.ymax, bbox.zmin, bbox.zmax,
            ]}


def assembly_component(result, name):
    if not isinstance(result, cq.Assembly):
        raise ValueError(f"expected named assembly component: {name}")

    def walk(node, parent):
        world = parent * node.loc
        if node.name == name and node.shapes:
            yield node.shapes, world
        for child in node.children:
            yield from walk(child, world)

    (shapes, location), = walk(result, cq.Location())
    shape, = shapes
    transform = location.wrapped.Transformation()
    matrix = [[transform.Value(i, j) for j in range(1, 5)] for i in range(1, 4)]
    return shape.moved(location), {"name": name, "world_transform": matrix,
                                   "parent_solids": len(result.toCompound().Solids())}


def export_and_measure(part, params, name, config, path, pair_index):
    build_parameters = {key: params[key] for key in inspect.signature(part.build).parameters}
    result = part.build(**build_parameters)
    if config.get("component"):
        shape, component = assembly_component(result, config["component"])
        if component["parent_solids"] <= 1:
            raise ValueError("expected a multi-body parent for the single-part slice")
    else:
        shape = result.val() if isinstance(result, cq.Workplane) else result
        component = None
    native = shape_state(shape)
    shape.exportStep(str(path))
    imported = cq.importers.importStep(str(path)).val()
    readback = shape_state(imported)
    observations = {"native": MEASURE[name](shape, params), "readback": MEASURE[name](imported, params)}
    expected = {metric: pair[pair_index] for metric, pair in config["features"].items()}
    feature_checks = {
        source: {metric: {"expected": value, "actual": observed[metric],
                          "pass": compare_feature(observed[metric], value)}
                 for metric, value in expected.items()}
        for source, observed in observations.items()
    }
    roundtrip = all(
        state["valid"] and state["solids"] == state["shells"] == 1 and state["volume_mm3"] > 0
        for state in (native, readback)
    ) and math.isclose(native["volume_mm3"], readback["volume_mm3"], rel_tol=VOLUME_REL_TOL)
    roundtrip = roundtrip and all(math.isclose(a, b, abs_tol=POSITION_TOL_MM, rel_tol=0.0)
                                 for a, b in zip(native["bounding_box_mm"], readback["bounding_box_mm"]))
    passed = roundtrip and all(row["pass"] for rows in feature_checks.values() for row in rows.values())
    return {"status": "pass" if passed else "failed", "native": native, "readback": readback,
            "roundtrip_pass": roundtrip, "feature_checks": feature_checks,
            "step": repo_path(path), "step_sha256": sha256(path), "component": component,
            "build_parameters": build_parameters}


def run_case(directory, name, case):
    # Reuse BenchCAD's pinned CQ 2.3 / OCP 7.9 shim only in the isolated worker.
    sys.path.insert(0, str(SOURCE / "framework"))
    from bench2.execute import _OCP_HASHCODE_FIX
    from bench2.loader import load_family

    exec(_OCP_HASHCODE_FIX, {})
    part, spec = load_family(SOURCE / "designs" / name)
    config = CASES[name]
    index = int(case == "mutation")
    params = dict(config["base"])
    if index:
        params.update(config["change"])
    if hasattr(spec, "refine"):
        spec.refine(params, config.get("difficulty", "hard"), np.random.default_rng(0))
    if case == "conflict":
        params.update(config["conflict"])
    errors = list(spec.check(params))
    if case == "conflict":
        result = {"status": "rejected_as_expected" if errors else "failed",
                  "build_attempted": False, "rule_errors": errors}
    elif errors:
        result = {"status": "failed", "build_attempted": False, "rule_errors": errors}
    else:
        result = {"build_attempted": True, "rule_errors": []}
        try:
            result.update(export_and_measure(part, params, name, config, directory / f"{case}.step", index))
        except Exception as error:
            result.update(status="failed", error_type=type(error).__name__, error=str(error).replace(str(ROOT), "."))
    result["parameters"] = params
    (directory / f"{case}.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")


def capture(command, cwd, env, path, timeout):
    try:
        with path.open("wb") as log:
            result = subprocess.run(command, cwd=cwd, env=env, stdout=log,
                                    stderr=subprocess.STDOUT, timeout=timeout, check=False)
        return {"status": "pass" if result.returncode == 0 else "failed",
                "exit": result.returncode, "log": repo_path(path), "log_sha256": sha256(path)}
    except subprocess.TimeoutExpired:
        return {"status": "timeout", "timeout_seconds": timeout,
                "log": repo_path(path), "log_sha256": sha256(path)}


def audit_families(output, family_names, env):
    records = {}
    with tempfile.TemporaryDirectory(dir=output, prefix="cli-tmp-") as temporary:
        bench_environment = dict(env, PYTHONPATH=str(SOURCE / "framework"), TMPDIR=temporary)
        for name in family_names:
            directory = output / name
            directory.mkdir()
            metadata = json.loads((SOURCE / "designs" / name / "family.json").read_text())
            cli = capture(
                [sys.executable, "-c", "from bench2.cli import main; main()",
                 "validate", name, "--seeds", "1"],
                SOURCE, bench_environment, directory / "cli.log", CLI_TIMEOUT_SECONDS,
            )
            records[name] = {"family_id": metadata["family"], "standard": metadata["standard"],
                             "source_description": metadata["source"], "cli": cli, "cases": {}}
            for case in ("baseline", "conflict", "mutation"):
                receipt = capture(
                    [sys.executable, __file__, "--worker", name, case, "--out", str(directory)],
                    ROOT, bench_environment, directory / f"{case}.log", CASE_TIMEOUT_SECONDS,
                )
                if receipt["status"] == "pass":
                    result = json.loads((directory / f"{case}.json").read_text())
                    receipt.update(result)
                records[name]["cases"][case] = receipt
            statuses = [receipt["status"] for receipt in records[name]["cases"].values()]
            records[name]["terminal"] = ("pass" if cli["status"] == "pass"
                                          and statuses == ["pass", "rejected_as_expected", "pass"]
                                          else "review")
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="new output directory")
    parser.add_argument("--family", choices=list(CASES), action="append")
    parser.add_argument("--worker", nargs=2, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.worker:
        run_case(args.out, *args.worker)
        return
    runtime = {"platform": f"{platform.system()}-{platform.machine()}",
               "python": platform.python_version()}
    runtime.update({package: version(package) for package in ("cadquery", "cadquery-ocp", "numpy")})
    if runtime != EXPECTED_RUNTIME:
        parser.error(f"expected the frozen runtime {EXPECTED_RUNTIME}, got {runtime}")
    output = args.out.resolve()
    if output.is_relative_to(ROOT) and not output.is_relative_to(ROOT / "work/stage2"):
        parser.error("in-repository outputs belong under the ignored work/stage2 directory")
    output.mkdir(parents=True, exist_ok=False)
    snapshot = audit_snapshot()
    family_names = args.family or list(CASES)
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    print(f"source receipts verified: {snapshot['file_count']}")
    records = audit_families(output, family_names, env)
    (output / "benchcad-results.json").write_text(json.dumps({
        "runtime": runtime, "snapshot": snapshot,
        "tolerances": {"position_mm": POSITION_TOL_MM, "volume_rel": VOLUME_REL_TOL},
        "limits": {"cli_seconds": CLI_TIMEOUT_SECONDS, "case_seconds": CASE_TIMEOUT_SECONDS},
        "plan": {name: CASES[name] for name in family_names}, "records": records,
    }, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    for name, result in records.items():
        case_statuses = ", ".join(f"{case}={row['status']}" for case, row in result["cases"].items())
        print(f"{name}: {result['terminal']} (cli={result['cli']['status']}, {case_statuses})")


if __name__ == "__main__":
    main()
