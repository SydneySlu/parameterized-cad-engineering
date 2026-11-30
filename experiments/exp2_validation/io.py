"""Strict JSON, confined artifact reads, and atomic result publication."""

import hashlib
import json
import math
import os
import re
import stat
from pathlib import Path
from tempfile import NamedTemporaryFile

ROOT = Path(__file__).resolve().parents[2]
DATA = "agent-work/data/PHASE-4"
LEDGER_DIGEST = "9d885fd9ed1e95f1e8534f9f027bd65faf402e10ed588f750127b92e906e14c6"


def _pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def _nonfinite(token):
    raise ValueError(f"Non-finite JSON number: {token}")


def _float(token):
    number = float(token)
    return number if math.isfinite(number) else _nonfinite(token)


def _strings(value):
    if isinstance(value, dict):
        for key, item in value.items():
            _strings(key)
            _strings(item)
    elif isinstance(value, list):
        for item in value:
            _strings(item)
    elif isinstance(value, str):
        if "\x00" in value:
            raise ValueError("NUL in JSON string")
        value.encode("utf-8")


def decode(raw):
    value = json.loads(raw.decode("utf-8"), object_pairs_hook=_pairs,
                       parse_constant=_nonfinite, parse_float=_float)
    if not isinstance(value, dict):
        raise ValueError("Expected a JSON object")
    _strings(value)
    return value


def encode(doc):
    return (json.dumps(doc, sort_keys=True, allow_nan=False) + "\n").encode("utf-8")


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def path_parts(path):
    if not isinstance(path, str) or not re.fullmatch(r"[-A-Za-z0-9_.]+(?:/[-A-Za-z0-9_.]+)*", path):
        raise ValueError(f"Invalid relative artifact path: {path!r}")
    parts = path.split("/")
    if any(part in {".", ".."} for part in parts):
        raise ValueError(f"Invalid relative artifact path: {path!r}")
    return parts


def read(root, path):
    parts = path_parts(path)
    directory = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    fd = os.open(root, directory)
    try:
        for part in parts[:-1]:
            child = os.open(part, directory, dir_fd=fd)
            os.close(fd)
            fd = child
        with os.fdopen(os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd), "rb") as stream:
            if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
                raise ValueError(f"Expected a regular file: {path}")
            return stream.read()
    finally:
        os.close(fd)


def write(path, raw):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        scratch = Path(stream.name)
        try:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
            scratch.replace(path)
        finally:
            scratch.unlink(missing_ok=True)


def artifact(role, path, raw):
    path_parts(path)
    return {"role": role, "path": path, "sha256": digest(raw), "bytes": len(raw)}


def verify(raw, row):
    if len(raw) != row["bytes"] or digest(raw) != row["sha256"]:
        raise ValueError(f"Artifact does not match its frozen size and SHA-256: {row['path']}")
    return raw


def failure(out, path, status, stage, exc):
    report = {"status": status, "stage": stage, "error_type": getattr(exc, "error_type", type(exc).__name__),
              "message": str(exc) or type(exc).__name__}
    raw = encode(report)
    write(out / path, raw)
    return artifact("failure", path, raw)


def verify_failure(event, outputs):
    failures = [decode(raw) for row, raw in outputs if row["role"] == "failure"]
    if event["stage"] != "terminal":
        if failures:
            raise ValueError("Failure record outside terminal event")
        return
    if event["status"] in {"timeout", "blocked"} and not failures:
        raise ValueError("Missing terminal failure record")
    if not failures:
        return
    if len(failures) != 1 or len(outputs) != 1:
        raise ValueError("A failed worker must publish exactly one failure record")
    (report,) = failures
    if (set(report) != {"status", "stage", "error_type", "message"}
            or not all(isinstance(value, str) and value for value in report.values())
            or report["status"] != event["status"] or report["message"] != event["reason"]
            or report["status"] not in {"fail", "timeout", "blocked"}
            or report["stage"] not in {"input_validation", "rules", "build", "native",
                                       "step_export", "step_readback", "measurement", "deformation"}):
        raise ValueError("Invalid terminal failure record")


def ledger():
    raw = read(ROOT, f"{DATA}/asset-hashes-v1.json")
    if digest(raw) != LEDGER_DIGEST:
        raise ValueError("Asset ledger differs from the signed data freeze")
    return decode(raw)


def frozen_file(name, assets, *, score=False):
    path = f"{DATA}/{name}"
    row = next(item for item in assets["files"] if item["path"] == path)
    if row["access"] != "contract" and not score:
        raise PermissionError("Frozen private artifact belongs to the scoring process")
    return verify(read(ROOT, path), row)


def validators(assets):
    from jsonschema import Draft202012Validator, FormatChecker

    schema = decode(frozen_file("telemetry-schema-v1.json", assets))
    return {
        name: Draft202012Validator({"$defs": schema["$defs"], "$ref": f"#/$defs/{name}"},
                                   format_checker=FormatChecker())
        for name in ("event", "summary")
    }
