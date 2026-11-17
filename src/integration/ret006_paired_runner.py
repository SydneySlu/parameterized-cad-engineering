"""Offline-only RET-006 paired C0/C1 runner.

This implementation gate has no formal, credential, network, batch/ledger, or
CAD path. FakeTransport validates the frozen matrix and condition assembly;
live execution is intentionally a later, separately authorized change.
"""
from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path
from typing import Any

from llm.contract import FORMAL_EVALUATION_ALLOWED
from llm.prompt_loader import FROZEN_PROMPT_PATH, load_frozen_prompt
from llm.ret006_authorization import (
    RET006_BATCH_ID, RET006_CONFIG_SHA256, RET006_DENIED_INPUT_IDS, RET006_PROFILE_ID,
    RET006_INPUTS_SHA256, RET006_INPUT_IDS, RET006_LABELS_SHA256,
    RET006_MANIFEST_SHA256, RET006_MAX_ATTEMPTS_PER_RUN, RET006_MAX_HTTP,
    RET006_MAX_LOGICAL_RUNS, RET006_POOL_IDS, RET006_PROMPT_SHA256,
    RET006_CONTRACT_SHA256, RET006_TOP_K, RET006Authorization,
    authorize_ret006,
)
from llm.transport import FakeTransport
from retrieval.config import REPO_ROOT
from integration.ret005_pool_runner import (
    POOL_STATUS_BLOCKED, POOL_STATUS_NEEDS_CONFIRMATION,
    PoolRunState, _run_extraction,
)

_TASK_DIR = REPO_ROOT / "agent-work/integration/RET-006-HELDOUT-PAIRED-C0C1-20261117-01"
_INPUTS = _TASK_DIR / "model-inputs.json"
_CONFIG = REPO_ROOT / "agent-work/integration/RET-002-retrieval-baseline/retrieval-config.json"
_MANIFEST = REPO_ROOT / "agent-work/data/RET-001-retrieval-manifest/manifest-v0.jsonl"
_CONTRACT = REPO_ROOT / "src/llm/contract.py"
_POOL_IDS = RET006_POOL_IDS


class RET006OfflineOnlyError(RuntimeError):
    """Raised when anything except the exact FakeTransport path is requested."""


class RET006ArtifactError(RuntimeError):
    pass


POOL_STATUS_CONFIRMED_OFFLINE = "confirmed_offline"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_inputs() -> dict[str, str]:
    raw = _INPUTS.read_bytes()
    if hashlib.sha256(raw).hexdigest() != RET006_INPUTS_SHA256:
        raise RET006ArtifactError("RET006_INPUT_HASH_MISMATCH")
    data = json.loads(raw)
    if not isinstance(data, dict) or data.get("scope_id") != RET006_PROFILE_ID:
        raise RET006ArtifactError("RET006_INPUT_SCOPE_INVALID")
    rows = data.get("inputs")
    if not isinstance(rows, list):
        raise RET006ArtifactError("RET006_INPUT_SCHEMA_INVALID")
    result: dict[str, str] = {}
    for row in rows:
        if (not isinstance(row, dict) or set(row) != {"input_id", "request_text"}
                or type(row.get("input_id")) is not str
                or type(row.get("request_text")) is not str
                or not row["request_text"] or row["input_id"] in result):
            raise RET006ArtifactError("RET006_INPUT_SCHEMA_INVALID")
        result[row["input_id"]] = row["request_text"]
    if tuple(result) != RET006_INPUT_IDS:
        raise RET006ArtifactError("RET006_INPUT_IDS_INVALID")
    return result


def run_ret006_offline_preflight() -> dict[str, Any]:
    """Read-only integrity probe; deliberately not a formal preflight."""
    artifacts = {
        _INPUTS: RET006_INPUTS_SHA256,
        FROZEN_PROMPT_PATH: RET006_PROMPT_SHA256,
        _CONTRACT: RET006_CONTRACT_SHA256,
        _MANIFEST: RET006_MANIFEST_SHA256,
        _CONFIG: RET006_CONFIG_SHA256,
    }
    hashes = {}
    errors = []
    for path, expected in artifacts.items():
        try:
            actual = _sha256(path)
        except OSError:
            actual = None
        hashes[path.relative_to(REPO_ROOT).as_posix()] = actual
        if actual != expected:
            errors.append("artifact_hash_mismatch")
    try:
        prompt = load_frozen_prompt()
        if prompt.version != "app001-extraction.v5":
            errors.append("prompt_version_mismatch")
    except Exception:
        errors.append("prompt_unavailable")
    try:
        _load_inputs()
    except Exception:
        errors.append("inputs_invalid")
    return {
        "ok": not errors, "errors": errors, "artifact_hashes": hashes,
        "profile_id": RET006_PROFILE_ID, "batch_id": RET006_BATCH_ID,
        "planned_runs": RET006_MAX_LOGICAL_RUNS,
        "max_attempts_per_run": RET006_MAX_ATTEMPTS_PER_RUN,
        "max_http": RET006_MAX_HTTP, "labels_sha256_bound": RET006_LABELS_SHA256,
        "evaluator_labels_read": False, "formal_preflight": False,
        "formal_evaluation_allowed": FORMAL_EVALUATION_ALLOWED,
        "batch_or_ledger_created": False,
    }


def _fingerprint(state: PoolRunState) -> str:
    serialized = json.dumps(state.as_dict(), ensure_ascii=False, sort_keys=True,
                            separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


def _copy_state(state: PoolRunState) -> PoolRunState:
    return copy.deepcopy(state)


def _new_run_record(input_id: str, condition: str) -> dict[str, Any]:
    return {
        "input_id": input_id, "condition_id": condition,
        "run_status": "not_started", "attempted": False,
        "confirmation_status": "denied_by_scope" if input_id in RET006_DENIED_INPUT_IDS else "not_started",
        "cad_status": "not_run", "errors": [],
    }


class RET006PairedService:
    """In-memory matrix runner accepting only an exact FakeTransport.

    Labels are bound by frozen digest but never opened. Confirmation only
    records an in-memory decision in this phase; it cannot invoke CAD.
    """

    def __init__(self, *, auth: RET006Authorization, transport: Any):
        if type(auth) is not RET006Authorization:
            raise RET006OfflineOnlyError("RET006_AUTHORIZATION_TYPE_INVALID")
        try:
            auth.__post_init__()
        except Exception as exc:
            raise RET006OfflineOnlyError("RET006_AUTHORIZATION_INVALID") from exc
        if type(transport) is not FakeTransport or "send" in vars(transport):
            raise RET006OfflineOnlyError("RET006_OFFLINE_REQUIRES_EXACT_FAKE_TRANSPORT")
        integrity = run_ret006_offline_preflight()
        if not integrity.get("ok"):
            raise RET006ArtifactError("RET006_ARTIFACT_INTEGRITY_FAILED")
        self.auth = auth
        self.transport = transport
        self.inputs = _load_inputs()  # labels are intentionally not loaded here
        self.prompt = load_frozen_prompt()
        self.states: dict[str, PoolRunState] = {}
        self._fingerprints: dict[str, str] = {}
        self._confirmations: dict[str, bool] = {}
        self.summary: dict[str, Any] = {
            "schema_version": "ret006-paired-summary.v1",
            "profile_id": RET006_PROFILE_ID, "batch_id": RET006_BATCH_ID,
            "batch_status": "not_started", "planned_runs": RET006_MAX_LOGICAL_RUNS,
            "max_attempts_per_run": RET006_MAX_ATTEMPTS_PER_RUN,
            "max_batch_http": RET006_MAX_HTTP,
            "artifact_hashes": {
                "inputs": RET006_INPUTS_SHA256, "labels_bound_only": RET006_LABELS_SHA256,
                "prompt": RET006_PROMPT_SHA256, "contract": RET006_CONTRACT_SHA256,
                "manifest": RET006_MANIFEST_SHA256, "retrieval_config": RET006_CONFIG_SHA256,
            },
            "evaluator_labels_read": False,
            "runs": {self.auth.logical_run_id(i, c): _new_run_record(i, c)
                     for i in RET006_INPUT_IDS for c in self.auth.conditions},
        }
        self._http_attempts = 0

    def run_matrix(self) -> dict[str, PoolRunState]:
        if self.states:
            raise RET006OfflineOnlyError("RET006_MATRIX_ALREADY_STARTED")
        self.summary["batch_status"] = "running"
        try:
            for input_id in RET006_INPUT_IDS:
                for condition in self.auth.conditions:
                    run_id = self.auth.logical_run_id(input_id, condition)
                    calls_before = len(self.transport.calls)
                    state = _run_extraction(
                        run_id=run_id, condition_id=condition,
                        request_text=self.inputs[input_id], pool_sample_ids=list(self.auth.pool_ids),
                        transport=self.transport, prompt=self.prompt,
                        retrieval_top_k=self.auth.top_k,
                        max_attempts=self.auth.max_attempts_per_run,
                        prompt_query_id=input_id,
                    )
                    attempts = len(self.transport.calls) - calls_before
                    if attempts:
                        state.llm_meta["attempt_count"] = attempts
                    self._http_attempts += attempts
                    if attempts > self.auth.max_attempts_per_run or self._http_attempts > self.auth.max_http:
                        raise RET006OfflineOnlyError("RET006_BUDGET_EXCEEDED")
                    if state.llm_meta.get("candidate_source_ids") and condition == "C1":
                        if tuple(state.llm_meta["candidate_source_ids"]) != tuple(state.candidate_source_ids):
                            raise RET006OfflineOnlyError("RET006_CANDIDATE_PROVENANCE_MISMATCH")
                    if input_id in RET006_DENIED_INPUT_IDS:
                        state = _copy_state(state)
                        state.product_status = POOL_STATUS_BLOCKED
                        state.errors = list(state.errors) + [{
                            "code": "SCOPE_CAD_DENIED",
                            "message": "RET-006 scope permanently denies CAD for this input",
                        }]
                    self.states[run_id] = _copy_state(state)
                    self._fingerprints[run_id] = _fingerprint(self.states[run_id])
                    self._record_run(input_id, condition, state)
        except Exception:
            self.summary["batch_status"] = "failed"
            raise
        self.summary["http_attempts"] = self._http_attempts
        operational_failures = any(
            error.get("code") in {"TRANSPORT_EXCEPTION", "NO_RESPONSE", "PARSE_ERROR"}
            for record in self.summary["runs"].values() for error in record["errors"]
        )
        self.summary["batch_status"] = "failed" if operational_failures else "awaiting_confirmation" if any(
            state.product_status == POOL_STATUS_NEEDS_CONFIRMATION
            for state in self.states.values()
        ) else "complete"
        return {key: _copy_state(value) for key, value in self.states.items()}

    def _record_run(self, input_id: str, condition: str, state: PoolRunState) -> None:
        run_id = state.run_id
        schema_status = "not_applicable" if state.unsupported_requests else "not_run"
        schema_error_codes: list[str] = []
        if state.extracted_parameters and not state.unsupported_requests:
            try:
                from llm.projector import project_to_cad003
                from schema.set_screw_shaft_collar import validate_parameters
                projected = project_to_cad003(state.extracted_parameters)
                if not projected.ok:
                    schema_status = "reject"
                    schema_error_codes = [item.code for item in projected.errors]
                else:
                    validation = validate_parameters(projected.projected_payload)
                    schema_status = "pass" if validation.ok else "reject"
                    schema_error_codes = [item.code for item in validation.errors]
            except Exception:
                schema_status = "error"
        self.summary["runs"][run_id].update({
            "run_status": state.product_status, "attempted": bool(state.llm_meta.get("attempt_count")),
            "confirmation_status": (
                "denied_by_scope" if input_id in RET006_DENIED_INPUT_IDS else
                "pending" if state.product_status == POOL_STATUS_NEEDS_CONFIRMATION else
                "not_required"
            ),
            "decision": state.decision, "extracted_parameters": dict(state.extracted_parameters),
            "explicit_parameters": dict(state.explicit_parameters),
            "unsupported_requests": list(state.unsupported_requests),
            "candidate_source_ids": list(state.candidate_source_ids),
            "bore_d_used_for_query": state.bore_d_used_for_query,
            "reference_context_sha256": state.reference_context_sha256,
            "attempt_count": state.llm_meta.get("attempt_count", 0),
            "schema_status": schema_status,
            "schema_error_codes": schema_error_codes,
            "errors": [{"code": item.get("code", "ERROR")} for item in state.errors],
            "cad_status": "denied_by_scope" if input_id in RET006_DENIED_INPUT_IDS else "not_run",
        })

    def get_state(self, logical_run_id: str) -> PoolRunState:
        if logical_run_id not in self.states:
            raise KeyError("RET006_RUN_NOT_FOUND")
        return _copy_state(self.states[logical_run_id])

    def confirm(self, logical_run_id: str, *, confirmed: bool) -> PoolRunState:
        if type(confirmed) is not bool:
            raise ValueError("RET006_CONFIRMATION_MUST_BE_BOOL")
        state = self.states.get(logical_run_id)
        if state is None:
            raise KeyError("RET006_RUN_NOT_FOUND")
        input_id = self.summary["runs"][logical_run_id]["input_id"]
        if input_id in RET006_DENIED_INPUT_IDS:
            raise RET006OfflineOnlyError("SCOPE_CAD_DENIED")
        if self._fingerprints.get(logical_run_id) != _fingerprint(state):
            raise RET006OfflineOnlyError("RET006_CONFIRMATION_STATE_CHANGED")
        if state.product_status != POOL_STATUS_NEEDS_CONFIRMATION:
            raise RET006OfflineOnlyError("RET006_RUN_NOT_CONFIRMABLE")
        if logical_run_id in self._confirmations:
            raise RET006OfflineOnlyError("RET006_DUPLICATE_CONFIRMATION")
        self._confirmations[logical_run_id] = confirmed
        result = _copy_state(state)
        result.confirmed = confirmed
        result.confirmed_at = "offline-confirmation-recorded"
        result.product_status = POOL_STATUS_CONFIRMED_OFFLINE if confirmed else POOL_STATUS_BLOCKED
        result.pipeline_status = "not_run"
        result.errors = [] if confirmed else [{"code": "CONFIRMATION_REJECTED"}]
        self.states[logical_run_id] = _copy_state(result)
        self._fingerprints[logical_run_id] = _fingerprint(self.states[logical_run_id])
        self.summary["runs"][logical_run_id].update({
            "run_status": result.product_status,
            "confirmation_status": "confirmed" if confirmed else "declined",
            "cad_status": "not_run",
        })
        records = list(self.summary["runs"].values())
        operational_failures = any(
            error.get("code") in {"TRANSPORT_EXCEPTION", "NO_RESPONSE", "PARSE_ERROR"}
            for record in records for error in record["errors"]
        )
        all_terminal = all(record["run_status"] != "not_started" for record in records)
        any_pending = any(record["confirmation_status"] == "pending" for record in records)
        self.summary["batch_status"] = (
            "failed" if operational_failures else
            "awaiting_confirmation" if any_pending else
            "complete" if all_terminal else "running"
        )
        return _copy_state(result)


def create_ret006_service(*, transport: Any, auth: RET006Authorization | None = None) -> RET006PairedService:
    """Construct the offline-only service; there is no live-mode switch."""
    return RET006PairedService(auth=auth or authorize_ret006(), transport=transport)
