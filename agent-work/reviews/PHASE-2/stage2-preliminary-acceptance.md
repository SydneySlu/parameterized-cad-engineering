# 阶段 2 初验报告

## 锚点与状态

- 冻结基线：本地 `main`，`eaf077aa2347a74034b063f625780a457de19efe`（`eaf077a`）。
- 代码与契约锚点：`6560d6e0d87184e6754b0785185e2f24ef5dbfe8`（`6560d6e`），位于候选分支 `codex/phase-2-shared-contract-and-probe`，已通过第三次独立只读复核 `PASS`。
- 阶段状态：阶段 2 自检与独立复核通过，提交本报告后交 Codex 中枢终验。终验合入前不标记为项目完成。

## 共享操作契约 v1

三轮独立复核形成闭环：首轮 `59ab3e2` 为 `BLOCK`，发现 `realizes` 节点可落在输出依赖链外、跨需求锁权限未采用 deny-overrides、共享截面可能在第二次消费时报错；第二轮 `03ca754` 为 `BLOCK`，发现死分支 `supports + locked` 仍可进入绑定索引；第三轮对 `6560d6e` 复验为 `PASS`，覆盖所有绑定角色的可达性、合法绑定索引和指定回归。

契约 v1 现冻结。每条绑定节点必须是 `Graph.result` 本身或其传递依赖，不可达绑定以 `UNREACHABLE_BINDING` 在构造前拒绝。跨需求同字段的 `locked` 采用 deny-overrides，补丁返回 `PATCH_LOCKED_TARGET`。不可变 `ProfileGeometry` 让拉伸和回转消费者分别重建截面工作平面，支持 DAG 中共享截面复用。

证据文件为 `agent-work/reviews/PHASE-2/independent-review-first-block.md`、`agent-work/reviews/PHASE-2/independent-review-second-block.md`、`agent-work/reviews/PHASE-2/independent-review-third-pass.md`、`agent-work/typed-cad-ir/PHASE-2/operation-contract-v1.md`、`src/cadv2/validate.py`、`src/cadv2/backend.py`、`tests/cadv2/test_contract.py`。

## 闸门 1 与实验基准池

GOPR-CAD 原规格与冻结 CadQuery/OCP 环境存在依赖和接口差异，按闸门 1 技术止损方案切换为本地共享操作契约。离线映射及本地契约正反例均有复跑证据，未修改冻结虚拟环境。

负责人拍板的最终 5 族为新架构轴环，以及 `slotted_din_rail`、`clevis_fork_head`、`speaker_pole_mount_socket`、`stop_bar_tailpiece`。书面储备为 `t_handle_ball_lock_pin/shaft` 和 `single_row_deep_groove_ball_bearing/outer_ring`。`metric_plastic_cable_gland` 的实测总长短 0.906345 mm，故暂缓；`minifix_cam_housing` 因第三方 SLDPRT 来源和授权未核实而暂缓。固定快照 MIT 源码获准本地科研实验使用；自产 STEP、供应商参考及第三方原件仍标注 `license_scope_uncertain`，对外发布或共享前需另行确权。决策表与许可材料见 `agent-work/data/PHASE-2/family-decision-table.md` 和 `agent-work/data/PHASE-2/source-license-matrix.md`。

## 验收结果

| 验收项 | 实际结果 |
|---|---|
| 旧轨兼容回归 | 11 模块、301 项，300 通过、1 个既有 skip。skip 用例要求至少 6 个 manifest 样本，冻结池有 3 个。 |
| CAD v2 测试 | `unittest discover -s tests/cadv2 -v`，13/13 通过。覆盖全角色死分支可达性反例、合法可达 supports、锁优先、共享截面和跨拓扑。 |
| GOPR | `local_contract`，离线规格映射 6/6、本地契约 6/6。 |
| 轴环等价性 | 目录 15/15、规则拒绝 8/8、B 层 620/620、C 层 2/2、20° 偏移定位 1/1、跨拓扑 1/1。 |
| RET-001 | 隔离 tracked-only 校验 15 行、660 项、零失败。 |
| 路径和差异 | 冻结路径零触碰；候选阶段 2 文件无本机仓库绝对路径；`git diff --check eaf077a HEAD` 通过。 |

## 中枢终验交接

请终验分支与锚点关系、阶段 2 路径边界、三轮复核归档、五族及许可决策、契约可达性和锁定语义，并复跑关键命令。交付材料如下：

- 复核与治理归档：`agent-work/reviews/PHASE-2/approved-stage2-startup.md`、`agent-work/reviews/PHASE-2/codex-four-red-lines-pass.md`、`agent-work/reviews/PHASE-2/independent-review-first-block.md`、`agent-work/reviews/PHASE-2/independent-review-second-block.md`、`agent-work/reviews/PHASE-2/independent-review-third-pass.md`、`agent-work/reviews/PHASE-2/pre-review-handoff.md`。
- 初验报告：`agent-work/reviews/PHASE-2/stage2-preliminary-acceptance.md`。
- 契约和实现：`agent-work/typed-cad-ir/PHASE-2/operation-contract-v1.md`、`agent-work/typed-cad-ir/PHASE-2/operation-graph-v1.schema.json`、`agent-work/typed-cad-ir/PHASE-2/domain-pack-v1.md`、`src/cadv2/`、`tests/cadv2/`。
- 候选与许可：`agent-work/data/PHASE-2/family-decision-table.md`、`agent-work/data/PHASE-2/source-license-matrix.md`、`agent-work/data/PHASE-2/benchcad-results.json`。
- 几何与回归报告：`agent-work/cad-validation/PHASE-2/equivalence-report.md`、`agent-work/cad-validation/PHASE-2/equivalence-results.json`、`agent-work/reviews/PHASE-2/verify_ret001.py`。

在仓库根目录、使用冻结环境复跑：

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
"$CAD_PY" -m unittest discover -s tests/cadv2 -v
"$CAD_PY" -m cadv2.probes.gopr \
  --spec-root work/stage2/gopr-source/efa8f167f00e95aa555ccd1f549d1a2acf757126 \
  --out work/stage2/gopr-terminal-review
"$CAD_PY" -m tests.cadv2.run_equivalence --out work/stage2/equivalence-terminal-review
"$CAD_PY" agent-work/reviews/PHASE-2/verify_ret001.py --tracked-only
git diff --check eaf077a HEAD
```

原始运行产物位于忽略目录 `work/stage2/`。旧轴环链路、正式 `docs/`、前端、冻结 Schema/IR 与虚拟环境保持只读。阶段 3 规划待后续明确启动。
