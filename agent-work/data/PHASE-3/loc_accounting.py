"""Reproducible Phase 3 implementation LOC accounting against the frozen base."""

from pathlib import Path
import subprocess
import ast

ROOT = Path(__file__).resolve().parents[3]
BASE = "ddfa0937a73a8637f5aa1afe0e5d898a0ca38910"


def _effective(path):
    return sum(1 for line in path.read_text(encoding="utf-8").splitlines()
               if line.strip() and not line.lstrip().startswith("#"))


def _changed(path):
    result = subprocess.run(["git", "diff", "--unified=0", BASE, "--", str(path)],
                            cwd=ROOT, check=True, capture_output=True, text=True)
    added = deleted = 0
    for line in result.stdout.splitlines():
        if line.startswith("+++") or line.startswith("---"):
            continue
        if line.startswith("+") and line[1:].strip() and not line[1:].lstrip().startswith("#"):
            added += 1
        elif line.startswith("-") and line[1:].strip() and not line[1:].lstrip().startswith("#"):
            deleted += 1
    return {"added": added, "deleted": deleted, "net": added - deleted}


def _bucket(prefix, *, exclude=()):
    files = [path for path in (ROOT / prefix).rglob("*.py")
             if not any(part in exclude for part in path.parts)]
    return {"files": len(files), "current_effective_loc": sum(_effective(path) for path in files),
            "diff": {str(path.relative_to(ROOT)): _changed(path) for path in files}}


def _function_loc(path, function_names):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    lines = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name in function_names:
            for number in range(node.lineno, node.end_lineno + 1):
                line = path.read_text(encoding="utf-8").splitlines()[number - 1]
                if line.strip() and not line.lstrip().startswith("#"):
                    lines.add(number)
    return len(lines)


def _class_loc(path, class_names):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    lines = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef) and node.name in class_names:
            for number in range(node.lineno, node.end_lineno + 1):
                line = path.read_text(encoding="utf-8").splitlines()[number - 1]
                if line.strip() and not line.lstrip().startswith("#"):
                    lines.add(number)
    return len(lines)


def _module_loc_excluding_functions(path, function_names):
    excluded = set()
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name in function_names:
            excluded.update(range(node.lineno, node.end_lineno + 1))
    return sum(1 for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1)
               if number not in excluded and line.strip() and not line.lstrip().startswith("#"))


def build_report():
    families = ("slotted_din_rail", "clevis_fork_head", "speaker_pole_mount_socket")
    legacy_functions = {
        "slotted_din_rail": ("build_rail_ir", "build_rail"),
        "clevis_fork_head": ("build_clevis_ir", "build_clevis"),
        "speaker_pole_mount_socket": ("build_socket_ir", "build_socket"),
    }
    ir_classes = {"slotted_din_rail": "RailIR", "clevis_fork_head": "ClevisIR",
                  "speaker_pole_mount_socket": "SocketIR"}
    legacy_path = ROOT / "experiments/exp1_legacy/runner.py"
    new_tracks = {}
    legacy_tracks = {}
    for family in families:
        path = ROOT / "src/cadv2/packs" / family / "__init__.py"
        new_tracks[family] = {**_bucket(f"src/cadv2/packs/{family}"),
                              "rule_loc": _function_loc(path, ("validate_parameters",)),
                              "rule_loc_included_in_family_total": True}
        legacy_tracks[family] = {"effective_loc": _function_loc(legacy_path, legacy_functions[family])
                                 + _class_loc(legacy_path, (ir_classes[family],)),
                                 "rule_loc": _function_loc(legacy_path, tuple(name for name in legacy_functions[family] if name.endswith("_ir"))),
                                 "rule_loc_included_in_family_total": True}
    shared = _bucket("src/cadv2", exclude=("packs", "tests"))
    shared["modified_files"] = sum(1 for change in shared["diff"].values()
                                   if change["added"] or change["deleted"])
    primitive_accounting = [
        {"operation": "boolean.union.v1", "trigger_families": families,
         "net_implementation_loc": 4, "allocation": "union kernel, dispatch and registry"},
        {"operation": "boolean.intersect.v1", "trigger_families": ["clevis_fork_head"],
         "net_implementation_loc": 4, "allocation": "intersection kernel, dispatch and registry"},
        {"operation": "profile.arc_polygon.v1",
         "trigger_families": ["clevis_fork_head", "speaker_pole_mount_socket"],
         "net_implementation_loc": 24, "allocation": "immutable profile construction, backend, registry and validation"},
        {"operation": "contract_and_registry_adaptation", "trigger_families": families,
         "net_implementation_loc": 15, "allocation": "shared dispatch, operation lookup, schema extension and compatibility adapters"},
    ]
    shared_net = sum(change["net"] for change in shared["diff"].values())
    primitive_net = sum(item["net_implementation_loc"] for item in primitive_accounting)
    if shared_net != 47 or primitive_net != shared_net:
        raise ValueError(f"shared core LOC allocation mismatch: diff={shared_net}, allocated={primitive_net}")
    return {
        "baseline": BASE,
        "rules": {"exclude_blank_and_comment": True, "exclude_tests": True,
                  "exclude_docs_and_json": True, "diff_base": BASE},
        "shared_core": shared,
        "new_track_common": _bucket("src/cadv2/packs", exclude=families),
        "new_tracks": new_tracks,
        "legacy_tracks": legacy_tracks,
        "legacy_shared_implementation": {"effective_loc": _module_loc_excluding_functions(
            legacy_path, tuple(name for values in legacy_functions.values() for name in values))},
        "tests": {"cadv2": _bucket("tests/cadv2"),
                  "legacy": {"file": "experiments/exp1_legacy/test_legacy_smoke.py",
                             "effective_loc": _effective(ROOT / "experiments/exp1_legacy/test_legacy_smoke.py")}},
        "primitive_accounting": primitive_accounting,
    }


def main():
    report = build_report()
    import json
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
