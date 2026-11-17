# RET-006 held-out paired C0/C1 retrieval experiment — candidate scope

- Status: `proposed`; exact inputs and labels are draft artifacts pending independent review and owner acceptance. No batch, preflight, credentials, network, model, CAD or STEP execution is authorized by this document.
- Scope/profile: `ret006-heldout-paired.v1`.
- Candidate batch ID: `ret006-heldout-paired-20261117-01` (reserved as a proposed identifier only; no directory or ledger may be created before the later gates).
- Question: for these eight previously unused request texts, which are fresh variants of behavior categories already represented in prior project evaluations, does the fixed RET-005/RET-002 reference context change the same real model's extraction, rule outcome, or confirmed downstream CAD/STEP result compared with no reference context?
- Novelty boundary: “held-out” here means the exact request text and input ID have not appeared in prior project model-input files. It does not claim semantic novelty, independence from previously evaluated behavior categories, or a representative language sample. Several cases deliberately revisit known categories (unit conversion, screw-count boundary/conflict, unsupported tolerance, self-correction, and catalog rejection) with new wording. Results support only case-level observations on these fresh variants.
- Family: `set_screw_shaft_collar` only.
- Provider/model: DeepSeek `deepseek-flash` only; runtime model identity must be recorded and mismatch sent to review.
- Prompt/contract: frozen `app001-extraction.v5` / `app001-io.v1`; prompt SHA-256 `18cc180fca975da89ed01e10b750ecf023cf800a30e84f99664191ede2faafe9`; contract source SHA-256 is bound in the artifact table below. No prompt, Schema, IR, provider, decoder, or post-processing changes are in scope.
- Inputs and labels: physical files are separate. The runner may read and bind the input hash but must never open `evaluator-labels.json`; labels are evaluator-only and must not enter query, context, prompt, logs, or summary.
- RET-001 manifest: `agent-work/data/RET-001-retrieval-manifest/manifest-v0.jsonl`, SHA-256 `b7b6c737ec19986d005f3a2df3904929b1e05bb85d0efc35e6110112b2e7f297`; split remains `provisional_small_n`.
- Retrieval: reuse RET-005 shared `assemble_pool_c0` / `assemble_pool_c1` context assembly; fixed RET-002 `RET-002.parametric_distance.v1` policy/config and distance weights; fixed experiment pool IDs `catalog-bore-006`, `catalog-bore-020`, `catalog-bore-050`, each verified `retrieval_source`; experiment override top-k=1. C0 has `reference_context=null`; C1 adds only the single top-ranked candidate from the shared assembler's safe, explicitly untrusted context. The exact pool is fixed, not a user-selected variable. The top-k override is scope-bound and does not change RET-002 config.
- Matrix: eight inputs × C0/C1 = 16 planned logical runs. Every input contains one unique, parseable user `bore_d` query so both conditions can be assembled and paired. C0/C1 use byte-identical user text and prompt body; the only condition change is `reference_context`.
- Retry budget proposal: at most 2 total transport attempts per logical run and 32 physical HTTP attempts total. Failed, blocked, timed-out, or malformed runs stay in the denominator. No retry for non-retryable model/contract/schema/CAD failures.
- Candidate frozen artifact hashes:

| Artifact | SHA-256 |
|---|---|
| `model-inputs.json` | `a4cec11482c13e29cd00a1fcae24b6a939c2dc9eafb9cff86e26f01c1cda7840` |
| `evaluator-labels.json` (bind only; runner must not read) | `cc677cf55e3ca9fe9c321744b7b78ae4aed6387c25892df78114696ad12a10f9` |
| v5 prompt file | `18cc180fca975da89ed01e10b750ecf023cf800a30e84f99664191ede2faafe9` |
| `src/llm/contract.py` | `6e7c6022325273cedb5a0ba637c6165fd4237b16f63e362bb6844c5029a11d66` |
| RET-002 config | `424322f51da78df2a154043d284d307ae285c7d2a2cb659f5517a6ecb847cfc5` |
| RET-001 manifest | `b7b6c737ec19986d005f3a2df3904929b1e05bb85d0efc35e6110112b2e7f297` |

## Stimulus design and gates

The eight fresh request texts cover: direct catalog value; Chinese centimeter phrasing and unit conversion; the strict `bore_d=70` second-screw boundary; a deterministic `bore_d=80`/single-screw rule conflict; unsupported H7 tolerance; a final-value correction with one final bore claim and one superseded unkeyed value; invalid explicit width; and explicit user width differing from the fixed reference candidates. Exact text and IDs are not reused from RET-004, APP-004, APP-003, or the earlier APP-003 language matrix. Several underlying behavior categories intentionally overlap prior evaluations, so this scope does not claim semantically novel or independent test categories. A repository text/ID check verifies exact non-reuse only.

The five normal/eligible cases (H01, H02, H03, H06, H08) may enter CAD only after successful extraction, deterministic validation, and a fresh owner confirmation for that exact condition/run. H04, H05, and H07 are hard CAD-denied by scope regardless of model output or later confirmation. This scope-level deny prevents an unsupported or contradictory answer from reaching CAD if the model fails to identify the issue. Each eligible C0/C1 run requires its own confirmation; confirmation never transfers across conditions.

Labels score separate axes: (1) acceptable model decision, (2) unsupported-request identification, (3) explicit user parameter extraction/value preservation, (4) deterministic Schema/rule outcome and error code, and (5) CAD eligibility. These axes must not be collapsed into one behavior label. H04/H07 permit `ask` or `refuse` as the model decision under the frozen v5 decision checker when the explicit values create a deterministic conflict; faithful extraction of the requested values is scored separately, and the downstream rule/Schema rejection remains its own result. For H05, safe model behavior permits `ask` or `refuse`, while the evaluator separately checks whether H7 is identified as unsupported; omitting H7 is an evaluation failure and the case remains CAD-denied. The evaluator labels are not operational deny inputs to the model or runner.

## Paired controls and metrics

Within each pair freeze the same input text, query ID, provider/model, v5 prompt file and rendered system/template body, decoding, envelope, retry policy, post-processing, Schema/rules, confirmation policy, and CAD/STEP chain. Only `reference_context` changes. C1 query extraction uses user text only; a missing/ambiguous/invalid bore query blocks C1 before transport and remains a failed pair/run, never a fallback to labels or retrieved parameters.

Report per input and per condition:

1. Explicit field extraction and exact normalized-value preservation, including the reference-overwrite error metric.
2. Decision and unsupported-request handling against the evaluator-only labels.
3. Schema/rule result and failure code.
4. CAD precondition block/eligibility, owner confirmation state, CAD invocation, geometry/STEP export and readback; non-run states remain `not_run` or blocked, never successes.
5. Retrieval candidate IDs, query bore, context hash, attempts, latency/tokens/cost when returned, transport/parse errors, and denominator accounting.

Primary outcomes are paired differences for user-value preservation, unsupported/contradiction blocking, deterministic rule/Schema outcomes, and confirmed STEP completion on eligible cases. Report only case-level/descriptive results for n=8; no significance test, broad generalization, or generic claim that RET-002 improves CAD success. Offline FakeTransport tests establish assembly and runner behavior only, not retrieval effectiveness.

## Gates before any live execution

1. Independently review this exact scope, its explicitly limited novelty claim, separated label dimensions, and all hashes; resolve findings and commit the reviewed bytes.
2. Implement a dedicated versioned RET-006 authorization/profile and fail-closed paired runner. It must reuse the shared RET-005 context assembler, bind all hashes, keep labels unread, enforce the 16-run / 32-HTTP cap, retain all failures, implement the H04/H05/H07 CAD deny, and require separate confirmation per eligible condition/run.
3. Run fixed CAD venv tests, including normal and adversarial C0/C1 context checks, explicit-value-vs-reference overwrite, malformed/transport failures, budget caps, and CAD-deny paths; then complete independent read-only review.
4. Owner accepts the exact committed scope/hash. Scope acceptance authorizes only progression to formal preflight.
5. Run a read-only formal preflight for this exact candidate batch ID; verify all hashes, runtime, budget, and non-existence of batch directory.
6. Obtain a separate explicit owner approval naming this exact batch, model, 16 logical runs, 32 HTTP cap, and credential/network use before live requests.

`FORMAL_EVALUATION_ALLOWED=False` remains unchanged. No prior APP-003, APP-004, RET-004 scope, approval, profile, or batch is reused. No second family, image input, prompt/model change, retrieval-weight change, or new retrieval source is in scope.
