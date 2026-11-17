from __future__ import annotations

import json
import unittest
from unittest.mock import patch

from integration.ret006_paired_runner import (
    POOL_STATUS_BLOCKED, POOL_STATUS_CONFIRMED_OFFLINE,
    POOL_STATUS_NEEDS_CONFIRMATION, RET006OfflineOnlyError,
    RET006PairedService, run_ret006_offline_preflight,
)
from llm.contract import CONTRACT_VERSION, FORMAL_EVALUATION_ALLOWED, PROMPT_VERSION
from llm.ret006_authorization import (
    RET006_DENIED_INPUT_IDS, RET006_INPUT_IDS, RET006_MAX_HTTP,
    RET006_MAX_LOGICAL_RUNS, RET006Authorization, authorize_ret006,
)
from llm.transport import (
    COND_HTTP_5XX, FakeTransport, TransportError, TransportResponse,
)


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
