"""Reproducible Phase 3 implementation LOC accounting against the frozen base."""

import ast
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[3]
BASE = "ddfa0937a73a8637f5aa1afe0e5d898a0ca38910"
PHASE3A = "2dba2cf409e6855481940ccabd0e56fa4de26322"
TAILPIECE = "stop_bar_tailpiece"


def _effective_lines(source):
    return {number for number, line in enumerate(source.splitlines(), 1)
            if line.strip() and not line.lstrip().startswith("#")}


def _effective(path):
    return len(_effective_lines(path.read_text(encoding="utf-8")))


def _changed(path, base=BASE, end=None):
    revisions = [base, end] if end else [base]
    result = subprocess.run(["git", "diff", "--unified=0", *revisions, "--", str(path)],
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


def _bucket(prefix, *, exclude=(), base=BASE, end=None):
    files = sorted(path for path in (ROOT / prefix).rglob("*.py")
                   if not any(part in exclude for part in path.relative_to(ROOT / prefix).parts))
    return {"files": len(files), "current_effective_loc": sum(_effective(path) for path in files),
            "diff": {str(path.relative_to(ROOT)): _changed(path, base, end) for path in files}}


def _core_loc(*, base=BASE, end=None):
    core = _bucket("src/cadv2", exclude=("packs", "tests"), base=base, end=end)["diff"]
    diff = {path: change for path, change in core.items() if change["added"] or change["deleted"]}
    return {"modified_files": len(diff), "diff": diff,
            **{key: sum(change[key] for change in diff.values()) for key in ("added", "deleted", "net")}}


def _definition_lines(source, names):
    spans = set()
    for node in ast.parse(source).body:
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)) and node.name in names:
            start = min((decorator.lineno for decorator in node.decorator_list), default=node.lineno)
            spans.update(range(start, node.end_lineno + 1))
        elif isinstance(node, ast.Assign) and any(
                isinstance(target, ast.Name) and target.id in names for target in node.targets):
            spans.update(range(node.lineno, node.end_lineno + 1))
    return spans & _effective_lines(source)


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
    legacy_source = legacy_path.read_text(encoding="utf-8")
    legacy_fixtures = _definition_lines(legacy_source, ("LEGACY_CASES", "LEGACY_CONFLICTS"))
    assigned = set(legacy_fixtures)
    new_tracks = {}
    legacy_tracks = {}
    for family in families:
        path = ROOT / "src/cadv2/packs" / family / "__init__.py"
        new_tracks[family] = {**_bucket(f"src/cadv2/packs/{family}"),
                              "rule_loc": len(_definition_lines(path.read_text(encoding="utf-8"),
                                                                ("validate_parameters",))),
                              "rule_loc_included_in_family_total": True}
        rules, constructor = legacy_functions[family]
        family_lines = _definition_lines(legacy_source, (rules, constructor, ir_classes[family]))
        if assigned & family_lines:
            raise ValueError(f"Overlapping legacy LOC for {family}")
        assigned.update(family_lines)
        legacy_tracks[family] = {"effective_loc": len(family_lines),
                                 "rule_loc": len(_definition_lines(legacy_source, (rules,))),
                                 "rule_loc_included_in_family_total": True}
    shared = _core_loc(end=PHASE3A)
    shared_3b = _core_loc(base=PHASE3A)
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
    shared_net = shared["net"]
    primitive_net = sum(item["net_implementation_loc"] for item in primitive_accounting)
    if shared["modified_files"] != 5 or shared_net != 47 or primitive_net != shared_net:
        raise ValueError(f"shared core LOC allocation mismatch: diff={shared_net}, allocated={primitive_net}")
    common_diff = _bucket("src/cadv2/packs", exclude=(*families, TAILPIECE))["diff"]
    common_changes = {
        path: values for path, values in common_diff.items()
        if values["added"] or values["deleted"]
    }
    common = {
        "diff": common_changes,
        "phase3_increment_loc": sum(item["net"] for item in common_changes.values()),
        "frozen_phase2_loc_excluded": sum(_effective(ROOT / path)
                                          for path in common_diff.keys() - common_changes.keys()),
    }
    legacy_effective = _effective_lines(legacy_source)
    return {
        "baseline": BASE,
        "rules": {"exclude_blank_and_comment": True, "exclude_tests": True,
                  "exclude_docs_and_json": True, "diff_base": BASE},
        "shared_core": shared,
        "new_track_common": common,
        "new_tracks": new_tracks,
        "legacy_tracks": legacy_tracks,
        "legacy_shared_implementation": {"effective_loc": len(legacy_effective - assigned)},
        "legacy_fixture_loc": len(legacy_fixtures),
        "legacy_runner_file_loc": len(legacy_effective),
        "tests": {"cadv2": _bucket("tests/cadv2"),
                  "legacy": _bucket("experiments/exp1_legacy", exclude=("runner.py", "__init__.py"))},
        "primitive_accounting": primitive_accounting,
        "phase3b": {
            "baseline": PHASE3A,
            "shared_core": shared_3b,
            "operations": ["solid.loft.v1", "profile.multi_arc_polygon.v1"],
            "trigger_family": TAILPIECE,
            "pack": {
                **_bucket(f"src/cadv2/packs/{TAILPIECE}", base=PHASE3A),
                "rule_loc": len(_definition_lines(
                    (ROOT / f"src/cadv2/packs/{TAILPIECE}/__init__.py").read_text(encoding="utf-8"),
                    ("validate_parameters",))),
                "rule_loc_included_in_family_total": True,
            },
            "tests": _bucket("tests/cadv2", base=PHASE3A),
        },
    }


def main():
    report = build_report()
    import json
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
