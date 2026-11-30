# 阶段 3A 闸门 2 三轮独立只读复核回执

**BLOCK，暂缓进入阶段 3B。** 候选 `f2deec616993e23fd93380c96e828ee8690d60f3`，分支 `codex/phase-3-exp1-and-family-onboarding`。二轮锚点 `f58af4249609f2c6b8d2c3a4c10a0f5f5d6ac973`，总基线及本地 main `ddfa0937a73a8637f5aa1afe0e5d898a0ca38910`。

## 两项放行阻断

1. **冻结分母可被输入副本缩小。** 从副本删除导轨 `rail.width`，同时删除对应 `deformation.expect_hold`，原命令退出 0，保留六名额但导轨两轨各按 7/7 计满分。这是输入解释层的问题，候选提交中的清单本身保持原来的 8/5/7。`run_exp1.py:415` 由传入清单构造需求，419 行只校验变形字段与当前清单成分一致，479 行只固定轨道、名额和族。应固定每族需求 ID 集与唯一性，副本仍可按已验收方式覆盖测试输入和判定值。
2. **同一输入的规则边界仍有分歧。** 导轨 `slot_count=4.0` 在旧轨通过，实际导出并回读有效单实体 STEP。新轨在规则入口返回 `CATALOG_MISMATCH`。旧轨 `runner.py:99` 的元组比较接受 4.0 与 4 等值，新轨 `packs/slotted_din_rail/__init__.py:28` 要求 int。两轨应明确采用同一整数类型或归一化口径，并把此案例纳入现有边界表。

## 五项复验

| 项目 | 裁定 | 独立证据 |
|---|---|---|
| 增量、冻结 JSON、归档 | 通过 | 1 新增、12 修改，共享核心无二轮到三轮差异。冻结路径零差异，无 3B 代码。新增修改文件未命中个人绝对路径，diff check 通过。二轮归档与仓外原件仅差末尾空行。以 JSON 解析逐值断言原、新 20 项需求对象与分母相等。变更将合法输入、冲突数据和变形移入同一文件，记录导轨有符号变化，叉头变形总长用 Oracle 实测差，并补充保持项。 |
| 几何与覆盖率 | 通过 | 直径 2 mm 穿孔在 X=5 和 12 mm 均判封底 false，缺失体积各 6.283185 mm³。X=8 mm 处从 2 mm 局部削至 1.2 mm，缺失 2.513274 mm³，也判 false。三例仅扣 `socket.closed_bottom`，6/7，整链退出 1。导轨盲槽剩 4/8，四项 `rail.slot_*` 失分。叉头单侧堵孔剩 3/5，`clevis.pin_hole_diameter`、`clevis.pin_hole_axis_height` 失分。Oracle STEP 开口 Z=2、内底 Z=−74 mm，杯深 76 mm。正常及变形 Oracle 12/12。 |
| 输入、终态、STEP | 冻结分母 BLOCK，指定探针通过 | 冲突孔径改回 6.6 后，两轨均接受该输入，导致冲突检查失败。预期码改为 GEOMETRY_RULE 后，实际两个 CATALOG_MISMATCH 均导致失败。变形到深度 57 mm，测得 −19 mm 对 +19 mm，判失败。预期改为 +19.002 mm，实际 +19 mm，超过 0.001 mm 容差，判失败。四个副本均两轨 fail、退出 1。正常 12 路径全部位于 out 下，各回读为有效单实体。实际旧轨构造器和新轨构图入口各注入 RuntimeError，均退出 1，JSON 保留六名额，唯一失败项记录 stage=build、error_type 和 message。 |
| 双轨规则、旧轨测试、LOC | 边界 BLOCK，计量通过 | 指定三个输入均前置同码拒绝。附加负宽度、字符串直径、临界杯深判定也一致。整数值的浮点表示仍有分歧。5 个旧轨测试方法含三族 IR 替换后二次 STEP 回读和双轨规则边界对比，产生文件的测试使用 TemporaryDirectory。LOC 与自动统计及候选回执逐项相符。 |
| 特征绑定、ADR-0031 | 通过 | 20 个需求 ID 均有匹配绑定。合法和变形图在 JSON 往返后全部 binding 可达。导轨所有槽实例覆盖宽、长、数、距，插座四孔覆盖孔径、数、节圆，杯深关联 flange-body、cavity-placed、cavity-cut。独立验证两种绑定顺序的跨需求锁优先，并复跑原死绑定 8/8、双拉伸与拉伸加回转的不可变圆弧 DAG，均过。 |

## 独立 LOC

去空行和纯注释，保留 docstring，规则含在各族实现中。旧轨 runner 按 AST 含装饰器互斥计算，包入口的说明行独立于 runner。新轨冻存 121 行已排除。

| 项 | 旧轨实现 | 旧轨规则 | 新轨实现 | 新轨规则 |
|---|---:|---:|---:|---:|
| 导轨 | 48 | 27 | 108 | 27 |
| 叉头 | 49 | 15 | 96 | 14 |
| 插座 | 36 | 12 | 88 | 13 |
| 族合计 | 133 | 54 | 292 | 54 |
| 公共 | 65 | | 76 | |
| 适配总计 | 198 | | 368 | |
| 独立夹具／冻结存量 | 14 | | 121 | |
| 测试净增 | 121 | | 289 | |

旧轨 runner 为 212=133+65+14。共享核心 5 文件加 56、删 9、净增 47，分配为 union 4、intersect 4、arc_polygon 24、共同契约适配 15。新旧族代码比 292/133≈2.20，候选承认新轨代码更多，并标注工时 `untracked_in_round1`／`not_instrumented`。

## 增量清单

```text
M	agent-work/data/PHASE-3/loc_accounting.py
M	agent-work/data/PHASE-3/measurement-protocol.md
M	agent-work/data/PHASE-3/requirements-v1.json
M	agent-work/data/PHASE-3/run_exp1.py
A	agent-work/reviews/PHASE-3/gate2-independent-review-second-block.md
M	agent-work/reviews/PHASE-3/gate2-receipt.md
M	experiments/exp1_legacy/runner.py
M	experiments/exp1_legacy/test_legacy_smoke.py
M	src/cadv2/packs/_simple.py
M	src/cadv2/packs/clevis_fork_head/__init__.py
M	src/cadv2/packs/slotted_din_rail/__init__.py
M	src/cadv2/packs/speaker_pole_mount_socket/__init__.py
M	tests/cadv2/test_phase3_families.py
```

## 固定环境复跑

`PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:.`，解释器 `work/benchcad-output/venv/bin/python`，保护整个仓库树禁止写入，禁止 IP 网络，临时输出指向本目录。以下八条命令全部退出 0。

```text
-m unittest discover -s tests/cadv2 -v
-m unittest discover -s experiments/exp1_legacy -v
agent-work/data/PHASE-3/run_exp1.py --requirements agent-work/data/PHASE-3/requirements-v1.json --out /tmp/phase3-gate2-independent-review-r3/exp1
-m cadv2.probes.gopr --spec-root work/stage2/gopr-source/efa8f167f00e95aa555ccd1f549d1a2acf757126 --out /tmp/phase3-gate2-independent-review-r3/gopr
-m tests.cadv2.run_equivalence --out /tmp/phase3-gate2-independent-review-r3/equivalence
agent-work/reviews/PHASE-3/verify_ret001.py --tracked-only --out /tmp/phase3-gate2-independent-review-r3/ret001
-m unittest tests.schema.test_set_screw_shaft_collar tests.typed_cad_ir.test_axis_mapping tests.typed_cad_ir.test_schema_contract tests.cad_compilation.test_handoff tests.cad_compilation.test_compiler tests.integration.test_pipeline tests.integration.test_schema_to_ir tests.retrieval.test_ret005_pool tests.integration.test_ret005_pool_runner tests.demo.test_ret005_pool_server tests.integration.test_ret006_paired_runner -v
-m tests.cad_compilation.test_handoff
```

- CAD v2 23/23，实验旧轨 5/5，普通矩阵 6/6、Oracle 12/12。
- GOPR JSON 明确断言 `local_contract` 与两套各 6/6。
- 等价性目录 15/15、拒绝 8/8、变形 2/2、缺陷定位与跨拓扑各 1/1、B 层 620/620。
- RET-001 15 行、660/660，阶段 2 原报告及 tracked 报告 SHA-256 前后一致。
- 旧轨 11 模块 301 项，300 通过，既有样本数不足跳过 1 项。handoff 的合法构造和前置拒绝均通过。

探针位于本目录 `independent.py`，输出分别见 `independent-results.json`、`empty-family-requirements/exp1-results.json` 与各运行目录，LOC 证据见 `loc-independent.txt`。终检 `git status --short` 输出 0 字节，HEAD 为精确候选，真实模型调用为 0。
