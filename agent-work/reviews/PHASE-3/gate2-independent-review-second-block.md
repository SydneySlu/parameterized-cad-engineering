# 阶段 3A 闸门 2 二轮独立只读复核回执

**BLOCK。维持闸门 2，暂缓进入 3B。** 2026-11-30。

唯一候选 `f58af4249609f2c6b8d2c3a4c10a0f5f5d6ac973`，分支 `codex/phase-3-exp1-and-family-onboarding`。首轮锚点 `97fbc2e0be676e5a0fb854ca47a8a585c9f1cf74`，本地 main 与总基线均为 `ddfa0937a73a8637f5aa1afe0e5d898a0ca38910`。

## 必须返修

1. **封底连续性仍会假通过。** 独立探针在新轨插座的杯底坐标 `(X,Y)=(5,0) mm` 处钻直径 2 mm 的贯通孔。回读实体内外点检测在 `(5,0,-75)` 显示底壁由有材料变为空腔，中心底壁保留。六名额整链仍退出 0，插座新轨 `closed_bottom_continuous=true`、覆盖率 7/7，Oracle 面数 13→14，相对体积误差 0.015536%。封底检测仅采样全局轴心的半径 0.35 mm 柱体，从外底下方 0.1 mm 起长 2 mm，并将任意正交体积作为连续性证据。应按杯底有效区域核验内外通路与实体连续性。导轨／叉头的贯通布尔检查须进入对应需求的评分，两个首轮盲孔反例目前仍分别报告 8/8、5/5。定位 `run_exp1.py:110`、`:118`、`:135`、`:224`。
2. **按冻结明细执行并保留可复查终态。** 旧新轨需求错配与新版合法构图异常已能正常落盘。冻结副本将叉头预期长度变化改为 120 mm、插座冲突孔径改回合法 6.6 mm，矩阵仍退出 0。Runner 从代码常量读取合法输入、冲突及变形，且变形取绝对值。单独验证把插座杯深从 76 减到 57 mm，会被判为符合预期增量 19 mm。注入旧轨构造器 RuntimeError 虽有六名额和错误文本，但缺结构化阶段、类型和冻结覆盖率字段。六个常规成功名额 JSON 中的 STEP 路径均已随临时目录删除。需用冻结数据核对冲突和有方向的变形，统一异常结构与保留证据。定位 `run_exp1.py:317`、`:356`、`:379`、`:402`、`:456`，`experiments/exp1_legacy/runner.py:183`。
3. **对齐规则与重算不重复的 LOC。** 旧轨 IR 已实际被构造器消费。首轮导轨 pitch 与插座 depth 差异修正，叉头 `d2=5` 仍能通过旧轨并生成 STEP，新轨在构造前返回 `CATALOG_MISMATCH`。额外复现导轨 `slot_count=4.5` 仅新轨接受，叉头 `is_long=0.0` 仅新轨接受，插座 `hole_bcd=120` 都拒绝但错误码不一致。旧轨三个 IR 类正文被重复入账 30 行，三个装饰器归入公共层。新轨公共 184 是 63 行本轮增量加 121 行冻结包存量。按下表更新自动账目和回执，旧轨测试补上 IR 消费与双边规则矩阵。定位 `experiments/exp1_legacy/runner.py:76`、`:105`、`:140`，`loc_accounting.py:49`、`:83`、`:115`。
4. **特征绑定应覆盖决定需求的参数和重复实例。** 严格 manifest、Kernels、Registry 和运行时 schema 三项一致。20/20 需求均有可达锁定绑定，18 项瞄准参数。导轨与插座的计数仍各只绑定成品端口。孔径／槽宽只关联首个实例，孔距和节圆分别只关联首个槽端与首个孔位。杯深只关联外杯轮廓，实测深度由开口面与内底共同决定，仍缺内腔或开口约束。应补足直接相关参数／特征的可定位关联。现有测试只要求同族至少两个目标节点。定位三族 pack 的 `binding_specs`，`tests/cadv2/test_phase3_families.py:74`。

## 五项判定

| 项目 | 判断 | 独立证据 |
|---|---|---|
| 增量、归档、路径 | 边界通过，归档为摘要 | 1 新增、12 修改。冻结路径零差异，未进入 3B，`git diff --check ddfa093..f58af42` 通过。新增与修改内容无个人绝对路径。归档主结论、故障及数字与原回执相符，杯深裁定写入摘要，完整原文的目录、表格和逐项证据由 /tmp 引用保留。归档应显式标为摘要，避免误读为原件。 |
| 内特征及杯深 | 5/5 首轮反例拦截，仍 BLOCK | 固定 Oracle 的 STEP 回读开口 Z=2 mm、内底 Z=−74 mm，净深 76 mm。新旧轨实测一致。测量协议留有口径变更，冻结 JSON 第 57 行仍为 76 mm、axial-cavity-depth。新增偏心孔整链假通过。 |
| 终态、覆盖率、异常 | 部分通过，BLOCK | 100→101 后两轨均 fail/false、覆盖率 7/8、退出 1。注入新轨构图异常，六名额仍落盘，保留 legal/RuntimeError/原因，退出 1。指定三个冲突的错误码对齐。冻结值、方向、异常归一化与 STEP 保留仍见上一节。 |
| LOC、专用 IR、规则 | IR 消费通过，规则与计量 BLOCK | 独立替换三个 IR 字段，回读导轨 X=101、叉头 X≈13、插座 Z=79 mm，验证构造器消费类型化字段。旧轨 3 个方法均循环三族，组内测合法、三项标准拒绝及单外尺寸变形，缺 IR 字段消费断言、错误码和双轨边界对比。工时字段按缺失记录。 |
| 契约与绑定 | JSON 与 ADR 不变量通过，特征映射待补 | manifest 精确含 union、intersect、arc_polygon，未含 loft。序列化回读后逐 ID 检查 20 个可达绑定。每族两个锁顺序共 6/6 拒绝，死绑定 8/8 拒绝，双拉伸与拉伸＋回转 STEP 有效单体。 |

## 首轮五个独立 STEP 反例

从原首轮探针脚本复制，只改变输出位置，额外用独立内外点检测验证偏心孔。新版整链明确要求 requirements 与 features 同时通过。

| 反例 | 二轮独立结果 |
|---|---|
| 导轨一槽加 0.05 mm 封膜 | `through_slots=false`，槽内交体积 0.0192423 mm³，特征失败。逐 ID 仍 8/8。 |
| 叉头单侧销孔 0.05 mm 堵片 | `pin_hole_through=false`，交体积 0.0192423 mm³，特征失败。逐 ID 仍 5/5。 |
| 插座内底抬高 0.1 mm | 杯深 75.9 mm，期望 76.0 mm，失败。 |
| 插座中心直径 2 mm 通孔 | 底壁探针体积为 0，`closed_bottom=false`，整链退出 1。 |
| 安装孔不同圆 | 实测径向距 41.1 / 41.3 / 41.3 / 41.3 mm，`mount_holes_same_circle=false`，失败。 |

五个反例的 Oracle 体量检查均通过，失败来自新增特征门槛。独立脚本 `probes.py` 与 `targeted.py`、机器证据和实际 STEP 均在本目录。

## 完整增量清单

```text
M	agent-work/data/PHASE-3/loc_accounting.py
M	agent-work/data/PHASE-3/measurement-protocol.md
M	agent-work/data/PHASE-3/run_exp1.py
A	agent-work/reviews/PHASE-3/gate2-independent-review-first-block.md
M	agent-work/reviews/PHASE-3/gate2-receipt.md
M	agent-work/typed-cad-ir/PHASE-3/operation-graph-v1-extensions.json
M	experiments/exp1_legacy/runner.py
M	experiments/exp1_legacy/test_legacy_smoke.py
M	src/cadv2/packs/_simple.py
M	src/cadv2/packs/clevis_fork_head/__init__.py
M	src/cadv2/packs/slotted_din_rail/__init__.py
M	src/cadv2/packs/speaker_pole_mount_socket/__init__.py
M	tests/cadv2/test_phase3_families.py
```

## 双轨 LOC

独立计数基于 Git 精确树，去掉空行和纯注释。规则包含在对应族总额。IR 装饰器随类归属。括号内注明再去除 docstring 的数字。旧轨输入夹具与测试独立列账，冻结存量不加到 3A 增量。

| 项目 | 旧轨实现 | 旧轨规则 | 新轨实现 | 新轨规则 |
|---|---:|---:|---:|---:|
| 导轨 | 36 = 15 规则及适配 + 11 IR + 10 构造 | 15 | 89（88） | 18 |
| 叉头 | 43 = 9 规则及适配 + 12 IR + 22 构造 | 9 | 96（95） | 17 |
| 插座 | 33 = 9 规则及适配 + 10 IR + 14 构造 | 9 | 78（77） | 14 |
| 族合计 | 112 | 33 | 263（260） | 49 |
| 公共执行及辅助 | 44，runner.py 导入、OCP shim、异常、派发及 STEP 运行 | | 63（62），packs/_simple.py | |
| 独立输入夹具 | 14 | | 无新增独立文件 | |
| 模块说明 | runner.py 1 + __init__.py 1 | | packs/__init__.py 1，冻结 | |
| 冻结轴环知识包存量 | | | 120（119） | |
| 共享核心净增 | | | 47 | |
| 3A 知识包与旧轨实现，不含夹具及 docstring | **156** | **33** | **322**，加核心净增为 **369** | **49** |
| 测试 | 47，test_legacy_smoke.py | | 134，test_phase3_families.py | |
| CAD v2 冻结测试与辅助 | | | 679（672） | |

旧轨 `runner.py` 共 171 行，精确分为 112 族 + 44 公共执行 + 14 夹具 + 1 docstring。候选回执旧轨合计是 35+42+32+92=201，较 171 多计 30 行 IR 类正文。新公共的 184 = `_simple.py` 63 + 冻结轴环 120 + 冻结包入口 1。回执 CAD v2 的 94 未与单文件 134 的当前有效行数及新增行数一致。旧轨 47 行正确。审计脚本 `count_loc.py`。工时仍为 `untracked_in_round1` / `not_instrumented`；分项 `not_recorded`。

| 核心文件 | 加 / 删 / 净 | 并 | 交 | 圆弧截面 | 公共适配 |
|---|---:|---:|---:|---:|---:|
| backend.py | 25 / 0 / 25 | 3 | 3 | 13 | 6 |
| registry.py | 14 / 0 / 14 | 1 | 1 | 6 | 6 |
| validate.py | 11 / 6 / 5 | 0 | 0 | 5 | 0 |
| serialization.py | 4 / 1 / 3 | 0 | 0 | 0 | 3 |
| executor.py | 2 / 2 / 0 | 0 | 0 | 0 | 0 |
| 合计 | **56 / 9 / 47** | **4** | **4** | **24** | **15** |

## 复跑命令与状态

固定解释器 `work/benchcad-output/venv/bin/python`，`PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:.`。文件写入保护覆盖整个仓库树，IP 网络禁用，`TMPDIR` 和显式产物均在本目录。以下八条命令全部退出 0。

```text
-m unittest discover -s tests/cadv2 -v
-m unittest discover -s experiments/exp1_legacy -v
agent-work/data/PHASE-3/run_exp1.py --requirements agent-work/data/PHASE-3/requirements-v1.json --out /tmp/phase3-gate2-independent-review-r2/exp1
-m cadv2.probes.gopr --spec-root work/stage2/gopr-source/efa8f167f00e95aa555ccd1f549d1a2acf757126 --out /tmp/phase3-gate2-independent-review-r2/gopr
-m tests.cadv2.run_equivalence --out /tmp/phase3-gate2-independent-review-r2/equivalence
agent-work/reviews/PHASE-3/verify_ret001.py --tracked-only --out /tmp/phase3-gate2-independent-review-r2/ret001
-m unittest tests.schema.test_set_screw_shaft_collar tests.typed_cad_ir.test_axis_mapping tests.typed_cad_ir.test_schema_contract tests.cad_compilation.test_handoff tests.cad_compilation.test_compiler tests.integration.test_pipeline tests.integration.test_schema_to_ir tests.retrieval.test_ret005_pool tests.integration.test_ret005_pool_runner tests.demo.test_ret005_pool_server tests.integration.test_ret006_paired_runner -v
-m tests.cad_compilation.test_handoff
```

- CAD v2 21/21，旧轨实验 3/3。常规实验矩阵 6/6、Oracle 12/12。
- GOPR 严格解析 JSON，`local_contract`，离线规格映射和本地契约均 6/6。
- 轴环等价性为目录 15/15、规则 8/8、变形 2/2、缺陷定位 1/1、跨拓扑 1/1、B 层 620/620。
- RET-001 为 15 行、660/660，阶段 2 原报告与 tracked 报告 SHA-256 前后相同。
- 旧轨回归 301 项中 300 过、1 项既有跳过（需要至少 6 个样本），handoff 合法单实体以及前置拒绝均通过。

`git status --short` 终检无输出，字节数 0。HEAD 仍为候选。未修改仓库文件或冻结环境，真实模型调用 0。
