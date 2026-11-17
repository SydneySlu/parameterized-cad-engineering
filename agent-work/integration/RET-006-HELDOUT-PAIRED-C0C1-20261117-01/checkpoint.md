# RET-006 held-out paired C0/C1 — checkpoint

- Task: `RET-006-HELDOUT-PAIRED-C0C1-20261117-01`
- Status: `review` (implementation independently reviewed and owner-accepted; read-only formal preflight passed; separate live-request approval still required)
- Owner scope acceptance: `e8c2338868fa464b3681e214e907d88259b8d051` (2026-11-17)
- Implementation commit: `5d5b72b` (`feat: add RET-006 offline paired runner [RET-006]`)
- Initial scope-preparation commits: `221a3359cecea22f619ad4394cd7432043ae4ccc`, `cfdc26d5d6e4cc50f6080818777d4452afc309c2`
- Revision status: scope accepted after independent review; runner implementation must bind these exact artifacts and remain offline-only for this implementation gate
- Base: `main`/`origin/main` `d4cd61ac5cc890d5f6bea1d1e46d52e812b67736`
- Working branch: `codex/RET-006-HELDOUT-C0C1-SCOPE`
- Worktree: shared repository `/Users/syd/Desktop/参数化 cad 工程辅助设计`

## Goal and boundary

Prepare and validate a new eight-input held-out C0/C1 paired retrieval experiment after RET-005. The accepted inputs use a fixed 3-sample RET-001 `retrieval_source` pool and scope-bound RET-002 top-k=1. Owner acceptance authorized the dedicated profile and offline runner implementation only. The implementation cannot create a persisted batch/ledger, run a formal preflight, read credentials, call external network/model, or invoke CAD/STEP. `FORMAL_EVALUATION_ALLOWED=False` remains unchanged.

## Artifacts

- `scope.md`: proposed exact experimental question, pairing, sample gates, metrics, budgets, and later gates.
- `model-inputs.json`: eight new stimuli; no evaluator expectations embedded.
- `evaluator-labels.json`: separate evaluator-only expectations, bound by hash only.

## Independent review revision

- Finding addressed: prior input behavior categories overlapped earlier APP-003/APP-004/RET-004 evaluations. Inputs are unchanged, but scope wording now limits “held-out” to exact text/ID non-reuse and explicitly disclaims semantic novelty, independent behavior categories, or representativeness. The question and result claims are restricted to descriptive observations on fresh wording variants.
- Finding addressed: `expected_behavior` combined model decisions with deterministic rule/Schema and CAD safety outcomes. Labels now use distinct fields for `expected_model_decision`, `unsupported_request_identification`, `schema_rule_outcome`, and `cad_eligibility`; explicit parameter expectations remain separate. The runner must not read labels.
- Follow-up finding addressed: H04/H07 model decisions now permit `ask`/`refuse`, consistent with the frozen v5 P2-5 conflict checker; extraction fidelity and deterministic rejection remain separately scored. Scope eligible-case count corrected to five (H01, H02, H03, H06, H08).
- `model-inputs.json` is byte-for-byte unchanged; its SHA-256 remains `a4cec11482c13e29cd00a1fcae24b6a939c2dc9eafb9cff86e26f01c1cda7840`.
- Revised `evaluator-labels.json` SHA-256: `cc677cf55e3ca9fe9c321744b7b78ae4aed6387c25892df78114696ad12a10f9`.
- No implementation/profile, batch, ledger, preflight, credential access, network/model, CAD or STEP work was performed. `FORMAL_EVALUATION_ALLOWED=False` remains unchanged.

## Handoff checks performed

- Re-read RET-005 checkpoint, RET-004 scope, RET-002 config, RET-001 manifest role metadata, v5 activation manifest/prompt loader, contract constants, and historical APP-003/APP-004/RET-004 model-input files.
- Fixed pool IDs selected from `retrieval_source`: `catalog-bore-006`, `catalog-bore-020`, `catalog-bore-050`.
- Confirmed shared assembler entry points are `assemble_pool_c0` and `assemble_pool_c1`; C1 query derives from natural-language bore only. RET-001 currently has only three allowed sources, so the experiment uses top-k=1 to make retrieved candidate selection query-conditioned; RET-002 weights/config remain unchanged.
- Deterministic spot check: CAD-003 accepts bore 70 with one screw and rejects bore 80 with one screw as `SECOND_SCREW_CONSTRAINT`; explicit parser accepts bore 16 plus width 99 for deterministic Schema rejection, and detects the tested user fields.
- Scope has eight inputs, each with one queryable bore value; C0/C1 matrix is 16 logical runs, proposed cap 2 attempts/run and 32 HTTP total.
- Fixed CAD venv Python 3.11.18 rerun: every input produced exactly one user-text query bore, no explicit parser errors, and one C1 candidate from the fixed source pool; C0 context was empty. Normal H02 cm conversion, H04 threshold rejection, H07 catalog mismatch, and H08 explicit width preservation are covered by the direct deterministic probes.
- Fixed CAD venv RET-005 pool/runner/server regression suite: `159 tests, OK (skipped=1)`; `git diff --check`: passed.
- Exact-text scan across existing `agent-work/integration/**/model-inputs.json`: no stimulus text reuse. Independent review identified semantic/category overlap; revised claim is limited to fresh wording variants, not novel behavior categories.
- `git diff --check`: passed before final documentation append; rerun before commit.

## Hashes

Current exact artifact hashes:

- inputs SHA-256: `a4cec11482c13e29cd00a1fcae24b6a939c2dc9eafb9cff86e26f01c1cda7840`
- evaluator-labels SHA-256: `cc677cf55e3ca9fe9c321744b7b78ae4aed6387c25892df78114696ad12a10f9`
- prompt: `18cc180fca975da89ed01e10b750ecf023cf800a30e84f99664191ede2faafe9`
- contract: `6e7c6022325273cedb5a0ba637c6165fd4237b16f63e362bb6844c5029a11d66`
- RET-002 config: `424322f51da78df2a154043d284d307ae285c7d2a2cb659f5517a6ecb847cfc5`
- RET-001 manifest: `b7b6c737ec19986d005f3a2df3904929b1e05bb85d0efc35e6110112b2e7f297`

## Unresolved / next

- Independent read-only review must verify the implementation, frozen bindings, C0/C1 prompt fairness, error/denominator handling, label isolation, hard CAD denies and offline-only boundary.
- If review passes, owner acceptance of the exact implementation commit/hash is required before any formal preflight can be considered. Live execution requires a separate exact-batch approval.

## Profile/runner implementation checkpoint

- Added `src/llm/ret006_authorization.py`, a frozen `ret006-heldout-paired.v1` profile binding the accepted inputs/labels/prompt/contract/RET-001 manifest/RET-002 config hashes, fixed three-sample retrieval pool, top-k=1, 16 logical runs, two attempts per run and 32 HTTP ceiling.
- Added `src/integration/ret006_paired_runner.py`, an offline-only FakeTransport service with a prefilled 16-run denominator, bounded retry use, label-hash binding without opening labels, distinct C0/C1 assembly, per-run confirmation registry, copied states/fingerprints, and H04/H05/H07 scope-level CAD denial. Confirmation records offline intent only and cannot call the pipeline. Its integrity helper is explicitly `run_ret006_offline_preflight`; no formal preflight or batch files are created.
- Extended the shared RET-005 extraction helper with optional retrieval top-k, attempt limit and paired visible query ID. Defaults preserve RET-005 behavior. RET-006 uses the same user-visible query ID for C0/C1 so rendered prompts differ only in the reference-context slot.
- Added 14 RET-006 tests covering the frozen profile, artifact hashes, exact FakeTransport enforcement (including instance send override), all 16 logical runs, C0/C1 prompt equality outside reference context, top-k=1, user-width preservation/conflict blocking, independent Schema results, hard CAD deny, separate confirmation, state mutation, malformed output and the retry ceiling.
- Fixed CAD venv: Python 3.11.18. `py_compile` passed. Combined RET-006 + RET-005 pool/runner/server + RET-004 paired + conditions/retry + retrieval baseline suite: 256 tests passed, 1 existing skip. `git diff --check` passed. Deprecation warnings from existing CadQuery/nptyping dependencies appeared; no test failures.
- Not run: full repository suite, formal preflight, credential access, external network/LLM, persisted batch/ledger, CAD/STEP. `FORMAL_EVALUATION_ALLOWED=False` remains unchanged. No scope artifact or historical batch was modified.
- Current gate: implementation is `review`; independent read-only review is required. After that, the owner must accept the exact implementation commit/hash before any formal preflight may be considered. Live requests still need separate explicit authorization.

## Review follow-up: enforce artifact integrity at runner construction

- Finding addressed: `RET006PairedService` now calls the read-only `run_ret006_offline_preflight()` artifact-integrity helper during construction, after exact auth/transport checks and before loading inputs or allowing any run. Any mismatched frozen input/prompt/contract/RET-002 config/RET-001 manifest fails construction with `RET006_ARTIFACT_INTEGRITY_FAILED`.
- This helper is not a formal preflight: it does not read labels, credentials, check/create the batch directory or ledger, access network/model, or invoke CAD. The labels digest remains bound as a constant only.
- Added a regression test that forces artifact mismatch and confirms construction fails with `transport.call_count == 0`.
- Validation after the fix: fixed CAD venv RET-006 + RET-005 pool/runner/server + RET-004 paired + conditions/retry + retrieval baseline: `257 tests, OK (skipped=1)`; `py_compile` and `git diff --check` passed. Existing CadQuery/nptyping dependency deprecation warnings were emitted.
- Frozen inputs, labels, prompt, contract, RET-002 config, and RET-001 manifest hashes were rechecked and match the accepted scope. Labels remain unread by the runner.
- Normal/failure evidence: the offline matrix tests still exercise valid C0/C1 runs and hard-denied/schema boundary cases; the new integrity-mismatch test proves service construction raises `RET006_ARTIFACT_INTEGRITY_FAILED` before any FakeTransport call (`call_count == 0`). No CAD path is available in this implementation.
- Not run: full repository suite, formal preflight, credential access, external network/LLM, persisted batch/ledger, CAD/STEP. `FORMAL_EVALUATION_ALLOWED=False` remains unchanged. No scope artifact or historical batch was modified.
- Status remains `review`; after independent re-review and owner acceptance of the exact implementation hash, formal preflight can be considered as a separate gate.

## Formal preflight (read-only)

- Owner accepted implementation HEAD `b1b0e13527a08e39635724e21177aabe91587fff` and authorized proceeding to formal preflight.
- Result: `pass`. The exact profile was valid; all six frozen hashes matched; prompt version loaded; RET-002 config and RET-001 manifest identities matched; the candidate pool was exactly the three frozen `retrieval_source` IDs and top-k=1; computed budget was 16 logical runs × 2 attempts = 32 HTTP, matching the cap; CAD runtime check passed with Python environment dependencies `jsonschema 4.26.0`, CadQuery `2.3.0`, OCP `7.9.3.0`; canonical candidate batch directory did not exist.
- The existing `run_ret006_offline_preflight()` helper itself remains an artifact integrity probe and reports `formal_preflight=false`; the formal result above is the combined read-only gate check, including canonical batch-directory, budget, retrieval identity, and CAD-runtime checks. This distinction is intentional.
- No labels were opened by the runner; labels were hash-verified separately. No credentials were read, network/model called, batch/ledger/directory created, or CAD/STEP operation run. `FORMAL_EVALUATION_ALLOWED=False` remains unchanged.
- A first ad hoc probe attempt used a nonexistent `ReferencePool.display_entries()` method and exited before producing results; it had no side effects. The corrected probe used the pool's validated candidate record and passed all checks.
- Next gate: obtain a separate explicit owner approval for the exact live batch, provider/model, 16 logical runs, 32 HTTP cap, and credential/network use. Preflight pass does not itself authorize requests.
