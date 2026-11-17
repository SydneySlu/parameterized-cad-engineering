# RET-006 held-out paired C0/C1 — checkpoint

- Task: `RET-006-HELDOUT-PAIRED-C0C1-20261117-01`
- Status: `review` (scope-preparation draft; not accepted/frozen, no implementation or execution approval)
- Initial scope-preparation commits: `221a3359cecea22f619ad4394cd7432043ae4ccc`, `cfdc26d5d6e4cc50f6080818777d4452afc309c2`
- Revision status: addressing independent review follow-up; exact scope/labels hashes updated, awaiting independent re-review before owner acceptance
- Base: `main`/`origin/main` `d4cd61ac5cc890d5f6bea1d1e46d52e812b67736`
- Working branch: `codex/RET-006-HELDOUT-C0C1-SCOPE`
- Worktree: shared repository `/Users/syd/Desktop/参数化 cad 工程辅助设计`

## Goal and boundary

Prepare a new eight-input held-out C0/C1 paired retrieval scope after RET-005. The inputs use a fixed 3-sample RET-001 `retrieval_source` pool and scope-bound RET-002 top-k=1. This work does not implement a runner/profile, create a batch/ledger, run formal preflight, read credentials, access network/model, or invoke CAD/STEP. `FORMAL_EVALUATION_ALLOWED=False` remains unchanged.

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

- Independent re-review must verify the revised exact hashes, limited novelty claim, separated label dimensions, all C1 queries and explicit parser support, label/runner separation, evaluation gates, and whether H04/H05/H07 hard-deny is represented in a future dedicated runner without exposing labels.
- After this scope is accepted, implement RET-006 profile/runner and offline tests. Only after implementation review and owner acceptance of exact committed hashes may a formal preflight be considered; live execution requires a separate exact-batch approval.
