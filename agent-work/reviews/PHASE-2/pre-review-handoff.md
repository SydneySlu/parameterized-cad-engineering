# 阶段 2 候选自检与独立复核交接

日期 2026-11-29。统筹 Agent A。任务 `RESEARCH-PHASE-2`，状态 `review`。基线 `eaf077aa2347a74034b063f625780a457de19efe`，候选分支 `codex/phase-2-shared-contract-and-probe`。本回执随候选提交交给负责人。独立复核由负责人派发，复核回执返回后再归档并出具《阶段 2 初验报告》。

首轮独立审查将候选 `59ab3e2` 判为 `BLOCK`，具体结论原样归档于 `independent-review-first-block.md`。按定向修订指令已在当前候选分支修复三个契约阻塞、单测临时目录卫生、契约规范文本，并记录负责人拍板的五族池。修订实现提交为 `7f502ac`。

## 执行自检

| 里程碑 | 实际结果及证据 |
|---|---|
| 冻结基线 | 11 模块运行 301 项，300 通过，原有超大参考池用例跳过 1 项。handoff 合法案例为单实体，非法第二螺钉在构造前拒绝。RET-001 15 行、660 条 tracked-only 检查通过。 |
| 闸门 1 | GOPR 固定快照 6/6 文件双哈希通过，MIT 原文已核对。冻结环境依赖预检 4 项冲突，切换本地契约。离线规格映射与本地契约分别通过 3 个正例和 3 个拒绝例。 |
| BenchCAD | 固定快照 217/217 文件核验。8/8 候选有终态，CLI 8/8，规则冲突 8/8 前置拒绝，16/16 合法输入的构造及 STEP 回读为有效单实体，7/8 通过该族全部定点几何核查。 |
| v1 与几何 | 契约专项 7/7，实际跨拓扑 1/1。新旧轴环目录 15/15，拒绝 8/8，B 层 620/620，C 层 2/2，偏移反例及定位 1/1。20° 偏移通过 A 层，B 层定位到 `primary-angle`。修正后原始需求全部通过。 |
| 定向修订 | 可达性拒绝 1/1、deny-overrides 拒绝 1/1、共享截面双消费者构造 1/1。跨拓扑与共享截面单测均使用系统临时目录。 |

负责人正式拍板新架构轴环加 `slotted_din_rail`、`clevis_fork_head`、`speaker_pole_mount_socket` 和 `stop_bar_tailpiece`。锁销 `shaft` 与轴承 `outer_ring` 仅为书面储备。电缆接头保留尺寸偏差结果，Minifix 的第三方来源待核。工业替补条件未触发。

## 交付入口

- `agent-work/data/PHASE-2/` 的 `source-license-matrix.md`、`family-decision-table.md`、`benchcad-results.json`、`audit_benchcad.py` 及执行 checkpoint。检查八族来源、适用许可、计划名额、终态和切片范围。原始运行材料在 `work/stage2/benchcad/audit-02/`。
- `agent-work/typed-cad-ir/PHASE-2/` 的操作契约、JSON Schema、领域知识包规范、GOPR 兼容性报告和执行 checkpoint。核对 `src/cadv2/` 的共享注册表、执行器、双向绑定和参数补丁边界。旧 Schema 适配位于 `src/cadv2/packs/shaft_collar/`。
- 首轮复核、批准的启动单与红线 PASS 回执位于 `agent-work/reviews/PHASE-2/`。复核者请对比首轮 BLOCK 中三条最小反例及本次对应测试。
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
git diff --check eaf077a HEAD
```

建议先抽查轴环 `catalog-bore-020` 与非法第二螺钉，再抽查 `catalog-bore-080`、植入偏移、一个装配切片和电缆接头尺寸偏差。实际结果只覆盖上表的固定样本与有限规格子集。环形近似证据不覆盖真实螺旋牙或制造公差，源数据许可状态不外推给自产 STEP。

## 二次独立复核交接点

候选 `03ca754b684a9740db6830a95ad72bfd0a3e5865` 的二次独立复核结论为 `BLOCK`，回执原样归档于 `independent-review-second-block.md`。该回执发现死分支 `supports + locked` 可通过校验。本次定向微修将所有绑定角色的可达性约束统一为 `UNREACHABLE_BINDING`，覆盖 `supports + locked` 和 `supports + editable`，并保留合法可达 `supports` 的回归断言。

经三次独立复核 `PASS` 锁定的代码与契约锚点为 `6560d6e0d87184e6754b0785185e2f24ef5dbfe8`。第三次 PASS 回执归档于 `independent-review-third-pass.md`，阶段 2 初验报告见 `stage2-preliminary-acceptance.md`。锚点专项 `tests/cadv2` 为 13/13 通过，GOPR 离线规格映射和本地契约各 6/6，轴环等价性为目录 15/15、拒绝 8/8、B 620/620、C 2/2、偏移 1/1、跨拓扑 1/1，旧轨为 301 项、300 通过、1 个既有 skip，RET-001 tracked-only 为 15 行、660 项通过。`git diff --check` 与绝对路径扫描通过。终验前不标记为项目完成。复核重点和交付路径列于初验报告。
