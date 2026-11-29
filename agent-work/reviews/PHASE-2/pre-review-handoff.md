# 阶段 2 候选自检与独立复核交接

日期 2026-11-29。统筹 Agent A。任务 `RESEARCH-PHASE-2`，状态 `review`。基线 `eaf077aa2347a74034b063f625780a457de19efe`，候选分支 `codex/phase-2-shared-contract-and-probe`。本回执随候选提交交给负责人。独立复核由负责人派发，复核回执返回后再归档并出具《阶段 2 初验报告》。

实现与验证证据提交为 `530ede5`。候选分支的下一提交仅纳入本交接回执。

## 执行自检

| 里程碑 | 实际结果及证据 |
|---|---|
| 冻结基线 | 11 模块运行 301 项，300 通过，原有超大参考池用例跳过 1 项。handoff 合法案例为单实体，非法第二螺钉在构造前拒绝。RET-001 15 行、660 条 tracked-only 检查通过。 |
| 闸门 1 | GOPR 固定快照 6/6 文件双哈希通过，MIT 原文已核对。冻结环境依赖预检 4 项冲突，切换本地契约。离线规格映射与本地契约分别通过 3 个正例和 3 个拒绝例。 |
| BenchCAD | 固定快照 217/217 文件核验。8/8 候选有终态，CLI 8/8，规则冲突 8/8 前置拒绝，16/16 合法输入的构造及 STEP 回读为有效单实体，7/8 通过该族全部定点几何核查。 |
| v1 与几何 | 契约专项 7/7，实际跨拓扑 1/1。新旧轴环目录 15/15，拒绝 8/8，B 层 620/620，C 层 2/2，偏移反例及定位 1/1。20° 偏移通过 A 层，B 层定位到 `primary-angle`。修正后原始需求全部通过。 |

本地终选建议为新架构轴环加导轨、叉头、扬声器座、尾件四个整件。第 5 个新族可选锁销的 `shaft` 命名切片。轴承 `outer_ring` 为储备切片。电缆接头保留尺寸偏差结果，Minifix 的第三方来源待核。工业替补条件未触发。名单和切片范围待负责人确认。

## 交付入口

- `agent-work/data/PHASE-2/` 的 `source-license-matrix.md`、`family-decision-table.md`、`benchcad-results.json`、`audit_benchcad.py` 及执行 checkpoint。检查八族来源、适用许可、计划名额、终态和切片范围。原始运行材料在 `work/stage2/benchcad/audit-02/`。
- `agent-work/typed-cad-ir/PHASE-2/` 的操作契约、JSON Schema、领域知识包规范、GOPR 兼容性报告和执行 checkpoint。核对 `src/cadv2/` 的共享注册表、执行器、双向绑定和参数补丁边界。旧 Schema 适配位于 `src/cadv2/packs/shaft_collar/`。
- `agent-work/cad-validation/PHASE-2/` 的双轨报告及结构化摘要、`tests/cadv2/` 的真值、测量和复跑入口。原始轴环及跨拓扑结果位于 `work/stage2/equivalence-final/`，GOPR 回执在 `work/stage2/gopr-final/`。检查真实正反例结果、STEP 与运行记录绑定、B/C 输入和期望的独立性。
- `agent-work/reviews/PHASE-2/verify_ret001.py` 运行冻结校验器并重定向其报告。直接运行历史校验器时产生的三项生成差异已恢复为基线版本。

## 复跑命令

从仓库根执行，使用固定环境 macOS arm64、Python 3.11.18、CadQuery 2.3.0、OCP 7.9.3.0、NumPy 1.26.4 和 jsonschema 4.26.0。需要复跑时选用新的输出目录。独立复核若在其他设备执行，需要同版本的两份离线源快照和历史轴环回归输入。

```sh
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:.
CAD_PY=work/benchcad-output/venv/bin/python
git status --short
git diff --name-status eaf077a HEAD
git diff --check eaf077a HEAD
"$CAD_PY" -m unittest \
  tests.schema.test_set_screw_shaft_collar \
  tests.typed_cad_ir.test_axis_mapping tests.typed_cad_ir.test_schema_contract \
  tests.cad_compilation.test_handoff tests.cad_compilation.test_compiler \
  tests.integration.test_pipeline tests.integration.test_schema_to_ir \
  tests.retrieval.test_ret005_pool tests.integration.test_ret005_pool_runner \
  tests.demo.test_ret005_pool_server tests.integration.test_ret006_paired_runner -q
"$CAD_PY" -m tests.cad_compilation.test_handoff
"$CAD_PY" agent-work/reviews/PHASE-2/verify_ret001.py --tracked-only
"$CAD_PY" -m cadv2.probes.gopr \
  --spec-root work/stage2/gopr-source/efa8f167f00e95aa555ccd1f549d1a2acf757126 \
  --out work/stage2/gopr-review
"$CAD_PY" agent-work/data/PHASE-2/audit_benchcad.py --out work/stage2/benchcad/review-01
"$CAD_PY" -m unittest discover -s tests/cadv2 -v
"$CAD_PY" -m tests.cadv2.run_equivalence --out work/stage2/equivalence-review
```

建议先抽查轴环 `catalog-bore-020` 与非法第二螺钉，再抽查 `catalog-bore-080`、植入偏移、一个装配切片和电缆接头尺寸偏差。实际结果只覆盖上表的固定样本与有限规格子集。环形近似证据不覆盖真实螺旋牙或制造公差，源数据许可状态不外推给自产 STEP。
