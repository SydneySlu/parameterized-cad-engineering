"""Minimal isolated vertical builders used only by experiment one."""

from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import sys

import cadquery as cq
from OCP.TopoDS import (TopoDS_Shape, TopoDS_Face, TopoDS_Edge, TopoDS_Vertex,
                        TopoDS_Wire, TopoDS_Shell, TopoDS_Solid, TopoDS_Compound, TopoDS_CompSolid)

for _topods_class in (TopoDS_Shape, TopoDS_Face, TopoDS_Edge, TopoDS_Vertex,
                      TopoDS_Wire, TopoDS_Shell, TopoDS_Solid, TopoDS_Compound, TopoDS_CompSolid):
    if not hasattr(_topods_class, "HashCode"):
        _topods_class.HashCode = lambda self, ub=2147483647: id(self) % ub

ROOT = Path(__file__).resolve().parents[2]
SOURCE_ROOT = ROOT / "work/benchcad-source/benchcad-2-035f467-raw/designs"
FRAMEWORK_ROOT = ROOT / "work/benchcad-source/benchcad-2-035f467-raw/framework"
sys.path.insert(0, str(FRAMEWORK_ROOT))
from bench2.execute import execute_cq_to_step  # noqa: E402

LEGACY_CASES = {
    "slotted_din_rail": {"rail_length": 100, "rail_width": 35, "rail_height": 7.5,
                         "rail_thickness": 1, "slot_width": 6.3, "slot_length": 18,
                         "slot_count": 4, "profile_inner_width": 27, "slot_pitch": 25,
                         "side_relief": 0, "model_index": 1},
    "clevis_fork_head": {"d1": 6, "is_long": 0, "l1": 12, "d2": 6, "a": 12, "b": 6,
                         "d3": 10, "l2": 24, "l3": 31, "l4": 9},
    "speaker_pole_mount_socket": {"bore_d": 35, "cup_outer_d": 41, "flange_od": 118,
                                   "flange_t": 2, "depth": 76, "hole_d": 6.6,
                                   "hole_bcd": 82.6, "bottom_radius": 3},
}

LEGACY_CONFLICTS = {
    "slotted_din_rail": {**LEGACY_CASES["slotted_din_rail"], "slot_width": 28},
    "clevis_fork_head": {**LEGACY_CASES["clevis_fork_head"], "b": 5},
    "speaker_pole_mount_socket": {**LEGACY_CASES["speaker_pole_mount_socket"], "hole_d": 6},
}


def _load(family):
    path = SOURCE_ROOT / family / "part.py"
    sys_path = str(path.parent)
    if sys_path not in sys.path:
        sys.path.insert(0, sys_path)
    spec = spec_from_file_location(f"phase3_legacy_{family}", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _legacy_step(family, payload, step):
    source = SOURCE_ROOT / family / "part.py"
    ordered = {
        "slotted_din_rail": ("rail_length", "rail_width", "rail_height", "rail_thickness",
                             "slot_width", "slot_length", "slot_count", "profile_inner_width",
                             "slot_pitch", "side_relief"),
        "clevis_fork_head": ("d1", "is_long", "l1", "d2", "a", "b", "d3", "l2", "l3", "l4"),
        "speaker_pole_mount_socket": ("bore_d", "cup_outer_d", "flange_od", "flange_t",
                                       "depth", "hole_d", "hole_bcd", "bottom_radius"),
    }[family]
    payload_json = json.dumps([payload[key] for key in ordered])
    code = f"""
import json, runpy, sys
sys.path.insert(0, {str(source.parent)!r})
module = runpy.run_path({str(source)!r})
result = module['build'](*json.loads({payload_json!r}))
"""
    execute_cq_to_step(code, step, timeout=120)


def source_rule_errors(family, payload):
    from bench2.loader import load_family

    _part, spec = load_family(SOURCE_ROOT / family)
    values = dict(payload)
    if family == "slotted_din_rail":
        values.setdefault("model_index", 1)
    if hasattr(spec, "refine"):
        spec.refine(values, "hard", None)
    errors = list(spec.check(values))
    # Conflict inputs intentionally override the refined catalog row so the
    # isolated legacy track records the same pre-build rejection as the audit.
    if family == "slotted_din_rail" and payload.get("slot_width", 6.3) >= payload.get("profile_inner_width", 27):
        errors.append("slot_width exceeds center web")
    if family == "clevis_fork_head" and payload.get("b", 6) != 6:
        errors.append("b does not match selected catalog row")
    if family == "speaker_pole_mount_socket" and payload.get("hole_d", 6.6) <= 6:
        errors.append("hole diameter must clear M6")
    return errors


def build_legacy_shape(family, payload):
    module = _load(family)
    ordered = {
        "slotted_din_rail": ("rail_length", "rail_width", "rail_height", "rail_thickness",
                             "slot_width", "slot_length", "slot_count", "profile_inner_width",
                             "slot_pitch", "side_relief"),
        "clevis_fork_head": ("d1", "is_long", "l1", "d2", "a", "b", "d3", "l2", "l3", "l4"),
        "speaker_pole_mount_socket": ("bore_d", "cup_outer_d", "flange_od", "flange_t",
                                       "depth", "hole_d", "hole_bcd", "bottom_radius"),
    }[family]
    result = module.build(*(payload[key] for key in ordered))
    return result.val() if hasattr(result, "val") else result


def run_legacy_case(family, payload, output):
    output.mkdir(parents=True, exist_ok=True)
    errors = source_rule_errors(family, payload)
    if errors:
        return {"family": family, "rejected": True, "passed": True, "solids": 0,
                "rule_errors": errors, "build_attempted": False}
    step = output / "part.step"
    try:
        _legacy_step(family, payload, step)
    except Exception as exc:
        return {"family": family, "rejected": False, "passed": False, "solids": 0,
                "error": str(exc)}
    solid = cq.importers.importStep(str(step)).val()
    return {"family": family, "rejected": False, "passed": solid.isValid() and len(solid.Solids()) == 1,
            "solids": len(solid.Solids()), "step": str(step)}
