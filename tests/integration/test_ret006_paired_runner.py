from __future__ import annotations

import json
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

from integration.ret006_paired_runner import (
    POOL_STATUS_BLOCKED, POOL_STATUS_CONFIRMED_OFFLINE,
    POOL_STATUS_NEEDS_CONFIRMATION, RET006OfflineOnlyError,
    RET006PairedService, RET006PreflightError, run_ret006_offline_preflight,
    run_ret006_formal_preflight, run_ret006_paired_batch, _safe_raw_meta,
    _final_formal_batch_status,
)
from llm.contract import CONTRACT_VERSION, FORMAL_EVALUATION_ALLOWED, PROMPT_VERSION
from llm.ret006_authorization import (
    RET006_DENIED_INPUT_IDS, RET006_INPUT_IDS, RET006_MAX_HTTP,
    RET006_MAX_LOGICAL_RUNS, RET006Authorization, RET006Approval, authorize_ret006,
    RET006_BATCH_ID, RET006_PROFILE_ID, RET006_INPUTS_SHA256, RET006_LABELS_SHA256,
    RET006_PROMPT_SHA256, RET006_CONTRACT_SHA256, RET006_MANIFEST_SHA256,
    RET006_CONFIG_SHA256, RET006_MAX_ATTEMPTS_PER_RUN,
)
from llm.transport import (
    COND_HTTP_5XX, FakeTransport, PreparedRequest, TransportError, TransportResponse,
)
from llm.budget import BudgetAwareTransport, BudgetLedger, BudgetExhausted
from llm.retry import send_with_retry


def _approval(**overrides):
    values = {
        "owner_approval_basis": "owner explicitly approved this exact RET-006 batch in the current conversation",
        "batch_id": RET006_BATCH_ID, "profile_id": RET006_PROFILE_ID,
        "inputs_sha256": RET006_INPUTS_SHA256, "labels_sha256": RET006_LABELS_SHA256,
        "prompt_sha256": RET006_PROMPT_SHA256, "contract_sha256": RET006_CONTRACT_SHA256,
        "manifest_sha256": RET006_MANIFEST_SHA256,
        "retrieval_config_sha256": RET006_CONFIG_SHA256,
        "provider": "DeepSeek", "model": "deepseek-flash",
        "logical_runs": RET006_MAX_LOGICAL_RUNS,
        "max_attempts_per_run": RET006_MAX_ATTEMPTS_PER_RUN,
        "max_http": RET006_MAX_HTTP, "credentials_and_network_approved": True,
    }
    values.update(overrides)
    return RET006Approval(**values)


def _envelope(*, bore: float, width: float | None = None, second_screw: int | None = None,
              decision: str = "answer", unsupported: list[str] | None = None) -> str:
    params = {"bore_d": bore}
    if width is not None:
        params["width"] = width
    if second_screw is not None:
        params["second_screw"] = second_screw
    evidence = [
        {"field": key, "quote": str(value), "source": "user_input"}
        for key, value in params.items()
    ]
    return json.dumps({
        "contract_version": CONTRACT_VERSION, "prompt_version": PROMPT_VERSION,
        "decision": decision, "extracted_parameters": params,
        "unsupported_requests": unsupported or [], "evidence": evidence,
        "missing_fields": [], "questions": [], "confidence": None,
    })


def _transport_for_matrix() -> FakeTransport:
    transport = FakeTransport()
    fixtures = {
        RET006_INPUT_IDS[0]: _envelope(bore=24),
        RET006_INPUT_IDS[1]: _envelope(bore=30),
        RET006_INPUT_IDS[2]: _envelope(bore=70, second_screw=0),
        RET006_INPUT_IDS[3]: _envelope(bore=80, second_screw=0, decision="ask"),
        RET006_INPUT_IDS[4]: _envelope(bore=24, decision="refuse", unsupported=["H7 fit tolerance"]),
        RET006_INPUT_IDS[5]: _envelope(bore=12),
        RET006_INPUT_IDS[6]: _envelope(bore=16, width=99, decision="ask"),
        RET006_INPUT_IDS[7]: _envelope(bore=24, width=16),
    }
    # Fake fixtures repeat across conditions. The role is deterministic and
    # tests inspect paired prompt bodies to ensure only reference_context differs.
    for input_id in RET006_INPUT_IDS:
        for _condition in ("C0", "C1"):
            transport.queue_response(TransportResponse(status=200, body=fixtures[input_id]))
    return transport


def _transport_with_h08_width(width: float) -> FakeTransport:
    transport = FakeTransport()
    fixtures = [
        _envelope(bore=24), _envelope(bore=30),
        _envelope(bore=70, second_screw=0),
        _envelope(bore=80, second_screw=0, decision="ask"),
        _envelope(bore=24, decision="refuse", unsupported=["H7 fit tolerance"]),
        _envelope(bore=12), _envelope(bore=16, width=99, decision="ask"),
        _envelope(bore=24, width=width),
    ]
    for body in fixtures:
        for _condition in ("C0", "C1"):
            transport.queue_response(TransportResponse(status=200, body=body))
    return transport


class TestRET006OfflineProfile(unittest.TestCase):
    def test_profile_binds_16_runs_and_32_http_cap(self):
        auth = authorize_ret006()
        self.assertEqual(auth.max_logical_runs, 16)
        self.assertEqual(auth.max_attempts_per_run * auth.max_logical_runs, RET006_MAX_HTTP)
        self.assertEqual(len(auth.input_ids), 8)

    def test_tampered_profile_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "RET006_SCOPE_MISMATCH"):
            RET006Authorization(top_k=2)

    def test_offline_preflight_only_binds_hashes(self):
        result = run_ret006_offline_preflight()
        self.assertTrue(result["ok"], result["errors"])
        self.assertFalse(result["evaluator_labels_read"])
        self.assertFalse(result["formal_preflight"])
        self.assertFalse(result["formal_evaluation_allowed"])
        self.assertFalse(FORMAL_EVALUATION_ALLOWED)

    def test_approved_formal_preflight_is_read_only_and_exactly_bound(self):
        auth = authorize_ret006()
        approval = _approval()

        with tempfile.TemporaryDirectory() as temporary_dir:
            run_root = Path(temporary_dir) / "app001-runs"
            batch_dir = run_root / RET006_BATCH_ID
            with patch("integration.ret006_paired_runner._RUN_ROOT", run_root):
                result = run_ret006_formal_preflight(auth=auth, approval=approval)
                self.assertTrue(result["ok"], result["errors"])
                self.assertTrue(result["formal_preflight"])
                self.assertFalse(result["evaluator_labels_read"])
                self.assertFalse(result["batch_directory_exists"])
                self.assertEqual(result["planned_runs"], 16)
                self.assertEqual(result["max_http"], 32)
                self.assertFalse(run_root.exists())

                batch_dir.mkdir(parents=True)
                result = run_ret006_formal_preflight(auth=auth, approval=approval)
                self.assertFalse(result["ok"])
                self.assertTrue(result["batch_directory_exists"])
                self.assertEqual(result["errors"], ["batch_directory_already_exists"])
                self.assertEqual(list(batch_dir.iterdir()), [])

    def test_preflight_rejects_scope_mismatched_approval(self):
        from dataclasses import replace
        with self.assertRaisesRegex(ValueError, "APPROVAL_SCOPE_MISMATCH"):
            approval = replace(_approval(), max_http=33)
            run_ret006_formal_preflight(auth=authorize_ret006(), approval=approval)

    def test_live_entry_rejects_missing_or_mismatched_approval_before_credentials(self):
        with patch("integration.ret006_paired_runner.load_deepseek_environment",
                   side_effect=AssertionError("credentials must not be touched")) as loader:
            with self.assertRaisesRegex(RET006PreflightError, "OWNER_APPROVAL_REQUIRED"):
                run_ret006_paired_batch(approval=None)
            with self.assertRaisesRegex(RET006PreflightError, "OWNER_APPROVAL_REQUIRED"):
                run_ret006_paired_batch(approval=object())
            bad = _approval()
            object.__setattr__(bad, "max_http", 33)
            with self.assertRaisesRegex(RET006PreflightError, "APPROVAL_OR_SCOPE_INVALID"):
                run_ret006_paired_batch(approval=bad)
        loader.assert_not_called()

    def test_public_formal_service_constructor_rejects_before_transport(self):
        auth = authorize_ret006()
        from llm.real_transport import DeepSeekTransport
        transport = DeepSeekTransport(auth)
        ledger = type("Ledger", (), {"authorization": auth, "_batch_dir": __import__("pathlib").Path("/tmp/ret006")})()
        with self.assertRaisesRegex(RET006OfflineOnlyError,
                                    "FORMAL_CONSTRUCTION_REQUIRES_APPROVED_ENTRY"):
            RET006PairedService(auth=auth, transport=transport, formal=True,
                                ledger=ledger, batch_dir=ledger._batch_dir,
                                approval=_approval(),
                                formal_preflight={"ok": True, "formal_preflight": True})

    def test_live_entry_rejects_missing_approval_before_any_side_effect(self):
        transport = _transport_for_matrix()
        with self.assertRaisesRegex(RET006PreflightError, "OWNER_APPROVAL_REQUIRED"):
            run_ret006_paired_batch(approval=None, transport=transport)
        self.assertEqual(transport.call_count, 0)

    def test_live_entry_rejects_non_deepseek_transport_before_credentials(self):
        transport = _transport_for_matrix()
        with patch("integration.ret006_paired_runner.run_ret006_formal_preflight",
                   side_effect=AssertionError("must reject transport first")):
            with self.assertRaisesRegex(RET006PreflightError, "EXACT_FAKE_TRANSPORT"):
                run_ret006_paired_batch(
                    approval=_approval(), transport=object()
                )
        self.assertEqual(transport.call_count, 0)

    def test_raw_metadata_summary_is_redacted_and_batch_contained(self):
        body_secret = "API_KEY_SHOULD_NEVER_APPEAR"
        import os
        from pathlib import Path
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            batch = root / "work/app001-runs" / RET006_BATCH_ID
            raw = batch / "raw"
            raw.mkdir(parents=True)
            response = raw / "response.json"
            response.write_text("{}", encoding="utf-8")
            with patch("integration.ret006_paired_runner.REPO_ROOT", root), patch(
                    "integration.ret006_paired_runner._RUN_ROOT", root / "work/app001-runs"):
                allowed = _safe_raw_meta({
                    "retained": True,
                    "path": response.relative_to(root).as_posix(),
                    "body_length": 23, "saved_length": 23,
                    "body_sha256": "a" * 64, "body": body_secret,
                    "authorization": body_secret,
                })
                root_file = batch / "batch_summary.json"
                root_file.write_text("{}", encoding="utf-8")
                rejected_root = _safe_raw_meta({"retained": True,
                                                 "path": root_file.relative_to(root).as_posix()})
                outside = root / "outside.json"
                outside.write_text("{}", encoding="utf-8")
                link = raw / "escape.json"
                os.symlink(outside, link)
                rejected_link = _safe_raw_meta({"retained": True,
                                                "path": link.relative_to(root).as_posix()})
        self.assertNotIn("body", allowed)
        self.assertNotIn("authorization", allowed)
        self.assertNotIn(body_secret, json.dumps(allowed))
        for invalid in (rejected_root, rejected_link):
            self.assertFalse(invalid["retained"])
            self.assertNotIn("path", invalid)
            self.assertEqual(invalid["error"], "RAW_RETENTION_PATH_INVALID")


class TestRET006BudgetReservation(unittest.TestCase):
    def _request(self):
        return PreparedRequest(
            provider="DeepSeek", model="deepseek-flash", base_url="https://example.invalid",
            endpoint="/chat/completions", body={"model": "deepseek-flash"},
        )

    def test_each_fake_attempt_is_reserved_and_retry_exhaustion_accounted(self):
        auth = authorize_ret006()
        run_id = auth.logical_run_id(RET006_INPUT_IDS[0], "C0")
        fake = FakeTransport()
        fake.queue_error(TransportError(COND_HTTP_5XX, 503, "redacted"))
        fake.queue_error(TransportError(COND_HTTP_5XX, 503, "redacted"))
        with tempfile.TemporaryDirectory() as directory, patch.object(
                BudgetLedger, "_verify_canonical_batch_path", lambda self: None):
            ledger = BudgetLedger(Path(directory) / auth.batch_id, auth)
            ledger.acquire_lock()
            try:
                wrapped = BudgetAwareTransport(
                    fake, ledger=ledger, authorization=auth, logical_run_id=run_id,
                    provider=auth.provider, model=auth.model, adapter_run_id=run_id,
                    query_id=RET006_INPUT_IDS[0], condition_id="C0",
                )
                response, outcomes, _ = send_with_retry(
                    wrapped, self._request(), max_attempts=auth.max_attempts_per_run,
                    sleeper=lambda _seconds: None,
                )
                self.assertIsNone(response)
                self.assertEqual(len(outcomes), 2)
                data = ledger._read_ledger()
                self.assertEqual(data["total_attempts_used"], 2)
                self.assertEqual(data["run_attempts_used"][run_id], 2)
                self.assertEqual([item["outcome"] for item in data["attempts"]],
                                 ["transient_retryable", "transient_retryable"])
                ledger.record_run_result(logical_run_id=run_id, result="retry_exhausted")
                self.assertEqual(ledger._read_ledger()["run_results"][run_id], "retry_exhausted")
                with self.assertRaises(BudgetExhausted):
                    ledger.reserve_attempt(logical_run_id=run_id, provider=auth.provider,
                                          endpoint="/chat/completions")
            finally:
                ledger.release_lock()


class TestRET006FormalBatchStatus(unittest.TestCase):
    def test_formal_finalization_preserves_operational_failure_with_pending_runs(self):
        service = type("ServiceSnapshot", (), {
            "summary": {
                "batch_status": "failed",
                "runs": {
                    "H01__C0": {"confirmation_status": "pending"},
                    "H02__C0": {"confirmation_status": "not_required"},
                },
            },
        })()
        self.assertEqual(_final_formal_batch_status(service), "failed")

    def test_formal_finalization_reports_pending_only_after_successful_matrix(self):
        service = type("ServiceSnapshot", (), {
            "summary": {
                "batch_status": "awaiting_confirmation",
                "runs": {
                    "H01__C0": {"confirmation_status": "pending"},
                    "H02__C0": {"confirmation_status": "not_required"},
                },
            },
        })()
        self.assertEqual(_final_formal_batch_status(service), "awaiting_confirmation")

    def test_budget_ledger_rejects_out_of_scope_run(self):
        auth = authorize_ret006()
        with tempfile.TemporaryDirectory() as directory, patch.object(
                BudgetLedger, "_verify_canonical_batch_path", lambda self: None):
            ledger = BudgetLedger(Path(directory) / auth.batch_id, auth)
            ledger.acquire_lock()
            try:
                with self.assertRaises(BudgetExhausted):
                    ledger.reserve_attempt(logical_run_id="other-batch__C0__DeepSeek__deepseek-flash",
                                           provider=auth.provider, endpoint="/chat/completions")
                self.assertFalse((Path(directory) / auth.batch_id / "budget_ledger.json").exists())
            finally:
                ledger.release_lock()

    def test_non_exact_fake_transport_rejected_before_send(self):
        class Subclass(FakeTransport):
            def send(self, request):
                raise AssertionError("must not send")
        with self.assertRaisesRegex(RET006OfflineOnlyError, "EXACT_FAKE_TRANSPORT"):
            RET006PairedService(auth=authorize_ret006(), transport=Subclass())

    def test_instance_send_override_is_rejected_before_send(self):
        transport = FakeTransport()
        transport.send = lambda request: (_ for _ in ()).throw(AssertionError("must not send"))
        with self.assertRaisesRegex(RET006OfflineOnlyError, "EXACT_FAKE_TRANSPORT"):
            RET006PairedService(auth=authorize_ret006(), transport=transport)

    def test_artifact_integrity_mismatch_fails_before_transport_call(self):
        transport = FakeTransport()
        with patch("integration.ret006_paired_runner.run_ret006_offline_preflight",
                   return_value={"ok": False, "errors": ["artifact_hash_mismatch"]}):
            with self.assertRaisesRegex(RuntimeError, "ARTIFACT_INTEGRITY_FAILED"):
                RET006PairedService(auth=authorize_ret006(), transport=transport)
        self.assertEqual(transport.call_count, 0)


@unittest.skipUnless(run_ret006_offline_preflight()["ok"], "frozen RET-006 artifacts unavailable")
class TestRET006PairedOfflineMatrix(unittest.TestCase):
    def setUp(self):
        self.transport = _transport_for_matrix()
        self.service = RET006PairedService(auth=authorize_ret006(), transport=self.transport)

    def test_matrix_preserves_full_denominator_and_hard_denies(self):
        states = self.service.run_matrix()
        self.assertEqual(len(states), RET006_MAX_LOGICAL_RUNS)
        self.assertEqual(len(self.service.summary["runs"]), RET006_MAX_LOGICAL_RUNS)
        self.assertEqual(len(self.transport.calls), 16)
        self.assertEqual(self.service.summary["http_attempts"], 16)
        for input_id in RET006_DENIED_INPUT_IDS:
            for condition in ("C0", "C1"):
                run_id = authorize_ret006().logical_run_id(input_id, condition)
                state = states[run_id]
                self.assertEqual(state.product_status, POOL_STATUS_BLOCKED)
                self.assertIn("SCOPE_CAD_DENIED", {e["code"] for e in state.errors})
                self.assertEqual(self.service.summary["runs"][run_id]["cad_status"], "denied_by_scope")
        for input_id in set(RET006_INPUT_IDS) - set(RET006_DENIED_INPUT_IDS):
            for condition in ("C0", "C1"):
                run_id = authorize_ret006().logical_run_id(input_id, condition)
                self.assertEqual(states[run_id].product_status, POOL_STATUS_NEEDS_CONFIRMATION)

    def test_c0_c1_pair_changes_only_reference_context_and_c1_top_k_is_one(self):
        self.service.run_matrix()
        calls = self.transport.calls
        for i in range(0, len(calls), 2):
            c0_messages = calls[i].body["messages"]
            c1_messages = calls[i + 1].body["messages"]
            self.assertEqual(c0_messages[0]["content"], c1_messages[0]["content"])
            c0 = c0_messages[-1]["content"]
            c1 = c1_messages[-1]["content"]
            marker = "reference_context:\n"
            self.assertIn(marker, c0)
            self.assertIn(marker, c1)
            c0_prefix = c0.split(marker, 1)[0]
            c1_prefix = c1.split(marker, 1)[0]
            self.assertEqual(c0_prefix, c1_prefix)
            self.assertEqual(c0.split(marker, 1)[1], "null")
            context = json.loads(c1.split(marker, 1)[1])
            self.assertEqual(len(context["candidates"]), 1)
            self.assertTrue(context["note"].find("UNTRUSTED") >= 0)
            self.assertEqual(context["candidates"][0]["role"], "pool_retrieval_source_untrusted_reference")

    def test_user_explicit_width_is_not_overwritten_by_reference_and_schema_blocks_bad_width(self):
        states = self.service.run_matrix()
        valid = states[authorize_ret006().logical_run_id(RET006_INPUT_IDS[7], "C1")]
        self.assertEqual(valid.explicit_parameters["width"], 16)
        self.assertEqual(valid.extracted_parameters["width"], 16)
        invalid = states[authorize_ret006().logical_run_id(RET006_INPUT_IDS[6], "C0")]
        self.assertEqual(invalid.product_status, POOL_STATUS_BLOCKED)
        invalid_record = self.service.summary["runs"][invalid.run_id]
        self.assertIn("CATALOG_MISMATCH", invalid_record["schema_error_codes"])

    def test_reference_width_conflict_with_user_width_blocks(self):
        service = RET006PairedService(
            auth=authorize_ret006(), transport=_transport_with_h08_width(14)
        )
        states = service.run_matrix()
        conflict = states[authorize_ret006().logical_run_id(RET006_INPUT_IDS[7], "C1")]
        self.assertEqual(conflict.product_status, POOL_STATUS_BLOCKED)
        self.assertTrue(any(item.get("code") == "USER_PARAM_CONFLICT_WIDTH"
                            for item in conflict.conflicts))
        self.assertEqual(service.summary["runs"][conflict.run_id]["cad_status"], "not_run")

    def test_schema_outcome_is_recorded_independently_of_ask_and_scope_deny(self):
        service = RET006PairedService(auth=authorize_ret006(), transport=_transport_for_matrix())
        service.run_matrix()
        h04 = authorize_ret006().logical_run_id(RET006_INPUT_IDS[3], "C0")
        h05 = authorize_ret006().logical_run_id(RET006_INPUT_IDS[4], "C0")
        self.assertEqual(service.summary["runs"][h04]["decision"], "ask")
        self.assertEqual(service.summary["runs"][h04]["schema_status"], "reject")
        self.assertIn("SECOND_SCREW_CONSTRAINT", service.summary["runs"][h04]["schema_error_codes"])
        self.assertEqual(service.summary["runs"][h05]["schema_status"], "not_applicable")

    def test_each_eligible_condition_requires_separate_confirmation_and_no_cad_runs(self):
        states = self.service.run_matrix()
        input_id = RET006_INPUT_IDS[0]
        c0 = authorize_ret006().logical_run_id(input_id, "C0")
        c1 = authorize_ret006().logical_run_id(input_id, "C1")
        result = self.service.confirm(c0, confirmed=True)
        self.assertEqual(result.product_status, POOL_STATUS_CONFIRMED_OFFLINE)
        self.assertEqual(result.pipeline_status, "not_run")
        self.assertEqual(self.service.summary["runs"][c0]["confirmation_status"], "confirmed")
        self.assertEqual(self.service.summary["runs"][c1]["confirmation_status"], "pending")
        with self.assertRaisesRegex(RET006OfflineOnlyError, "RUN_NOT_CONFIRMABLE"):
            self.service.confirm(c0, confirmed=True)
        with self.assertRaisesRegex(RET006OfflineOnlyError, "SCOPE_CAD_DENIED"):
            self.service.confirm(authorize_ret006().logical_run_id(RET006_INPUT_IDS[3], "C0"), confirmed=True)

    def test_returned_state_mutation_cannot_change_confirmation_registry(self):
        self.service.run_matrix()
        run_id = authorize_ret006().logical_run_id(RET006_INPUT_IDS[0], "C0")
        leaked = self.service.get_state(run_id)
        leaked.extracted_parameters["bore_d"] = 20
        result = self.service.confirm(run_id, confirmed=True)
        self.assertEqual(result.extracted_parameters["bore_d"], 24)

    def test_malformed_response_retains_failed_run_in_denominator(self):
        transport = FakeTransport()
        for _ in range(16):
            transport.queue_response(TransportResponse(status=200, body="not-json"))
        service = RET006PairedService(auth=authorize_ret006(), transport=transport)
        states = service.run_matrix()
        self.assertEqual(len(states), 16)
        self.assertEqual(len(service.summary["runs"]), 16)
        self.assertTrue(all(record["attempted"] for record in service.summary["runs"].values()))
        self.assertTrue(all(record["run_status"] == POOL_STATUS_BLOCKED for record in service.summary["runs"].values()))
        self.assertEqual(service.summary["batch_status"], "failed")

    def test_retry_is_capped_at_two_attempts_for_a_logical_run(self):
        transport = FakeTransport()
        transport.queue_error(TransportError(COND_HTTP_5XX, 503, "temporary"))
        transport.queue_response(TransportResponse(status=200, body=_envelope(bore=24)))
        for _ in range(15):
            transport.queue_response(TransportResponse(status=200, body=_envelope(bore=24)))
        service = RET006PairedService(auth=authorize_ret006(), transport=transport)
        states = service.run_matrix()
        first_id = authorize_ret006().logical_run_id(RET006_INPUT_IDS[0], "C0")
        self.assertEqual(states[first_id].llm_meta["attempt_count"], 2)
        self.assertEqual(service.summary["runs"][first_id]["attempt_count"], 2)
        self.assertEqual(service.summary["http_attempts"], 17)
        self.assertLessEqual(service.summary["http_attempts"], RET006_MAX_HTTP)


if __name__ == "__main__":
    unittest.main()
