"""Compare a pinned GOPR specification subset with the local CAD v2 executor."""

from __future__ import annotations

import argparse
from hashlib import sha1, sha256
from importlib.metadata import PackageNotFoundError, version
import json
from pathlib import Path
import subprocess
import tomllib

from packaging.requirements import Requirement

from cadv2.model import ContractError, Graph, Node, Quantity, Ref

COMMIT = "efa8f167f00e95aa555ccd1f549d1a2acf757126"
PREFIX = "src/gopr/oplib/"
BLOBS = {
    "LICENSE": "5d76902285e041e54c7d3338b0de87d4987bf06d",
    "pyproject.toml": "49753b46c3aec2ab0ade3d779b8a77df8a9e709a",
    PREFIX + "ops/block/spec.yaml": "06fdd8a6b937040d4f2e6618dc2cbefcc88a069e",
    PREFIX + "ops/hole/spec.yaml": "7b63bae48c781fc3c697b1172fdf0a3af19bb1d6",
    PREFIX + "relations/on_face/spec.yaml": "a749605dde445954517d566ee1bbb3347db7eb63",
    PREFIX + "relations/through/spec.yaml": "908b3944eb145cd05cece76924858f8a8a207eab",
}

CASES = (
    ("block", None, None),
    ("blind", {"offset": (-3, 0), "depth": 3}, None),
    ("through", {"offset": (3, 0), "through": True}, None),
    ("wrong-port", {"offset": (0, 0), "depth": 3, "port": "axis"}, "GOPR_PORT_TYPE"),
    ("invalid-depth", {"offset": (0, 0), "depth": -1}, "GOPR_DEPTH"),
    ("missing-host", {"offset": (0, 0), "depth": 3, "host": ""}, "GOPR_HOST"),
)


def snapshot_specs(root: Path):
    manifest = {}
    for line in (root / "SHA256SUMS").read_text(encoding="utf-8").splitlines():
        digest, path = line.split(maxsplit=1)
        if path in manifest:
            raise ValueError(f"Duplicate manifest path: {path}")
        manifest[path] = digest
    if set(manifest) != BLOBS.keys():
        raise ValueError("Unexpected GOPR snapshot manifest contents.")
    for name, blob_id in BLOBS.items():
        payload = (root / name).read_bytes()
        header = f"blob {len(payload)}\0".encode()
        if sha256(payload).hexdigest() != manifest[name] or sha1(header + payload).hexdigest() != blob_id:
            raise ValueError(f"GOPR snapshot integrity mismatch: {name}")
    if not (root / "LICENSE").read_text(encoding="utf-8").startswith("MIT License\n"):
        raise ValueError("Expected the pinned GOPR MIT license.")
    # The frozen CAD environment has no PyYAML. macOS Ruby parses the
    # validated source files as data without loading the upstream package.
    paths = [str(root / name) for name in BLOBS if name.endswith(".yaml")]
    decoded = subprocess.check_output(
        ["/usr/bin/ruby", "-ryaml", "-rjson", "-e",
         "puts JSON.generate(ARGV.map { |p| YAML.safe_load(File.read(p)) })", *paths],
        text=True, timeout=15,
    )
    block, hole, on_face, through = json.loads(decoded)
    if (
        (block["id"], hole["id"], on_face["id"], through["id"]) != ("block", "hole", "on_face", "through")
        or block["effect"] != "add" or hole["effect"] != "cut"
        or any(block["params"][field]["unit"] != "mm" for field in ("l", "w", "h"))
        or block["params"]["ends"]["default"] != {"start": "square", "end": "square"}
        or block["ports"]["top"]["geometry"]["normal"] != [0, 0, 1]
        or (hole["params"]["d"]["unit"], hole["params"]["depth"]["unit"]) != ("mm", "mm")
        or hole["params"]["head"]["default"] != "none" or hole["params"]["bottom"]["default"] != "flat"
        or "+Z into material" not in hole["frame"]
        or "on_face" not in hole["placements"]
        or "depth" not in through["derives"] or hole["extents"]["through"] != "depth"
    ):
        raise ValueError("Pinned GOPR contract does not match the supported probe subset.")
    return manifest, block, on_face


def upstream_preflight(root: Path):
    project = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    constraints = []
    for declared in project["dependencies"]:
        requirement = Requirement(declared)
        try:
            installed = version(requirement.name)
        except PackageNotFoundError:
            installed = None
        satisfies = installed is not None and requirement.specifier.contains(installed)
        constraints.append({"declared": declared, "installed": installed, "satisfies": satisfies})
    return {
        "constraints": constraints,
        "decision": "local_contract" if any(not item["satisfies"] for item in constraints) else "spec_probe_only",
    }


def make_graph(holes=(), *, family_id="probe.block", specs=None):
    """Construct a simple block with zero or more top-faced circular cuts."""
    length, width, height, radius = 16, 12, 8, 1
    top = "top"
    allowed_hosts = {"plane"}
    port_types = {"top": "plane", "axis": "axis"}
    if specs is not None:
        block, on_face = specs
        allowed_hosts = set(on_face["host_types"])
        port_types = {name: data["type"] for name, data in block["ports"].items()}
    nodes = [
        Node("outline", "profile.polygon.v1", parameters={"points": Quantity(
            ((-length / 2, -width / 2), (length / 2, -width / 2),
             (length / 2, width / 2), (-length / 2, width / 2)), "mm")}),
        Node("base", "solid.extrude.v1", {"profile": Ref("outline")}, {"distance": Quantity(height, "mm")}),
    ]
    result = Ref("base")
    for index, hole in enumerate(holes, start=1):
        if hole.get("host", "block") != "block":
            raise ContractError("GOPR_HOST", "Hole placement requires the block host.")
        port = hole.get("port", top)
        port_type = port_types.get(port)
        if not isinstance(port_type, str) or port_type not in allowed_hosts or port != top:
            raise ContractError("GOPR_PORT_TYPE", "The probe requires the top plane port.")
        through = hole.get("through", False)
        depth = height if through else hole["depth"]
        if not 0 < depth <= height:
            raise ContractError("GOPR_DEPTH", "Depth must be positive and inside the block.")
        x, y = hole["offset"]
        profile, shaft, placed, cut = (f"hole{index}.{part}" for part in ("profile", "tool", "place", "cut"))
        # A small tool overrun separates the boolean tool from the entry face.
        clearance = 0.1
        length_mm = depth + clearance * (2 if through else 1)
        nodes.extend((
            Node(profile, "profile.circle.v1", parameters={"radius": Quantity(radius, "mm")}),
            Node(shaft, "solid.extrude.v1", {"profile": Ref(profile)}, {"distance": Quantity(length_mm, "mm")}),
            Node(placed, "shape.transform.v1", {"shape": Ref(shaft)}, {
                "axis": Quantity((1, 0, 0), "1"), "angle": Quantity(180, "deg"),
                "translation": Quantity((x, y, height + clearance), "mm"),
            }),
            Node(cut, "boolean.cut.v1", {"base": result, "tool": Ref(placed)}),
        ))
        result = Ref(cut)
    provenance = {"specification": f"GOPR-CAD@{COMMIT}"} if specs else {"specification": "local-v1"}
    return Graph(family_id, tuple(nodes), result, provenance=provenance)


def inspect_shape(shape, holes):
    """Measure the block and circular cuts on a constructed B-rep."""
    import cadquery as cq

    bbox = shape.BoundingBox()
    dimensions = [bbox.xlen, bbox.ylen, bbox.zlen]
    measured = []
    for face in shape.Faces():
        if face.geomType() != "CYLINDER":
            continue
        cylinder = face._geomAdaptor().Cylinder()
        center = cylinder.Location()
        box = face.BoundingBox()
        measured.append({"x": center.X(), "y": center.Y(), "diameter": 2 * cylinder.Radius(),
                         "depth": bbox.zmax - box.zmin,
                         "through": not shape.isInside(cq.Vector(center.X(), center.Y(), bbox.zmin + 0.1))})
    measurements = sorted(measured, key=lambda item: item["x"])
    expected = sorted(holes, key=lambda item: item["offset"][0])
    match = len(measurements) == len(expected)
    for hole, actual in zip(expected, measurements):
        through = hole.get("through", False)
        nominal = (*hole["offset"], 2, 8 if through else hole["depth"])
        observed = (actual["x"], actual["y"], actual["diameter"], actual["depth"])
        match &= all(abs(a - b) <= 1e-6 for a, b in zip(nominal, observed)) and actual["through"] == through
    return {"pass": match and all(abs(a - b) <= 1e-6 for a, b in zip(dimensions, (16, 12, 8))),
            "dimensions": dimensions, "holes": measurements}


def run_cases(output: Path, specs=None):
    import cadquery as cq
    from cadv2 import execute

    results = []
    for case, hole, reject in CASES:
        holes = () if hole is None else (hole,)
        case_dir = output / case
        try:
            execution = execute(make_graph(holes, specs=specs), output_dir=case_dir)
        except ContractError as exc:
            results.append({"case": case, "expected_error": reject, "actual_error": exc.code,
                            "pass": exc.code == reject and not case_dir.exists()})
        except (ValueError, RuntimeError, OSError) as exc:
            results.append({"case": case, "error": type(exc).__name__, "pass": False})
        else:
            native = inspect_shape(execution.shape, holes)
            readback = inspect_shape(cq.importers.importStep(str(execution.step_path)).val(), holes)
            results.append({"case": case, "pass": reject is None and native["pass"] and readback["pass"],
                            "native": native, "readback": readback})
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--spec-root", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    manifest, block, on_face = snapshot_specs(args.spec_root)
    upstream = upstream_preflight(args.spec_root)
    result = {"source_commit": COMMIT, "source_sha256": manifest, "upstream_preflight": upstream,
              "offline_spec_mapping": run_cases(args.out / "mapping", (block, on_face)),
              "local_contract": run_cases(args.out / "local")}
    result["pass"] = all(row["pass"] for row in result["local_contract"])
    (args.out / "gopr-results.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(f"gate={upstream['decision']} local_pass={result['pass']}")
    return 0 if result["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
