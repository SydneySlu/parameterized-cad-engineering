"""Verify the signed inputs and load only the execution projection."""

from pathlib import Path

from .io import DATA, ROOT, decode, frozen_file, ledger, verify, read


MANIFEST = "run-manifest-v1.json"
LABELS = "evaluator-labels-v1.json"


def _index(rows, key):
    result = {row[key]: row for row in rows}
    if len(result) != len(rows):
        raise ValueError(f"Duplicate {key}")
    return result


def manifest_at(path, assets):
    if path.name != MANIFEST:
        raise ValueError("Expected the public run manifest")
    raw = read(path.parent, path.name)
    decode(raw)
    if raw != frozen_file(MANIFEST, assets):
        raise ValueError("Run manifest does not match the signed data freeze")
    return raw


def load(manifest):
    # The ledger's pinned digest fixes all nested field whitelists and values.
    # Inputs with any changed key or value are rejected before projection.
    assets = ledger()
    raw = manifest_at(manifest, assets)
    plan = decode(raw)
    names = plan["runtime_inputs"]
    docs = {name: frozen_file(name, assets) for paths in names.values() for name in paths}
    for name in ("measurement-contract-v1.md", "scoring-contract-v1.md"):
        frozen_file(name, assets)
    candidates = _index(decode(docs["candidates-v1.json"])["samples"], "id")
    requirements = _index(decode(docs["requirements-v1.json"])["samples"], "id")
    config = decode(docs["measurement-config-v1.json"])
    references = load_references(assets, config)
    return assets, plan, docs, candidates, requirements, config, references


def load_references(assets, config):
    from cadv2.verification.references import normalized_step

    references = {}
    for row, public in zip(assets["reference_geometry"], config["reference_assets"], strict=True):
        if any(row[key] != value for key, value in public.items()):
            raise ValueError("Reference roles disagree with the asset ledger")
        raw = read(ROOT, row["path"])
        references[row["path"]] = verify(normalized_step(raw), row)
    return references


def read_labels(path, assets):
    if path.name != LABELS:
        raise ValueError("Expected the independent evaluator label file")
    raw = read(path.parent, path.name)
    row = next(item for item in assets["files"] if item["path"] == f"{DATA}/{LABELS}")
    return decode(verify(raw, row))
