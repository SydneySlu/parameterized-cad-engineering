# PHASE-2 共享契约执行自检

日期为 2026-11-29。基线为 `eaf077a`，目标分支为 `codex/phase-2-shared-contract-and-probe`。

- 修改范围为 `src/cadv2/` 中的本地共享契约和轴环包、`tests/cadv2/test_contract.py` 及本目录中的契约和知识包文档。GOPR 外部探针由统筹 Agent A 维护，几何 A/B/C 完整验收由 CAD 与验证执行者维护。
- 旧轨移交复跑 `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:. work/benchcad-output/venv/bin/python -m tests.cad_compilation.test_handoff`，正常目录行通过并产出一个实体，非法第二螺钉由规则拒绝。
- 共享契约专项执行 `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:. work/benchcad-output/venv/bin/python -m unittest discover -s tests/cadv2 -p test_contract.py -v`，7 项通过。覆盖 JSON 往返、双向绑定、非法操作、单位、端口、环依赖、绑定不一致、补丁约束和旧规则拒绝。
- 轴环实现自检实际跑完 15/15 目录行的新旧构造和 STEP 往返，原生摘要全部通过冻结比较，每行体积差为 0。原始调试日志位于 `work/stage2/contract-smoke/cross-geometry.log`，正式可复跑入口为 `tests/cadv2/run_equivalence.py`，A/B/C 的最终结果以 CAD 验证交付为准。
- 独立复核待负责人派发。统筹收集候选提交。后续复核重点为旧 Schema 是否仅在轴环包引用，图和绑定拒绝是否发生于内核运行前，以及替换族 ID 或几何拓扑时是否继续复用同一注册表和执行器。
