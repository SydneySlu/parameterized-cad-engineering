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


def build_report():
    families = ("slotted_din_rail", "clevis_fork_head", "speaker_pole_mount_socket")
    legacy_functions = {
        "slotted_din_rail": ("build_rail_ir", "build_rail"),
        "clevis_fork_head": ("build_clevis_ir", "build_clevis"),
        "speaker_pole_mount_socket": ("build_socket_ir", "build_socket"),
    }
    legacy_path = ROOT / "experiments/exp1_legacy/runner.py"
    new_tracks = {}
    legacy_tracks = {}
    for family in families:
        path = ROOT / "src/cadv2/packs" / family / "__init__.py"
        new_tracks[family] = {**_bucket(f"src/cadv2/packs/{family}"),
                              "rule_loc": _function_loc(path, ("validate_parameters",)),
                              "rule_loc_included_in_family_total": True}
        legacy_tracks[family] = {"effective_loc": _function_loc(legacy_path, legacy_functions[family]),
                                 "rule_loc": _function_loc(legacy_path, tuple(name for name in legacy_functions[family] if name.endswith("_ir"))),
                                 "rule_loc_included_in_family_total": True}
    shared = _bucket("src/cadv2", exclude=("packs", "tests"))
    shared["modified_files"] = sum(1 for change in shared["diff"].values()
                                   if change["added"] or change["deleted"])
    return {
        "baseline": BASE,
        "rules": {"exclude_blank_and_comment": True, "exclude_tests": True,
                  "exclude_docs_and_json": True, "diff_base": BASE},
        "shared_core": shared,
        "new_tracks": new_tracks,
        "legacy_tracks": legacy_tracks,
        "legacy_shared_implementation": {"effective_loc": _function_loc(legacy_path, ("run_legacy_case",))},
        "tests": {"cadv2": _bucket("tests/cadv2"),
                  "legacy": {"file": "experiments/exp1_legacy/test_legacy_smoke.py",
                             "effective_loc": _effective(ROOT / "experiments/exp1_legacy/test_legacy_smoke.py")}},
        "primitive_accounting": [
            {"operation": "boolean.union.v1", "trigger_families": families,
             "implementation_files": ["src/cadv2/backend.py", "src/cadv2/registry.py", "src/cadv2/packs/_simple.py"]},
            {"operation": "boolean.intersect.v1", "trigger_families": ["clevis_fork_head"],
             "implementation_files": ["src/cadv2/backend.py", "src/cadv2/registry.py", "src/cadv2/packs/_simple.py"]},
            {"operation": "profile.arc_polygon.v1", "trigger_families": ["clevis_fork_head", "speaker_pole_mount_socket"],
             "implementation_files": ["src/cadv2/backend.py", "src/cadv2/registry.py", "src/cadv2/packs/_simple.py", "src/cadv2/validate.py", "src/cadv2/serialization.py"]},
            {"operation": "solid.loft.v1", "trigger_families": ["stop_bar_tailpiece"], "status": "deferred_until_gate2_release"},
        ],
    }


def main():
    report = build_report()
    import json
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
