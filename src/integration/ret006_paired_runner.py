"""RET-006 paired C0/C1 runner with offline and exact approved live entries.

The live entry is bound to the frozen RET-006 approval, artifact hashes, real
DeepSeek transport, and durable per-attempt budget ledger. It performs model
extraction only; CAD remains behind per-run confirmation and scope hard-denies.
"""
from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path
from typing import Any

from llm.contract import FORMAL_EVALUATION_ALLOWED
from llm.adapter import RetentionPolicy, _retain_response
from llm.budget import BudgetAwareTransport, BudgetLedger
from llm.env_loader import EnvironmentConfigurationError, load_deepseek_environment
from llm.prompt_loader import FROZEN_PROMPT_PATH, load_frozen_prompt
from llm.real_transport import DeepSeekTransport
from llm.ret006_authorization import (
    RET006_BATCH_ID, RET006_CONFIG_SHA256, RET006_CONDITIONS, RET006_DENIED_INPUT_IDS, RET006_PROFILE_ID,
    RET006_INPUTS_SHA256, RET006_INPUT_IDS, RET006_LABELS_SHA256,
    RET006_MANIFEST_SHA256, RET006_MAX_ATTEMPTS_PER_RUN, RET006_MAX_HTTP,
    RET006_MAX_LOGICAL_RUNS, RET006_POOL_IDS, RET006_PROMPT_SHA256,
    RET006_CONTRACT_SHA256, RET006_TOP_K, RET006Authorization, RET006Approval,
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
_RUN_ROOT = REPO_ROOT / "work/app001-runs"
_POOL_IDS = RET006_POOL_IDS
_FORMAL_ENTRY_TOKEN = object()


class RET006OfflineOnlyError(RuntimeError):
    """Raised when anything except the exact FakeTransport path is requested."""


class RET006ArtifactError(RuntimeError):
    pass


class RET006PreflightError(RuntimeError):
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


def validate_ret006_approval(auth: RET006Authorization, approval: RET006Approval) -> None:
    if type(auth) is not RET006Authorization:
        raise RET006PreflightError("RET006_AUTHORIZATION_TYPE_INVALID")
    if type(approval) is not RET006Approval:
        raise RET006PreflightError("RET006_OWNER_APPROVAL_REQUIRED")
    try:
        auth.__post_init__()
        approval.__post_init__()
    except Exception as exc:
        raise RET006PreflightError("RET006_APPROVAL_OR_SCOPE_INVALID") from exc
    for name in ("batch_id", "profile_id", "inputs_sha256", "labels_sha256",
                 "prompt_sha256", "contract_sha256", "manifest_sha256",
                 "retrieval_config_sha256", "provider", "model"):
        if getattr(approval, name) != getattr(auth, name):
            raise RET006PreflightError("RET006_APPROVAL_BINDING_MISMATCH")
    if (approval.logical_runs != auth.max_logical_runs
            or approval.max_attempts_per_run != auth.max_attempts_per_run
            or approval.max_http != auth.max_batch_attempts
            or approval.credentials_and_network_approved is not True):
        raise RET006PreflightError("RET006_APPROVAL_BUDGET_OR_PERMISSION_MISMATCH")


def run_ret006_formal_preflight(
    *, auth: RET006Authorization | None = None,
    approval: RET006Approval | None = None,
) -> dict[str, Any]:
    """Read-only execution gate for the exact owner-approved RET-006 batch.

    Never reads credentials, labels, or creates the batch/ledger.
    """
    auth = auth or authorize_ret006()
    validate_ret006_approval(auth, approval)
    integrity = run_ret006_offline_preflight()
    errors = list(integrity["errors"])
    batch_dir = _RUN_ROOT / auth.batch_id
    if batch_dir.exists():
        errors.append("batch_directory_already_exists")
    if auth.max_logical_runs * auth.max_attempts_per_run != auth.max_batch_attempts:
        errors.append("budget_infeasible")
    if tuple(auth.input_ids) != RET006_INPUT_IDS or len(auth.input_ids) * len(auth.conditions) != auth.max_logical_runs:
        errors.append("logical_run_matrix_mismatch")
    try:
        from integration.product_live_runner import _check_cad_runtime
        cad_runtime = _check_cad_runtime()
        if not cad_runtime.get("ok"):
            errors.append("cad_runtime_unavailable")
    except Exception:
        cad_runtime = {"ok": False}
        errors.append("cad_runtime_check_failed")
    # Retrieval identity and candidate-role gate are read-only and labels-free.
    try:
        from integration.ret005_pool_runner import _load_pool
        pool = _load_pool(list(auth.pool_ids))
        if tuple(pool.sample_ids) != tuple(auth.pool_ids):
            errors.append("retrieval_pool_identity_mismatch")
    except Exception:
        errors.append("retrieval_pool_invalid")
    return {
        "ok": not errors, "formal_preflight": True, "errors": errors,
        "profile_id": auth.profile_id, "batch_id": auth.batch_id,
        "provider": auth.provider, "model": auth.model,
        "planned_runs": auth.max_logical_runs,
        "max_attempts_per_run": auth.max_attempts_per_run,
        "max_http": auth.max_batch_attempts,
        "batch_directory_exists": batch_dir.exists(),
        "artifact_hashes": integrity["artifact_hashes"],
        "evaluator_labels_read": False,
        "labels_sha256_bound_only": auth.labels_sha256,
        "cad_runtime": cad_runtime,
        "formal_evaluation_allowed": FORMAL_EVALUATION_ALLOWED,
    }


def _fingerprint(state: PoolRunState) -> str:
    serialized = json.dumps(state.as_dict(), ensure_ascii=False, sort_keys=True,
                            separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


def _copy_state(state: PoolRunState) -> PoolRunState:
    return copy.deepcopy(state)


def _safe_raw_meta(meta: Any) -> dict[str, Any] | None:
    if not isinstance(meta, dict):
        return None
    allowed = {"retained", "path", "body_length", "saved_length", "body_sha256",
               "truncated", "retention_failed", "error"}
    safe = {key: meta[key] for key in allowed if key in meta}
    candidate = safe.get("path")
    if candidate is not None:
        try:
            candidate_path = Path(candidate)
            if candidate_path.is_absolute() or ".." in candidate_path.parts:
                raise ValueError
            resolved = (REPO_ROOT / candidate_path).resolve(strict=True)
            resolved.relative_to((_RUN_ROOT / RET006_BATCH_ID / "raw").resolve())
        except (OSError, ValueError):
            safe.pop("path", None)
            safe["retained"] = False
            safe["retention_failed"] = True
            safe["error"] = "RAW_RETENTION_PATH_INVALID"
    return safe


def _new_run_record(input_id: str, condition: str) -> dict[str, Any]:
    return {
        "input_id": input_id, "condition_id": condition,
        "run_status": "not_started", "attempted": False,
        "confirmation_status": "denied_by_scope" if input_id in RET006_DENIED_INPUT_IDS else "not_started",
        "cad_status": "not_run", "errors": [],
    }


def _final_formal_batch_status(service: "RET006PairedService") -> str:
    """Finalize status without erasing operational failures from run_matrix()."""
    status = service.summary.get("batch_status")
    if status == "failed":
        return "failed"
    records = service.summary.get("runs", {}).values()
    if any(record.get("confirmation_status") == "pending" for record in records):
        return "awaiting_confirmation"
    return "complete"


class RET006PairedService:
    """In-memory matrix runner accepting only an exact FakeTransport.

    Labels are bound by frozen digest but never opened. Confirmation only
    records an in-memory decision in this phase; it cannot invoke CAD.
    """

    def __init__(self, *, auth: RET006Authorization, transport: Any,
                 formal: bool = False, ledger: BudgetLedger | None = None,
                 batch_dir: Path | None = None,
                 approval: RET006Approval | None = None,
                 formal_preflight: dict[str, Any] | None = None,
                 _entry_token: object | None = None):
        if type(auth) is not RET006Authorization:
            raise RET006OfflineOnlyError("RET006_AUTHORIZATION_TYPE_INVALID")
        try:
            auth.__post_init__()
        except Exception as exc:
            raise RET006OfflineOnlyError("RET006_AUTHORIZATION_INVALID") from exc
        if not formal and (type(transport) is not FakeTransport or "send" in vars(transport)):
            raise RET006OfflineOnlyError("RET006_OFFLINE_REQUIRES_EXACT_FAKE_TRANSPORT")
        if formal and _entry_token is not _FORMAL_ENTRY_TOKEN:
            raise RET006OfflineOnlyError("RET006_FORMAL_CONSTRUCTION_REQUIRES_APPROVED_ENTRY")
        if formal and (type(transport) is not DeepSeekTransport or ledger is None or batch_dir is None):
            raise RET006OfflineOnlyError("RET006_FORMAL_TRANSPORT_NOT_LEDGER_BOUND")
        if formal:
            validate_ret006_approval(auth, approval)
            if (not isinstance(formal_preflight, dict)
                    or formal_preflight.get("ok") is not True
                    or formal_preflight.get("formal_preflight") is not True
                    or formal_preflight.get("batch_id") != auth.batch_id):
                raise RET006OfflineOnlyError("RET006_FORMAL_PREFLIGHT_REQUIRED")
        if formal and transport.authorization is not auth:
            raise RET006OfflineOnlyError("RET006_FORMAL_AUTHORIZATION_MISMATCH")
        if formal:
            expected_batch_dir = (_RUN_ROOT / RET006_BATCH_ID).resolve()
            if (ledger.authorization is not auth
                    or ledger._batch_dir.resolve() != expected_batch_dir
                    or Path(batch_dir).resolve() != expected_batch_dir):
                raise RET006OfflineOnlyError("RET006_FORMAL_LEDGER_BINDING_MISMATCH")
        integrity = run_ret006_offline_preflight()
        if not integrity.get("ok"):
            raise RET006ArtifactError("RET006_ARTIFACT_INTEGRITY_FAILED")
        self.auth = auth
        self.transport = transport
        self.formal = formal
        self.ledger = ledger
        self.batch_dir = batch_dir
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
                     for i in RET006_INPUT_IDS for c in RET006_CONDITIONS},
        }
        self._http_attempts = 0

    def _flush_summary(self) -> None:
        if not self.formal or self.batch_dir is None:
            return
        target = self.batch_dir / "batch_summary.json"
        temporary = target.with_suffix(".json.tmp")
        temporary.write_text(json.dumps(self.summary, ensure_ascii=False, sort_keys=True,
                                        indent=2, allow_nan=False) + "\n", encoding="utf-8")
        temporary.replace(target)

    def run_matrix(self) -> dict[str, PoolRunState]:
        if self.states:
            raise RET006OfflineOnlyError("RET006_MATRIX_ALREADY_STARTED")
        self.summary["batch_status"] = "running"
        try:
            for input_id in RET006_INPUT_IDS:
                for condition in RET006_CONDITIONS:
                    run_id = self.auth.logical_run_id(input_id, condition)
                    run_transport = self.transport
                    retention_policy = None
                    if self.formal:
                        self.transport._diagnostic_retainer = lambda body, rid=run_id, iid=input_id: _retain_response(
                            body, rid, iid,
                            RetentionPolicy(retain_raw=True,
                                            base_dir=f"work/app001-runs/{RET006_BATCH_ID}/raw"),
                        )
                        run_transport = BudgetAwareTransport(
                            self.transport, ledger=self.ledger, authorization=self.auth,
                            logical_run_id=run_id, provider=self.auth.provider, model=self.auth.model,
                            adapter_run_id=run_id, query_id=input_id, condition_id=condition,
                        )
                        retention_policy = RetentionPolicy(
                            retain_raw=True,
                            base_dir=f"work/app001-runs/{RET006_BATCH_ID}/raw",
                        )
                    calls_before = (len(self.transport.calls) if not self.formal
                                    else len(run_transport.attempt_numbers))
                    state = _run_extraction(
                        run_id=run_id, condition_id=condition,
                        request_text=self.inputs[input_id], pool_sample_ids=list(self.auth.pool_ids),
                        transport=run_transport, prompt=self.prompt,
                        retrieval_top_k=self.auth.top_k,
                        max_attempts=self.auth.max_attempts_per_run,
                        prompt_query_id=input_id,
                        raw_retention_policy=retention_policy,
                    )
                    attempts = ((len(self.transport.calls) - calls_before) if not self.formal
                                else len(run_transport.attempt_numbers) - calls_before)
                    if attempts:
                        state.llm_meta["attempt_count"] = attempts
                    self._http_attempts += attempts
                    self.summary["http_attempts"] = self._http_attempts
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
                    if self.formal:
                        error_codes = {item.get("code") for item in state.errors}
                        result = (
                            "success" if state.product_status == POOL_STATUS_NEEDS_CONFIRMATION else
                            "retry_exhausted" if "NO_RESPONSE" in error_codes else
                            "non_retryable_error" if state.product_status in {"error", "failed"} else
                            "blocked"
                        )
                        self.ledger.record_run_result(logical_run_id=run_id, result=result)
                    self._flush_summary()
        except Exception:
            self.summary["batch_status"] = "failed"
            self.summary["http_attempts"] = self._http_attempts
            self._flush_summary()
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
        self._flush_summary()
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
            "raw_retention": _safe_raw_meta(state.raw_retention_meta),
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


def run_ret006_paired_batch(
    *, approval: RET006Approval,
    authorization: RET006Authorization | None = None,
    transport: Any = None,
) -> tuple[RET006PairedService | None, dict[str, Any]]:
    """Run the single approved live batch, or an explicitly injected FakeTransport test.

    ``transport=None`` is the only production live path. Credentials are loaded
    only after exact authorization, approval, and read-only preflight pass.
    This function executes extraction only; it never enters CAD.
    """
    auth = authorization or authorize_ret006()
    validate_ret006_approval(auth, approval)
    formal = transport is None
    if not formal and type(transport) is not FakeTransport:
        raise RET006PreflightError("RET006_OFFLINE_REQUIRES_EXACT_FAKE_TRANSPORT")
    if not formal and "send" in vars(transport):
        raise RET006PreflightError("RET006_OFFLINE_TRANSPORT_OVERRIDE_FORBIDDEN")
    preflight = run_ret006_formal_preflight(auth=auth, approval=approval)
    if not preflight["ok"]:
        return None, {"preflight": preflight, "batch_status": "not_started"}
    if not formal:
        service = RET006PairedService(auth=auth, transport=transport)
        service.run_matrix()
        return service, {"preflight": preflight, "batch_status": service.summary["batch_status"],
                         "http_attempts": service.summary.get("http_attempts", 0)}

    service: RET006PairedService | None = None
    try:
        load_deepseek_environment(repo_root=REPO_ROOT)
    except EnvironmentConfigurationError as exc:
        raise RET006PreflightError("RET006_CREDENTIALS_UNAVAILABLE") from exc

    batch_dir = _RUN_ROOT / auth.batch_id
    batch_dir.mkdir(parents=False, exist_ok=False)
    summary = {
        "schema_version": "ret006-paired-summary.v1",
        "profile_id": auth.profile_id, "batch_id": auth.batch_id,
        "provider": auth.provider, "model": auth.model,
        "batch_status": "initializing", "planned_runs": auth.max_logical_runs,
        "max_attempts_per_run": auth.max_attempts_per_run,
        "max_batch_http": auth.max_batch_attempts,
        "artifact_hashes": {
            "inputs": auth.inputs_sha256, "labels_bound_only": auth.labels_sha256,
            "prompt": auth.prompt_sha256, "contract": auth.contract_sha256,
            "manifest": auth.manifest_sha256,
            "retrieval_config": auth.retrieval_config_sha256,
        },
        "evaluator_labels_read": False, "http_attempts": 0,
        "runs": {auth.logical_run_id(input_id, condition): _new_run_record(input_id, condition)
                 for input_id in auth.input_ids for condition in auth.conditions},
    }
    summary_path = batch_dir / "batch_summary.json"
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, sort_keys=True,
                                       indent=2) + "\n", encoding="utf-8")
    ledger: BudgetLedger | None = None
    try:
        ledger = BudgetLedger(batch_dir, auth)
        ledger.acquire_lock()
        real_transport = DeepSeekTransport(authorization=auth)
        service = RET006PairedService(auth=auth, transport=real_transport, formal=True,
                                      ledger=ledger, batch_dir=batch_dir, approval=approval,
                                      formal_preflight=preflight,
                                      _entry_token=_FORMAL_ENTRY_TOKEN)
        service.summary.update(summary)
        service.summary["batch_status"] = "running"
        service._flush_summary()
        service.run_matrix()
        ledger_data = ledger._read_ledger()
        service.summary["http_attempts"] = ledger_data["total_attempts_used"]
        service.summary["batch_status"] = _final_formal_batch_status(service)
        service._flush_summary()
        return service, {"preflight": preflight,
                         "batch_status": service.summary["batch_status"],
                         "http_attempts": service.summary["http_attempts"]}
    except Exception:
        failed_summary = service.summary if service is not None else summary
        failed_summary["batch_status"] = "aborted"
        try:
            temporary = summary_path.with_suffix(".json.tmp")
            temporary.write_text(json.dumps(failed_summary, ensure_ascii=False, sort_keys=True,
                                            indent=2) + "\n", encoding="utf-8")
            temporary.replace(summary_path)
        except OSError:
            pass
        raise
    finally:
        if ledger is not None:
            ledger.release_lock()
