"""Record validated events and independently derive the frozen summary."""

from collections import Counter
from datetime import datetime, timezone
from time import perf_counter_ns
from uuid import uuid4

from .io import artifact, decode, digest, encode, read, verify, verify_failure


COUNTS = ("native_builds", "reference_builds", "measurements", "step_exports", "step_imports")
EXTERNAL = dict.fromkeys(("http_requests", "model_calls", "input_tokens", "output_tokens", "cost"), 0)
STATUSES = ("pass", "fail", "rejected", "timeout", "blocked", "unverifiable", "not_run")
CONDITIONS = ("A", "AB", "ABC", "RULE")


def slots(plan):
    return {(item["sample_id"], condition): item["family_id"]
            for item in plan["items"] for condition in item["conditions"]}


class Journal:
    def __init__(self, out, validator, environment_hash, inputs=()):
        self.path = out / "events.jsonl"
        self.validator = validator
        self.environment_hash = environment_hash
        self.inputs = list(inputs)
        self.run_id = str(uuid4())
        self.started = perf_counter_ns()

    def event(self, item, condition, stage, status, *, reason=None, elapsed_ns=0,
              evidence_id=None, requirement_id=None, bindings=(), deformation_id=None,
              outputs=(), count=None, wall_time=None):
        row = {
            "schema_version": "phase4.telemetry.v1", "run_id": self.run_id,
            "sample_id": item["sample_id"], "family_id": item["family_id"], "condition": condition,
            "requirement_id": requirement_id, "deformation_id": deformation_id,
            "evidence_id": evidence_id, "attempt": 1, "stage": stage, "status": status,
            "wall_time": wall_time or datetime.now(timezone.utc).isoformat(), "elapsed_ns": elapsed_ns,
            "reason": reason, "method_version": "phase4.brep.v1",
            "bindings": list(bindings), "environment_sha256": self.environment_hash,
            "inputs": self.inputs, "outputs": list(outputs),
            "counts": {key: int(key == count) for key in COUNTS}, "external": EXTERNAL,
        }
        self.validator.validate(row)
        with self.path.open("ab") as stream:
            stream.write(encode(row))


def verify_events(root, raw, validator, locked):
    for line in raw.splitlines():
        event = decode(line)
        validator.validate(event)
        if type(event["attempt"]) is not int or any(type(event["external"][key]) is not int for key in EXTERNAL):
            raise ValueError("Attempt and external usage fields must be integers")
        outputs = []
        for row in event["outputs"]:
            if locked.get(row["path"]) != row:
                raise ValueError("Event output is absent from the observation lock")
            outputs.append((row, verify(read(root, row["path"]), row)))
        verify_failure(event, outputs)
        if event["stage"] == "terminal" and event["status"] == "fail" and not outputs:
            raise ValueError("Failed terminal lacks geometry or failure evidence")
        yield event


def summarize(raw, events, plan, manifest_sha256):
    expected = slots(plan)
    planned, terminated, owned = set(), {}, {}
    if not events or len({(e["run_id"], e["environment_sha256"]) for e in events}) != 1:
        raise ValueError("Events must identify a single run and environment")
    counts = {key: Counter() for key in expected}
    for event in events:
        key = event["sample_id"], event["condition"]
        if expected.get(key) != event["family_id"] or key in terminated:
            raise ValueError("Unexpected event or event after terminal")
        if event["stage"] == "plan":
            if key in planned or event["status"] != "planned":
                raise ValueError("Invalid or duplicate planned slot")
            planned.add(key)
        elif key not in planned:
            raise ValueError("Event has no registered slot")
        if event["stage"] == "terminal":
            if event["status"] not in STATUSES:
                raise ValueError("Invalid terminal status")
            terminated[key] = event
        if (physical := sum(event["counts"].values())):
            evidence = event["evidence_id"]
            if physical != 1 or evidence is None or evidence in owned or event["status"] != "running":
                raise ValueError("Missing or duplicate physical action evidence")
            owned[evidence] = key
            counts[key].update(event["counts"])
    if set(terminated) != set(expected):
        raise ValueError("Missing terminal slots")
    rows = []
    for key, event in terminated.items():
        evidence = [eid for eid, owner in owned.items() if owner[0] == key[0]
                    and CONDITIONS.index(owner[1]) <= CONDITIONS.index(key[1])]
        rows.append({field: event[field] for field in ("sample_id", "condition", "status", "reason", "elapsed_ns")}
                    | {"physical_evidence_ids": evidence})
    groups = []
    for family in [*sorted(set(expected.values())), "all"]:
        for condition in CONDITIONS:
            keys = [key for key in expected if key[1] == condition and (family == "all" or expected[key] == family)]
            states = Counter(terminated[key]["status"] for key in keys)
            groups.append({"family_id": family, "condition": condition, "planned": len(keys),
                           "terminal_counts": {name: states[name] for name in STATUSES},
                           "elapsed_ns": sum(terminated[key]["elapsed_ns"] for key in keys),
                           "physical_counts": {name: sum(counts[key][name] for key in keys) for name in COUNTS}})
    return {"schema_version": "phase4.summary.v1", "run_id": events[0]["run_id"],
            "events_sha256": digest(raw), "manifest_sha256": manifest_sha256,
            "environment_sha256": events[0]["environment_sha256"], "slots": rows, "groups": groups,
            "counts": {name: sum(count[name] for count in counts.values()) for name in COUNTS},
            "external": EXTERNAL}
