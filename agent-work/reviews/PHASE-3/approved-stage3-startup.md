# 阶段 3 规划与启动单（正式修订版）

## 批准与基线

- 唯一基线：`ddfa0937a73a8637f5aa1afe0e5d898a0ca38910`。
- 候选分支：`codex/phase-3-exp1-and-family-onboarding`。
- 阶段 3 已由负责人审定，并经 Codex 中枢开工前四条红线快检，以“附带最小红线修补后放行”结论批准。
- 固定环境：macOS arm64、Python 3.11.18、CadQuery 2.3.0、OCP 7.9.3.0、NumPy 1.26.4、jsonschema 4.26.0；解释器为 `work/benchcad-output/venv/bin/python`。禁止安装依赖或更改冻结环境。

## 阶段目标与范围

本阶段对应 `docs/NEW_PHASE_DIRECTION.md` 的阶段 3，遵循 `ADR-0030`、`ADR-0031` 和 `docs/STAGE1_SCOPE_AND_BASELINE_FREEZE.md`。目标是在三个新族上隔离对照旧方式与新方式的扩族工作量，并为阶段 4 准备五族 `cadv2` 知识包、基础几何核验、规则冲突与变形用例、Requirement Binding、有效单实体和 STEP 回读证据。阶段 3 结论仅限本阶段固定族和需求范围。

### 3A：实验一三族双轨

对照族为 `slotted_din_rail` / `slotted_din_rail_th35_7_5`、`clevis_fork_head`、`speaker_pole_mount_socket`。每族预注册旧轨和新轨各一个逻辑名额，共六个。两轨共用 `agent-work/data/PHASE-3/requirements-v1.json` 和验收程序。旧轨代码仅位于 `experiments/exp1_legacy/`，按干净精简的垂直硬编码方式实现，不得导入 `src/cadv2/`，不得依赖或修改冻结旧轴环模块。新轨实现于 `src/cadv2/packs/`，不得导入旧轨代码。

先冻结需求、容差、冲突输入、变形输入、名额及统计规则。随后只实现三族触发的最小通用共享原语并锁稳回归。3A 禁止实现 `solid.loft`，禁止编写 `stop_bar_tailpiece` 代码。完成双轨、实验度量和验证后，提交闸门 2 回执并强制暂停，等待负责人明确放行。

### 3B：第四族与五族联合回归

仅在负责人明确放行闸门 2 后启动。届时才可评估并实现 `solid.loft`，接入 `stop_bar_tailpiece` 新架构知识包并执行五族联合回归。3B 完成后停止在独立只读复核交接点，不自行扮演独立复核 Agent。

## 需求冻结与实验度量

三族冻结需求、预期值、单位、容差、来源、规则冲突输入和变形输入见 `agent-work/data/PHASE-3/requirements-v1.json`。冻结后不得因实现困难删项或改分母。更正必须保留原名额和变更记录，并同步应用于两轨。

每族每轨均记录计划名额、终态、失败/超时/未交付原因、冻结需求覆盖率、实体有效性、单实体、STEP 导出与回读、需求核验、工时及实现量。需求覆盖率以该族全部冻结需求为分母。阶段 2 既有共享操作复用率为调用阶段 2 操作节点数除以该族总操作节点数。跨族通用共享原语总复用率为调用阶段 2 与阶段 3 通用操作节点数除以总操作节点数，族专属代码不计入分子，两项逐族并列报告。

逐个新增共享原语记录操作 ID、触发来源族、首次实现工时、核心文件数及实现 LOC。三族触发的共享扩充单独记账；仅由 `stop_bar_tailpiece` 触发的扩充（例如 `solid.loft`）单列，不混入实验一。多族触发时逐一记录来源，区分首次实现与后续适配成本。

LOC 统一由脚本从基线差异复算。实现 LOC 排除空行、纯注释行、测试、文档、JSON/schema 静态目录数据和生成物。共享核心、族知识包、族规则、旧轨分别列账。规则 LOC 可注明包含在族专属总数内，汇总不得重复相加；测试 LOC 另报，不计入实现 LOC。适配工时、首次共享层原语扩充/重构工时分别记录。阶段 2 等价性矩阵与旧轨 11 模块回归分别报告通过数、总数及 skip 原因。

`agent-work/data/PHASE-3/run_exp1.py` 逐族运行旧轨与新轨的合法构造、规则冲突前置拒绝、参数变形、有效单实体、STEP 回读和冻结需求核验，并生成逐例结果及自动度量汇总。六个名额全部保留，失败、超时、未交付、阻断和无法验证均不得剔除。

## 共享核心与五族知识包

阶段 2 现有操作为 `profile.polygon.v1`、`profile.circle.v1`、`solid.extrude.v1`、`solid.revolve.v1`、`shape.transform.v1` 和 `boolean.cut.v1`。3A 可按需求增量添加通用布尔并、布尔交及带圆弧段的闭合截面操作。重复槽孔由知识包展开为操作图节点，不增加族专属阵列操作。新增操作采用新增版本 ID 与 schema/registry 条目，不改变已有 v1 语义。`solid.loft` 明确留到 3B。

所有契约扩展须保持 `ADR-0031` 三大不变量：全部 Requirement Binding 角色及可变性组合均须指向 `Graph.result` 或其传递依赖；跨需求同字段由 `locked` 优先；不可变 `ProfileGeometry` 等几何 DAG 可共享消费。阶段 2 的 13 项 `tests/cadv2`、轴环等价性和 GOPR 回归不得退化。

最终五族为新架构轴环 `set_screw_shaft_collar`、`slotted_din_rail`、`clevis_fork_head`、`speaker_pole_mount_socket` 和 `stop_bar_tailpiece`。每包应有稳定族 ID、版本、来源/许可记录、参数规范化和规则入口、图构建、需求/特征/绑定映射、几何核验及参数变形用例。每族至少有合法、冲突拒绝、变形案例；合法结果须为有效单实体并通过 STEP 回读。

## 边界与写入分工

- 统筹 Agent A 负责需求/度量冻结、协调、共享核心单写者安排、初验与交接材料。
- `src/cadv2/` 共享核心由单一实现负责人写入；各族目录可独立实现。
- `experiments/exp1_legacy/` 仅存三族旧轨实现和测试。
- `tests/cadv2/` 测试共享原语及新族；所有 `tests/cadv2/` 与 `experiments/exp1_legacy/` 单元测试使用 `tempfile.TemporaryDirectory()`，严禁硬编码向 `work/stage3/` 写入。
- 需求、度量、报告和复核输入写入 `agent-work/*/PHASE-3/`；RET-001 阶段 3 包装入口为 `agent-work/reviews/PHASE-3/verify_ret001.py`，不得修改或覆盖 `agent-work/reviews/PHASE-2/`。原始运行 JSON、STEP 和汇总输出位于忽略目录 `work/stage3/`。
- 固定旧轴环目录 `src/schema/`、`src/cad_compilation/`、`src/integration/`、`tests/schema/`、`tests/cad_compilation/`，前端演示、正式 `docs/` 和冻结 venv 均只读。禁止真实模型 API 调用、阶段 4 完整缺陷注入平台和阶段 5 修复控制器。
- 固定 BenchCAD 快照 MIT 源码仅获准本地科研使用。自产 STEP 与第三方参考继续标注 `license_scope_uncertain`。
- 负责人另行指定独立只读复核 Agent。复核材料放在仓库外的独立临时工作区。Codex 中枢负责开工前快检、终验及 `main`/正式 `docs/` 合入。

## 验收命令

从仓库根目录以固定解释器执行。两个 GOPR 判据都须解析 `gopr-results.json`，确认快照摘要中的 `upstream_preflight.decision == "local_contract"`、`offline_spec_mapping` 六项全通过、`local_contract` 六项全通过；仅退出码为 0 不构成 GOPR 验收通过。

```sh
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:.
CAD_PY=work/benchcad-output/venv/bin/python

"$CAD_PY" -m unittest \
  tests.schema.test_set_screw_shaft_collar \
  tests.typed_cad_ir.test_axis_mapping tests.typed_cad_ir.test_schema_contract \
  tests.cad_compilation.test_handoff tests.cad_compilation.test_compiler \
  tests.integration.test_pipeline tests.integration.test_schema_to_ir \
  tests.retrieval.test_ret005_pool tests.integration.test_ret005_pool_runner \
  tests.demo.test_ret005_pool_server tests.integration.test_ret006_paired_runner -q
"$CAD_PY" -m tests.cad_compilation.test_handoff
"$CAD_PY" agent-work/reviews/PHASE-3/verify_ret001.py --tracked-only
"$CAD_PY" -m tests.cadv2.run_equivalence --out work/stage3/shaft-collar-equivalence
"$CAD_PY" -m cadv2.probes.gopr \
  --spec-root work/stage2/gopr-source/efa8f167f00e95aa555ccd1f549d1a2acf757126 \
  --out work/stage3/gopr-regression
"$CAD_PY" -m unittest discover -s tests/cadv2 -v
"$CAD_PY" -m unittest discover -s experiments/exp1_legacy -v
"$CAD_PY" agent-work/data/PHASE-3/run_exp1.py \
  --requirements agent-work/data/PHASE-3/requirements-v1.json \
  --out work/stage3/exp1-review
git diff --check
git diff --check ddfa093..HEAD
```

所有单元测试须使用 `tempfile.TemporaryDirectory()` 清理运行产物，不向 `work/stage3/` 写入。等价性、GOPR 和实验运行入口使用全新输出目录。

## 退出门槛与停点

- 阶段 3A 的三族双轨六个名额均有终态；全部失败和无法验证名额留在分母并逐例说明。
- 三族冻结需求覆盖率、共享核心文件/LOC、族专属实现/规则 LOC、两种复用率、新增原语来源与成本、工时和旧轴环回归指标均可复算。
- 契约 v1 全绑定角色可达性、`locked` 优先和不可变几何 DAG 共享三项不变量零退化；原有 13 项 CAD v2 测试、轴环等价性和 GOPR 6/6 + 6/6 通过。
- 3A 完成后提交《闸门 2 回执与实验一对照报告》至 `agent-work/reviews/PHASE-3/gate2-receipt.md`，核实冻结路径和阶段 2 归档零差异、`solid.loft` 与 `stop_bar_tailpiece` 未触碰，并暂停等待负责人明确放行。不得自行进入 3B。
- 完成 3B 和独立只读复核、中枢终验及负责人确认后方可合入 `main` 并将阶段 3 标记为 `done`。
