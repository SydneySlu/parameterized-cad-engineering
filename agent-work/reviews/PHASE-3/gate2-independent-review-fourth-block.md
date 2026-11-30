# 阶段 3A 闸门 2 四轮独立只读复核回执

**BLOCK，暂缓进入 3B。** 候选 `c9735076559dfdc5afb8b997b477243f147dbe53`，分支 `codex/phase-3-exp1-and-family-onboarding`。父锚点 `f2deec616993e23fd93380c96e828ee8690d60f3`，冻结基线及本地 main `ddfa0937a73a8637f5aa1afe0e5d898a0ca38910`。

## 仍需返修

冻结 ID 集合、唯一性及六名额校验有效，冻结的变形目标和保持项归属仍可被副本改写。`agent-work/data/PHASE-3/run_exp1.py:63`–67 只校验两组键的合并结果，对照的也是全部需求 ID。独立副本把 `socket.cup_depth` 由目标移到保持项，令杯深输入仍为合法值 76 mm，把 `socket.flange_od` 换成唯一目标并设差值为零。两轨实际杯深均为 76→76 mm，法兰外径差值均为 0，两个变形报告仍都判通过。整链退出 0 并生成 12 份 STEP。另一副本把法兰外径从保持项移至目标并设差值为零，保留杯深目标，同样退出 0。应分别对照冻结清单校验目标组和保持组的 ID，保留已验证的数值覆盖能力。

## 四项复验

| 项目 | 判定 | 独立证据 |
|---|---|---|
| 增量边界、归档、路径 | 通过 | 1 新增、8 修改，核心和冻结需求 JSON 与三轮比较均为零差异。相对总基线，冻结 docs、阶段 2 归档、旧轴环、前端与 venv 路径无差异。无 3B 代码和个人绝对路径，diff check 通过，三轮归档与原件逐字节一致。 |
| 冻结分母、副本覆盖 | **BLOCK** | 七个缺失、未知或重复 ID 的副本均在 `requirements_validation` 阶段退出 1，落盘结构化诊断，无 artifacts 目录或 STEP。变更目标与保持项的分组仍能移除冻结变形目标，见上。 |
| 离散、布尔双轨规则 | 通过 | 导轨、叉头 10 个离散用例及三族 25 个尺寸字段各 True/False，共 60 组同码。导轨 slot_count、model_index、叉头 is_long 均按要求拒绝浮点及布尔并返回 CATALOG_MISMATCH。导轨 side_relief 异常均为 UNSUPPORTED_SIDE_RELIEF。尺寸布尔为 INVALID_PARAMETER，含插座 bore_d、depth、hole_bcd。正常与变形合法整数两轨均通过。 |
| LOC 与写入隔离 | 通过 | 旧轨 runner.py 216=135 族（规则 56）+67 公共+14 夹具。新轨 370=292 族（规则 54）+78 公共，已排除 121 冻结存量。核心加 56、删 9、净 47，分项 4/4/24/15。测试净增 123/354，CAD v2 总量 1033。两套单测的文件产物用 TemporaryDirectory，仓库树禁止写入时均通过。 |

结构反例分别为删除 rail.width 与保持项、删除整族、加入未知需求 ID、重复 ID 凑数、删除变形目标引用、换成未知保持项引用、同一 ID 同时设为目标和保持项。每例返回 `error_type=ValueError` 和具体 missing/unknown/duplicate。正常副本的期望改成 101，两轨 7/8 且退出 1。期望改成 100.0005 时，容差 0.001 使整链通过，改为 0.0001 使整链失败。预期拒绝码及有符号差值的覆盖均经过前置校验并使两个插座名额失败。所有探针表达与结果见同目录 `independent.py`、`independent-results.json`。

## 增量清单

```text
M	agent-work/data/PHASE-3/run_exp1.py
A	agent-work/reviews/PHASE-3/gate2-independent-review-third-block.md
M	agent-work/reviews/PHASE-3/gate2-receipt.md
M	experiments/exp1_legacy/runner.py
M	experiments/exp1_legacy/test_legacy_smoke.py
M	src/cadv2/packs/_simple.py
M	src/cadv2/packs/clevis_fork_head/__init__.py
M	src/cadv2/packs/slotted_din_rail/__init__.py
M	tests/cadv2/test_phase3_families.py
```

## 固定环境复跑

`PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:.`，解释器 `work/benchcad-output/venv/bin/python`，仓库树禁止写入，IP 网络禁用，TMPDIR 与产物根目录在本目录。八条命令均退出 0。

```text
-m unittest discover -s tests/cadv2 -v
-m unittest discover -s experiments/exp1_legacy -v
agent-work/data/PHASE-3/run_exp1.py --requirements agent-work/data/PHASE-3/requirements-v1.json --out /tmp/phase3-gate2-independent-review-r4/exp1
-m cadv2.probes.gopr --spec-root work/stage2/gopr-source/efa8f167f00e95aa555ccd1f549d1a2acf757126 --out /tmp/phase3-gate2-independent-review-r4/gopr
-m tests.cadv2.run_equivalence --out /tmp/phase3-gate2-independent-review-r4/equivalence
agent-work/reviews/PHASE-3/verify_ret001.py --tracked-only --out /tmp/phase3-gate2-independent-review-r4/ret001
-m unittest tests.schema.test_set_screw_shaft_collar tests.typed_cad_ir.test_axis_mapping tests.typed_cad_ir.test_schema_contract tests.cad_compilation.test_handoff tests.cad_compilation.test_compiler tests.integration.test_pipeline tests.integration.test_schema_to_ir tests.retrieval.test_ret005_pool tests.integration.test_ret005_pool_runner tests.demo.test_ret005_pool_server tests.integration.test_ret006_paired_runner -v
-m tests.cad_compilation.test_handoff
```

- CAD v2 24/24，实验旧轨 5/5，常规双轨 6/6、Oracle 12/12。
- GOPR JSON 断言 local_contract、离线规格映射与本地契约各 6/6。
- 等价性目录 15/15、规则拒绝 8/8、变形 2/2、缺陷定位及跨拓扑各 1/1、B 层 620/620。
- RET-001 15 行、660/660。阶段 2 原报告和被跟踪报告的 SHA-256 前后一致。
- 旧轨 301 项中 300 通过、1 项既有样本数不足跳过，handoff 通过。

终检 `git status --short` 输出 0 字节，HEAD 保持精确候选。所有复跑产物位于仓库外，真实模型调用为 0。
