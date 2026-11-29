# RET-006 held-out paired C0/C1 — checkpoint

- Task: `RET-006-HELDOUT-PAIRED-C0C1-20261117-01`
- Status: `review` (the exact implementation was accepted and the authorized batch completed; all eligible CAD runs and owner visual inspection are complete; Codex read-only closeout review passed; merge to `main` remains the final task gate)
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
- At the time of the preflight record, the live-execution approval was still outstanding. The owner has since explicitly granted the exact approval; see “Live execution approval and implementation blocker” below.

## Live execution approval and implementation blocker

- Owner explicitly approved batch `ret006-heldout-paired-20261117-01`, DeepSeek `deepseek-flash`, 16 logical runs (8 inputs × C0/C1), at most 2 attempts per run / 32 HTTP total, and reading configured credentials plus sending real requests.
- Execution has not started. `RET006PairedService` still requires exact `FakeTransport`; `create_ret006_service()` is explicitly offline-only, and no RET-006 formal batch runner/approval-bound real transport path exists. The RET-004 live runner is bound to another profile, inputs, and batch and cannot be reused for this authorization.
- Do not bypass the profile by injecting a transport or calling lower-level providers. A RET-006-specific live entry must be implemented, budget-ledger-bound, tested, and independently reviewed before the approved live calls. The already completed preflight covered the current reviewed implementation; it must be repeated after any execution-path code change.
- The current approval covers model requests for this exact batch and budget. Any eligible CAD run still requires a fresh, per-condition/run owner confirmation after reviewing that run's extracted result; H04/H05/H07 remain permanently CAD-denied by scope.
- No credentials read, network/model request sent, batch/ledger created, or CAD/STEP run during the attempted transition. `FORMAL_EVALUATION_ALLOWED=False` remains unchanged.

## RET-006 live entry and post-implementation formal preflight

- Implementation candidate: RET-006 authorization now implements the common formal authorization contract while retaining the exact profile values; a separate approval record binds the already owner-approved batch/model/scope/16 runs/2 attempts/32 HTTP/credential-network permission. The explicit batch entry checks approval and read-only preflight before credential loading, then uses exact `DeepSeekTransport` wrapped by `BudgetAwareTransport` and `BudgetLedger` at the canonical batch directory.
- The shared extraction helper gained an optional raw-retention policy used only by the RET-006 formal entry. Raw responses remain under the ignored batch `raw/` directory; summary stores only allowlisted metadata and rejects paths escaping the batch. It still does not read evaluator labels or call CAD. H04/H05/H07 remain scope-denied; eligible runs remain `needs_confirmation` and require a fresh owner decision per input/condition before CAD.
- Added read-only `run_ret006_formal_preflight()` checking the frozen execution artifact integrity, profile matrix/budget, retrieval pool, CAD runtime, and absence of the canonical batch directory. It reads no credentials or labels and creates no files.
- Verification in fixed CAD venv (Python 3.11.18): `py_compile` passed; RET-006 + RET-005 pool/runner/server + RET-004 paired + conditions/retry + retrieval baseline: **264 passed, 1 existing skip**. Warnings were existing CadQuery/pyparsing and nptyping deprecations. `git diff --check` passed.
- Post-change read-only formal preflight: `ok=true`, no errors; exact batch `ret006-heldout-paired-20261117-01`, DeepSeek `deepseek-flash`, 16 logical runs, 2 attempts/run, 32 HTTP; CAD runtime passed; labels not read; `FORMAL_EVALUATION_ALLOWED=False`; batch directory absent.
- The new budget tests use temporary directories and a patched canonical-path guard only within the tests; they verify two per-run retry reservations, retry exhaustion accounting, out-of-scope run rejection, and no request. They did not create the authorized batch directory. Summary/raw tests check body/secret field exclusion and canonical batch containment.
- No production credentials read, external request, formal batch/ledger/raw output, CAD, or STEP was run. This is implementation/test evidence, not live experiment evidence. The approved live request scope remains exact to this batch and does not approve CAD confirmation.

## Codex review follow-up — preserve failed batch status

- 中枢定向复核重跑固定 CAD venv 套件，发现 live entry 外层 finalizer 会基于 pending confirmation 重算终态，可能把 `run_matrix()` 已标记的 `failed` 覆盖成 `awaiting_confirmation`；针对 operational failure 与 pending 同时出现的情形补充状态合并 helper 和回归测试。
- 修复规则：`failed` 优先保留；仅当矩阵成功时，pending run 才产生 `awaiting_confirmation`；无 pending 且所有矩阵运行正常时为 `complete`。
- 当前固定 CAD venv 定向回归：**266 tests passed, 1 existing skip**；`py_compile` 和 `git diff --check` 通过。只读 formal preflight 在代码修复后再次通过，精确 batch 目录仍不存在，六项冻结哈希匹配；CAD runtime 检查通过。既有 CadQuery/pyparsing、nptyping deprecation warnings 存在。
- 续任正常/失败案例：成功矩阵包含 pending run 时状态为 `awaiting_confirmation`；`failed` 矩阵同时含 pending run 时仍为 `failed`。离线 RET-006 matrix 正常配对与 malformed-envelope 失败分母测试均通过。
- 本轮未读取凭据或 labels 正文，未创建 batch/ledger/raw，未访问外网/模型，未运行 CAD/STEP。`FORMAL_EVALUATION_ALLOWED=False` 保持。
- 下一 gate：提交实现候选并提供 exact hash；独立只读复核、负责人接受该实现 hash 后，才可依既有 live 请求授权执行。模型抽取后的 eligible run 仍需逐条件新鲜负责人确认后才可进入 CAD。

## Exact implementation handoff

- Live runner 基线提交：`f23e458c5839c59cf3b391dcdacbfd162bdab921`（含 working tree 中的 live-path 候选）；收束提交：`cf75ca65815a6168577bf6211f624deea1569d87`（失败终态保真修复、测试和文档）；`1738e1efd04864d5c8bf1161e2a02e52f51e9a79`（RET-006 authorization/live runner 代码）。
- Exact review target HEAD：`96035664a6ef29ab635bf56a2de2009b12677e39`，branch `codex/RET-006-HELDOUT-C0C1-SCOPE`，提交后工作区干净。最新提交后重新运行只读 formal preflight：`ok=true`、无 errors、batch 目录不存在、CAD runtime pass、labels 未读、global formal gate false。
- Independent reviewer focus: approval is a profile-bound code object (authorization scope is exact and user authorization already exists in conversation); check that live entry never reaches credential loader before approval+formal preflight, actual requests always go through canonical-path budget ledger, raw metadata cannot escape batch, and failed/partial matrix cannot be finalized as complete. Verify summary denominator, retry cap, error evidence, hard CAD deny and that no live/CAD action is triggered by tests.
- After independent review, ask owner to accept this exact implementation HEAD. Only then invoke the approved RET-006 live batch. That model-request approval does not authorize CAD: present each eligible C0/C1 extraction separately to the owner and require fresh confirmation before running CAD; never CAD-run H04/H05/H07.
- No production credentials, live request, formal batch/ledger/raw, CAD or STEP was used while preparing this handoff.

## Independent review findings narrow fix — 2026-11-17

- Finding baseline: read-only review of `f2f9cdce2a7da3e8ecd8362c930ccb7ab4bc4413` reported two P1 authorization-boundary issues and one P2 raw-path issue. The review was supplied by the project owner; this work addresses the concrete entry/path findings and documents the provenance limit explicitly.
- Approval representation: `RET006Approval` now requires every field, including the exact approval basis, scope hashes, provider/model, run and HTTP ceilings, and credentials/network permission. The unconditional `approve_ret006_live_batch()` factory was removed. The type documentation explicitly says this object is a caller assertion and Python does not prove who created it. The actual approval remains the external conversation fact; this value is not a signature or identity credential.
- Formal service construction: `RET006PairedService(formal=True)` now requires the module-private entry token, an exact validated approval, and a successful formal-preflight result bound to the batch. The only production call site is `run_ret006_paired_batch()` after approval validation and read-only preflight. A direct public-constructor regression test verifies rejection before transport use. This is an in-process API boundary, not a security boundary against a malicious process with module access.
- Raw containment: `_safe_raw_meta()` now resolves existing paths strictly and only accepts a path under the canonical batch `raw/` directory. Regression coverage rejects a file at the batch root and a symlink escaping `raw/`.
- Validation: fixed CAD venv `PYTHONPATH=src:. work/benchcad-output/venv/bin/python -m unittest tests.integration.test_ret006_paired_runner tests.retrieval.test_ret005_pool tests.integration.test_ret005_pool_runner tests.demo.test_ret005_pool_server tests.integration.test_ret004_paired_runner tests.llm.test_conditions tests.llm.test_retry tests.retrieval.test_retrieval_baseline -q` — **268 passed, 1 existing skip**. Existing CadQuery/pyparsing/nptyping deprecation warnings only. Read-only `run_ret006_formal_preflight(auth=authorize_ret006(), approval=...)` — `ok=true`, no errors; exact 16 runs, 2 attempts/run, 32 HTTP, CAD runtime passed, labels not read, formal gate false. Canonical batch directory remains absent. No credentials, network/model requests, batch/ledger/raw, CAD, or STEP were used.
- Remaining review boundary: because Python cannot authenticate the creator of a caller-provided approval assertion, the independent reviewer must confirm the code and documentation do not overclaim provenance enforcement. Before live execution, the orchestrator must rely on the actual explicit owner authorization in the conversation; an approval object alone is insufficient evidence of owner identity.
- Next gate: commit this exact candidate, then ask a different agent to perform read-only review of the exact HEAD. After a passing review, the owner must accept the exact implementation hash before the already authorized live batch can be invoked. H04/H05/H07 remain permanently CAD-denied; every other run needs fresh per-run confirmation before CAD.

## Live batch result and per-run confirmation gate — 2026-11-17

- Owner accepted implementation HEAD `63bf04263192c398f365ee372318253cb021fa3e`; the exact batch execution approval was already explicitly granted in this conversation.
- Before execution, verified repository root, branch, accepted HEAD, clean workspace, and absence of the canonical batch directory. The runner repeated formal preflight immediately before credentials: `ok=true`, exact batch/profile, six frozen hashes match, labels not read, CAD runtime available, 16 logical runs, 2 attempts/run, 32 HTTP ceiling, global formal gate false.
- Executed only `run_ret006_paired_batch()` for batch `ret006-heldout-paired-20261117-01`, DeepSeek `deepseek-flash`; 16/16 logical runs completed with 16 HTTP attempts total. No run needed retry. Ledger and summary both report 16 attempts; summary is `awaiting_confirmation` with all 16 planned records retained. Sixteen raw response files and only their paths/lengths/hashes are retained under ignored `batch/raw/`; raw bodies were not opened during post-run audit. Evaluator labels were not read.
- Results: H01 (`bore_d=24`), H02 (`bore_d=30`), H03 (`bore_d=70`, `second_screw=0`), H06 (final corrected `bore_d=12`), and H08 (`bore_d=24`, `width=16`) each returned `answer` with Schema pass in both C0 and C1. Each of those ten condition-specific runs remains `needs_confirmation` / `pending` / CAD `not_run`. For C1, the fixed pool's top-1 source IDs were respectively `catalog-bore-020`, `catalog-bore-020`, `catalog-bore-050`, `catalog-bore-020`, and `catalog-bore-020`.
- H04 C0/C1 returned `refuse`, Schema `SECOND_SCREW_CONSTRAINT`, and remain permanently `denied_by_scope`; H05 C0/C1 returned `refuse` for unsupported H7 tolerance and remain permanently `denied_by_scope`; H07 C0/C1 returned `refuse`, Schema `CATALOG_MISMATCH`, and remain permanently `denied_by_scope`.
- Post-run audit confirmed 16 logical records, 16 ledger attempts, 16 raw files, and no pipeline/CAD/STEP files in the batch. No CAD or STEP was run. These results are a small descriptive comparison only; they do not establish broad retrieval benefit or statistical generalization.
- Next gate: present each of the ten eligible logical runs separately to the owner. Only a fresh explicit confirmation for the exact logical run and extracted parameters may enter CAD; declines or missing confirmation remain unrun. H04/H05/H07 can never enter CAD under this scope.

## Per-run CAD confirmation and STEP result — 2026-11-17

- Owner explicitly confirmed H02 C0/C1 (`bore_d=30`), H03 C0/C1 (`bore_d=70`, `second_screw=0`), and H08 C0/C1 (`bore_d=24`, `width=16`) for CAD. This grants six exact logical-run confirmations only.
- RET-006 in-memory `confirm()` records offline confirmation and does not call CAD. For this explicit confirmation, each persisted run was reconstructed only after validating the batch/profile, summary binding hashes, ledger count, frozen input hash, exact logical run ID, pending state, `answer`, Schema pass, no errors/unsupported fields, and exact approved parameters. Each output root was checked absent before use. No raw response bodies or evaluator labels were read.
- Used existing deterministic `confirm_pool_run(..., confirmed=True)` and the standard pipeline for the six exact states. Each run wrote to its own `cad-confirmations/<logical_run_id>/<pipeline_uuid>/` path; each reached `success` / `step_readback`.
- Independent local audit checked the six summary entries, confirmation result records, pipeline summaries, run indexes, STEP existence, containment under that run's directory, size, SHA-256, and equality with pipeline index/readback records. All passed. The first audit probe assumed an incorrect nested index key and exited read-only; inspection of the actual flat index schema led to a corrected audit, which passed.
- Exact STEP evidence:
  - H02 C0: 137,187 bytes; SHA-256 `070f53c35bb5eeff487cf65c055036d0fa8f3a1191034daa2241e22be53156d3`.
  - H02 C1: 137,187 bytes; SHA-256 `efdb0ee0471fad9b02501222f2ab4993f8226d246c77bf463946a3b8bed4bf35`.
  - H03 C0: 174,090 bytes; SHA-256 `9aa6a0e08a90fef7508da824caf5bef8f642e754a96f97b2379270effed233f2`.
  - H03 C1: 174,073 bytes; SHA-256 `7faf74f958e129e8bf99f06e84d8a5122da7fef66e95df3c7e97659e8bb7adcc`.
  - H08 C0: 148,393 bytes; SHA-256 `ed15ada21ef9d387be5490d35e2f6e7f93e6f8ebd349d88f549b76edc7eb6c7d`.
  - H08 C1: 148,393 bytes; SHA-256 `89d66130dff2475c27cc7a2cbd94aec33088591243cf915d0aa9fba198f92f84`.
- Batch summary records the six confirmed/succeeded runs. H01/H06 C0/C1 remain `pending` / CAD `not_run`; H04/H05/H07 remain `denied_by_scope`. Batch remains `awaiting_confirmation`; model budget remains 16/32 HTTP. No further model requests were made.
- No FreeCAD GUI visual inspection has been performed. Next: optional owner visual inspection, or separately confirm H01/H06 per condition/run before any CAD. Current six STEP results are deterministic pipeline evidence, not manufacturing certification or evidence of broad retrieval benefit.

## Remaining eligible CAD runs confirmed — 2026-11-17

- Owner explicitly confirmed H01 C0/C1 (`bore_d=24`) and H06 C0/C1 (final corrected `bore_d=12`) for CAD. This authorizes exactly four logical runs; no model requests were authorized or sent in this step.
- Before execution, a read-only gate checked batch/profile IDs, `awaiting_confirmation`, all 16 summary rows, HTTP count 16, frozen input hash, RET-001 pool identity, the existing six confirmation records, per-run pending/`needs_confirmation`/answer/Schema-pass state, exact extracted and explicit parameters, deterministic Schema validation, denied-input exclusion, and absence of each output root.
- All four runs reached `success` / `step_readback`; each STEP is inside its own logical-run directory. Post-run audit checked all ten eligible runs' batch records, confirmation result entries, pipeline `summary.json`/`index.json`, STEP existence, containment, size and SHA-256. It also confirmed H04/H05/H07 remain `denied_by_scope` with no run output directory. Batch summary is `complete`; HTTP attempts remain 16/32; labels and raw response bodies were not read.
- New STEP evidence:
  - H01 C0: 148,393 bytes; SHA-256 `1341eb2b5e9fbc775b23617bff192fbdae88f895e8bec5bddd730ff32dd2356e`.
  - H01 C1: 148,393 bytes; SHA-256 `e57d1892a48f1d057b6ea3420a8aa0535c9fd73a5a461511e5225cb2e34e2a7c`.
  - H06 C0: 122,064 bytes; SHA-256 `7bf9b3a184b0d7ee20d9ec3602e149ac97d47f73f1153d056cad9c24f773c9a7`.
  - H06 C1: 122,064 bytes; SHA-256 `362b76ccacfa45b8e4fe26a4d51514a0944f2d3f75513f857c08f4736010b138`.
- Validation command: fixed CAD venv inline read-only audit over the exact batch; result `AUDIT PASS`, 10 CAD successes, 6 scope denies, labels not read, 16 HTTP attempts. A first post-run audit helper assumed a nonexistent `pipeline_summary.json`; it stopped after H01 C0 STEP generation. The actual pipeline evidence is `summary.json` and `index.json`; H01 C0 was recovered from those files, then the remaining three runs executed and the full audit passed. No output was overwritten or model request repeated.
- Current next step: owner performs FreeCAD visual inspection of all ten STEP files, then Codex performs final read-only closeout review. These STEP results remain deterministic pipeline/round-trip evidence, not manufacturing certification or broad retrieval-effect evidence.

## Owner visual inspection and final read-only closeout — 2026-11-17

- Owner reports that FreeCAD visual inspection of the generated STEP files found no issue. This is recorded as owner visual acceptance, not as a separate geometry certification.
- Codex read-only review: `pass`; report: `agent-work/reviews/RET-006-HELDOUT-PAIRED-C0C1-20261117-01-codex-closeout-review.md`.
- Verified exact batch/profile identity, all six frozen hashes, summary/ledger totals (16/16 HTTP, 16 planned runs, 32 cap), ten confirmed eligible runs and all corresponding STEP/pipeline summary/index hashes and sizes. H04/H05/H07 C0/C1 remain scope-denied with no CAD output. Labels JSON and raw bodies were not opened; labels hash was checked from bytes. `FORMAL_EVALUATION_ALLOWED=False` remains unchanged.
- No blocking findings. The task remains `review` pending merge to `main`; the empirical claim remains descriptive and limited to these eight inputs.
