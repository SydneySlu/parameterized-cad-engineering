# RET-006 final batch and CAD closeout — Codex read-only review

- Date: 2026-11-17
- Verdict: `pass`
- Review target: branch `codex/RET-006-HELDOUT-C0C1-SCOPE`, HEAD `17c7b3f2d7b97a8424319cf7d1d734f969aab8c9`
- Repository: `/Users/syd/Desktop/参数化 cad 工程辅助设计`
- Review mode: read-only audit of repository records and the ignored RET-006 batch. No batch, ledger, raw response, CAD, STEP or source artifact was modified.

## Reviewed scope

Read `AGENTS.md`, project status/plan/worklog/decisions, the handoff and delivery protocols, RET-006 scope/checkpoint, authorization/profile constants, batch summary, budget ledger, CAD confirmation results, and every eligible run's pipeline `summary.json`, `index.json`, and STEP metadata/hash. The evaluator-label file was read only as bytes for SHA-256 verification; its JSON/body was not parsed. Raw response bodies and credentials were not opened.

## Commands and evidence

- Verified repository root, branch, HEAD, clean worktree, and `git diff --check 63bf042..HEAD`.
- Fixed CAD venv read-only audit checked all six frozen artifact digests against the RET-006 authorization profile: inputs, labels, v5 prompt, contract, RET-002 config and RET-001 manifest. All matched.
- Batch identity is `ret006-heldout-paired-20261117-01`, provider/model `DeepSeek` / `deepseek-flash`; summary is `complete`, with 16 planned logical runs, 16 HTTP attempts, 32-attempt batch ceiling, and 2-attempt per-run ceiling. Ledger independently records 16 successful, claimed model attempts, one per logical run. Summary says evaluator labels were not read; `FORMAL_EVALUATION_ALLOWED=False` remains in force.
- All 10 eligible runs (H01/H02/H03/H06/H08 × C0/C1) have exact expected extracted parameters, `confirmed` status, deterministic Schema pass, successful pipeline status and `step_readback`. For each, the STEP exists inside its own logical-run directory; byte length and SHA-256 match both batch summary and confirmation record, and match pipeline `index.json`. Pipeline `summary.json` reports success with no errors.
- H04/H05/H07 × C0/C1 remain `blocked` with `SCOPE_CAD_DENIED` and `denied_by_scope`; no confirmation result or CAD output directory exists for those six runs.
- Owner reports that FreeCAD visual inspection of the generated STEP files found no issue. This is recorded as owner visual acceptance, not an independent CAD geometry certification.
- No model request, credential access, CAD execution, or STEP modification occurred during this review. No tests were run because this review only audited persisted run evidence; prior fixed-environment implementation tests remain documented in the checkpoint.

## Findings and next gate

No blocking findings in the reviewed closeout evidence. The experiment remains limited to case-level descriptive observations on eight fresh wording variants; it does not establish statistical significance, broad retrieval benefit, manufacturing suitability, or cross-family generalization. RET-006 remains `review` until the reviewed branch is merged to `main` under the project workflow.
